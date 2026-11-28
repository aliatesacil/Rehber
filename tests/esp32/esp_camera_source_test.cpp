#include "esp_camera_source_fixture.h"
int main(){unsigned cases=0;
 for(unsigned mask=0;mask<16;++mask){Backend b;CameraSource<Backend>s(b);Qualification q{bool(mask&1),bool(mask&2),bool(mask&4),bool(mask&8)};assert(s.configure(pins(),q)==(mask==15));assert(b.inits==0);++cases;}
 {Backend b;b.psram=false;CameraSource<Backend>s(b);assert(!s.configure(pins(),qualified()));++cases;}
 for(int pin:{-1,0,1,2,3,19,20,22,26,32,33,34,35,36,37,45,46,48,99}){Backend b;CameraSource<Backend>s(b);auto p=pins();p.xclk=pin;assert(!s.configure(p,qualified()));++cases;}
 {Backend b;CameraSource<Backend>s(b);auto p=pins();p.sda=p.data[0];assert(!s.configure(p,qualified()));p=pins();p.reset=p.pwdn=-1;assert(s.configure(p,qualified()));++cases;}
 {Backend b;CameraSource<Backend>s(b);assert(!s.begin(1,1,100));assert(s.configure(pins(),qualified()));assert(!s.begin(0,1,100)&&!s.begin(1,0,100));assert(s.begin(1,1,100));s.cancel();s.work();assert(b.inits==0&&s.phase()==SourcePhase::Idle);++cases;}
 for(size_t n:{4u,513u,524288u})for(uint32_t at:{100u,UINT32_MAX-10u}){
  Backend b(n);b.now_=at;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(9,7,at));std::thread w([&]{s.work();});until([&]{return s.phase()==SourcePhase::Ready;});
  Control c;assert(s.poll(at,c)==CaptureResult::Ready&&c.epoch==9&&c.ticket==7&&c.bytes==n&&c.crc==crc32(b.bytes.data(),n));assert(b.gets==3&&b.puts==2);
  uint32_t len=99,crc=99;assert(!s.acquire(9,8,len,crc)&&!len&&!crc);assert(s.acquire(9,7,len,crc)&&len==n);assert(!s.acquire(9,7,len,crc));uint8_t out[512];
  for(size_t pos=0;pos<n;){size_t count=std::min(sizeof(out),n-pos);assert(s.read(pos,out,count)&&!std::memcmp(out,b.bytes.data()+pos,count));pos+=count;}
  assert(!s.read(n,out,1)&&!s.read(0,out,513)&&!s.read(0,const_cast<uint8_t*>(b.bytes.data()),4));assert(!s.configure(pins(),qualified())&&!s.begin(9,8,at));s.cancel();until([&]{return s.phase()==SourcePhase::Cleaning;});assert(b.puts==2&&!b.deinits);assert(!s.read(0,out,4));s.release();w.join();assert(b.puts==3&&b.deinits==1&&s.phase()==SourcePhase::Idle);++cases;
 }
 for(unsigned bad=1;bad<=8;++bad){Backend b;b.bad=bad;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(1,1,100));s.work();assert(s.phase()==SourcePhase::Failed&&b.deinits==1);assert(b.puts==3);uint32_t n,c;assert(!s.acquire(1,1,n,c));++cases;}
 for(unsigned fail=1;fail<=3;++fail){Backend b;b.failGet=fail;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(1,1,100));s.work();assert(s.phase()==SourcePhase::Failed&&b.puts==fail-1&&b.deinits==1);++cases;}
 for(unsigned mode=0;mode<3;++mode){Backend b;if(mode==0)b.initOK=false;if(mode==1)b.sensor=false;if(mode==2)b.deinitOK=false;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(1,1,100));if(mode==2)s.cancel();s.work();if(mode==2){assert(b.inits==0);}else assert(s.phase()==SourcePhase::Failed&&b.gets==0&&b.deinits==1);++cases;}
 {Backend b;b.deinitOK=false;b.bad=1;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(1,1,100));s.work();assert(s.phase()==SourcePhase::Poisoned&&!s.begin(2,1,100));++cases;}
 {Backend b;b.waitGet=true;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(1,1,100));std::thread w([&]{s.work();});until([&]{return b.insideGet.load();});s.cancel();uint32_t n,c;assert(!s.acquire(1,1,n,c));b.waitGet=false;w.join();assert(b.gets==1&&b.puts==1&&b.deinits==1&&s.phase()==SourcePhase::Idle);++cases;}
 {Backend b;b.advanceGet=2000;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(1,1,100));s.work();assert(s.phase()==SourcePhase::Failed&&b.gets==2&&b.puts==2&&b.deinits==1);++cases;}
 {Backend b;CameraSource<Backend>s(b);assert(s.configure(pins(),qualified())&&s.begin(1,1,100));b.now_=4100;s.work();assert(b.inits==0&&s.phase()==SourcePhase::Failed);++cases;}
 std::cout<<"{\"source_scenarios\":"<<cases<<",\"single_SDK_frame_no_full_copy\":true,\"worker_and_foreground_threads\":true,\"physical_camera\":false}\n";
}
