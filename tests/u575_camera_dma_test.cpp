#include "CameraDmaCore.h"
#include <vector>
#include <fstream>
#include <cassert>
#include <iostream>
#include <cstring>
using namespace rehber_v11;
struct Fake:CameraDmaIo {
 std::vector<uint8_t> b=std::vector<uint8_t>(CameraDmaCore::capacity,0),image;bool startOk=true,stopOk=true;int starts=0,stops=0;
 CameraDmaSample s={false,false,false,true,false,0};
 explicit Fake(const std::vector<uint8_t>& p):image(p){}
 bool start()override{++starts;std::fill(b.begin(),b.end(),0);std::memcpy(b.data(),image.data(),image.size());s.written=(image.size()+3)&~size_t(3);return startOk;}
 CameraDmaSample sample()override{return s;}
 bool stop()override{++stops;return stopOk;}
 uint8_t* buffer()override{return b.data();}
};
int main(int argc,char** argv){assert(argc==4);std::ifstream f(argv[1],std::ios::binary);std::vector<uint8_t> jpg((std::istreambuf_iterator<char>(f)),{});assert(jpg.size()>100&&jpg.size()<CameraDmaCore::capacity);
 size_t checks=0;auto ok=[&](bool p){assert(p);++checks;};
 auto padded=jpg;padded.resize((padded.size()+3)&~size_t(3));ok(jpegFrameBytes(padded.data(),padded.size())==jpg.size());
 ok(!jpegFrameBytes(nullptr,8));for(size_t n=0;n<512&&n<jpg.size();++n)ok(!jpegFrameBytes(jpg.data(),n));for(size_t n=jpg.size()-100;n<jpg.size();++n)ok(!jpegFrameBytes(jpg.data(),n));
 auto bad=jpg;bad[0]=0;ok(!jpegFrameBytes(bad.data(),bad.size()));bad=jpg;bad.pop_back();ok(!jpegFrameBytes(bad.data(),bad.size()));bad=jpg;bad.resize(jpg.size()+4);ok(!jpegFrameBytes(bad.data(),bad.size()));
 for(size_t i=2;i+4<jpg.size();++i)if(jpg[i]==0xff&&(jpg[i+1]==0xdb||jpg[i+1]==0xc4||jpg[i+1]==0xc0||jpg[i+1]==0xda)){bad=jpg;bad[i+2]=0xff;bad[i+3]=0xff;ok(!jpegFrameBytes(bad.data(),bad.size()));}
 for(int a=2;a<4;++a){std::ifstream x(argv[a],std::ios::binary);std::vector<uint8_t> p((std::istreambuf_iterator<char>(x)),{});ok(!p.empty());ok(!jpegFrameBytes(p.data(),p.size()));}
 {Fake io(jpg);CameraDmaCore c(io);ok(!c.request(0,false));ok(io.starts==0&&c.quiescent());ok(c.request(0,true));ok(!c.data()&&!c.bytes()&&!c.request(1,true)&&!c.release());io.s.frame=true;io.s.captureOff=true;c.poll(1);ok(c.busy());c.poll(1);ok(c.busy());c.poll(2);ok(c.result()==CameraDmaResult::Ok&&c.bytes()==jpg.size()&&c.data()&&c.quiescent()&&io.stops==1);ok(!c.request(3,true));ok(c.release()&&!c.data()&&c.request(4,true));c.cancel();ok(io.stops==1);c.poll(5);ok(c.result()==CameraDmaResult::Cancelled&&!c.data()&&c.quiescent());}
 {Fake io(jpg);CameraDmaCore c(io);ok(c.request(0,true));io.s.frame=true;io.s.captureOff=true;io.s.fifoEmpty=false;c.poll(1);c.poll(2);ok(c.busy()&&io.stops==0);io.s.fifoEmpty=true;c.poll(3);io.s.written-=4;c.poll(4);ok(c.busy());c.poll(5);ok(c.result()==CameraDmaResult::Format&&!c.data());}
 {Fake io(jpg);CameraDmaCore c(io);ok(c.request(0,true));io.s.error=true;c.poll(1);ok(c.result()==CameraDmaResult::Transfer&&!c.data()&&io.stops==1);}
 {Fake io(jpg);CameraDmaCore c(io);ok(c.request(0,true));io.s.full=true;c.poll(1);ok(c.result()==CameraDmaResult::Overflow&&!c.data());}
 for(size_t n:{size_t(3),CameraDmaCore::capacity+4}){Fake io(jpg);CameraDmaCore c(io);ok(c.request(0,true));io.s.written=n;c.poll(1);ok(c.result()==CameraDmaResult::Transfer&&!c.data());}
 {Fake io(jpg);CameraDmaCore c(io);ok(c.request(0,true));c.poll(2999);ok(c.busy());c.poll(3000);ok(c.result()==CameraDmaResult::Timeout&&!c.data());}
 {Fake io(jpg);CameraDmaCore c(io);ok(c.request(0xfffffff0U,true));c.poll(10);ok(c.busy());c.poll(uint32_t(0xfffffff0U+3000U));ok(c.result()==CameraDmaResult::Timeout);}
 {Fake io(jpg);CameraDmaCore c(io);ok(c.request(0,true));io.s.frame=true;io.s.fifoEmpty=false;c.poll(1);c.poll(21);ok(c.result()==CameraDmaResult::Timeout&&!c.data());}
 {Fake io(jpg);CameraDmaCore c(io);ok(c.request(0,true));io.stopOk=false;c.cancel();c.poll(1);ok(c.phase()==CameraDmaPhase::Poisoned&&!c.quiescent()&&!c.data()&&!c.release()&&!c.request(2,true));}
 {Fake io(jpg);CameraDmaCore c(io);io.startOk=false;ok(!c.request(0,true));ok(c.result()==CameraDmaResult::Transfer&&c.quiescent()&&io.stops==1);}
 {Fake io(jpg);CameraDmaCore c(io);io.startOk=false;io.stopOk=false;ok(!c.request(0,true));ok(c.phase()==CameraDmaPhase::Poisoned&&!c.quiescent());}
 std::cout<<"PASS "<<checks<<" JPEG/bounded-DMA core checks;12 capture state/fault cases;hardware effects mocked\n";
}
