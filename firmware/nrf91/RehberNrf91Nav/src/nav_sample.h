#ifndef REHBER_NAV_SAMPLE_H
#define REHBER_NAV_SAMPLE_H
#include <math.h>
#include "protocol.h"
#include "NrfPositionWire.h"
#include <nrf_modem_gnss.h>
static inline uint64_t nav_utc(const struct rg_fix *f) {
 if(!f->utc_valid || f->year<2020 || f->year>2099 || f->month<1 || f->month>12 || f->hour>23 || f->minute>59 || f->second>59 || f->ms>999)return 0;
 const unsigned days[]={31,28,31,30,31,30,31,31,30,31,30,31};
 if(!f->day || f->day>days[f->month-1]+(unsigned)(f->month==2 && f->year%4==0))return 0;
 unsigned count=10957;
 for(unsigned y=2000;y<f->year;++y)count+=365+(unsigned)(y%4==0);
 for(unsigned m=1;m<f->month;++m)count+=days[m-1]+(unsigned)(m==2 && f->year%4==0);
 return (((uint64_t)(count+f->day-1)*24+f->hour)*60+f->minute)*60000+(uint64_t)f->second*1000+f->ms;
}
static inline void nav_from_pvt(const struct nrf_modem_gnss_pvt_data_frame *p,const struct rg_fix *f,uint32_t seq,struct np_frame *out) {
 memset(out,0,sizeof(*out));out->state=NP_INVALID;
 if(!f->valid || !isfinite(p->latitude)||!isfinite(p->longitude)||!isfinite(p->accuracy)||p->latitude < -90||p->latitude>90||p->longitude < -180||p->longitude>180||p->accuracy<=0||p->accuracy>100000)return;
 out->sequence=seq;out->uptime_ms=(uint32_t)f->received_ms;out->state=NP_FIX;
 out->lat_e7=(int32_t)llround(p->latitude*1e7);out->lon_e7=(int32_t)llround(p->longitude*1e7);
 out->accuracy_mm=(uint32_t)ceil((double)p->accuracy*1000);out->utc_ms=nav_utc(f);
 for(unsigned i=0;i<NRF_MODEM_GNSS_MAX_SATELLITES;++i)
  if(p->sv[i].sv && (p->sv[i].flags&NRF_MODEM_GNSS_SV_FLAG_USED_IN_FIX))++out->satellites;
 if((p->flags&NRF_MODEM_GNSS_PVT_FLAG_VELOCITY_VALID) && isfinite(p->speed)&&isfinite(p->speed_accuracy)&&isfinite(p->heading)&&isfinite(p->heading_accuracy)&&
    p->speed>=0&&p->speed<=1000&&p->speed_accuracy>=0&&p->speed_accuracy<=1000&&p->heading>=0&&p->heading<360&&p->heading_accuracy>0&&p->heading_accuracy<=360) {
  out->motion_valid=1;out->speed_mm_s=(uint32_t)llround((double)p->speed*1000);
  out->speed_accuracy_mm_s=(uint32_t)ceil((double)p->speed_accuracy*1000);
  out->course_e5=(uint32_t)llround((double)p->heading*1e5);
  if(out->course_e5==36000000)out->course_e5=0;
  out->course_accuracy_e5=(uint32_t)ceil((double)p->heading_accuracy*1e5);
 }
}
#endif
