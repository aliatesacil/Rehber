#include <assert.h>
#include <stdarg.h>
#include <stdlib.h>
#include <stdio.h>
#include "../../firmware/nrf91/RehberNrf91Cell/src/cell.c"
static unsigned checks,calls,fail_at,deletes,writes,closes,connects,send_calls,polls;
static int64_t fake_time;static bool cert_exists,registered,async_connect,wrong_clock,cancel_in_dns,bad_host_option,nettime_bad,nettime_short,extended_registration;
static int cmp_result,close_result,offline_result,poll_error,socket_error,recv_mode,send_mode;
static char cert[RC_CA_MAX+1],clock_text[21];static size_t cert_bytes,tx_size;
static const uint8_t *http_data;static size_t http_bytes,http_offset,http_chunk;static unsigned http_again;
static uint8_t sent_data[RC_TX_MAX];static uint32_t options;
#define CHECK(x) do{assert(x);++checks;}while(0)
static bool called(void){fake_time++;return ++calls==fail_at;}
static void reset(void){
 http_data=NULL;http_bytes=http_offset=0;http_chunk=RC_PAYLOAD;http_again=0;
 memset(&link,0,sizeof(link));link.fd=-1;cancelled=0;fake_time=1000;calls=fail_at=deletes=writes=closes=connects=send_calls=polls=0;
 cert_exists=false;registered=true;async_connect=wrong_clock=cancel_in_dns=bad_host_option=nettime_bad=nettime_short=extended_registration=false;
 cmp_result=close_result=offline_result=poll_error=socket_error=recv_mode=send_mode=0;cert_bytes=tx_size=options=0;memset(cert,0,sizeof(cert));
}
int64_t k_uptime_get(void){return fake_time;}
void k_sleep(int ms){fake_time+=ms;}
int nrf_modem_at_printf(const char*fmt,...){
 char b[256];va_list a;va_start(a,fmt);vsnprintf(b,sizeof(b),fmt,a);va_end(a);if(called())return -1;
 if(!strcmp(b,"AT+CFUN=0"))return offline_result;
 if(!strncmp(b,"AT%CCLK=\"",9)){assert(strlen(b)==32);memcpy(clock_text,b+9,20);clock_text[20]=0;return 0;}
 assert(!strcmp(b,"AT%XNETTIME=0,0")||!strcmp(b,"AT+CEREG=0")||!strcmp(b,"AT+CGDCONT=0,\"IPV4V6\",\"internet\"")||!strcmp(b,"AT+CFUN=1"));return 0;
}
int nrf_modem_at_cmd(void*out,size_t n,const char*fmt,...){
 char command[100];va_list a;va_start(a,fmt);vsnprintf(command,sizeof(command),fmt,a);va_end(a);if(called())return -1;
 if(!strcmp(command,"AT+CEREG?"))snprintf(out,n,"+CEREG: 0,%d%s\r\nOK\r\n",registered?1:2,extended_registration?",\"002F\",\"0012BEEF\",7":"");
 else if(!strcmp(command,"AT+CGATT?"))snprintf(out,n,"+CGATT: 1\r\nOK\r\n");
 else if(!strcmp(command,"AT%XNETTIME?"))snprintf(out,n,"%%XNETTIME: %s\r\nOK\r\n",nettime_bad?"1,0":nettime_short?"0":"0,0");
 else if(!strcmp(command,"AT+CCLK?")){char t[21];assert(cell_calendar(link.utc+(uint64_t)(fake_time-link.at)/1000,t));snprintf(out,n,"+CCLK: \"%s\"\r\nOK\r\n",wrong_clock?"20/01/01,00:00:00+00":t);}
 else assert(0);return 0;
}
int modem_key_mgmt_exists(nrf_sec_tag_t t,enum modem_key_mgmt_cred_type kind,bool*yes){assert(t==CELL_TAG&&kind==MODEM_KEY_MGMT_CRED_TYPE_CA_CHAIN);if(called())return -1;*yes=cert_exists;return 0;}
int modem_key_mgmt_cmp(nrf_sec_tag_t t,enum modem_key_mgmt_cred_type kind,const void*p,size_t n){assert(t==CELL_TAG&&kind==0);if(called())return -1;if(cmp_result)return cmp_result;return n!=cert_bytes||memcmp(p,cert,n)?1:0;}
int modem_key_mgmt_delete(nrf_sec_tag_t t,enum modem_key_mgmt_cred_type kind){assert(t==CELL_TAG&&kind==0);deletes++;if(called())return -1;cert_exists=false;return 0;}
int modem_key_mgmt_write(nrf_sec_tag_t t,enum modem_key_mgmt_cred_type kind,const void*p,size_t n){assert(t==CELL_TAG&&kind==0&&n<=RC_CA_MAX);writes++;if(called())return -1;memcpy(cert,p,n);cert_bytes=n;cert_exists=true;return 0;}
static struct nrf_sockaddr address;static struct nrf_addrinfo info;
int nrf_getaddrinfo(const char*host,const char*service,const struct nrf_addrinfo*hints,struct nrf_addrinfo**out){assert(!strcmp(host,"ocr.example.com")&&!strcmp(service,"443")&&hints->ai_socktype==NRF_SOCK_STREAM);if(called())return -1;info=(struct nrf_addrinfo){.ai_family=NRF_AF_INET,.ai_addr=&address,.ai_addrlen=sizeof(address)};*out=&info;if(cancel_in_dns)cell_cancel();return 0;}
void nrf_freeaddrinfo(struct nrf_addrinfo*p){assert(p==&info);}
int nrf_socket(int family,int type,int protocol){assert(family==NRF_AF_INET&&type==NRF_SOCK_STREAM&&protocol==NRF_SPROTO_TLS1v2);if(called())return -1;return 3;}
int nrf_setsockopt(int fd,int level,int option,const void*value,nrf_socklen_t n){
 assert(fd==3&&level==NRF_SOL_SECURE);if(called())return -1;options|=1u<<option;
 switch(option){case NRF_SO_SEC_HOSTNAME:assert(n==strlen("ocr.example.com")&&!memcmp(value,"ocr.example.com",n));if(bad_host_option)return -1;break;
 case NRF_SO_SEC_PEER_VERIFY:assert(n==sizeof(int)&&*(const int*)value==NRF_SO_SEC_PEER_VERIFY_REQUIRED);break;
 case NRF_SO_SEC_TAG_LIST:assert(n==sizeof(nrf_sec_tag_t)&&*(const nrf_sec_tag_t*)value==CELL_TAG);break;
 case NRF_SO_SEC_SESSION_CACHE:assert(*(const int*)value==NRF_SO_SEC_SESSION_CACHE_DISABLED);break;
 case NRF_SO_SEC_SESSION_CACHE_PURGE:break;
 case NRF_SO_SEC_CIPHERSUITE_LIST:assert(n==2*sizeof(int));break;
 default:assert(0);
 }return 0;
}
int nrf_fcntl(int fd,int cmd,int flags){assert(fd==3&&cmd==NRF_F_SETFL&&flags==NRF_O_NONBLOCK);return called()?-1:0;}
int nrf_connect(int fd,const struct nrf_sockaddr*p,nrf_socklen_t n){assert(fd==3&&p==&address&&n==sizeof(address));connects++;if(called())return -1;if(async_connect){errno=NRF_EINPROGRESS;return -1;}return 0;}
int nrf_poll(struct nrf_pollfd*p,nrf_nfds_t n,int ms){assert(n==1&&ms==100&&p->fd==3);polls++;fake_time+=100;if(called())return -1;if(poll_error){p->revents=NRF_POLLERR;return 1;}p->revents=p->events;return 1;}
int nrf_getsockopt(int fd,int level,int option,void*out,nrf_socklen_t*n){assert(fd==3&&level==NRF_SOL_SOCKET&&option==NRF_SO_ERROR&&*n==sizeof(int));if(called())return -1;*(int*)out=socket_error;return 0;}
ssize_t nrf_send(int fd,const void*p,size_t n,int flags){assert(fd==3&&flags==NRF_MSG_DONTWAIT);send_calls++;if(called())return -1;if(send_mode==1){errno=NRF_EAGAIN;return -1;}if(send_mode==2)return 0;if(n>7)n=7;assert(tx_size+n<=sizeof(sent_data));memcpy(sent_data+tx_size,p,n);tx_size+=n;return (ssize_t)n;}
ssize_t nrf_recv(int fd,void*p,size_t n,int flags){assert(fd==3&&flags==NRF_MSG_DONTWAIT&&n>0&&n<=RC_PAYLOAD);if(called())return -1;if(recv_mode==1){errno=NRF_EAGAIN;return -1;}if(recv_mode==2)return 0;if(http_data){if(http_again){http_again--;errno=NRF_EAGAIN;return -1;}if(n>http_bytes-http_offset)n=http_bytes-http_offset;if(n>http_chunk)n=http_chunk;memcpy(p,http_data+http_offset,n);http_offset+=n;return (ssize_t)n;}memcpy(p,"abc",3);return 3;}
int nrf_close(int fd){assert(fd==3);closes++;return called()?-1:close_result;}
static char pem[300];static size_t pem_len;
static struct rc_frame q,r;
static void issue(unsigned op,const void*p,size_t n){q.id++;q.op=(uint8_t)op;q.length=(uint16_t)n;memset(q.data,0,sizeof(q.data));if(n)memcpy(q.data,p,n);cell_execute(&q,&r);CHECK(r.id==q.id&&r.session==q.session&&r.op==q.op);}
static void config(void){
 memset(&q,0,sizeof(q));q.session=1234;uint8_t p[138]={8,15};pem_len=(size_t)snprintf(pem,sizeof(pem),"-----BEGIN CERTIFICATE-----\n%0100u\n-----END CERTIFICATE-----\n",0u);
 rc_p16(p+2,(uint16_t)pem_len);rc_p64(p+4,1791300000);memcpy(p+12,"internetocr.example.com",23);issue(RC_CONFIG,p,35);CHECK(r.status==RC_OK);
}
static void ca(void){uint8_t data[RC_PAYLOAD];rc_p16(data,0);memcpy(data+2,pem,pem_len);issue(RC_CA,data,pem_len+2);CHECK(r.status==RC_OK);}
static void open_ready(void){config();ca();issue(RC_OPEN,NULL,0);CHECK(r.status==RC_OK&&link.opened);}
#ifdef CELL_BACKEND_LIBRARY
void mock_reset(void){reset();}
void mock_advance(unsigned ms){fake_time+=ms;}
uint32_t mock_time(void){return (uint32_t)fake_time;}
void mock_http(const uint8_t*p,size_t n,size_t chunk,unsigned again){http_data=p;http_bytes=n;http_offset=0;http_chunk=chunk;http_again=again;}
size_t mock_sent_size(void){return tx_size;}
const uint8_t* mock_sent_data(void){return sent_data;}
void mock_fail_close(void){close_result=-1;}
void mock_fail_network(void){registered=false;}
int mock_closed(void){return link.closed;}
#else
int main(void){
 reset();open_ready();unsigned open_calls=calls;CHECK(options&(1u<<NRF_SO_SEC_HOSTNAME));CHECK(options&(1u<<NRF_SO_SEC_PEER_VERIFY));CHECK(writes==1&&!deletes);CHECK(!memcmp(link.ca,(char[RC_CA_MAX+1]){0},sizeof(link.ca)));
 issue(RC_SEND,"123456789012345",15);CHECK(r.status==RC_OK&&send_calls==3&&tx_size==15);issue(RC_RECV,NULL,0);CHECK(r.status==RC_OK&&r.length==3&&!memcmp(r.data,"abc",3));
 recv_mode=1;issue(RC_RECV,NULL,0);CHECK(r.status==RC_AGAIN&&!r.length);recv_mode=2;issue(RC_RECV,NULL,0);CHECK(r.status==RC_EOF);
 issue(RC_CLOSE,NULL,0);CHECK(r.status==RC_OK&&link.closed&&!link.opened&&link.fd==-1);CHECK(closes==1);
 for(unsigned fail=1;fail<=open_calls;fail++){reset();config();ca();fail_at=calls+fail;issue(RC_OPEN,NULL,0);if(calls>=fail_at){CHECK(r.status>=RC_CONFIG_ERROR&&!link.opened&&link.closed);CHECK(!r.length);}}
 reset();config();ca();cert_exists=true;memcpy(cert,pem,pem_len);cert_bytes=pem_len;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_OK&&!writes&&!deletes);
 reset();config();ca();cert_exists=true;cmp_result=-EIO;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_CERT_ERROR&&!writes&&!deletes);
 reset();config();ca();cert_exists=true;cert_bytes=1;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_OK&&writes==1&&deletes==1);
 reset();nettime_short=true;extended_registration=true;open_ready();CHECK(connects==1);
 reset();config();ca();wrong_clock=true;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_CLOCK_ERROR&&!connects);
 reset();config();ca();nettime_bad=true;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_CLOCK_ERROR&&!connects);
 reset();config();ca();cancel_in_dns=true;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_CANCELLED&&!connects);
 reset();config();ca();registered=false;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_TIMEOUT&&!connects&&fake_time>=181000);
 reset();config();ca();async_connect=true;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_OK&&polls);
 reset();config();ca();async_connect=true;socket_error=NRF_ECONNREFUSED;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_TLS_ERROR&&!link.opened);
 reset();config();ca();bad_host_option=true;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_TLS_ERROR&&!connects);
 reset();open_ready();send_mode=1;issue(RC_SEND,"abc",3);CHECK(r.status==RC_TIMEOUT&&link.closed&&tx_size==0);
 reset();open_ready();send_mode=2;issue(RC_SEND,"abc",3);CHECK(r.status==RC_IO_ERROR&&link.closed);
 reset();open_ready();close_result=-1;issue(RC_CLOSE,NULL,0);CHECK(r.status==RC_IO_ERROR);issue(RC_CLOSE,NULL,0);CHECK(r.status==RC_IO_ERROR&&closes==1);
 reset();open_ready();offline_result=-1;issue(RC_CLOSE,NULL,0);CHECK(r.status==RC_IO_ERROR);issue(RC_ABORT,NULL,0);CHECK(r.status==RC_IO_ERROR);
 reset();open_ready();link.tx_bytes=RC_TX_MAX;issue(RC_SEND,"x",1);CHECK(r.status==RC_LIMIT);
 reset();open_ready();link.rx_bytes=RC_RX_MAX;issue(RC_RECV,NULL,0);CHECK(r.status==RC_LIMIT);
 reset();config();fake_time+=300000;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_TIMEOUT&&!connects);
 reset();config();q.id--;issue(RC_OPEN,NULL,0);CHECK(r.status==RC_PROTOCOL_ERROR&&!connects);
 reset();config();q.session++;issue(RC_CA,"x",1);CHECK(r.status==RC_PROTOCOL_ERROR);
 reset();config();uint8_t wrong_offset[]={1,0,'x'};issue(RC_CA,wrong_offset,3);CHECK(r.status==RC_STATE_ERROR);
 reset();config();ca();link.ca[40]='"';issue(RC_OPEN,NULL,0);CHECK(r.status==RC_CERT_ERROR&&!writes);
 reset();config();cell_cancel();issue(RC_OPEN,NULL,0);CHECK(r.status==RC_CANCELLED);
 reset();config();issue(RC_CLOSE,"x",1);CHECK(r.status==RC_PROTOCOL_ERROR&&link.closed);
 reset();open_ready();fake_time+=300000;cell_idle();CHECK(link.closed&&!link.opened&&link.fd==-1);
 CHECK(cell_registration("0,1,\"002F\",\"0012BEEF\",7")==1);CHECK(cell_registration("0,90")==90);
 CHECK(cell_registration("0,11")==-1);CHECK(cell_registration("0,1\r\nERROR")==-1);CHECK(cell_registration("0,1,\"123")==-1);
 printf("PASS: %u real cellular backend assertions; modem/key/socket API mocked; no radio or TLS handshake hardware proof\n",checks);
}

#endif
