#pragma once
#include <cstddef>
#include <cstdint>
#include "../haptics/TactonHaptic.h"
// Shared BLE v1 extended protocol contract aligned byte-for-byte with Android Protocol.java
// and nRF52 RehberBileklik/Protocol.h:
//   - Command packet (Phone -> Wristband, 4 bytes): [version=1, opcode, seq, crc]
//   - Event packet   (Wristband -> Phone, 8 bytes): [version=1, evt, seq, batLo, batHi, flags, result, crc]
//   - Checksum: 0xA5 XOR over all preceding bytes.
//   - Opcodes 0..7 are original v1 commands; opcode 8 is reserved local-only WAIT_FIX;
//     extended opcodes 9..24 add waiting feedback, environmental sound alert relay, silent haptic
//     clock, quiet mode, all-ages user profiles, ambient light check, and what became of the phone's SOS message.
namespace rehber::protocol {

constexpr uint8_t kBleVersion = 1;
constexpr uint8_t kBleLocalWaitFix = 8;  // Local-only, never accepted over BLE

enum class BleCommand : uint8_t {
  Heartbeat = 0,
  Left = 1,
  Right = 2,
  Straight = 3,
  Arrived = 4,
  Stop = 5,
  Find = 6,
  StopAll = 7,
  // 8 = local-only WAIT_FIX
  WaitAck = 9,
  WaitTick = 10,
  AlertSmoke = 11,
  AlertSiren = 12,
  AlertHorn = 13,
  AlertDoorbell = 14,
  HapticClock = 15,
  QuietOn = 16,
  QuietOff = 17,
  ProfileChild = 18,
  ProfileStandard = 19,
  ProfileSenior = 20,
  ProfileExpert = 21,
  LightCheck = 22,
  SosSent = 23,     // the phone knows that its SOS message left for at least one contact
  SosFailed = 24,   // it reached nobody (no contact, permission or SIM, a limit, a send error)
};

enum class BleEvent : uint8_t {
  Status = 0,
  Ack = 1,
  Read = 2,
  Repeat = 3,
  Stopped = 4,
  LinkLost = 5,
  LowBattery = 6,
  CameraResult = 7,
  AskVoice = 8,        // result = prewarm hint (bit0 = camera warm, bit1 = mic warm)
  FallSuspected = 9,   // result = seconds left in cancelable countdown
  FallConfirmed = 10,  // countdown elapsed -> SOS
  FallCancelled = 11,  // wearer pressed STOP
  SosTriggered = 12,   // result bit0 = notifyGuardian
  LightState = 13,     // result: 0=Dark, 1=Dim, 2=Bright, 3=Glare/VeryBright
  ThermalState = 14,   // result: 0=Normal, 1=Warm, 2=Hot, 3=Critical, 4=Fault
  FitAdvice = 15,      // result: 0=Unknown, 1=Good, 2=Loose, 3=Tight
  SetupResult = 16,    // first setup over BLE (docs/architecture/TELEFONSUZ_AJAN.md section 3): 0 saved,
                       // 1 window closed, 2 frame, 3 CRC, 4 invalid field, 5 too big, 6 storage
  LocationWanted = 17, // docs/architecture/YOL_TARIFI.md section 5: 1 = write your position to LOC, 0 = no longer.
                       // Repeated every 20 s while it is wanted; without it the phone stops by itself after 60 s
};

constexpr uint8_t bleChecksum(const uint8_t* p, size_t n) {
  uint8_t c = 0xA5u;
  for (size_t i = 0; i < n; ++i) c ^= p[i];
  return c;
}

constexpr bool isKnownBleCommand(uint8_t op) {
  return op <= static_cast<uint8_t>(BleCommand::StopAll) ||
         (op >= static_cast<uint8_t>(BleCommand::WaitAck) &&
          op <= static_cast<uint8_t>(BleCommand::SosFailed));
}

constexpr bool isUrgentAlertCommand(BleCommand cmd) {
  return cmd == BleCommand::AlertSmoke || cmd == BleCommand::AlertSiren ||
         cmd == BleCommand::AlertHorn;
}

constexpr bool isValidBleCommandPacket(const uint8_t* p, size_t n) {
  return p != nullptr && n == 4u && p[0] == kBleVersion && isKnownBleCommand(p[1]) &&
         p[3] == bleChecksum(p, 3u);
}

constexpr bool isValidBleEventPacket(const uint8_t* p, size_t n) {
  return p != nullptr && n == 8u && p[0] == kBleVersion &&
         p[1] <= static_cast<uint8_t>(BleEvent::LocationWanted) && p[7] == bleChecksum(p, 7u);
}

inline void packBleCommand(BleCommand cmd, uint8_t seq, uint8_t out[4]) {
  out[0] = kBleVersion;
  out[1] = static_cast<uint8_t>(cmd);
  out[2] = seq;
  out[3] = bleChecksum(out, 3u);
}

// Olay paketinin 5. baytı (durum bayrakları). Tek doğru düzen budur: nRF52 RehberBileklik,
// PoC (PocRuntime.h) ve Android MainActivity.event() bu bitleri okur/yazar.
constexpr uint8_t kFlagUsbPower = 1u << 0;    // USB/şarj beşiği bağlı
constexpr uint8_t kFlagLowBattery = 1u << 1;  // pil düşük: yön titreşimi verilmez
constexpr uint8_t kFlagArmed = 1u << 2;       // titreşim hazır; uygulama yön komutunu yalnız bu bitle yollar
constexpr uint8_t kFlagGpsPowered = 1u << 3;
constexpr uint8_t kFlagGpsFix = 1u << 4;
constexpr uint8_t kFlagStandalone = 1u << 5;  // telefonsuz (çevrimdışı) kip
constexpr uint8_t kFlagRouteStored = 1u << 6;
constexpr uint8_t kFlagHolding = 1u << 7;     // çevrimdışı rotada beklemede

inline void packBleEvent(BleEvent evt, uint8_t seq, uint16_t batteryMv, uint8_t flags,
                         uint8_t result, uint8_t out[8]) {
  out[0] = kBleVersion;
  out[1] = static_cast<uint8_t>(evt);
  out[2] = seq;
  out[3] = uint8_t(batteryMv & 0xFFu);
  out[4] = uint8_t((batteryMv >> 8u) & 0xFFu);
  out[5] = flags;
  out[6] = result;
  out[7] = bleChecksum(out, 7u);
}

// The phone's position for a watch without a satellite receiver (characteristic LOC, YOL_TARIFI.md section 5): one 18-byte
// write a second while LOCATION_WANTED stands.
constexpr size_t kPhonePositionBytes = 18;
struct PhonePosition {
  int32_t latE7 = 0, lonE7 = 0;
  uint16_t accDm = 0;
  bool speedValid = false, courseValid = false;
  uint16_t speedCms = 0, courseDeci = 0;
  uint8_t ageDs = 0;   // 0.1 s; 255 = older
};
inline bool parsePhonePosition(const uint8_t* p, size_t n, PhonePosition& out) {
  if (!p || n != kPhonePositionBytes || p[0] != 1 || (p[1] & ~3u) || p[17] != bleChecksum(p, 17u)) return false;
  const auto u32 = [p](size_t i) {
    return uint32_t(p[i]) | uint32_t(p[i + 1]) << 8 | uint32_t(p[i + 2]) << 16 | uint32_t(p[i + 3]) << 24;
  };
  const auto u16 = [p](size_t i) { return uint16_t(p[i] | p[i + 1] << 8); };
  PhonePosition q;
  q.latE7 = int32_t(u32(2));
  q.lonE7 = int32_t(u32(6));
  q.accDm = u16(10);
  q.speedValid = p[1] & 1u;
  q.courseValid = p[1] & 2u;
  q.speedCms = q.speedValid ? u16(12) : uint16_t(0);
  q.courseDeci = q.courseValid ? u16(14) : uint16_t(0);
  q.ageDs = p[16];
  if (q.latE7 < -900000000 || q.latE7 > 900000000 || q.lonE7 < -1800000000 || q.lonE7 > 1800000000 || !q.accDm ||
      q.courseDeci > 3599)
    return false;
  out = q;
  return true;
}

constexpr haptics::TactonId tactonForBleCommand(BleCommand cmd) {
  using haptics::TactonId;
  switch (cmd) {
    case BleCommand::Left: return TactonId::Left;
    case BleCommand::Right: return TactonId::Right;
    case BleCommand::Straight: return TactonId::Straight;
    case BleCommand::Arrived:
    case BleCommand::Find: return TactonId::Arrived;
    case BleCommand::Stop:
    case BleCommand::StopAll: return TactonId::Stopped;
    case BleCommand::WaitAck: return TactonId::ReadAccepted;
    case BleCommand::WaitTick: return TactonId::WorkingTick;
    case BleCommand::AlertSmoke: return TactonId::AlarmSmoke;
    case BleCommand::AlertSiren: return TactonId::AlertSiren;
    case BleCommand::AlertHorn: return TactonId::AlertHorn;
    case BleCommand::AlertDoorbell: return TactonId::AlertDoorbell;
    case BleCommand::LightCheck: return TactonId::LightFinderPing;
    default: return TactonId::None;
  }
}

}  // namespace rehber::protocol
