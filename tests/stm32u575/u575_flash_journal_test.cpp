#include "../../firmware/stm32u575/RehberU575Persistent/FlashRouteJournal.h"
#include <cassert>
#include <iostream>
#include "u575_flash_fixture.h"
using namespace rehber_v11;using rehber_v10::StoreResult;
static unsigned scenarios=0;
static std::vector<uint8_t> read(FlashModel& f,StoreResult expected){FlashRouteJournal j(f);std::vector<uint8_t> b(912);size_t size=42;assert(j.read(b.data(),b.size(),size)==expected);if(expected!=StoreResult::Ok)assert(size==0);b.resize(size);return b;}
static void setSeq(FlashModel& f,unsigned slot,uint32_t seq){auto put=[](uint8_t* p,uint32_t v){for(unsigned i=0;i<4;++i)p[i]=uint8_t(v>>(8*i));};auto* h=f.pages[slot].data();auto* c=h+FlashRouteJournal::commitOffset;put(h+4,seq);put(c+4,seq);put(c+8,~seq);put(c+12,rehber_v10::crc32(h,16));}
int main(){
 const auto old=storedBlob(),next=storedBlob(100,3000),third=storedBlob(3,6000);
 FlashModel seed;FlashRouteJournal j(seed);read(seed,StoreResult::Missing);assert(j.writeCommitted(old.data(),old.size()));assert(read(seed,StoreResult::Ok)==old);++scenarios;
 {auto f=seed;FlashRouteJournal x(f);unsigned e=f.erases;assert(x.writeCommitted(old.data(),old.size())&&f.erases==e);++scenarios;}
 {auto f=seed;FlashRouteJournal x(f);assert(x.writeCommitted(next.data(),next.size()));assert(read(f,StoreResult::Ok)==next);assert(x.writeCommitted(third.data(),third.size()));assert(read(f,StoreResult::Ok)==third);++scenarios;}
 // Power loss before/during every erase and program at every byte boundary.
 {auto complete=seed;FlashRouteJournal x(complete);complete.operations=0;assert(x.writeCommitted(next.data(),next.size()));int count=complete.operations;assert(count==60);
  for(int at=0;at<count;++at)for(int partial=0;partial<=16;++partial){auto f=seed;f.operations=0;f.cut=at;f.partial=partial;FlashRouteJournal w(f);assert(!w.writeCommitted(next.data(),next.size()));f.reboot();auto restored=read(f,StoreResult::Ok);assert(restored==old||restored==next);if(at+1<count)assert(restored==old);++scenarios;}
 }
 // Oldest page contains a previous committed record during later rollover.
 {auto older=seed;FlashRouteJournal x(older);assert(x.writeCommitted(next.data(),next.size()));
  for(int partial=0;partial<=16;++partial){auto f=older;f.operations=0;f.cut=0;f.partial=partial;FlashRouteJournal w(f);assert(!w.writeCommitted(third.data(),third.size()));f.reboot();assert(read(f,StoreResult::Ok)==next);++scenarios;}
 }
 // Every bit in committed header, actual payload and commit fails CRC/shape.
 {auto complete=seed;FlashRouteJournal x(complete);assert(x.writeCommitted(next.data(),next.size()));
  for(size_t byte=0;byte<16+912+16;++byte)for(unsigned bit=0;bit<8;++bit){auto f=complete;f.pages[1][byte]^=uint8_t(1<<bit);assert(read(f,StoreResult::Ok)==old);++scenarios;}
  for(size_t q=0;q<59;++q){auto f=complete;f.ecc[1][q]=true;assert(read(f,StoreResult::Ok)==old);++scenarios;}
 }
 {FlashModel blank;blank.ecc[0][0]=true;read(blank,StoreResult::Corrupt);assert(blank.erases==0);++scenarios;}
 {auto f=seed;f.supported_=false;read(f,StoreResult::IoError);FlashRouteJournal x(f);assert(!x.writeCommitted(next.data(),next.size())&&f.operations==seed.operations);++scenarios;}
 {auto f=seed;FlashRouteJournal x(f);auto bad=next;bad.back()^=1;unsigned e=f.erases;assert(!x.writeCommitted(bad.data(),bad.size())&&f.erases==e);assert(!x.writeCommitted(nullptr,30));++scenarios;}
 {auto f=seed;setSeq(f,0,UINT32_MAX);FlashRouteJournal x(f);assert(x.writeCommitted(next.data(),next.size()));assert(read(f,StoreResult::Ok)==next);assert(rehber_v10::u32(f.pages[1].data()+4)==0);++scenarios;}
 for(uint32_t seq:{0U,0x80000000U}){auto f=seed;FlashRouteJournal x(f);assert(x.writeCommitted(next.data(),next.size()));setSeq(f,1,seq);read(f,StoreResult::Corrupt);unsigned e=f.erases;assert(!x.writeCommitted(third.data(),third.size())&&f.erases==e);++scenarios;}
 {auto f=seed;FlashRouteJournal x(f);uint8_t b[29];size_t n=1;assert(x.read(b,sizeof(b),n)==StoreResult::Corrupt&&n==0);assert(x.read(nullptr,0,n)==StoreResult::IoError);++scenarios;}
 // Any transient read error refuses acknowledgement; reboot retains old/new.
 {auto baseline=seed;baseline.reads=0;FlashRouteJournal x(baseline);assert(x.writeCommitted(next.data(),next.size()));int count=baseline.reads;
  for(int at=0;at<count;++at){auto f=seed;f.reads=0;f.readFail=at;FlashRouteJournal w(f);assert(!w.writeCommitted(next.data(),next.size()));f.reboot();const auto r=read(f,StoreResult::Ok);assert(r==old||r==next);++scenarios;}
 }
 std::cout<<"PASS: "<<scenarios<<" journal/reset/bit-corruption/ECC/I/O scenarios; flash physics simulated\n";
}
