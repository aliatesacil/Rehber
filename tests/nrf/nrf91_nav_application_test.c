#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#define main firmware_main
#include "../../firmware/nrf91/RehberNrf91Nav/src/main.c"
#undef main
struct device fake_device;
static unsigned checks,call_index,fail_index,abort_calls;
static int tx_mode,buf_fail,read_fail,gpio_error;
static int64_t fake_time=1000;
static char calls[24][80];
static struct nrf_modem_gnss_pvt_data_frame fake_pvt;
#define CHECK(x) do {assert(x);++checks;} while(0)
static int record(const char *s) {
 assert(call_index<24);strcpy(calls[call_index++],s);
 return call_index==fail_index ? -1 : 0;
}
static void reset(void) {
 transport_fault=0;fix_generation=0;tx_result=0;gnss_running=false;modem_ready=false;
 call_index=fail_index=abort_calls=0;tx_mode=buf_fail=read_fail=gpio_error=0;fake_time=1000;
 sample_sequence=0;
 memset(calls,0,sizeof(calls));memset(rx_busy,0,sizeof(rx_busy));
 rx_bytes.count=0;tx_done.count=0;clear_fix();
}
int nrf_modem_lib_init(void) {return record("init");}
int nrf_modem_at_printf(const char *fmt,...) {
 char s[80];va_list a;va_start(a,fmt);vsnprintf(s,sizeof(s),fmt,a);va_end(a);return record(s);
}
int nrf_modem_at_cmd(char *out,size_t n,const char *fmt,...) {
 char s[80];va_list a;va_start(a,fmt);vsnprintf(s,sizeof(s),fmt,a);va_end(a);
 if (record(s)) return -1;
 snprintf(out,n,"nRF9151-LACA\r\nOK\r\n");return 0;
}
int nrf_modem_gnss_event_handler_set(void (*cb)(int)) {assert(cb==gnss_event);return record("handler");}
int nrf_modem_gnss_fix_interval_set(uint16_t n) {assert(n==1);return record("interval");}
int nrf_modem_gnss_fix_retry_set(uint16_t n) {assert(n==0);return record("retry");}
int nrf_modem_gnss_nmea_mask_set(uint16_t n) {assert(n==0);return record("nmea");}
int nrf_modem_gnss_use_case_set(uint8_t n) {assert(n==1);return record("hot");}
int nrf_modem_gnss_power_mode_set(uint8_t n) {assert(n==1);return record("psm");}
int nrf_modem_gnss_start(void) {return record("start");}
int nrf_modem_gnss_stop(void) {return record("stop");}
int nrf_modem_gnss_read(void *p,size_t n,int type) {
 assert(n==sizeof(fake_pvt) && type==NRF_MODEM_GNSS_DATA_PVT);
 memcpy(p,&fake_pvt,n);return read_fail;
}
bool device_is_ready(const struct device *d) {(void)d;return true;}
int uart_callback_set(const struct device *d,void (*c)(const struct device *,struct uart_event *,void *),void *u) {(void)d;(void)c;(void)u;return 0;}
int uart_rx_enable(const struct device *d,uint8_t *p,size_t n,int t) {(void)d;(void)p;(void)n;(void)t;return 0;}
int uart_rx_disable(const struct device *d) {(void)d;return 0;}
int uart_rx_buf_rsp(const struct device *d,uint8_t *p,size_t n) {(void)d;assert(p && n==128);return buf_fail;}
int uart_tx(const struct device *d,const uint8_t *p,size_t n,int t) {
 assert(p==(uint8_t *)reply && n>0 && t==2000000);
 if (tx_mode==1) return -1;
 if (tx_mode==2) return 0;
 struct uart_event e={.type=tx_mode==3 ? UART_TX_ABORTED : UART_TX_DONE};
 uart_event(d,&e,NULL);return 0;
}
int uart_tx_abort(const struct device *d) {(void)d;++abort_calls;return 0;}
int k_msgq_put(struct k_msgq *q,const void *p,int t) {(void)t;if(q->count==1024)return -1;q->bytes[q->count++]=*(const uint8_t *)p;return 0;}
int k_msgq_get(struct k_msgq *q,void *p,int t) {(void)t;if(!q->count)return -1;*(uint8_t *)p=q->bytes[0];--q->count;memmove(q->bytes,q->bytes+1,q->count);return 0;}
void k_sem_reset(struct k_sem *s) {s->count=0;}
void k_sem_give(struct k_sem *s) {s->count=1;}
int k_sem_take(struct k_sem *s,int t) {(void)t;if(!s->count)return -1;s->count=0;return 0;}
k_spinlock_key_t k_spin_lock(struct k_spinlock *s) {(void)s;return 0;}
void k_spin_unlock(struct k_spinlock *s,k_spinlock_key_t k) {(void)s;(void)k;}
int64_t k_uptime_get(void) {return fake_time;}
int gpio_pin_get(const struct device *d,unsigned pin) {(void)d;assert(pin==1);return gpio_error ? -1 : (fake_time>=1010 && fake_time!=1013);}
void k_sleep(int n) {assert(n==1);++fake_time;assert(fake_time<2000);}
int main(void) {
 reset();CHECK(wait_host_idle()==0);CHECK(fake_time==1019);
 reset();gpio_error=1;CHECK(wait_host_idle()<0);
 reset();transport_fault=1;CHECK(wait_host_idle()<0);
 reset();CHECK(modem_setup()==0);CHECK(call_index==5);
 CHECK(!strcmp(calls[1],"AT+CFUN=0"));CHECK(!strcmp(calls[2],"AT%XSYSTEMMODE=1,0,1,0"));
 CHECK(!strcmp(calls[3],"AT%XCOEX0=1,1,1565,1586"));
 for(unsigned i=1;i<=5;++i) {reset();fail_index=i;CHECK(modem_setup()!=0);CHECK(call_index==i);}
 reset();CHECK(command_reply(RG_MODEL)>0);CHECK(!strcmp(calls[0],"AT+CGMM"));
 CHECK(!strcmp(reply,"nRF9151-LACA\r\nOK\r\n"));
 reset();fail_index=1;CHECK(command_reply(RG_MODEL)>0);CHECK(strstr(reply,"ERROR"));
 reset();CHECK(start_gnss()==0);CHECK(gnss_running);CHECK(!strcmp(calls[0],"AT+CFUN=31"));CHECK(call_index==7);
 CHECK(start_gnss()==0 && call_index==7);
 fake_pvt=(struct nrf_modem_gnss_pvt_data_frame){.latitude=41,.longitude=29,.accuracy=4,.flags=3};
 gnss_event(NRF_MODEM_GNSS_EVT_PVT);CHECK(have_fix && latest_fix.latitude==41);
 CHECK(stop_gnss()==0);CHECK(!gnss_running && !have_fix && !(fix_generation&1));
 gnss_event(NRF_MODEM_GNSS_EVT_PVT);CHECK(!have_fix);
 for(unsigned i=1;i<=7;++i) {
  reset();fail_index=i;CHECK(start_gnss()!=0);CHECK(!gnss_running && !have_fix && !(fix_generation&1));
  CHECK(!strcmp(calls[call_index-1],"AT+CFUN=0"));
 }
 reset();gnss_running=true;fix_generation=1;fail_index=2;
 CHECK(stop_gnss()!=0 && transport_fault && !gnss_running);
 reset();CHECK(send_reply(6)==0);CHECK(!transport_fault);
 for(int i=1;i<=3;++i) {reset();tx_mode=i;CHECK(send_reply(6)!=0);CHECK(transport_fault);CHECK(abort_calls==(i==2));}
 reset();rx_busy[0]=true;struct uart_event e={.type=UART_RX_BUF_REQUEST};
 uart_event(host,&e,NULL);CHECK(rx_busy[1] && !transport_fault);
 uart_event(host,&e,NULL);CHECK(rx_busy[2] && !transport_fault);
 e=(struct uart_event){.type=UART_RX_BUF_RELEASED,.data.rx_buf.buf=rx_buffers[1]};
 uart_event(host,&e,NULL);CHECK(!rx_busy[1]);
 e.type=UART_RX_BUF_REQUEST;buf_fail=-1;uart_event(host,&e,NULL);CHECK(transport_fault && !rx_busy[1]);
 reset();rx_bytes.count=1024;uint8_t c='A';
 e=(struct uart_event){.type=UART_RX_RDY,.data.rx={.buf=&c,.len=1}};
 uart_event(host,&e,NULL);CHECK(transport_fault);
 reset();e.type=UART_RX_STOPPED;uart_event(host,&e,NULL);CHECK(transport_fault);
 reset();e.type=UART_RX_DISABLED;uart_event(host,&e,NULL);CHECK(transport_fault);
 reset();nrf_modem_fault_handler(NULL);CHECK(transport_fault);
 reset();CHECK(start_gnss()==0);
 fake_pvt=(struct nrf_modem_gnss_pvt_data_frame){.latitude=41,.longitude=29,.accuracy=1.25f,.flags=35,
  .speed=1.2f,.speed_accuracy=0.1f,.heading=90,.heading_accuracy=2,
  .datetime={.year=2026,.month=10,.day=6,.hour=12,.minute=0,.seconds=0,.ms=0}};
 for(unsigned i=0;i<6;++i){fake_pvt.sv[i].sv=(uint16_t)(i+1);fake_pvt.sv[i].flags=2;}
 gnss_event(NRF_MODEM_GNSS_EVT_PVT);CHECK(sample_sequence==1);
 CHECK(nav_reply(42,2)>0);char *end=strchr(reply,'\r');CHECK(end!=NULL);*end=0;
 struct np_frame frame;CHECK(np_decode(reply,&frame));CHECK(frame.request==42&&frame.sequence==1&&frame.satellites==6);
 CHECK(frame.motion_valid&&frame.speed_mm_s==1200&&frame.course_e5==9000000&&frame.utc_ms==1791288000000ULL);
 fake_pvt.flags=3;gnss_event(NRF_MODEM_GNSS_EVT_PVT);CHECK(latest_nav.motion_valid==0&&latest_nav.speed_mm_s==0);
 fake_pvt.accuracy=0;gnss_event(NRF_MODEM_GNSS_EVT_PVT);CHECK(latest_nav.state==NP_INVALID);
 CHECK(nav_reply(43,0)>0);end=strchr(reply,'\r');*end=0;CHECK(np_decode(reply,&frame)&&frame.state==NP_OFF&&frame.sequence==0);
 CHECK(nav_reply(44,1)>0);end=strchr(reply,'\r');*end=0;CHECK(np_decode(reply,&frame)&&frame.state==NP_SEARCHING);
 /* Discarded frames must not re-execute the preceding RPOS2 request. */
 struct rg_line input={0};enum rg_command cmd=RG_NONE;
 const unsigned char malformed[]="AT#RPOS2=55,1\rAT\0junk\r";
 for(unsigned i=0;i<sizeof(malformed)-1;++i){unsigned char b=malformed[i];bool discarded=input.discard;cmd=rg_feed(&input,b);
  if(discarded&&(b=='\r'||b=='\n'))input.text[0]=0;}
 uint32_t req;unsigned act;CHECK(cmd==RG_INVALID&&!np_request(input.text,&req,&act));
 printf("PASS: %u application/modem/UART failure assertions (mock SDK, not hardware)\n",checks);
}
