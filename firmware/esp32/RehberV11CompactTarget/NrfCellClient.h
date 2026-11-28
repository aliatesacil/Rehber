#ifndef REHBER_V11_COMPACT_TARGET_NRFCELLCLIENT_H
#define REHBER_V11_COMPACT_TARGET_NRFCELLCLIENT_H
#include "NrfModelProbe.h"
#include "NrfCellWire.h"
#include "NrfCellPolicy.h"
namespace rehber_v11 {
enum class CellClientState {Idle,Transmitting,Waiting,Complete,Fault};
enum class CellClientFault {None,Configuration,Transport,Framing,Correlation,Timeout,ServiceGap};
/* Sole UART owner after model probe and stopped GNSS. No blocking calls.
 * Copies request chunks; response remains borrowed until next request/reset.
 * Fault requires caller to quiesce/power-cycle radio; no ambiguous auto-retry. */
class NrfCellClient {
 public:
  explicit NrfCellClient(NrfSerialIo& io):io_(io){}
  bool begin(uint64_t session,const char*apn,const char*host,size_t caBytes,uint64_t utc){
    if(state_!=CellClientState::Idle||!session)return false;
    size_t a=length(apn),h=length(host);
    if(!cell_label(apn,a,false)||!cell_label(host,h,true)||caBytes<128||caBytes>RC_CA_MAX||!cell_utc_valid(utc))return fail(CellClientFault::Configuration);
    if(!io_.clearRx())return fail(CellClientFault::Transport);
    session_=session;id_=0;closed_=false;uint8_t data[138]{};
    data[0]=uint8_t(a);data[1]=uint8_t(h);rc_p16(data+2,uint16_t(caBytes));rc_p64(data+4,utc);
    memcpy(data+12,apn,a);memcpy(data+12+a,host,h);
    bool ok=issue(RC_CONFIG,data,12+a+h,true);rc_erase(data,sizeof(data));return ok;
  }
  bool request(uint8_t op,const uint8_t*data,size_t n){
    if(state_!=CellClientState::Complete||closed_||response_.status>=RC_CONFIG_ERROR||op<=RC_CONFIG||op>RC_CLOSE)return false;
    return issue(op,data,n,false);
  }
  bool abort(){
    if(aborting_||state_==CellClientState::Idle||state_==CellClientState::Fault||closed_)return false;
    aborting_=true;abortAt_=io_.nowMs();
    if(state_==CellClientState::Transmitting)return true; // Finish existing COBS frame first.
    discardId_=state_==CellClientState::Waiting?id_:0;discardOp_=op_;
    return issue(RC_ABORT,nullptr,0,false,true);
  }
  void resetAfterPowerOff(){
    state_=CellClientState::Idle;fault_=CellClientFault::None;closed_=aborting_=false;
    id_=discardId_=0;session_=0;rxUsed_=0;rc_erase(tx_,sizeof(tx_));rc_erase(rx_,sizeof(rx_));rc_erase(&response_,sizeof(response_));
  }
  bool active()const{return state_==CellClientState::Transmitting||state_==CellClientState::Waiting;}
  CellClientState state()const{return state_;}
  CellClientFault fault()const{return fault_;}
  const rc_frame* response()const{return state_==CellClientState::Complete?&response_:nullptr;}
  void poll(){
    if(!active())return;
    uint32_t now=io_.nowMs();
    if(uint32_t(now-last_)>200){fail(CellClientFault::ServiceGap);return;}last_=now;
    if(uint32_t(now-at_)>=timeout(op_)||(aborting_&&uint32_t(now-abortAt_)>=10000)){fail(CellClientFault::Timeout);return;}
    if(state_==CellClientState::Transmitting){
      size_t n=txBytes_-txAt_;if(n>96)n=96;
      int wrote=io_.transmit(tx_+txAt_,n);
      if(wrote<0||size_t(wrote)>n){fail(CellClientFault::Transport);return;}
      txAt_+=size_t(wrote);if(txAt_!=txBytes_)return;
      rc_erase(tx_,sizeof(tx_));
      if(aborting_&&op_!=RC_ABORT){discardId_=id_;discardOp_=op_;issue(RC_ABORT,nullptr,0,false,true);return;}
      state_=CellClientState::Waiting;
    }
    uint8_t bytes[96];int n=io_.receive(bytes,sizeof(bytes));
    if(n<0||n>int(sizeof(bytes))){fail(CellClientFault::Transport);return;}
    for(int i=0;i<n;i++){
      if(state_==CellClientState::Complete){fail(CellClientFault::Framing);break;}
      if(bytes[i]){if(rxUsed_>=sizeof(rx_)-1){fail(CellClientFault::Framing);break;}rx_[rxUsed_++]=bytes[i];continue;}
      if(!rxUsed_)continue;
      rc_frame frame{};bool decoded=rc_unpack(rx_,rxUsed_,&frame);rc_erase(rx_,sizeof(rx_));rxUsed_=0;
      if(!decoded){fail(CellClientFault::Framing);break;}
      if(frame.session!=session_){rc_erase(&frame,sizeof(frame));fail(CellClientFault::Correlation);break;}
      if(discardId_&&frame.id==discardId_&&frame.op==discardOp_){discardId_=0;rc_erase(&frame,sizeof(frame));continue;}
      if(frame.id!=id_||frame.op!=op_){rc_erase(&frame,sizeof(frame));fail(CellClientFault::Correlation);break;}
      if(!validReply(frame)){rc_erase(&frame,sizeof(frame));fail(CellClientFault::Framing);break;}
      response_=frame;rc_erase(&frame,sizeof(frame));state_=CellClientState::Complete;
      closed_=op_==RC_CLOSE||op_==RC_ABORT||response_.status>=RC_CONFIG_ERROR;aborting_=false;
    }
    rc_erase(bytes,sizeof(bytes));
  }
 private:
  static size_t length(const char*s){if(!s)return 0;size_t n=0;while(n<=63&&s[n])++n;return n;}
  static uint32_t timeout(uint8_t op){return op==RC_OPEN?250000:op==RC_SEND?15000:op==RC_CLOSE||op==RC_ABORT?10000:5000;}
  static bool validReply(const rc_frame& f){
    if(f.status>=RC_CONFIG_ERROR)return f.status<=RC_LIMIT&&!f.length;
    if(f.op==RC_RECV)return f.status==RC_OK?f.length>0:(f.status==RC_AGAIN||f.status==RC_EOF)&&!f.length;
    return f.status==RC_OK&&!f.length;
  }
  bool issue(uint8_t op,const uint8_t*data,size_t n,bool first,bool keepRx=false){
    if(n>RC_PAYLOAD||(n&&!data)||id_==UINT32_MAX)return fail(CellClientFault::Configuration);
    rc_frame f{};f.op=op;f.id=++id_;f.session=session_;f.length=uint16_t(n);if(n)memcpy(f.data,data,n);
    size_t offset=first?1:0;tx_[0]=0;txBytes_=rc_pack(&f,tx_+offset,sizeof(tx_)-offset);rc_erase(&f,sizeof(f));
    if(!txBytes_)return fail(CellClientFault::Configuration);
    txBytes_+=offset;txAt_=0;op_=op;
    if(!keepRx){rxUsed_=0;rc_erase(rx_,sizeof(rx_));}
    rc_erase(&response_,sizeof(response_));at_=last_=io_.nowMs();state_=CellClientState::Transmitting;return true;
  }
  bool fail(CellClientFault f){fault_=f;state_=CellClientState::Fault;rc_erase(tx_,sizeof(tx_));rc_erase(rx_,sizeof(rx_));rc_erase(&response_,sizeof(response_));return false;}
  NrfSerialIo& io_;CellClientState state_=CellClientState::Idle;CellClientFault fault_=CellClientFault::None;
  uint64_t session_=0;uint32_t id_=0,discardId_=0,at_=0,last_=0,abortAt_=0;
  uint8_t op_=0,discardOp_=0;bool aborting_=false,closed_=false;
  uint8_t tx_[RC_ENCODED+1]{},rx_[RC_ENCODED]{};size_t txBytes_=0,txAt_=0,rxUsed_=0;rc_frame response_{};
};
}

#endif // REHBER_V11_COMPACT_TARGET_NRFCELLCLIENT_H
