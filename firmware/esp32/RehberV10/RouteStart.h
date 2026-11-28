#pragma once
#include "RouteGuidance.h"
namespace rehber_v10 {
// Caller owns resource arbitration. Failure never leaves an active route with
// a receiver that failed to start; an active route cannot be restarted silently.
template<class Receiver>
bool startStoredRoute(RouteGuidance &route,Receiver &receiver,uint32_t now,bool allowed,bool reuseReceiver=false){
  if(!allowed || route.active() || (!reuseReceiver&&receiver.active()) || !route.start(now,true))return false;
  if(receiver.active() || receiver.begin(now))return true;
  route.stop();receiver.stop();return false;
}
}
