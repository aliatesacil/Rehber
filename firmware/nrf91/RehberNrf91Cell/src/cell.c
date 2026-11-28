#include "cell.h"
#include "NrfCellPolicy.h"
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <modem/modem_key_mgmt.h>
#include <nrf_modem_at.h>
#include <nrf_socket.h>
#include <nrf_errno.h>
#include <errno.h>
/* Application-owned, non-debug credential slot. Not an eSIM profile or IMEI. */
#define CELL_TAG 37141u
static struct {
 uint64_t session,utc;uint32_t last_id,tx_bytes,rx_bytes;
 int64_t at;uint16_t ca_expected,ca_used,cleanup_status;
 char apn[64],host[64],ca[RC_CA_MAX+1];
 bool configured,opened,closed,failed;int fd;
} link={.fd=-1};
static atomic_t cancelled;
void cell_cancel(void){atomic_set(&cancelled,1);}
static bool expired(void){int64_t age=k_uptime_get()-link.at;return age<0||age>=300000;}
static uint16_t allowed(void){return atomic_get(&cancelled)?RC_CANCELLED:expired()?RC_TIMEOUT:RC_OK;}
static bool query(const char*cmd,const char*prefix,char*out,size_t n,char**value){
 memset(out,0,n);return !nrf_modem_at_cmd(out,n,"%s",cmd)&&memchr(out,0,n)&&cell_value(out,prefix,value);
}
static bool utc_now(uint64_t*out){
 if(expired())return false;
 *out=link.utc+(uint64_t)(k_uptime_get()-link.at)/1000;return cell_utc_valid(*out);
}
static bool verify_clock(void){
 char b[80],*v,expect[21];uint64_t before,after;
 if(!utc_now(&before)||!query("AT+CCLK?","+CCLK: ",b,sizeof(b),&v)||!utc_now(&after)||after<before||after-before>2)return false;
 if(strlen(v)!=22||v[0]!='"'||v[21]!='"')return false;
 for(uint64_t t=before;t<=after;t++){if(cell_calendar(t,expect)&&!memcmp(v+1,expect,20))return true;}
 return false;
}
static bool set_clock(void){
 char text[21],response[80],*v;uint64_t utc;
 if(!query("AT%XNETTIME?","%XNETTIME: ",response,sizeof(response),&v)||(strcmp(v,"0")&&strcmp(v,"0,0")))return false;
 return utc_now(&utc)&&cell_calendar(utc,text)&&!nrf_modem_at_printf("AT%%CCLK=\"%s\",0",text)&&verify_clock();
}
static uint16_t cleanup(void){
 if(link.closed)return link.cleanup_status;
 uint16_t result=RC_OK;
 if(link.fd>=0){if(nrf_close(link.fd))result=RC_IO_ERROR;else link.fd=-1;}
 if(link.configured && !link.closed && nrf_modem_at_printf("AT+CFUN=0"))result=RC_IO_ERROR;
 link.opened=false;link.closed=true;link.cleanup_status=result;link.failed|=result!=RC_OK;
 rc_erase(link.ca,sizeof(link.ca));link.ca_used=0;
 return result;
}
void cell_cleanup(void){(void)cleanup();}
void cell_idle(void){if(link.configured&&!link.closed&&expired()){link.failed=true;(void)cleanup();}}
static uint16_t provision(void){
 bool exists=false;int err=modem_key_mgmt_exists(CELL_TAG,MODEM_KEY_MGMT_CRED_TYPE_CA_CHAIN,&exists);
 if(err)return RC_CERT_ERROR;
 if(exists){
  int match=modem_key_mgmt_cmp(CELL_TAG,MODEM_KEY_MGMT_CRED_TYPE_CA_CHAIN,link.ca,link.ca_used);
  if(!match)return RC_OK;
  if(match!=1)return RC_CERT_ERROR;
 }
 if(exists&&modem_key_mgmt_delete(CELL_TAG,MODEM_KEY_MGMT_CRED_TYPE_CA_CHAIN))return RC_CERT_ERROR;
 if(allowed()!=RC_OK)return allowed();
 if(modem_key_mgmt_write(CELL_TAG,MODEM_KEY_MGMT_CRED_TYPE_CA_CHAIN,link.ca,link.ca_used)||
    modem_key_mgmt_cmp(CELL_TAG,MODEM_KEY_MGMT_CRED_TYPE_CA_CHAIN,link.ca,link.ca_used))return RC_CERT_ERROR;
 return allowed();
}
static uint16_t register_lte(void){
 char b[256],*v;
 if(nrf_modem_at_printf("AT+CFUN=0")||nrf_modem_at_printf("AT%%XNETTIME=0,0")||
    nrf_modem_at_printf("AT+CEREG=0")||nrf_modem_at_printf("AT+CGDCONT=0,\"IPV4V6\",\"%s\"",link.apn)||
    nrf_modem_at_printf("AT+CFUN=1"))return RC_NETWORK_ERROR;
 int64_t at=k_uptime_get();
 while(k_uptime_get()-at<180000){
  uint16_t permit=allowed();if(permit)return permit;
  if(!query("AT+CEREG?","+CEREG: ",b,sizeof(b),&v))return RC_NETWORK_ERROR;
  int registration=cell_registration(v);if(registration<0)return RC_NETWORK_ERROR;
  if(registration==1||registration==5){
   if(!query("AT+CGATT?","+CGATT: ",b,sizeof(b),&v)||strcmp(v,"1"))return RC_NETWORK_ERROR;
   return RC_OK;
  }
  if(registration==3||registration==90)return RC_NETWORK_ERROR; /* registration denied, never retry as success */
  k_sleep(K_MSEC(500));
 }
 return RC_TIMEOUT;
}
static uint16_t socket_ready(short events,int64_t deadline){
 while(k_uptime_get()<deadline){
  uint16_t permit=allowed();if(permit)return permit;
  struct nrf_pollfd p={.fd=link.fd,.events=events};
  int n=nrf_poll(&p,1,100);if(n<0){if(errno==NRF_EINTR)continue;return RC_IO_ERROR;}
  if(n>0){if(p.revents&(NRF_POLLERR|NRF_POLLNVAL))return RC_IO_ERROR;
   if(p.revents&events)return RC_OK;
   if(p.revents&NRF_POLLHUP)return events==NRF_POLLIN?RC_OK:RC_IO_ERROR;
  }
 }
 return RC_TIMEOUT;
}
static uint16_t open_tls(void){
 uint16_t err=allowed();if(err)return err;
 if(link.ca_used!=link.ca_expected||!cell_pem(link.ca,link.ca_used))return RC_CERT_ERROR;
 /* This function is called only after GNSS stopped, before LTE activation. */
 if(nrf_modem_at_printf("AT+CFUN=0"))return RC_NETWORK_ERROR;
 err=provision();if(err)return err;
 err=register_lte();if(err)return err;
 if(!set_clock())return RC_CLOCK_ERROR;
 struct nrf_addrinfo hints={.ai_flags=NRF_AI_NUMERICSERV,.ai_family=NRF_AF_UNSPEC,.ai_socktype=NRF_SOCK_STREAM},*res=NULL;
 /* Modem DNS/AT/close calls may block. Dedicated worker keeps host RX separate;
  * cancellation is checked on return, not claimed to interrupt these SDK calls. */
 int dns=nrf_getaddrinfo(link.host,"443",&hints,&res);
 err=allowed();
 if(dns||!res||err){if(res)nrf_freeaddrinfo(res);return err?err:RC_DNS_ERROR;}
 if((res->ai_family!=NRF_AF_INET&&res->ai_family!=NRF_AF_INET6)||!res->ai_addr){nrf_freeaddrinfo(res);return RC_DNS_ERROR;}
 link.fd=nrf_socket(res->ai_family,NRF_SOCK_STREAM,NRF_SPROTO_TLS1v2);
 if(link.fd<0){nrf_freeaddrinfo(res);return RC_TLS_ERROR;}
 int verify=NRF_SO_SEC_PEER_VERIFY_REQUIRED,cache=NRF_SO_SEC_SESSION_CACHE_DISABLED;
 nrf_sec_tag_t tag=CELL_TAG;const int ciphers[]={NRF_TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256,NRF_TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256};
 if(nrf_setsockopt(link.fd,NRF_SOL_SECURE,NRF_SO_SEC_PEER_VERIFY,&verify,sizeof(verify))||
    nrf_setsockopt(link.fd,NRF_SOL_SECURE,NRF_SO_SEC_TAG_LIST,&tag,sizeof(tag))||
    nrf_setsockopt(link.fd,NRF_SOL_SECURE,NRF_SO_SEC_HOSTNAME,link.host,strlen(link.host))||
    nrf_setsockopt(link.fd,NRF_SOL_SECURE,NRF_SO_SEC_SESSION_CACHE,&cache,sizeof(cache))||
    nrf_setsockopt(link.fd,NRF_SOL_SECURE,NRF_SO_SEC_SESSION_CACHE_PURGE,&cache,sizeof(cache))||
    nrf_setsockopt(link.fd,NRF_SOL_SECURE,NRF_SO_SEC_CIPHERSUITE_LIST,ciphers,sizeof(ciphers))||
    nrf_fcntl(link.fd,NRF_F_SETFL,NRF_O_NONBLOCK))err=RC_TLS_ERROR;
 else {
  int connected=nrf_connect(link.fd,res->ai_addr,res->ai_addrlen);
  if(connected && errno!=NRF_EINPROGRESS)err=RC_TLS_ERROR;
  else if(connected){
   err=socket_ready(NRF_POLLOUT,k_uptime_get()+30000);
   int error=-1;nrf_socklen_t n=sizeof(error);
   if(!err&&(nrf_getsockopt(link.fd,NRF_SOL_SOCKET,NRF_SO_ERROR,&error,&n)||n!=sizeof(error)||error))err=RC_TLS_ERROR;
  }
 }
 nrf_freeaddrinfo(res);if(err)return err;
 if(!verify_clock())return RC_CLOCK_ERROR;
 err=allowed();if(err)return err;
 link.opened=true;rc_erase(link.ca,sizeof(link.ca));return RC_OK;
}
static uint16_t send_bytes(const uint8_t*p,size_t n){
 if(!n||n>RC_TX_MAX-link.tx_bytes)return RC_LIMIT;
 size_t offset=0;int64_t deadline=k_uptime_get()+10000;
 while(offset<n){
  uint16_t err=allowed();if(err)return err;
  if(k_uptime_get()>=deadline)return RC_TIMEOUT;
  int sent=nrf_send(link.fd,p+offset,n-offset,NRF_MSG_DONTWAIT);
  if(sent>0&&(size_t)sent<=n-offset){offset+=(size_t)sent;continue;}
  if(sent<0&&(errno==NRF_EAGAIN||errno==NRF_EWOULDBLOCK)){
   err=socket_ready(NRF_POLLOUT,deadline);if(err)return err;continue;
  }
  return RC_IO_ERROR;
 }
 link.tx_bytes+=(uint32_t)n;return RC_OK;
}
static uint16_t receive_bytes(struct rc_frame*r){
 if(link.rx_bytes>=RC_RX_MAX)return RC_LIMIT;
 size_t cap=RC_RX_MAX-link.rx_bytes;if(cap>RC_PAYLOAD)cap=RC_PAYLOAD;
 int n=nrf_recv(link.fd,r->data,cap,NRF_MSG_DONTWAIT);
 if(n<0)return errno==NRF_EAGAIN||errno==NRF_EWOULDBLOCK?RC_AGAIN:RC_IO_ERROR;
 if(n==0)return RC_EOF;
 if((size_t)n>cap)return RC_IO_ERROR;
 r->length=(uint16_t)n;link.rx_bytes+=(uint32_t)n;return RC_OK;
}
void cell_execute(const struct rc_frame*q,struct rc_frame*r){
 memset(r,0,sizeof(*r));r->session=q->session;r->id=q->id;r->op=q->op;r->status=RC_STATE_ERROR;
 if(q->status||q->length>RC_PAYLOAD||!q->session||!q->id){r->status=RC_PROTOCOL_ERROR;goto fail;}
 if(!link.configured){
  if(link.failed||link.closed||q->op!=RC_CONFIG||q->id!=1||q->length<12||atomic_get(&cancelled))goto fail;
  const uint8_t*p=q->data;size_t a=p[0],h=p[1];uint16_t n=rc_u16(p+2);uint64_t utc=rc_u64(p+4);
  if(q->length!=12+a+h||!cell_label((const char*)p+12,a,false)||!cell_label((const char*)p+12+a,h,true)||
     n<128||n>RC_CA_MAX||!cell_utc_valid(utc)){r->status=RC_CONFIG_ERROR;goto fail;}
  link.session=q->session;link.last_id=q->id;link.utc=utc;link.at=k_uptime_get();link.ca_expected=n;
  memcpy(link.apn,p+12,a);memcpy(link.host,p+12+a,h);link.configured=true;r->status=RC_OK;return;
 }
 if(q->session!=link.session||link.last_id==UINT32_MAX||q->id!=link.last_id+1){r->status=RC_PROTOCOL_ERROR;goto fail;}
 link.last_id=q->id;
 if(q->op==RC_ABORT||q->op==RC_CLOSE){
  if(q->length){r->status=RC_PROTOCOL_ERROR;goto fail;}
  if(q->op==RC_ABORT)cell_cancel();
  r->status=cleanup();return;
 }
 r->status=allowed();if(r->status)goto fail;
 if(link.closed||link.failed){r->status=RC_STATE_ERROR;goto fail;}
 switch(q->op){
 case RC_CA:
  if(link.opened||q->length<=2||rc_u16(q->data)!=link.ca_used||q->length-2u>(unsigned)(link.ca_expected-link.ca_used)){r->status=RC_STATE_ERROR;break;}
  memcpy(link.ca+link.ca_used,q->data+2,q->length-2);link.ca_used+=(uint16_t)(q->length-2);r->status=RC_OK;return;
 case RC_OPEN:
  r->status=q->length||link.opened?RC_STATE_ERROR:open_tls();break;
 case RC_SEND:
  r->status=!link.opened?RC_STATE_ERROR:send_bytes(q->data,q->length);break;
 case RC_RECV:
  r->status=!link.opened||q->length?RC_STATE_ERROR:receive_bytes(r);break;
 default:r->status=RC_PROTOCOL_ERROR;break;
 }
 if(r->status<RC_CONFIG_ERROR)return;
 fail:link.failed=true;r->length=0;rc_erase(r->data,sizeof(r->data));(void)cleanup();
}
