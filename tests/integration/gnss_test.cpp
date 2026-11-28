#include <cassert>
#include <cstdio>
#include <vector>
#include <fstream>
#include "../../firmware/nrf52/RehberBileklik/Gnss.h"
#include "../../firmware/nrf52/RehberBileklik/Protocol.h"
using namespace rehber;
void put(std::vector<uint8_t>& b,size_t i,uint32_t v){for(int j=0;j<4;j++)b[i+j]=v>>(8*j);}
std::vector<uint8_t> routeBytes(){
 std::vector<uint8_t> b(39);memcpy(b.data(),"RBR2",4);b[4]=3;
 put(b,8,410000000);put(b,12,290000000);b[16]=3;
 put(b,17,410005000);put(b,21,290000000);b[25]=2;
 put(b,26,410005000);put(b,30,290007000);b[34]=4;
 put(b,35,crc32(b.data(),35));return b;
}
std::vector<uint8_t> frame(uint32_t tow=1000){
 std::vector<uint8_t> b(100);b[0]=0xb5;b[1]=0x62;b[2]=1;b[3]=7;b[4]=92;
 put(b,6,tow);b[26]=3;b[27]=1;b[29]=8;put(b,30,290000000);put(b,34,410000000);put(b,46,4000);put(b,66,1000);
 uint8_t a=0,c=0;for(int i=2;i<98;i++){a+=b[i];c+=a;}b[98]=a;b[99]=c;return b;
}
Fix at(int32_t lat,int32_t lon,uint32_t tow,uint32_t now){Fix f;f.lat=lat;f.lon=lon;f.tow=tow;f.received=now;f.accuracy=4000;f.speed=1000;f.valid=true;return f;}
int main(int argc,char** argv){
 assert(crc32((const uint8_t*)"123456789",9)==0xcbf43926);
 auto data=routeBytes();Route r;assert(r.decode(data.data(),data.size()));assert(r.count==3);
 if(argc>1){std::ifstream file(argv[1],std::ios::binary);std::vector<uint8_t> fromPython((std::istreambuf_iterator<char>(file)),{});assert(fromPython==data);}
 for(size_t n=0;n<data.size();n++){Route bad;assert(!bad.decode(data.data(),n));}
 for(size_t i=0;i<data.size();i++){auto bad=data;bad[i]^=1;Route x;assert(!x.decode(bad.data(),bad.size()));}
 auto bad=data;bad[16]=4;put(bad,35,crc32(bad.data(),35));Route x;assert(!x.decode(bad.data(),bad.size()));
 bad=data;put(bad,17,410000001);put(bad,35,crc32(bad.data(),35));assert(!x.decode(bad.data(),bad.size()));
 UbxParser parser;Fix f;auto bytes=frame();int accepted=0;
 for(auto v:bytes)accepted+=parser.feed(v,123,f);
 assert(accepted==1 && f.lat==410000000 && f.lon==290000000 && f.usable(5123) && !f.usable(5124));
 for(size_t i=0;i<bytes.size();i++){auto corrupt=bytes;corrupt[i]^=1;parser.reset();for(auto v:corrupt)assert(!parser.feed(v,100,f));}
 parser.reset();for(int i=0;i<50;i++)assert(!parser.feed(bytes[i],100,f));for(size_t i=50;i<bytes.size();i++)assert(!parser.feed(bytes[i],1000,f));
 accepted=0;for(auto v:bytes)accepted+=parser.feed(v,1100,f);assert(accepted==1);
 // Untrusted streams, including huge lengths, never escape the fixed buffer.
 uint32_t random=7;for(int i=0;i<100000;i++){random=random*1664525+1013904223;parser.feed(random>>24,2000+i/100,f);}
 OfflineNavigation n;n.start(r);assert(n.active&&n.holding);
 assert(!n.update(at(411000000,290000000,1000,100),100));assert(n.holding);
 assert(!n.update(at(410000000,290000000,2000,1100),1100));assert(!n.holding);
 assert(!n.update(at(410000000,290000000,2000,1200),1200)); // duplicate isn't second fix
 assert(n.update(at(410000000,290000000,3000,2100),2100)==STRAIGHT);
 n.tick(7101);assert(n.holding); // no stale cue after transport loss
 auto invalid=at(410005000,290000000,4000,3100);invalid.accuracy=13000;
 assert(!n.update(invalid,3100)&&n.holding);
 assert(!n.update(at(410005000,290000000,4000,3100),3100));
 assert(n.update(at(410005000,290000000,5000,4100),4100)==RIGHT);
 assert(!n.update(at(410030000,290003000,6000,5100),5100)&&n.holding); // off corridor
 assert(!n.update(at(410005000,290007000,7000,6100),6100));
 assert(n.update(at(410005000,290007000,8000,7100),7100)==ARRIVED);assert(n.arrived&&!n.active);
 n.start(r);auto wrap=at(410000000,290000000,604799000,UINT32_MAX-1000);
 assert(!n.update(wrap,wrap.received));wrap.tow=0;wrap.received=1;assert(n.update(wrap,1)==STRAIGHT);
 n.stop();assert(!n.active&&n.holding);
 Haptics h;h.start(WAIT_FIX,0);int rising=0;bool prev=false;
 for(uint32_t t=0;t<=1400;t++){h.tick(t);assert(h.mask!=3);if(h.mask&&!prev)rising++;prev=h.mask;}
 assert(rising==6&&h.mask==0);
 puts("PASS: CRC, USB route interoperability, invalid routes, UBX checksum/bounds/gaps/fuzz, stale/duplicate fixes, corridor, arrival, rollover, warning pattern");
}
