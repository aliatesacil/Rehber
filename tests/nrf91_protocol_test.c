#include "protocol.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
static unsigned tests;
static enum rg_command feed(struct rg_line *l,const char *s) {
 enum rg_command result=RG_NONE;
 while (*s) { enum rg_command n=rg_feed(l,(unsigned char)*s++); if (n!=RG_NONE) result=n; }
 return result;
}
#define CHECK(x) do { assert(x); ++tests; } while(0)
int main(void) {
 struct rg_line l={0};
 CHECK(feed(&l,"AT\r\n")==RG_PING);
 CHECK(feed(&l,"AT+CG")==RG_NONE);
 CHECK(feed(&l,"MM\r")==RG_MODEL);
 CHECK(feed(&l,"AT+CGMR\n")==RG_VERSION);
 CHECK(feed(&l,"AT#RGNSS=1\r")==RG_GNSS_ON);
 CHECK(feed(&l,"AT#RGNSS=0\r")==RG_GNSS_OFF);
 CHECK(feed(&l,"AT#RGNSS?\r")==RG_GNSS_QUERY);
 CHECK(feed(&l,"AT+CFUN=1\r")==RG_INVALID);
 CHECK(feed(&l,"AT#RGNSS=1;AT\r")==RG_INVALID);
 CHECK(feed(&l,"at\r")==RG_INVALID);
 CHECK(feed(&l,"\r\n")==RG_NONE);
 CHECK(feed(&l,"AT")==RG_NONE);
 CHECK(rg_feed(&l,0)==RG_NONE);
 CHECK(feed(&l,"#RGNSS=1\r")==RG_INVALID);
 CHECK(feed(&l,"AT\r")==RG_PING);
 for (unsigned i=0;i<256;++i) (void)rg_feed(&l,'A');
 CHECK(feed(&l,"AT#RGNSS=1\r")==RG_INVALID);
 CHECK(feed(&l,"AT\r")==RG_PING);
 CHECK(rg_feed(&l,0xff)==RG_NONE);
 CHECK(feed(&l,"AT\r")==RG_INVALID);
 struct rg_fix f={.latitude=41.0082376,.longitude=28.9783589,.accuracy=3.25f,
  .year=2026,.month=10,.day=6,.hour=13,.minute=14,.second=15,.ms=456,
  .valid=true,.utc_valid=true,.received_ms=1000};
 char out[256];
 #define FORMAT() CHECK(rg_format_fix(out,sizeof(out),&f,true,true,1100)>0)
 FORMAT(); CHECK(!strcmp(out,"\r\n#RGNSS: FIX,410082376,289783589,3250,100,2026-10-06T13:14:15.456Z\r\nOK\r\n"));
 CHECK(rg_format_fix(out,5,&f,true,true,1100)==-1);
 CHECK(rg_format_fix(out,sizeof(out),&f,false,true,1100)>0 && strstr(out,"OFF"));
 CHECK(rg_format_fix(out,sizeof(out),&f,true,false,1100)>0 && strstr(out,"SEARCHING"));
 CHECK(rg_format_fix(out,sizeof(out),&f,true,true,4000)>0 && strstr(out,"FIX"));
 CHECK(rg_format_fix(out,sizeof(out),&f,true,true,4001)>0 && strstr(out,"STALE"));
 CHECK(rg_format_fix(out,sizeof(out),&f,true,true,999)>0 && strstr(out,"STALE"));
 f.valid=false; FORMAT();CHECK(strstr(out,"SEARCHING"));f.valid=true;
 f.utc_valid=false;FORMAT();CHECK(strstr(out,"UNKNOWN"));f.utc_valid=true;
 f.month=2;f.day=29;FORMAT();CHECK(strstr(out,"UNKNOWN"));
 f.year=2028;FORMAT();CHECK(strstr(out,"2028-02-29"));
 f.month=0;FORMAT();CHECK(strstr(out,"UNKNOWN"));
 f.month=1;f.day=1;f.second=60;FORMAT();CHECK(strstr(out,"UNKNOWN"));
 f.latitude=NAN;FORMAT();CHECK(strstr(out,"INVALID"));
 f.latitude=90.0001;FORMAT();CHECK(strstr(out,"INVALID"));
 f.latitude=-90;f.longitude=-180;FORMAT();CHECK(strstr(out,"-900000000,-1800000000"));
 f.longitude=180;FORMAT();CHECK(strstr(out,",1800000000,"));
 f.longitude=INFINITY;FORMAT();CHECK(strstr(out,"INVALID"));
 f.longitude=0;f.accuracy=0;FORMAT();CHECK(strstr(out,"INVALID"));
 f.accuracy=-1;FORMAT();CHECK(strstr(out,"INVALID"));
 f.accuracy=INFINITY;FORMAT();CHECK(strstr(out,"INVALID"));
 f.accuracy=0.0001f;FORMAT();CHECK(strstr(out,",1,100,"));
 f.accuracy=100001;FORMAT();CHECK(strstr(out,"INVALID"));
 f.accuracy=100000;FORMAT();CHECK(strstr(out,",100000000,"));
 f.received_ms=-1;FORMAT();CHECK(strstr(out,"STALE"));
 printf("PASS: %u command/framing/coordinate/freshness/UTC assertions\n",tests);
}
