#ifndef REHBER_V11_COMPACT_TARGET_NRFMODELPROBE_H
#define REHBER_V11_COMPACT_TARGET_NRFMODELPROBE_H
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace rehber_v11 {
struct NrfSerialIo {
  virtual ~NrfSerialIo()=default;
  virtual bool clearRx()=0;
  virtual int transmit(const uint8_t*,size_t)=0;
  virtual int receive(uint8_t*,size_t)=0;
  virtual uint32_t nowMs() const=0;
};
enum class NrfProbeState { Idle, Sending, Waiting, Matched, Failed };
// Read-only identity probe; this is not SIM activation, registration or GNSS.
class NrfModelProbe {
 public:
  explicit NrfModelProbe(NrfSerialIo& io):io_(io){}
  bool begin() {
    if (state_==NrfProbeState::Sending||state_==NrfProbeState::Waiting) return false;
    used_=sent_=total_=0;model_=false;at_=io_.nowMs();
    if (!io_.clearRx()) {state_=NrfProbeState::Failed;return false;}
    state_=NrfProbeState::Sending;return true;
  }
  void cancel() {state_=NrfProbeState::Idle;used_=sent_=total_=0;model_=false;}
  NrfProbeState state() const {return state_;}
  void poll() {
    if (state_!=NrfProbeState::Sending&&state_!=NrfProbeState::Waiting) return;
    if (uint32_t(io_.nowMs()-at_)>=5000) {state_=NrfProbeState::Failed;return;}
    if (state_==NrfProbeState::Sending) {
      const int n=io_.transmit(reinterpret_cast<const uint8_t*>(command)+sent_,sizeof(command)-1-sent_);
      if (n<0||size_t(n)>sizeof(command)-1-sent_) {state_=NrfProbeState::Failed;return;}
      sent_+=size_t(n);if (sent_==sizeof(command)-1) state_=NrfProbeState::Waiting;
      return;
    }
    uint8_t bytes[128];const int n=io_.receive(bytes,sizeof(bytes));
    if (n<0||n>int(sizeof(bytes))) {state_=NrfProbeState::Failed;return;}
    for (int i=0;i<n;++i) {
      if (++total_>2048) {state_=NrfProbeState::Failed;return;}
      const auto c=bytes[i];
      if (c=='\r') continue;
      if (c=='\n') {
        line_[used_]=0;
        if (!std::strcmp(line_,"nRF9151-LACA")) model_=true;
        else if (!std::strcmp(line_,"OK")) {
          state_=model_?NrfProbeState::Matched:NrfProbeState::Failed;return;
        } else if (!std::strcmp(line_,"ERROR")||!std::strncmp(line_,"+CME ERROR",10)||!std::strcmp(line_,"INIT ERROR")) {
          state_=NrfProbeState::Failed;return;
        }
        used_=0;
      } else {
        if (c<32||c>126||used_==sizeof(line_)-1) {state_=NrfProbeState::Failed;return;}
        line_[used_++]=char(c);
      }
    }
  }
 private:
  NrfSerialIo& io_;NrfProbeState state_=NrfProbeState::Idle;
  inline static constexpr char command[]="AT+CGMM\r";
  char line_[96]={};size_t used_=0,sent_=0,total_=0;bool model_=false;uint32_t at_=0;
};
}

#endif // REHBER_V11_COMPACT_TARGET_NRFMODELPROBE_H
