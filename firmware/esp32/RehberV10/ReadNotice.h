#pragma once
#include "ReadSession.h"
#include "CellularOcrUpload.h"
namespace rehber_v10 {
enum class ReadNotice { None, Unavailable, Setup, Clock, Camera, Connection, SecureConnection, Service, Device, Timeout, AimReady, Count };
inline ReadNotice readFailureNotice(ReadFault fault,ReadState failedAt,UploadFault upload){
  switch(fault){
    case ReadFault::None:case ReadFault::Cancelled:return ReadNotice::None;
    case ReadFault::Unavailable:return ReadNotice::Unavailable;
    case ReadFault::Clock:return ReadNotice::Clock;
    case ReadFault::Capture:return ReadNotice::Camera;
    case ReadFault::Modem:case ReadFault::Probe:case ReadFault::Network:case ReadFault::Data:return ReadNotice::Connection;
    case ReadFault::PollLate:case ReadFault::Prompt:return ReadNotice::Device;
    case ReadFault::Timeout:
      if(failedAt==ReadState::Clock)return ReadNotice::Clock;
      if(failedAt==ReadState::Capture)return ReadNotice::Camera;
      if(failedAt>=ReadState::Modem&&failedAt<=ReadState::Data)return ReadNotice::Connection;
      return ReadNotice::Timeout;
    case ReadFault::Exchange:
      switch(upload){
        case UploadFault::Clock:return ReadNotice::Clock;
        case UploadFault::Certificate:case UploadFault::Tls:return ReadNotice::SecureConnection;
        case UploadFault::Configuration:return ReadNotice::Setup;
        case UploadFault::Image:return ReadNotice::Camera;
        case UploadFault::PdpLost:case UploadFault::Transport:return ReadNotice::Connection;
        case UploadFault::Response:return ReadNotice::Service;
        case UploadFault::Timeout:return ReadNotice::Timeout;
        default:return ReadNotice::Device;
      }
    default:return ReadNotice::Device;
  }
}
}
