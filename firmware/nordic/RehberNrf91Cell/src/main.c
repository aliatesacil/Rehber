#include <zephyr/kernel.h>
#include <zephyr/drivers/uart.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/sys/atomic.h>
#include <modem/nrf_modem_lib.h>
#include <nrf_modem_at.h>
#include <nrf_modem_gnss.h>
#include <errno.h>
#include <string.h>
#include "protocol.h"
#include "NrfPositionWire.h"
#include "nav_sample.h"
#include "cell.h"

BUILD_ASSERT(DT_PROP(DT_NODELABEL(uart0), hw_flow_control));
BUILD_ASSERT(DT_PROP(DT_NODELABEL(uart0), current_speed) == 115200);
static const struct device *const host = DEVICE_DT_GET(DT_NODELABEL(uart0));
K_MSGQ_DEFINE(rx_bytes, sizeof(uint8_t), 2048, 1);
K_SEM_DEFINE(tx_done, 0, 1);
static uint8_t rx_buffers[3][128];
static bool rx_busy[3]; /* UART callback owns these after initial enable. */
static atomic_t transport_fault, tx_result;
static char reply[256]; /* Persistent DMA source; never reused after a transport fault. */
static bool gnss_running, modem_ready;
static atomic_t fix_generation; /* Odd = accepting this GNSS run; even = stopped. */
static struct k_spinlock pvt_lock;
static struct rg_fix latest_fix;
static bool have_fix;
static struct np_frame latest_nav;
static uint32_t sample_sequence;
K_MSGQ_DEFINE(cell_requests,sizeof(struct rc_frame),2,4);
K_MSGQ_DEFINE(cell_responses,sizeof(struct rc_frame),2,4);
static bool binary_mode;
static unsigned cell_pending;
static uint8_t cell_rx[RC_ENCODED],cell_tx[RC_ENCODED];
static size_t cell_rx_used;
static int64_t cell_rx_at;
static struct rc_frame cell_in,cell_out;
static void cell_worker_step(bool *fault_cleaned)
{
 struct rc_frame request,response;
 if(k_msgq_get(&cell_requests,&request,K_MSEC(100))){
  cell_idle();
  if(atomic_get(&transport_fault)&&!*fault_cleaned){cell_cancel();cell_cleanup();*fault_cleaned=true;}
  return;
 }
 if(atomic_get(&transport_fault))cell_cancel();
 cell_execute(&request,&response);rc_erase(&request,sizeof(request));
 if(k_msgq_put(&cell_responses,&response,K_NO_WAIT)){cell_cancel();atomic_set(&transport_fault,1);}
 rc_erase(&response,sizeof(response));
}
static void cell_worker(void*a,void*b,void*c)
{
 (void)a;(void)b;(void)c;bool fault_cleaned=false;
 for(;;)cell_worker_step(&fault_cleaned);
}
K_THREAD_DEFINE(cell_task,6144,cell_worker,NULL,NULL,NULL,7,0,0);

static void uart_event(const struct device *dev, struct uart_event *event, void *ctx)
{
 (void)ctx;
 switch (event->type) {
 case UART_RX_RDY:
  for (size_t i=0;i<event->data.rx.len;++i) {
   uint8_t c=event->data.rx.buf[event->data.rx.offset+i];
   if (atomic_get(&transport_fault) || k_msgq_put(&rx_bytes,&c,K_NO_WAIT)) {
    atomic_set(&transport_fault,1); break;
   }
  }
  break;
 case UART_RX_BUF_REQUEST:
  for (size_t i=0;i<3;++i) if (!rx_busy[i]) {
   rx_busy[i]=true;
   if (uart_rx_buf_rsp(dev,rx_buffers[i],sizeof(rx_buffers[i]))) {
    rx_busy[i]=false; atomic_set(&transport_fault,1);
   }
   return;
  }
  atomic_set(&transport_fault,1);
  break;
 case UART_RX_BUF_RELEASED:
  for (size_t i=0;i<3;++i)
   if (event->data.rx_buf.buf==rx_buffers[i]) rx_busy[i]=false;
  break;
 case UART_RX_STOPPED:
 case UART_RX_DISABLED:
  atomic_set(&transport_fault,1);
  break;
 case UART_TX_DONE:
  atomic_set(&tx_result,0); k_sem_give(&tx_done); break;
 case UART_TX_ABORTED:
  atomic_set(&tx_result,-EIO); atomic_set(&transport_fault,1);
  k_sem_give(&tx_done); break;
 default: break;
 }
}
static int send_payload(const uint8_t *bytes,size_t length)
{
 if (atomic_get(&transport_fault) || !length || length>RC_ENCODED) return -EIO;
 k_sem_reset(&tx_done); atomic_set(&tx_result,-EINPROGRESS);
 if (uart_tx(host,bytes,length,2000000)) {
  atomic_set(&transport_fault,1); return -EIO;
 }
 if (k_sem_take(&tx_done,K_SECONDS(3))) {
  atomic_set(&transport_fault,1);
  (void)uart_tx_abort(host);
  (void)k_sem_take(&tx_done,K_MSEC(100));
  return -ETIMEDOUT;
 }
 return atomic_get(&tx_result);
}
static int send_reply(size_t length)
{
 return length<sizeof(reply)?send_payload((const uint8_t*)reply,length):-EIO;
}
static bool binary_poll(void)
{
 if(cell_rx_used&&k_uptime_get()-cell_rx_at>=2000)return false;
 if(k_msgq_get(&cell_responses,&cell_out,K_NO_WAIT)==0){
  if(!cell_pending)return false;
  size_t n=rc_pack(&cell_out,cell_tx,sizeof(cell_tx));
  rc_erase(&cell_out,sizeof(cell_out));
  if(!n||send_payload(cell_tx,n))return false;
  rc_erase(cell_tx,sizeof(cell_tx));--cell_pending;
 }
 return true;
}
static bool binary_feed(uint8_t byte)
{
 if(byte){
  if(cell_rx_used>=sizeof(cell_rx)-1)return false;
  if(!cell_rx_used)cell_rx_at=k_uptime_get();
  cell_rx[cell_rx_used++]=byte;return true;
 }
 if(!cell_rx_used)return true;
 bool valid=rc_unpack(cell_rx,cell_rx_used,&cell_in);rc_erase(cell_rx,sizeof(cell_rx));cell_rx_used=0;
 if(!valid||cell_in.status||cell_pending>1||(cell_pending&&cell_in.op!=RC_ABORT)){rc_erase(&cell_in,sizeof(cell_in));return false;}
 if(cell_in.op==RC_ABORT)cell_cancel();
 if(k_msgq_put(&cell_requests,&cell_in,K_NO_WAIT)){rc_erase(&cell_in,sizeof(cell_in));return false;}
 ++cell_pending;rc_erase(&cell_in,sizeof(cell_in));return true;
}
static void clear_fix(void)
{
 k_spinlock_key_t key=k_spin_lock(&pvt_lock);
 memset(&latest_fix,0,sizeof(latest_fix)); memset(&latest_nav,0,sizeof(latest_nav)); have_fix=false;
 k_spin_unlock(&pvt_lock,key);
}
static void gnss_event(int event)
{
 atomic_val_t generation=atomic_get(&fix_generation);
 if (event!=NRF_MODEM_GNSS_EVT_PVT || !(generation & 1)) return;
 struct nrf_modem_gnss_pvt_data_frame pvt;
 if (nrf_modem_gnss_read(&pvt,sizeof(pvt),NRF_MODEM_GNSS_DATA_PVT)) {
  clear_fix(); return;
 }
 struct rg_fix f={
  .latitude=pvt.latitude,.longitude=pvt.longitude,.accuracy=pvt.accuracy,
  .year=pvt.datetime.year,.month=pvt.datetime.month,.day=pvt.datetime.day,
  .hour=pvt.datetime.hour,.minute=pvt.datetime.minute,.second=pvt.datetime.seconds,
  .ms=pvt.datetime.ms,.valid=(pvt.flags & NRF_MODEM_GNSS_PVT_FLAG_FIX_VALID)!=0,
  .utc_valid=(pvt.flags & NRF_MODEM_GNSS_PVT_FLAG_LEAP_SECOND_VALID)!=0,
  .received_ms=k_uptime_get()
 };
 k_spinlock_key_t key=k_spin_lock(&pvt_lock);
 if (generation==atomic_get(&fix_generation)) { latest_fix=f; have_fix=true;
  if (++sample_sequence==0) ++sample_sequence;
  nav_from_pvt(&pvt,&f,sample_sequence,&latest_nav); }
 k_spin_unlock(&pvt_lock,key);
}
static int stop_gnss(void)
{
 if (atomic_get(&fix_generation) & 1) atomic_inc(&fix_generation);
 int a=gnss_running ? nrf_modem_gnss_stop() : 0;
 int b=nrf_modem_at_printf("AT+CFUN=0");
 gnss_running=false; clear_fix();
 /* Even after a failed stop, don't expose the previous fix as current. */
 if (b) atomic_set(&transport_fault,1);
 return a ? a : b;
}
static int start_gnss(void)
{
 if (gnss_running) return 0;
 clear_fix();
 int err=nrf_modem_at_printf("AT+CFUN=31"); /* GNSS only, not LTE registration. */
 if (!err) err=nrf_modem_gnss_fix_interval_set(1);
 if (!err) err=nrf_modem_gnss_fix_retry_set(0);
 if (!err) err=nrf_modem_gnss_nmea_mask_set(0);
 if (!err) err=nrf_modem_gnss_use_case_set(NRF_MODEM_GNSS_USE_CASE_MULTIPLE_HOT_START);
 if (!err) err=nrf_modem_gnss_power_mode_set(NRF_MODEM_GNSS_PSM_DUTY_CYCLING_PERFORMANCE);
 if (!err) { atomic_inc(&fix_generation); err=nrf_modem_gnss_start(); }
 if (err) { (void)stop_gnss(); return err; }
 gnss_running=true; return 0;
}
void nrf_modem_fault_handler(struct nrf_modem_fault_info *fault)
{
 (void)fault; atomic_set(&transport_fault,1);
}
static int modem_setup(void)
{
 int err=nrf_modem_lib_init();
 if (err) return err;
 modem_ready=true;
 err=nrf_modem_at_printf("AT+CFUN=0");
 if (!err) err=nrf_modem_at_printf("AT%%XSYSTEMMODE=1,0,1,0");
 /* COEX0 is modem-owned, SiP pin 52 -> GNSS_LNA_EN. No GPIO substitution. */
 if (!err) err=nrf_modem_at_printf("AT%%XCOEX0=1,1,1565,1586");
 if (!err) err=nrf_modem_gnss_event_handler_set(gnss_event);
 return err;
}
static int command_reply(enum rg_command cmd)
{
 memset(reply,0,sizeof(reply));
 if (cmd==RG_MODEL || cmd==RG_VERSION) {
  /* Preserve the real modem response, including its OK line. */
  int err=nrf_modem_at_cmd(reply,sizeof(reply),"%s",cmd==RG_MODEL?"AT+CGMM":"AT+CGMR");
  if (!err && memchr(reply,0,sizeof(reply)) && reply[0]) return (int)strlen(reply);
 } else if (cmd==RG_GNSS_QUERY) {
  struct rg_fix copy; bool present;
  k_spinlock_key_t key=k_spin_lock(&pvt_lock);
  copy=latest_fix; present=have_fix;
  k_spin_unlock(&pvt_lock,key);
  return rg_format_fix(reply,sizeof(reply),&copy,gnss_running,present,k_uptime_get());
 } else if (cmd==RG_PING || (cmd==RG_GNSS_ON && !start_gnss()) ||
            (cmd==RG_GNSS_OFF && !stop_gnss())) {
  strcpy(reply,"\r\nOK\r\n"); return (int)strlen(reply);
 }
 strcpy(reply,"\r\nERROR\r\n"); return (int)strlen(reply);
}
static int nav_reply(uint32_t id,unsigned action)
{
 if ((action==1 && start_gnss()) || (action==0 && stop_gnss())) {
  strcpy(reply,"\r\nERROR\r\n"); return (int)strlen(reply);
 }
 struct np_frame frame;struct rg_fix f;bool present;
 k_spinlock_key_t key=k_spin_lock(&pvt_lock);
 frame=latest_nav;f=latest_fix;present=have_fix;
 k_spin_unlock(&pvt_lock,key);
 int64_t age=k_uptime_get()-f.received_ms;
 unsigned state=!gnss_running?NP_OFF:!present||!f.valid?NP_SEARCHING:
                age<0||age>3000?NP_STALE:frame.state;
 if(state!=NP_FIX) { memset(&frame,0,sizeof(frame));frame.state=state; }
 else frame.age_ms=(uint32_t)age;
 frame.request=id;
 int n=np_encode(reply,sizeof(reply)-6,&frame);
 if(n<0)return -1;
 memcpy(reply+n,"\r\nOK\r\n",7);return n+6;
}
static int wait_host_idle(void)
{
 /* Keep the UART TX idle level established by its driver, but do not start
  * RX DMA while the host's isolated RX-to-Nordic line is held LOW.
  * No GPIO mode/pull change here: UART pinctrl already owns P0.01.
  * Debug power mode deliberately keeps this input LOW indefinitely.
  */
 const struct device *port=DEVICE_DT_GET(DT_NODELABEL(gpio0));
 if (!device_is_ready(port)) return -ENODEV;
 int64_t high_since=-1;
 for (;;) {
  if (atomic_get(&transport_fault)) return -EIO;
  int level=gpio_pin_get(port,1);
  if (level<0) return level;
  int64_t now=k_uptime_get();
  if (level) {
   if (high_since<0) high_since=now;
   if (now-high_since>=5) return 0;
  } else high_since=-1;
  k_sleep(K_MSEC(1));
 }
}
static bool host_feed(struct rg_line *line,uint8_t byte)
{
 if(binary_mode)return binary_feed(byte);
  if(byte==0){
   if(gnss_running||line->length||line->discard)return false;
   binary_mode=true;return true;
  }
  bool discarded=line->discard;
  enum rg_command cmd=rg_feed(line,byte);
  if(discarded && (byte=='\r'||byte=='\n'))line->text[0]=0;
  if (cmd==RG_NONE) return true;
  uint32_t request=0;unsigned action=0;
  int length=(cmd==RG_INVALID && line->text[0] && np_request(line->text,&request,&action))
      ?nav_reply(request,action):command_reply(cmd);
  return length>=0 && !send_reply((size_t)length);
}
int main(void)
{
 if (!device_is_ready(host) || uart_callback_set(host,uart_event,NULL)) return -ENODEV;
 if (wait_host_idle()) return -EIO;
 rx_busy[0]=true;
 if (uart_rx_enable(host,rx_buffers[0],sizeof(rx_buffers[0]),20000)) return -EIO;
 if (modem_setup()) atomic_set(&transport_fault,1);
 struct rg_line line={0};
 while (!atomic_get(&transport_fault)) {
  if(binary_mode&&!binary_poll()){atomic_set(&transport_fault,1);break;}
  uint8_t byte;
  if (k_msgq_get(&rx_bytes,&byte,K_MSEC(10))) continue;
  if (atomic_get(&transport_fault)) break;
  if(!host_feed(&line,byte)){atomic_set(&transport_fault,1);break;}
 }
 /* A truncated command or reply is never retried as a successful transaction. */
 if(binary_mode){cell_cancel();rc_erase(cell_rx,sizeof(cell_rx));rc_erase(&cell_in,sizeof(cell_in));}
 else if (modem_ready) (void)stop_gnss();
 (void)uart_rx_disable(host);
 for (;;) k_sleep(K_FOREVER); /* Explicit host power cycle required after fault. */
 return 0;
}
