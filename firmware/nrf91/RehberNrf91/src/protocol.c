#include "protocol.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

enum rg_command rg_feed(struct rg_line *l, unsigned char c)
{
 if (c == '\r' || c == '\n') {
  if (l->discard) { l->discard=false; l->length=0; return RG_INVALID; }
  if (!l->length) return RG_NONE;
  l->text[l->length]=0; l->length=0;
  static const struct { const char *text; enum rg_command command; } map[] = {
   {"AT",RG_PING},{"AT+CGMM",RG_MODEL},{"AT+CGMR",RG_VERSION},
   {"AT#RGNSS=1",RG_GNSS_ON},{"AT#RGNSS=0",RG_GNSS_OFF},
   {"AT#RGNSS?",RG_GNSS_QUERY}
  };
  for (size_t i=0;i<sizeof(map)/sizeof(map[0]);++i)
   if (!strcmp(l->text,map[i].text)) return map[i].command;
  return RG_INVALID;
 }
 if (l->discard) return RG_NONE;
 if (c<32 || c>126 || l->length>=RG_LINE_CAP-1) { l->discard=true; return RG_NONE; }
 l->text[l->length++]=(char)c;
 return RG_NONE;
}
static bool date_valid(const struct rg_fix *f)
{
 static const uint8_t days[]={31,28,31,30,31,30,31,31,30,31,30,31};
 if (f->year<2020 || f->year>2099 || f->month<1 || f->month>12 ||
     f->hour>23 || f->minute>59 || f->second>59 || f->ms>999) return false;
 unsigned d=days[f->month-1]+(f->month==2 && f->year%4==0);
 return f->day>=1 && f->day<=d;
}
int rg_format_fix(char *out, size_t n, const struct rg_fix *f,
                  bool running, bool have_fix, int64_t now)
{
 const char *state=NULL;
 if (!running) state="OFF";
 else if (!have_fix || !f->valid) state="SEARCHING";
 else if (now<0 || f->received_ms<0 || now<f->received_ms || now-f->received_ms>RG_MAX_FIX_AGE_MS) state="STALE";
 else if (!isfinite(f->latitude) || !isfinite(f->longitude) || !isfinite(f->accuracy) ||
          f->latitude < -90 || f->latitude > 90 || f->longitude < -180 || f->longitude > 180 ||
          f->accuracy<=0 || f->accuracy>100000) state="INVALID";
 int written;
 if (state) written=snprintf(out,n,"\r\n#RGNSS: %s\r\nOK\r\n",state);
 else {
  /* Bound values before rounding/casting. UTC is omitted until leap offset is known. */
  long lat=(long)llround(f->latitude*1e7),lon=(long)llround(f->longitude*1e7);
  unsigned long acc=(unsigned long)ceil((double)f->accuracy*1000);
  char utc[40]="UNKNOWN";
  if (f->utc_valid && date_valid(f))
   (void)snprintf(utc,sizeof(utc),"%04u-%02u-%02uT%02u:%02u:%02u.%03uZ",
                 f->year,f->month,f->day,f->hour,f->minute,f->second,f->ms);
  written=snprintf(out,n,"\r\n#RGNSS: FIX,%ld,%ld,%lu,%lu,%s\r\nOK\r\n",
                   lat,lon,acc,(unsigned long)(now-f->received_ms),utc);
 }
 return written<0 || (size_t)written>=n ? -1 : written;
}
