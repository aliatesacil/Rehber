#include "../../firmware/protocol/CaptureIdentity.h"
#include <vector>
#include <array>
#include <cassert>
#include <iostream>
using namespace rehber::camera;
struct Flash {
 std::vector<std::array<uint8_t,16>> data;std::vector<bool> touched,ecc;
 bool supported_=true,programOK=true,verifyBad=false,verifyEcc=false;int failRead=-1,readCalls=0,partial=16;unsigned programs=0;
 explicit Flash(unsigned n=16):data(n),touched(n),ecc(n){for(auto& b:data)b.fill(255);}
 bool supported()const{return supported_;}uint32_t records()const{return data.size();}
 IdentityRead read(uint32_t i,uint8_t* out){assert(i<data.size());if(readCalls++==failRead)return IdentityRead::IoError;if(ecc[i]||(verifyEcc&&programs))return IdentityRead::Corrupt;std::copy(data[i].begin(),data[i].end(),out);if(verifyBad&&programs)out[0]^=1;return IdentityRead::Ok;}
 bool program(uint32_t i,const uint8_t* b){assert(i<data.size());++programs;if(touched[i])return false;touched[i]=true;for(int j=0;j<partial;++j)data[i][j]&=b[j];return programOK;}
 void reboot(){failRead=-1;readCalls=programs=0;programOK=true;verifyBad=verifyEcc=false;partial=16;}
};
int main(){unsigned cases=0;
 {Flash f;CaptureIdentity<Flash> a(f);uint64_t e=12;uint32_t t=12;assert(!a.next(e,t)&&!e&&!t);assert(a.reserve()&&a.epoch()==1);for(unsigned i=1;i<=100;++i)assert(a.next(e,t)&&e==1&&t==i);unsigned calls=f.programs;assert(!a.reserve()&&f.programs==calls);++cases;}
 {Flash f;for(unsigned boot=0;boot<16;++boot){CaptureIdentity<Flash> a(f);assert(a.reserve()&&a.epoch()==boot+1);uint64_t e;uint32_t t;assert(a.next(e,t)&&e==boot+1&&t==1);}CaptureIdentity<Flash> a(f);assert(!a.reserve()&&a.fault()==IdentityFault::Exhausted);++cases;}
 for(unsigned consumed=0;consumed<16;++consumed){Flash f;f.data[consumed][3]=0;CaptureIdentity<Flash> a(f);assert(a.reserve()==(consumed<15));if(consumed<15)assert(a.epoch()==consumed+2);++cases;}
 for(unsigned corrupt=0;corrupt<16;++corrupt){Flash f;f.ecc[corrupt]=true;CaptureIdentity<Flash> a(f);assert(a.reserve()==(corrupt<15));if(corrupt<15)assert(a.epoch()==corrupt+2);++cases;}
 // Every truncation point. A failed call NEVER publishes an epoch. Torn FF
 // with hidden touched ECC may fail closed on the next program, never reuse IDs.
 for(int cut=0;cut<=16;++cut)for(bool visibleEcc:{false,true}){Flash f;f.partial=cut;f.programOK=false;CaptureIdentity<Flash> a(f);assert(!a.reserve()&&!a.ready()&&!a.epoch());uint64_t e=9;uint32_t t=9;assert(!a.next(e,t)&&!e&&!t);f.ecc[0]=visibleEcc;f.reboot();CaptureIdentity<Flash> b(f);bool ok=b.reserve();assert(ok==(cut>0||visibleEcc));if(ok)assert(b.epoch()==2);++cases;}
 for(int failure=0;failure<=16;++failure){Flash f;f.failRead=failure;CaptureIdentity<Flash> a(f);assert(!a.reserve()&&!a.ready());assert(f.programs==(failure==16?1u:0u));if(failure==16){f.reboot();CaptureIdentity<Flash> b(f);assert(b.reserve()&&b.epoch()==2);}++cases;}
 for(unsigned mode=0;mode<2;++mode){Flash f;if(mode)f.verifyEcc=true;else f.verifyBad=true;CaptureIdentity<Flash> a(f);assert(!a.reserve()&&a.fault()==IdentityFault::Verify);f.reboot();CaptureIdentity<Flash> b(f);assert(b.reserve()&&b.epoch()==2);++cases;}
 {Flash f;CaptureIdentity<Flash,3> a(f);assert(a.reserve());uint64_t e;uint32_t t;for(unsigned i=1;i<=3;++i)assert(a.next(e,t)&&t==i);assert(!a.next(e,t)&&!e&&!t&&a.fault()==IdentityFault::TicketExhausted);++cases;}
 {Flash f;f.supported_=false;CaptureIdentity<Flash> a(f);assert(!a.reserve()&&f.programs==0);++cases;}
 {Flash f(0);CaptureIdentity<Flash> a(f);assert(!a.reserve()&&f.programs==0);++cases;}
 // Actual production capacity and last-record boundary, without 8192^2 scans.
 {Flash f(8192);CaptureIdentity<Flash> a(f);assert(a.reserve()&&a.epoch()==1);f.data[8190][0]=0;CaptureIdentity<Flash> b(f);assert(b.reserve()&&b.epoch()==8192);CaptureIdentity<Flash> c(f);assert(!c.reserve()&&c.fault()==IdentityFault::Exhausted);++cases;}
 std::cout<<"{\"identity_scenarios\":"<<cases<<",\"power_cut_truncations_per_ECC_visibility_model\":17,\"production_record_capacity\":8192,\"ticket_exhaustion_test_limit\":3,\"physical_test\":false}\n";
}
