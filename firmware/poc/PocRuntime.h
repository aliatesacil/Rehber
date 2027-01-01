#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include "../haptics/AdaptiveHaptics.h"
#include "../haptics/DirectionCode.h"
#include "../haptics/HapticClock.h"
#include "../haptics/HapticPointer.h"
#include "../haptics/SoundCode.h"
#include "../haptics/TactonHaptic.h"
#include "../haptics/TapticEffects.h"
#include "../health/FallDetector.h"
#include "../health/WearFitMonitor.h"
#include "../protocol/BleAssistProtocol.h"
#include "../sensors/ArmGesture.h"
#include "../sensors/AttitudeFilter.h"
#include "../sensors/CameraMount.h"
#include "../sensors/ObstacleRanger.h"
#include "../sensors/SoundAlertDetector.h"
#include "../sensors/SpeechEnd.h"
#include "../system/AnswerWait.h"
#include "../system/BlindButtonUx.h"
#include "../system/ChargeFeedback.h"
#include "../system/LoadArbiter.h"
#include "../system/LowLightAssist.h"
#include "../system/UserProfile.h"
#include "AgentLink.h"
#include "CellGauge.h"
#include "ChargeWatch.h"
#include "EspCamBoard.h"
#include "KeyChord.h"
#include "LinkCheck.h"
#include "WalkGuide.h"
// PoC (v82 case, AI-Thinker ESP32-CAM) runtime: everything the device decides, with no Arduino
// dependency, so the whole behaviour runs in a host test. RehberPoc.ino only moves bytes:
// it reads the ADS1115 / MPU6050 / VL53L1X, calls step() every ~10 ms, reports camera, network
// and audio results back, and carries out what PocIo asks for.
//
//   keys      ADS1115 AIN0 -> KeyChord (READ, STOP, READ+STOP) -> BlindButtonUx (profile timing):
//             READ = read, READ x2 = repeat, READ long = status, STOP = stop all, STOP long =
//             volume, READ+STOP 3 s = SOS, READ x3 = silent haptic clock (profiles that enable it)
//   read      AnswerWait Ack -> preview frame (mean luma) -> LowLightAssist::planCapture ->
//             StillnessGate if dim -> capture (LoadArbiter: no vibration, drum still) -> upload
//             (staged ticks / filler / timeout while waiting) -> play the answer MP3
//             No WiFi but a phone: READ goes to the phone (EVT_READ, the app reads with its own camera).
//   fall      MPU6050 |a| -> FallDetector -> pre-alarm (STOP cancels) -> FALL_* events
//   obstacle  VL53L1X (when found at boot) + IMU pitch / rate / walking -> ObstacleRanger
//   haptics   one ERM: safety tactons > urgent obstacle > other tactons > haptic clock >
//             near/far obstacle pulses; nothing but safety while the camera exposes
//   BLE       the v1 protocol (BleAssistProtocol.h): commands 0..7, 9..24; events with the
//             nRF52 flag byte (bit0 USB, bit1 low battery, bit2 armed, bit3 GPS, bit4 fix)
//   agent     phone-free use (docs/architecture/TELEFONSUZ_AJAN.md): with a microphone, READ held
//             >= talkHoldMs records a question until release -> /v1/agent -> spoken reply + device
//             actions (AgentLink.h): settings at once, flow actions (read, look, light, seek,
//             repeat, clock, status, sos, setup) one by one whenever the device is idle again
//   SOS       chord / confirmed fall / agent (5 s countdown): BLE event for a paired phone and,
//             with WiFi, POST /v1/sos to the server, retried for sosRetryWindowMs
//   setup     the phone is needed for first setup only: the BLE setup window is open while the
//             device is unprovisioned, after boot with STOP held, or after the agent's "setup"
//   glass     (docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md) a glass break heard by the sound watch
//             -> AlertGlass + 60 s offer (READ tap = scan). Scan: the arm sweeps the floor; whenever it is
//             still and turned >= 35 deg from earlier frames a frame is taken with its camera pose
//             (AttitudeFilter + CameraMount) -> POST /v1/glass -> speech (not in quiet mode) -> the
//             nearest shard's clock direction as the vibration direction code -> HapticPointer for 20 s
//   sounds    (docs/architecture/SES_TANIMA.md) recognised sounds the wearer switched on (mask): safety
//             sounds as before; information sounds (knock, cough, baby, dog ...) when the device is free:
//             SoundHeard + their name, or in quiet mode the silent sound code; the last one for "ne duydun?"
//   taptic    with a haptic driver that plays Taps (DRV2605L) the short ack tactons and the pointer's
//             ticks are ROM clicks (overdrive + brake); otherwise short pulses through the ERM path
//   wear      (11 Dec 2026) MAX30102 IR bursts -> WearFitMonitor: off the wrist no fall alarm, no obstacle
//             pulses and no non-urgent vibration. No sensor (or a lost one) = always worn, as before.
//   comfort   the camera rests when the case floor (MAX30102, else MPU6050) or the processor is hot; without a fresh case
//             temperature after long camera work, by the clock (26 Dec 2026)
//   battery   cell readings only while nothing loads the cell -> CellGauge median -> percent; at or
//             below survivalPct the SOS survival mode: camera, agent and sound watch off; fall
//             detection, READ+STOP SOS, status and the haptic clock stay
//   CPU       cpuMhz(): the sketch drops the clock when idle (cpuIdleMs), off the wrist, hot or in
//             survival mode, and raises it again at the first key, wrist motion or job
//   trace     one ReadTrace per camera read (press, capture, answer, playback) for the Deney B log
//   haptics   PerceptionStaircase calibration (READ held at power-on, or the menu): 1-up/2-down taps,
//             READ = felt, STOP = not felt; the threshold sets the tacton floor and is stored
//   live      (16 Dec 2026, TELEFONSUZ_AJAN.md section 4.10) the agent's "live=look|panel" after its speech: SVGA
//             frame -> /v1/agent/live -> warning tacton if urgent -> speech (not in quiet mode) -> "dir=N" as the
//             direction code -> X-Live-Next-Ms -> next frame. STOP, a READ tap (then the read), done / ended, three
//             failures in a row and 10 min end it; push-to-talk pauses it until a reply that carries "live=" again
namespace rehber::poc {

// Everything the PoC can say. The PoC has no speech synthesiser: a prompt is a short MP3 clip (entry
// <number> of the LittleFS pack "/prompts.rpk", PromptPack.h) when one has been loaded, otherwise its tone
// (promptTone).
enum class Prompt : uint8_t {
  None = 0,
  Ready,
  ObstacleOn,
  ObstacleNoSensor,
  ObstacleFault,
  ObstacleHead,
  ReadNoLink,
  ReadPhone,
  ReadFailed,
  ReadTimeout,
  WaitFiller,
  WaitStillWorking,
  WaitSlow,
  WaitHoldSteady,
  AskForLight,
  NothingToRepeat,
  BatteryFull,
  BatteryGood,
  BatteryHalf,
  BatteryLow,
  BatteryUsb,
  LinkWifi,
  LinkPhone,
  LinkNone,
  BatteryLowWarn,
  FallQuestion,
  FallCancelled,
  HelpCalling,
  SosSent,
  SosNoPhone,
  ClockUnknown,
  LightDark,
  LightDim,
  LightBright,
  LightVeryBright,
  // phone-free additions (append only: clip numbers are file names)
  AgentNoLink,
  AgentFailed,
  AgentUnavailable,
  AgentTooShort,
  MicFailed,
  AgentFiller,
  AgentStillWorking,
  SosSending,
  SosSentServer,
  SosRetrying,
  SosFailed,
  SosNotConfigured,
  SosCountdown,
  SosCancelled,
  SetupOpen,
  SetupSaved,
  SetupRejected,
  SetupFailed,
  SeekStart,
  SeekEnd,
  SoundSmoke,
  SoundSiren,
  SoundHorn,
  SoundDoorbell,
  SosRateLimited,
  SosInProgress,
  MenuOpen,
  MenuClosed,
  MenuStatus,
  MenuExpiry,
  MenuDose,
  MenuMoney,
  MenuColor,
  MenuScene,
  MenuQr,
  MenuSeek,
  MenuSummary,
  MenuSlowRepeat,
  MenuDate,
  MenuQuiet,
  MenuSetup,
  // glass / floor-scan additions (append only: clip numbers are file names)
  SoundGlass,
  GlassOffer,
  GlassScanStart,
  GlassNoLink,
  GlassNoConsent,   // no longer said (see startGlassScan); kept because the voice pack is indexed by this enum
  GlassNoFrames,
  GlassScanFailed,
  GlassPointerEnd,
  MenuGlass,
  // sound recognition additions (append only)
  SoundKnock,
  SoundCough,
  SoundBaby,
  SoundDog,
  SoundCat,
  SoundWater,
  SoundBeep,
  SoundKettle,
  // reminders (append only, TELEFONSUZ_AJAN.md section 4.8)
  ReminderDue,
  // link check after a phone setup (section 3.4, LinkCheck.h): says what to fix
  LinkChecking,
  LinkOk,
  LinkMissing,
  LinkNoNetwork,
  LinkBadPassword,
  LinkWifiFailed,
  LinkNoAddress,
  LinkUnreachable,
  LinkCertificate,
  LinkToken,
  LinkServerError,
  // the spoken button guide: after a working setup and from the menu (section 6)
  GuideRead,
  GuideTalk,
  GuideMenu,
  GuideStop,
  MenuGuide,
  // power, comfort and vibration calibration (11 Dec 2026, append only)
  SurvivalOn,
  SurvivalRefused,
  SurvivalOff,
  Cooling,
  Cooled,
  CalibStart,
  CalibSaved,
  CalibWeak,
  CalibCancelled,
  MenuCalib,
  // live look and panel guide (16 Dec 2026, TELEFONSUZ_AJAN.md section 4.10, append only)
  LiveClosed,
  LiveStopped,
  MenuLive,
  // alarm clock (24 Dec 2026, TELEFONSUZ_AJAN.md section 4.17, append only)
  AlarmRinging,
  AlarmSnoozed,
  AlarmOff,
  AlarmMissed,
  // charging station (24 Dec 2026, module watch; words: system/ChargeFeedback.h, append only)
  ChargeStarted,
  ChargePoor,
  ChargeRemoved,
  // pulse (append only): the number is put together from the clips, no network
  PulseNone, PulseNotWorn, PulseFailed, PulseIs, MenuPulse,
  Num1, Num2, Num3, Num4, Num5, Num6, Num7, Num8, Num9, Num10, Num20, Num30, Num40, Num50, Num60, Num70, Num80, Num90, Num100,
  LocateFailed,
  ChargeFull,   // v14 board: the charger's own signal
  // no case temperature on this board (26 Dec 2026, append only): the camera rests by the clock. "It is warm" is not said,
  // because nothing measured it.
  CameraResting,
  CameraRested,
  NotCharging,   // module watch (26 Dec 2026, append only): in the station, but the cell does not fill (ChargeWatch.h)
  Count
};

enum class PromptTone : uint8_t { Info = 0, Ok, Warn, Alarm };

inline const char* promptText(Prompt p) {
  using system::WaitCue;
  using system::WaitTask;
  switch (p) {
    case Prompt::Ready: return "Rehber hazır.";
    case Prompt::ObstacleOn: return "Engel uyarısı açık. Kolunu öne doğru tut.";
    case Prompt::ObstacleNoSensor: return "Engel sensörü takılı değil. Engel uyarısı kapalı.";
    case Prompt::ObstacleFault: return "Engel sensörü okunamıyor. Engel uyarısı durdu.";
    case Prompt::ObstacleHead: return "Baş hizasında engel.";
    case Prompt::ReadNoLink: return "Okumak için bağlantı yok. Kablosuz ağ ayarını kontrol et.";
    case Prompt::ReadPhone: return "Telefon kamerasıyla okunacak.";
    case Prompt::ReadFailed: return "Okunamadı. Tekrar denemek için okuma tuşuna bas.";
    case Prompt::ReadTimeout: return system::promptFor(WaitCue::Timeout, WaitTask::ReadText);
    case Prompt::WaitFiller: return system::promptFor(WaitCue::Filler, WaitTask::ReadText);
    case Prompt::WaitStillWorking: return system::promptFor(WaitCue::StillWorking, WaitTask::ReadText);
    case Prompt::WaitSlow: return system::promptFor(WaitCue::SlowHint, WaitTask::ReadText);
    case Prompt::WaitHoldSteady:
      return system::stagePromptFor(WaitCue::StageNotice, WaitTask::ReadText, system::WaitStage::HoldingSteady);
    case Prompt::AskForLight: return system::promptFor(system::CaptureAid::AskForLight);
    case Prompt::NothingToRepeat: return "Tekrarlanacak okuma yok.";
    case Prompt::BatteryFull: return "Pil dolu.";
    case Prompt::BatteryGood: return "Pil yarıdan fazla.";
    case Prompt::BatteryHalf: return "Pil yarıdan az.";
    case Prompt::BatteryLow: return "Pil az. Şarj et.";
    case Prompt::BatteryUsb: return "Kablodan çalışıyor.";
    case Prompt::LinkWifi: return "Kablosuz ağ bağlı.";
    case Prompt::LinkPhone: return "Telefon bağlı.";
    case Prompt::LinkNone: return "Bağlantı yok.";
    case Prompt::BatteryLowWarn: return "Pil azaldı. Şarj et.";
    case Prompt::FallQuestion: return health::promptFor(health::FallEvent::Suspected);
    case Prompt::FallCancelled: return health::promptFor(health::FallEvent::Cancelled);
    case Prompt::HelpCalling: return health::promptFor(health::FallEvent::Confirmed);
    case Prompt::SosSent: return "Acil yardım isteği telefona gönderildi.";
    case Prompt::SosNoPhone: return "Telefon bağlı değil. Yardım isteği gönderilemedi.";
    case Prompt::ClockUnknown: return "Saat henüz bilinmiyor.";
    case Prompt::LightDark: return system::roomLightTurkishPrompt(system::RoomLightLevel::Dark);
    case Prompt::LightDim: return system::roomLightTurkishPrompt(system::RoomLightLevel::Dim);
    case Prompt::LightBright: return system::roomLightTurkishPrompt(system::RoomLightLevel::Bright);
    case Prompt::LightVeryBright: return system::roomLightTurkishPrompt(system::RoomLightLevel::VeryBright);
    case Prompt::AgentNoLink: return "Sesli asistan için bağlantı yok.";
    case Prompt::AgentFailed: return "Sesli asistan cevap vermedi. Tekrar dene.";
    case Prompt::AgentUnavailable: return "Sesli asistan şu an kullanılamıyor.";
    case Prompt::AgentTooShort: return "Konuşmak için okuma tuşunu basılı tutup konuş.";
    case Prompt::MicFailed: return "Mikrofon açılamadı.";
    case Prompt::AgentFiller: return system::promptFor(WaitCue::Filler, WaitTask::Answer);
    case Prompt::AgentStillWorking: return system::promptFor(WaitCue::StillWorking, WaitTask::Answer);
    case Prompt::SosSending: return "Acil yardım isteği gönderiliyor.";
    case Prompt::SosSentServer: return "Acil yardım isteği yakınlarına gönderildi.";
    case Prompt::SosRetrying: return "Yardım isteği gönderilemedi. Yeniden deneyeceğim.";
    case Prompt::SosFailed: return "Acil yardım isteği gönderilemedi.";
    case Prompt::SosNotConfigured: return "Acil kişi ayarlı değil. Yardım isteği gönderilemedi.";
    case Prompt::SosCountdown: return "Acil yardım beş saniye içinde gönderilecek. İptal için durdur tuşuna bas.";
    case Prompt::SosCancelled: return "Acil yardım iptal edildi.";
    case Prompt::SetupOpen: return "Kurulum açık. Ayarları telefondan gönder.";
    case Prompt::SetupSaved: return "Ayarlar kaydedildi.";
    case Prompt::SetupRejected: return "Kurulum kapalı. Ayarlar kaydedilmedi.";
    case Prompt::SetupFailed: return "Ayarlar kaydedilemedi.";
    case Prompt::SeekStart: return "Işık arama. Ses inceldikçe ışık artar.";
    case Prompt::SeekEnd: return "Işık arama bitti.";
    case Prompt::SoundSmoke: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::SmokeAlarm);
    case Prompt::SoundSiren: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::Siren);
    case Prompt::SoundHorn: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::CarHorn);
    case Prompt::SoundDoorbell: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::Doorbell);
    case Prompt::SosRateLimited: return "Son bir saatte çok sayıda acil istek gönderildi; bu istek gönderilemedi.";
    case Prompt::SosInProgress: return "Acil yardım isteği zaten gönderiliyor.";
    case Prompt::MenuOpen: return "Ajan menüsü. Okuma tuşu sıradakine geçer, uzun basış seçer, durdur kapatır.";
    case Prompt::MenuClosed: return "Menü kapandı.";
    case Prompt::MenuStatus: return "Durum.";
    case Prompt::MenuExpiry: return "Son kullanma tarihi.";
    case Prompt::MenuDose: return "İlaç dozu.";
    case Prompt::MenuMoney: return "Para, fiyat.";
    case Prompt::MenuColor: return "Bu ne renk.";   // Piper dfki: 3/3 understood; "Renk tanıma" 0/3
    case Prompt::MenuScene: return "Önümde ne var.";
    case Prompt::MenuQr: return "Karekod oku.";
    case Prompt::MenuSeek: return "Işığı bul.";
    case Prompt::MenuSummary: return "Son okumanın özeti.";
    case Prompt::MenuSlowRepeat: return "Yavaş tekrar.";
    case Prompt::MenuDate: return "Bugünün tarihi.";
    case Prompt::MenuQuiet: return "Sessiz kip.";
    case Prompt::MenuSetup: return "Kurulum kipi.";
    case Prompt::SoundGlass: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::GlassBreak);
    case Prompt::GlassOffer: return "Parçaları aramak için okuma tuşuna bas.";
    case Prompt::GlassScanStart: return "Kolunu öne ve yere doğru tut, bir an bekle. Sonra yana çevirip yine bekle.";
    case Prompt::GlassNoLink: return "Cam araması için bağlantı yok.";
    case Prompt::GlassNoConsent: return "Cam parçası aramak için bulut izni gerekiyor.";
    case Prompt::GlassNoFrames: return "Fotoğraf çekilemedi. Kolunu yere doğru tutup bir an sabit tut.";
    case Prompt::GlassScanFailed: return "Cam araması yapılamadı. Tekrar dene.";
    case Prompt::GlassPointerEnd: return "Yön gösterme bitti.";
    case Prompt::MenuGlass: return "Yerde kırık cam var mı.";
    case Prompt::SoundKnock: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::DoorKnock);
    case Prompt::SoundCough: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::Cough);
    case Prompt::SoundBaby: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::BabyCry);
    case Prompt::SoundDog: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::Dog);
    case Prompt::SoundCat: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::Cat);
    case Prompt::SoundWater: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::WaterRunning);
    case Prompt::SoundBeep: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::Beep);
    case Prompt::SoundKettle: return sensors::soundAlertTurkishMessage(sensors::SoundAlert::Kettle);
    case Prompt::LinkChecking: return "Bağlantıyı kontrol ediyorum.";   // Piper -> Whisper: "deniyorum" was "Bağlam t deniyorum"
    case Prompt::LinkOk: return "Kurulum tamam.";
    case Prompt::LinkMissing: return "Kablosuz ağ ya da sunucu bilgisi eksik.";
    case Prompt::LinkNoNetwork: return "Kablosuz ağ bulunamadı.";
    case Prompt::LinkBadPassword: return "Şifre yanlış, kablosuz ağa girilemedi.";   // "ağ şifresi" was heard "aşk resi"
    case Prompt::LinkWifiFailed: return "Kablosuz ağa bağlanamadım.";
    case Prompt::LinkNoAddress: return "Sunucu adresi bulunamadı.";
    case Prompt::LinkUnreachable: return "Sunucuya ulaşamadım.";
    case Prompt::LinkCertificate: return "Sunucu sertifikası doğrulanamadı.";
    case Prompt::LinkToken: return "Sunucu cihaz belirtecini kabul etmedi.";
    case Prompt::LinkServerError: return "Sunucu hata verdi.";
    case Prompt::GuideRead: return "Okuma tuşuna bir kez bas, okurum. İki kez bas, son cevabı tekrarlarım.";
    case Prompt::GuideTalk: return "Soru sormak için okuma tuşunu basılı tut, konuş, sonra bırak.";
    case Prompt::GuideMenu: return "Menü için okuma tuşunu basılı tut. Kısa basış sıradakine geçer, uzun basış seçer.";
    case Prompt::GuideStop: return "Durdur tuşu susturur. Acil durumda iki tuşu birlikte üç saniye basılı tut.";
    case Prompt::MenuGuide: return "Tuşlar nasıl kullanılır.";
    case Prompt::SurvivalOn: return "Pil çok az. Yalnız acil yardım, düşme algısı ve dokunsal saat açık.";
    case Prompt::SurvivalRefused: return "Pil çok az. Bu işlev kapalı.";
    case Prompt::SurvivalOff: return "Pil tasarrufu bitti. Bütün işlevler açık.";
    case Prompt::Cooling: return "Bileklik ısındı. Kamera biraz dinleniyor.";
    case Prompt::Cooled: return "Bileklik soğudu. Kamera hazır.";
    case Prompt::CalibStart:
      return "Titreşim ayarı. Titreşimi hissedersen okuma tuşuna, hissetmezsen durdur tuşuna bas.";
    case Prompt::CalibSaved: return "Titreşim ayarı kaydedildi.";
    case Prompt::CalibWeak: return "Titreşim zayıf hissediliyor. Kayışı biraz sık, sonra yeniden dene.";
    case Prompt::CalibCancelled: return "Titreşim ayarı iptal edildi.";
    case Prompt::MenuCalib: return "Titreşim ayarı.";
    case Prompt::LiveClosed: return "Canlı bakış kapandı.";
    case Prompt::LiveStopped: return "Canlı bakış durdu.";
    case Prompt::MenuLive: return "Canlı bak.";
    case Prompt::AlarmRinging: return "Alarm çalıyor. Durdur tuşu kapatır, okuma tuşu erteler.";
    case Prompt::AlarmSnoozed: return "Beş dakika ertelendi.";
    case Prompt::AlarmOff: return "Alarm kapandı.";
    case Prompt::AlarmMissed: return "Kaçan alarm var.";
    case Prompt::ChargeStarted: return system::chargeNoticeText(system::ChargeNotice::Started);
    case Prompt::ChargePoor: return system::chargeNoticeText(system::ChargeNotice::PoorContact);
    case Prompt::ChargeRemoved: return system::chargeNoticeText(system::ChargeNotice::Removed);
    case Prompt::PulseNone: return "Bu bileklikte nabız ölçer yok.";
    case Prompt::PulseNotWorn: return "Nabız için bilekliği koluna tak.";
    case Prompt::PulseFailed: return "Nabzını ölçemedim. Kolunu kıpırdatmadan yeniden dene.";
    case Prompt::PulseIs: return "Nabzın dakikada";
    case Prompt::MenuPulse: return "Nabzımı ölç.";
    case Prompt::Num1: return "Bir.";
    case Prompt::Num2: return "İki.";
    case Prompt::Num3: return "Üç.";
    case Prompt::Num4: return "Dört.";
    case Prompt::Num5: return "Beş.";
    case Prompt::Num6: return "Altı.";
    case Prompt::Num7: return "Yedi.";
    case Prompt::Num8: return "Sekiz.";
    case Prompt::Num9: return "Dokuz.";
    case Prompt::Num10: return "On.";
    case Prompt::Num20: return "Yirmi.";
    case Prompt::Num30: return "Otuz.";
    case Prompt::Num40: return "Kırk.";
    case Prompt::Num50: return "Elli.";
    case Prompt::Num60: return "Altmış.";
    case Prompt::Num70: return "Yetmiş.";
    case Prompt::Num80: return "Seksen.";
    case Prompt::Num90: return "Doksan.";
    case Prompt::Num100: return "Yüz.";
    case Prompt::LocateFailed: return "Konumunu bulamadım. Açık havada yeniden sor.";
    case Prompt::ChargeFull: return "Pil doldu.";
    case Prompt::CameraResting: return "Kamera uzun süre çalıştı, biraz dinleniyor.";
    case Prompt::CameraRested: return "Kamera dinlendi, hazır.";
    // The contact is seen, so "contact is weak" would send the wearer the wrong way; the thermal switch is only the likely cause.
    case Prompt::NotCharging: return "Saat şarj olmuyor. Isınmış olabilir; istasyondan alın, soğusun, yeniden koyun.";
    case Prompt::ReminderDue: return "Hatırlatma zamanı.";   // Piper dfki -> Whisper: exact; "Cam parçası ara" was heard as "Jam parçası ora"
    default: return "";
  }
}

constexpr PromptTone promptTone(Prompt p) {
  switch (p) {
    case Prompt::Ready:
    case Prompt::ObstacleOn:
    case Prompt::LinkWifi:
    case Prompt::LinkPhone:
    case Prompt::BatteryFull:
    case Prompt::BatteryGood:
    case Prompt::FallCancelled:
    case Prompt::SosCancelled:
    case Prompt::SetupSaved:
    case Prompt::LinkOk:
    case Prompt::SurvivalOff:
    case Prompt::Cooled:
    case Prompt::CameraRested:
    case Prompt::CalibSaved:
    case Prompt::AlarmOff:
      return PromptTone::Ok;
    case Prompt::ObstacleHead:
    case Prompt::FallQuestion:
    case Prompt::HelpCalling:
    case Prompt::SosSent:
    case Prompt::SosNoPhone:
    case Prompt::SosSending:
    case Prompt::SosSentServer:
    case Prompt::SosRetrying:
    case Prompt::SosFailed:
    case Prompt::SosNotConfigured:
    case Prompt::SosCountdown:
    case Prompt::SoundSmoke:
    case Prompt::SoundSiren:
    case Prompt::SoundHorn:
    case Prompt::SosRateLimited:
    case Prompt::SosInProgress:
    case Prompt::SoundGlass:
      return PromptTone::Alarm;
    case Prompt::ObstacleNoSensor:
    case Prompt::ObstacleFault:
    case Prompt::ReadNoLink:
    case Prompt::ReadFailed:
    case Prompt::ReadTimeout:
    case Prompt::AskForLight:
    case Prompt::BatteryLow:
    case Prompt::BatteryLowWarn:
    case Prompt::LinkNone:
    case Prompt::ClockUnknown:
    case Prompt::NothingToRepeat:
    case Prompt::AgentNoLink:
    case Prompt::AgentFailed:
    case Prompt::AgentUnavailable:
    case Prompt::AgentTooShort:
    case Prompt::MicFailed:
    case Prompt::SetupRejected:
    case Prompt::SetupFailed:
    case Prompt::GlassNoLink:
    case Prompt::GlassNoConsent:
    case Prompt::GlassNoFrames:
    case Prompt::GlassScanFailed:
    case Prompt::LinkMissing:
    case Prompt::LinkNoNetwork:
    case Prompt::LinkBadPassword:
    case Prompt::LinkWifiFailed:
    case Prompt::LinkNoAddress:
    case Prompt::LinkUnreachable:
    case Prompt::LinkCertificate:
    case Prompt::LinkToken:
    case Prompt::LinkServerError:
    case Prompt::SurvivalOn:
    case Prompt::SurvivalRefused:
    case Prompt::Cooling:
    case Prompt::CameraResting:
    case Prompt::CalibWeak:
    case Prompt::LiveStopped:
    case Prompt::AlarmMissed:
    case Prompt::ChargePoor:
    case Prompt::NotCharging:
      return PromptTone::Warn;
    default:
      return PromptTone::Info;
  }
}

// Agent menu for a wristband without a microphone (TELEFONSUZ_AJAN.md section 6): the same agent, asked
// with the keys. An entry with `text` goes to /v1/agent as X-Agent-Text (the server treats it exactly like a
// transcript); one without runs on the device and also works offline.
enum class MenuLocal : uint8_t { None = 0, Status, Seek, Setup, Glass, Guide, Calib, Pulse };
struct MenuEntry {
  Prompt name;
  const char* text;
  MenuLocal local;
};
constexpr MenuEntry kAgentMenu[] = {
    {Prompt::MenuStatus, nullptr, MenuLocal::Status},
    {Prompt::MenuExpiry, "Son kullanma tarihi ne?", MenuLocal::None},
    {Prompt::MenuDose, "Dozu ne?", MenuLocal::None},
    {Prompt::MenuMoney, "Bu kaç lira?", MenuLocal::None},
    {Prompt::MenuColor, "Bu ne renk?", MenuLocal::None},
    {Prompt::MenuScene, "Önümde ne var?", MenuLocal::None},
    {Prompt::MenuGlass, nullptr, MenuLocal::Glass},
    {Prompt::MenuQr, "Karekodu oku.", MenuLocal::None},
    {Prompt::MenuSeek, nullptr, MenuLocal::Seek},
    {Prompt::MenuSummary, "Özetle.", MenuLocal::None},
    {Prompt::MenuSlowRepeat, "Yavaş tekrar et.", MenuLocal::None},
    {Prompt::MenuDate, "Bugün günlerden ne?", MenuLocal::None},
    {Prompt::MenuQuiet, "Sessiz mod.", MenuLocal::None},
    {Prompt::MenuPulse, nullptr, MenuLocal::Pulse},   // offline
    {Prompt::MenuSetup, nullptr, MenuLocal::Setup},
    {Prompt::MenuCalib, nullptr, MenuLocal::Calib},   // vibration strength for this wearer, offline
    {Prompt::MenuLive, "canlı bak", MenuLocal::None},   // live look (section 4.10): the agent answers "live=look"
    // last: one double tap back from the first entry; offline, from the device's own clips
    {Prompt::MenuGuide, nullptr, MenuLocal::Guide},
};
constexpr uint8_t kAgentMenuSize = uint8_t(sizeof kAgentMenu / sizeof kAgentMenu[0]);

// Result codes in EVT_CAMERA_RESULT (0..9 as in RehberKamera.ino, then PoC additions).
enum class ReadResult : uint8_t {
  Ok = 0, Config = 1, Camera = 2, Network = 4, Http = 6, Memory = 7, Audio = 8, Cancelled = 9,
  Timeout = 10, Dark = 11, Phone = 12,
  Unavailable = 13,   // agent: the server has no speech recogniser (HTTP 503)
  Thermal = 14,       // the camera rests: the band is warm, or has no case temperature and worked long (CameraRest)
  Battery = 15,       // SOS survival mode (battery <= survivalPct): camera and agent are off
  Denied = 16,        // the server refused the device's token (HTTP 401 / 403); the phone is told Http
};

// Where a captured JPEG goes: the plain read, or the agent's camera turn (/v1/agent/look).
enum class UploadTarget : uint8_t { Read = 0, Look };

enum class FallMode : uint8_t { Profile = 0, On, Off };

// What survives a power cycle (NVS on the device): changed by setup, keys, BLE and the agent.
struct PocPrefs {
  system::UserProfileKind profile = system::UserProfileKind::Standard;
  FallMode fallMode = FallMode::Profile;
  bool quiet = false;
  system::VolumeLevel volume = system::VolumeLevel::Medium;
  uint16_t rateWpm = 165;
  bool obstacle = true;
  bool cloud = false;
  system::WristSide wrist = system::WristSide::Left;
  bool soundWatch = false;
  uint16_t soundMask = agent::kSoundMaskDefault;   // which recognised sounds are told (SES_TANIMA.md)
  uint16_t hapticThresholdPermille = 0;            // PerceptionStaircase result; 0 = never calibrated
  bool fastAnswers = false;                        // answer speed (section 4.11): "speed=fast"; sent as "spd"
};

// Which motor carries a cue. A watch with one motor has only Main, and the rhythm alone tells left from right; with a motor
// on each side of the wrist the place says it too (docs/architecture/YOL_TARIFI.md section 2). Left and right are those of an
// arm held forward with the palm down. They do not depend on the wrist: the lid is up and the camera looks to the fingers on
// both, so the same side of the case is left on both (hardware/v13-modullu/yon-motoru.json).
enum class MotorSpot : uint8_t { Main = 0, Left, Right };

// What the sketch must do. Called from step() and the on*() reports, always on the loop task.
struct PocIo {
  virtual ~PocIo() = default;
  virtual void motor(uint16_t drivePermille) = 0;                    // every step: final ERM drive
  virtual void motorAt(uint16_t drivePermille, MotorSpot where) { (void)where; motor(drivePermille); }   // what step() calls
  virtual void requestPreview() = 0;                                  // one frame -> onPreview(luma)
  virtual void requestCapture(const system::CapturePlan& plan, UploadTarget target) = 0;  // JPEG -> onCaptureDone, upload -> onAnswer
  virtual void cancelRead() = 0;                                      // abort capture / upload
  virtual void playAnswer(bool replay) = 0;                           // last answer MP3 -> onPlaybackDone
  virtual void stopAudio() = 0;
  virtual void prompt(Prompt p) = 0;                                  // queued behind the current prompt
  virtual void earcon(const system::EarconSpec& e) = 0;
  virtual void setVolume(system::VolumeLevel v) = 0;
  virtual void drumTo(float deg) = 0;
  virtual void drumStop() = 0;
  virtual void bleEvent(const uint8_t packet[8]) = 0;
  // Did that event leave, on an encrypted link, for a phone that asked for events? (Not yet a proof that the phone has it.)
  virtual bool bleAccepted() { return true; }
  // ---- phone-free additions ----
  virtual bool startListening() = 0;                // mic on (voice PoC: camera paused); false = no mic
  // After "Rehber" (onWakeWord): the 20 ms levels heard since the word, oldest first. The recording startListening() opens
  // then begins with the name and that sound: a sentence said in one breath is not cut. 0 = nothing kept.
  virtual uint8_t wakeLevels(uint16_t* out, uint8_t max) { (void)out; (void)max; return 0; }
  virtual void stopListening(bool send) = 0;        // send: PCM -> POST /v1/agent -> onAgentReply
  virtual void sendAgentText(const char* text) = 0; // no mic: X-Agent-Text -> POST /v1/agent -> onAgentReply
  virtual void sendSos(agent::SosKind kind) = 0;    // POST /v1/sos -> onSosResult with PocRuntime::sosRequest() of now
  virtual void followSos(agent::SosKind kind) { sendSos(kind); }   // the position that was missing from it (section 4.20)
  virtual void savePrefs(const PocPrefs& p) = 0;    // persist (NVS)
  // A record that outlives a reset, written before an SOS is sent: a weak cell can reset the processor just then, and
  // the alarm must not be lost with it. 0 = none. The next boot hands it back as PocConfig::keptSos. Low byte: the kind and
  // the boots so far; above it the number of the event, so that the server knows it again after the reset.
  virtual void keepSos(uint32_t record) { (void)record; }
  // A random number for a new SOS (section 4.3 `id`); its low 24 bits are used. 0: the alarm goes without one.
  virtual uint32_t newSosId() { return 0; }
  // The alarms, after every change (NVS): they outlive a reboot. The next boot hands them back as PocConfig::alarms.
  virtual void saveAlarms(const AlarmTable& t) { (void)t; }
  // Voice PoC: keep the mic listening for alarms between reads (-> onSoundAlert). The camera shares
  // I2S0 with the mic, so the sketch pauses listening while it reads. Default: no such hardware.
  virtual void setSoundWatch(bool on) { (void)on; }
  // ---- glass / Taptic additions (defaults: no such hardware) ----
  // The haptic driver plays one transient Tap itself (DRV2605L ROM effect: overdrive + active brake).
  // false = it cannot, and the runtime plays fallbackPulse() through motor(). Called only while nothing
  // else vibrates and the camera is not exposing.
  virtual bool tap(haptics::Tap t, uint16_t levelPermille) { (void)t; (void)levelPermille; return false; }
  // Floor scan: capture one JPEG into scan slot `index` (0..2) -> onScanFrame. Same camera rules as
  // requestCapture (the voice PoC pauses the mic).
  virtual void requestScanFrame(uint8_t index) { (void)index; }
  // POST /v1/glass with the stored frames 0..frames-1; `pose` and `camera` are the X-Glass-Pose and
  // X-Glass-Camera values -> onGlassResult
  virtual void sendGlassScan(uint8_t frames, const char* pose, const char* camera) {
    (void)frames; (void)pose; (void)camera;
  }
  virtual void discardScan() {}   // cancel a scan capture or upload and drop the stored frames
  // Sound recognition: the wearer's sound mask (NVS via savePrefs); the sketch may skip the classifier
  // when no model sound is switched on.
  virtual void setSoundMask(uint16_t mask) { (void)mask; }
  // Link check (section 3.4): POST /v1/ping on the network task -> onPingResult. Default: no network.
  virtual void pingServer() {}
  // ---- live look / panel guide and "forget" (section 4.10, 4.11) ----
  // One SVGA JPEG (<= agent::kLiveMaxJpeg) -> onLiveFrame, then POST /v1/agent/live -> onLiveReply. Same camera
  // rules as requestCapture (the voice PoC frees I2S0). Default: no camera (the runtime's timeouts count failures).
  virtual void requestLiveFrame() {}
  // Drop the stored answer MP3 (what repeat and the quiet-mode answer play back).
  virtual void forgetAnswer() {}
  // ---- wireless update (section 4.19): POST /v1/firmware into the free slot -> onUpdateResult. false = not on this board ----
  virtual bool startUpdate() { return false; }
  virtual void restart() {}
  virtual void keepReminders(const agent::ReminderNote& n) { (void)n; }
  // ---- pulse: continuous 100 Hz samples -> PocSensors::pulse*. false = no sensor. stopPulse: back to the wear bursts ----
  virtual bool startPulse() { return false; }
  virtual void stopPulse() {}
  // ---- position: wake the receiver -> PocSensors::loc*. false = no receiver. stopLocate: back to sleep ----
  virtual bool startLocate() { return false; }
  virtual void stopLocate() {}
  // ---- walking route (YOL_TARIFI.md) ----
  // A watch without a receiver asks the phone: Bluetooth on (it is off in daily use) -> PocSensors::phoneConnected, pos.
  virtual bool startPhonePosition() { return false; }
  virtual void stopPhonePosition() {}
  // POST /v1/nav/route -> onRoute(). again: the same destination from here.
  virtual void requestRoute(const walk::Fix& from, bool again) { (void)from; (void)again; }
};

struct PocConfig {
  system::UserProfileKind profile = system::UserProfileKind::Standard;
  FallMode fallMode = FallMode::Profile;
  bool tofPresent = false;        // VL53L1X answered at boot
  bool obstacleWanted = true;
  bool hasCaptureLed = false;     // v82: the flash LED is disabled (R13 removed, GPIO4 = servo)
  bool gpsPresent = true;
  bool pulsePresent = false;      // the PPG answered at boot
  uint32_t pulseMaxMs = 30000;    // then "ölçemedim"
  uint32_t locateMaxMs = 60000;   // then "bulamadım"
  bool phonePosition = false;     // no receiver here, but the phone's position can be had over Bluetooth (walking route)
  bool twoMotors = false;         // left and right have a motor each: a route begins with a tap on both, so a broken cable shows
  uint32_t navLocateMaxMs = 90000;   // walking route: this long for the phone or the satellites, then "bulamadım"
  uint32_t sosLocateMaxMs = 600000;   // after an SOS without a position: how long a later fix is still sent
  bool micPresent = false;        // voice PoC (REHBER_POC_VOICE): push-to-talk agent
  bool provisioned = true;        // server URL + token + CA known; false keeps the setup window open
  uint8_t wifiCount = 0;          // stored Wi-Fi networks (the link check needs one)
  bool setupAtBoot = false;       // STOP held at power-on: open the setup window
  bool setupLink = true;          // false: Bluetooth did not start, no phone can send the settings (no window is opened)
  uint8_t contacts = 0;           // emergency contacts stored (for the agent's device state)
  // stored preferences; volume -1 / rate 0 = the profile's default
  bool quiet = false;
  int8_t volume = -1;
  uint16_t rateWpm = 0;
  bool cloudConsent = false;
  AlarmTable alarms{};            // stored alarms (section 4.17)
  agent::ReminderNote keptReminders;   // the reminders that were waiting at the last restart (beforeRestart)
  uint32_t keptSos = 0;           // keepSos() record of an SOS that a reset interrupted
  system::WristSide wrist = system::WristSide::Left;
  bool soundWatch = false;        // stored "listen for alarms" (only acts with micPresent)
  uint16_t soundMask = agent::kSoundMaskDefault;   // stored: which recognised sounds are told
  uint32_t soundHoldMs = 10000;   // an information sound waits at most this long for a free device
  uint16_t talkHoldMs = 600;      // READ held this long starts listening (shorter = a tap)
  uint16_t listenMinMs = 300;
  uint16_t listenMaxMs = 15000;
  uint32_t setupWindowMs = 300000;
  uint32_t sosCountdownMs = 5000;
  uint32_t sosRetryMs = 20000;
  uint32_t sosRetryWindowMs = 120000;
  uint8_t sosMaxSends = 4;        // contract section 6: the first send and at most 3 more
  uint32_t sosSendTimeoutMs = 30000;
  uint32_t sosLateMs = 1800000;   // after the quick tries: this long ...
  uint32_t sosLateEveryMs = 60000;   // ... one try a minute
  uint32_t menuIdleMs = 30000;    // the agent menu closes itself after this long without a key
  uint32_t seekMs = 20000;
  uint32_t seekEveryMs = 400;
  float readAngleDeg = 0.0f;      // drum angle for reading (0 = camera facing up out of the lid)
  float parkAngleDeg = 0.0f;
  uint8_t tofAxis = 1;            // IMU axis along the ToF beam (0 X, 1 Y, 2 Z) and its sign
  int8_t tofAxisSign = 1;
  uint16_t lowBatteryMv = 3450;   // TPS7333 3.3 V rail starts to sag below ~3.45 V
  uint16_t lowBatteryClearMv = 3600;
  uint16_t usbBelowMv = 2500;     // Pil_SW reads 0 V on USB power with the switch off
  uint32_t lowBatteryRepeatMs = 300000;
  uint32_t statusEveryMs = 10000;
  uint32_t previewTimeoutMs = 2500;
  uint32_t captureTimeoutMs = 4000;
  uint32_t tofFaultMs = 3000;
  // ---- glass / Taptic ----
  bool hapticEffects = false;     // the haptic driver plays Taps (voice PoC: DRV2605L ROM clicks)
  sensors::CameraMountConfig camMount{};   // camera axes in the IMU frame at drum 0 (measure on the bench)
  float glassDrumDeg = 0.0f;      // drum angle for the floor scan
  uint16_t glassHeightCm = 0;     // camera above the floor; 0 = by profile (child 75 cm, others 100 cm)
  uint8_t glassMaxFrames = 3;     // <= agent::kGlassMaxFrames
  uint16_t glassMinSepDeg = 35;   // a new frame needs the arm turned this far from every earlier frame
  uint32_t glassScanMs = 12000;
  uint32_t glassIdleMs = 4000;    // with >= 1 frame: no new frame for this long -> send what there is
  uint32_t glassOfferMs = 60000;  // after a glass alert a READ tap starts the scan instead of a read
  uint32_t pointerMs = 20000;     // haptic pointer after a scan that found shards
  // ---- wear, comfort, battery, CPU, calibration (11 Dec 2026) ----
  // MAX30102 IR (fraction of full scale) on / off the wrist: WearFitMonitor's starting values, to be measured
  // on the bench (on the wrist, in the air, face down on a table) with the IR current Max30102Wear.h uses.
  health::WearFitConfig wear{};
  // The camera's rest (comfortStep). STARTING VALUES, none was measured on a watch. The case temperature is that of a chip at
  // the case floor, not of the skin: how far the two are apart was not measured.
  float hotC = 40.0f;             // case floor at which the camera rests (Deney B: floor <= 40 degC)
  float hotHysteresisC = 0.6f;
  float warmMarginC = 1.0f;       // a whole rest did not cool it (hot day, a sensor that reads high): below hotC + this ...
  uint32_t warmWorkMs = 20000;    // ... that much camera and network work after every whole rest. Starting value, not measured
  float chipHotC = 70.0f;         // the processor's own die. Seeed measured 77.9 degC on the bare module's back while it streamed
  float chipHysteresisC = 10.0f;
  uint32_t cameraWorkMs = 180000; // no fresh case temperature: this much camera and network work, then ...
  uint32_t cameraRestMs = 180000; // ... this long without a camera (twice as long while it charges)
  bool chipGuard = false;         // closed case (closedCase() below): the processor's temperature is the main guard
  float chipMaxC = 70.0f;         // with chipGuard: from here on not even a single read starts
  float chipOnceC = 70.0f;        // with chipGuard: after every whole rest one read may start up to here
  uint32_t cameraHoldMs = 0;      // the camera goes off this long after its last picture; 0 = it stays on and streams
  uint32_t blindWorkMs = 180000;  // with chipGuard: the clock's work time when the processor's temperature is not known
  bool chargeWatch = false;       // module watch: the station is seen before the thermal switch, so watch the cell fill (ChargeWatch.h)
  uint32_t stallRepeatMs = 3600000;   // ... and how often a station that does not charge is told again
  uint32_t cellSettleMs = 2000;   // a cell reading counts only this long after the last load ended
  uint8_t survivalPct = 10;       // SOS survival mode at or below this charge (CellGauge.h curve)
  uint8_t survivalExitPct = 25;   // ... and out of it at or above this (in practice: on USB / after charging)
  uint32_t cpuIdleMs = 120000;    // no key, wrist motion or work for this long: cpuLowMhz
  uint16_t cpuLowMhz = 80;        // Wi-Fi needs >= 80 MHz on the ESP32
  uint16_t cpuHighMhz = 240;
  float motionGyroDps = 20.0f;    // a wrist turning faster than this is activity (bias-corrected)
  uint16_t hapticThresholdPermille = 0;   // stored calibration (0 = factory default of AdaptiveHapticConfig)
  bool calibrateAtBoot = false;   // READ held at power-on: start the vibration calibration
  bool fastAnswers = false;       // stored answer speed (section 4.11), NVS "spd"
  // One-armed control (sensors/ArmGesture.h): the arm wearing the watch commands it while the other hand holds the
  // cane. Along the forearm: tofAxis / tofAxisSign; out of the watch face: Z. Off until tried on a wrist.
  bool armControl = false;
  // "Rehber" said to the watch starts a question (sensors/WakeWordNet.h, run by the sketch while the microphone is open).
  bool wakeWord = false;
};

// The module watch: everything in a closed resin case, the processor's hot side towards the wrist. STARTING VALUES from a
// calculation (hardware/v13-modullu/isi.json, scripts/hardware/v13_heat.py), nothing was measured; they are renewed after the
// heating test. chipTempC is read inside the processor, the calculation is about its back: the difference is not known.
inline void closedCase(PocConfig& c) {
  c.chipGuard = true;
  c.chipHotC = 50.0f;           // continuous work ends here ...
  c.chipHysteresisC = 8.0f;     // ... and may begin again below 42
  c.chipMaxC = 46.0f;           // a single read starts below this: reads one after another, wrist side 40 / 41 degC in the
                                // middle case, 42.5 / 43.3 in 95 % (room 25 / 35 degC); 60 gave 47.5 / 48.8. Lower is not possible: the
                                // watch that only waits reaches 46 in a quarter of the cases at 35 degC, and one read alone
                                // brings the wrist side to 40 there. If the sensor reads 5 degC too low: 44.4 / 45.3.
  c.chipOnceC = 60.0f;          // it does not cool below 46: one read after every whole rest. If the sensor reads 8 degC too high,
                                // no read would ever start without this (35 degC room); with it the wrist side reaches 42
  c.blindWorkMs = 30000;
  c.cameraHoldMs = 15000;       // "too blurred, again" comes within seconds; a longer answer is heard with the camera off
  c.cpuIdleMs = 30000;          // no key and no work: slow clock; and still as well: Wi-Fi off, asleep
  c.previewTimeoutMs = 4000;    // the sensor's start and its exposure come before the first picture
}

struct PocSensors {
  bool keyFresh = false;
  int16_t keyRaw = 26400;          // ADS1115 AIN0 count (26400 = 3.3 V, no key)
  bool keysDirect = false;         // module watch: the keys have a pin each; `keys` is read instead of keyRaw
  KeyPair keys{};
  bool docked = false;             // module watch: the charging station feeds it (raw pin; ChargeFeedback debounces)
  bool chargeDone = false;         // v14 board: the charger has ended the charge (AnaKart14.h DockWire)
  bool imuFresh = false;
  int16_t axMg = 0, ayMg = 0, azMg = 1000;
  float gyroDps = 0.0f;            // |omega|
  float gxDps = 0.0f, gyDps = 0.0f, gzDps = 0.0f;   // signed rates on the MPU6050 axes (attitude)
  bool tofFresh = false;
  sensors::TofSample tof{};
  bool cellFresh = false;
  uint16_t cellMv = 0;
  bool wifiReady = false;          // configured and associated: the device can upload
  bool wifiJoining = false;        // module watch, resting or just awake (RestSleep.h): Wi-Fi is off to save the cell, not lost
  bool sosIds = false;             // this server has said (X-Sos-Id) that it tells the tries of one alarm apart by their number
  bool phoneConnected = false;     // BLE link encrypted and notifications on
  bool gpsFix = false;
  bool locValid = false;           // position for the agent / SOS (GPS RMC); 1e-7 degrees
  int32_t latE7 = 0, lonE7 = 0;
  uint16_t accM = 0;
  uint16_t locAgeS = 0;            // age of the position (0 = fresh)
  bool posFresh = false;           // walking route: a new position came in this step ...
  walk::Fix pos{};                 // ... from the receiver or from the phone
  uint16_t pulseBpm = 0;           // a measured pulse that passed the quality rule; 0 = not yet
  bool pulseLost = false;          // the sensor stopped answering while it measured
  int8_t wifiRssi = 0;             // 0 = not associated
  link::WifiFail wifiFail = link::WifiFail::None;   // why the last connection attempt failed (IDF reason)
  bool clockValid = false;
  uint8_t hour24 = 0, minute = 0;
  uint32_t localMin = 0;           // local minutes since 1970, for the alarms; 0 = the time is not known
  bool drumMoving = false;
  bool audioBusy = false;
  // ---- wear, temperature and load (11 Dec 2026); the defaults are "no such sensor": today's behaviour ----
  bool wearSensor = false;         // MAX30102 answering its bursts (Max30102Wear.h); false = always worn
  bool wearFresh = false;          // a new IR reading this step
  uint32_t wearIr = 0;             // IR counts of 262143 (18-bit full scale)
  float skinTempC = NAN;           // MAX30102 die temperature (case floor, skin side); NaN = unknown or stale
  float imuTempC = NAN;            // MPU6050 die temperature (log, bias characterisation)
  float caseTempC = NAN;           // the same number for the camera's rest: of a known IMU at the case floor, fresh; else NaN
  float chipTempC = NAN;           // the processor's own sensor (ESP32-S3); far above the case: a limit of its own
  bool netBusy = false;            // the camera / network task runs a job (Wi-Fi transmits): a cell load
  bool micFresh = false;           // a new level of the running recording (PocMic.h), for SpeechEnd.h
  uint16_t micLevel = 0;           // mean absolute sample of ~20 ms
};

enum class ReadState : uint8_t {
  Idle = 0, Preview, WaitStill, CapturePending, Capturing, Uploading, Playing, LightCheck,
  Listening,     // agent: recording while READ is held
  AgentWait,     // agent: question uploaded, waiting for the reply
  AgentPlaying,  // agent: reply speech
  Seek,          // light seeking: preview frames -> pitch
  GlassAim,      // floor scan: waiting for a still arm turned away from the earlier frames
  GlassCapture,  // floor scan: one frame requested
  GlassUpload,   // floor scan: frames sent to /v1/glass
  GlassPlaying,  // floor scan: the spoken result
  // live look / panel guide (section 4.10), append only: the loop's phases
  LiveWait,      // X-Live-Next-Ms (and the direction code) before the next frame
  LiveCapture,   // one SVGA frame requested
  LiveUpload,    // frame sent to /v1/agent/live
  LivePlaying,   // the frame's speech
  Updating,      // the new program is being loaded (section 4.19)
  Pulse,         // the pulse is measured: no motor, no speech, no camera
  Locating,      // the receiver looks for satellites: no camera, no request
  Routing,       // walking route: the way is being asked for (YOL_TARIFI.md)
};

constexpr bool isGlassState(ReadState r) {
  return r == ReadState::GlassAim || r == ReadState::GlassCapture || r == ReadState::GlassUpload ||
         r == ReadState::GlassPlaying;
}
constexpr bool isLiveState(ReadState r) {
  return r == ReadState::LiveWait || r == ReadState::LiveCapture || r == ReadState::LiveUpload ||
         r == ReadState::LivePlaying;
}
constexpr bool isSpeaking(ReadState r) {
  return r == ReadState::Playing || r == ReadState::AgentPlaying || r == ReadState::GlassPlaying || r == ReadState::LivePlaying;
}

enum class SosState : uint8_t { Idle = 0, Countdown, Sending, WaitRetry,
                                Phone };   // the server's path is over: what is said depends on whether the phone has it

// Timing of one camera read for the Deney B bench log (RehberPoc.ino prints it as a "ttfa:" line). Loop-task
// times (millis); 0 = that stage was not reached. The network and audio moments ("request sent", "first
// answer sample") are added by the sketch from PocNet / PocAudio.
struct ReadTrace {
  uint32_t pressMs = 0;     // READ key-down edge that led to the read (the action time for agent / BLE reads)
  uint32_t startMs = 0;     // the read started: the first feedback (accepted tap / wait earcon) goes out here
  uint32_t captureMs = 0;   // the JPEG is taken (onCaptureDone)
  uint32_t answerMs = 0;    // the reply is in (onAnswer)
  uint32_t doneMs = 0;      // playback finished, or the read failed / was stopped
  ReadResult result = ReadResult::Ok;
  UploadTarget target = UploadTarget::Read;
  bool dim = false;         // the dim-scene path (StillnessGate + low-light boost)
  bool fromKey = false;     // pressMs is a real key edge
};

// PoC load budget (battery side, planning estimates): 400 mAh cell, ~2C pulses.
constexpr system::LoadBudget pocLoadBudget() {
  return {{160, 300, 150, 90, 350, 120}, 800};
}

// ERM drive -> LEDC duty in permille: the 3 V coin motor runs from Pil_SW (up to 4.2 V) through a
// BC337, so the mean voltage is capped at ratedMv and the duty never exceeds ERM_MAX_DUTY_PCT.
constexpr uint16_t ermDutyPermille(uint16_t drivePermille, uint16_t batteryMv, uint16_t ratedMv = 3000,
                                   uint8_t maxDutyPct = espcam::ERM_MAX_DUTY_PCT) {
  const uint32_t capPct = uint32_t(maxDutyPct) * 10u;
  const uint32_t capV = batteryMv > ratedMv ? uint32_t(ratedMv) * 1000u / batteryMv : 1000u;
  const uint32_t cap = capPct < capV ? capPct : capV;
  const uint32_t d = drivePermille > 1000u ? 1000u : drivePermille;
  return uint16_t(d * cap / 1000u);
}

// Walking / arm activity from |a|: smoothed mean absolute deviation from 1 g, with hysteresis.
// The on level is low on purpose: a forearm held forward while walking moves less than a
// swinging arm. A resting or seated wrist stays well under 25 mg. Starting values: tune on a wrist.
class MotionActivity {
 public:
  bool update(uint16_t magMg, uint32_t dtMs) {
    const float dev = std::fabs(float(magMg) - 1000.0f);
    const float a = float(dtMs) / (800.0f + float(dtMs));
    level_ += (dev - level_) * a;
    if (!active_ && level_ > 45.0f) active_ = true;
    else if (active_ && level_ < 25.0f) active_ = false;
    return active_;
  }
  bool active() const { return active_; }
  float levelMg() const { return level_; }

 private:
  float level_ = 0.0f;
  bool active_ = false;
};

class PocRuntime {
  friend struct PocRuntimeProbe;   // host tests only (tests/poc/poc_runtime_test.cpp): states no public path reaches
 public:
  explicit PocRuntime(PocIo& io)
      : io_(io), tactonOut_(tactonLatch_), clockOut_(clockLatch_), player_(tactonOut_), clock_(clockOut_),
        load_(pocLoadBudget()) {}

  void begin(uint32_t nowMs, const PocConfig& cfg) {
    cfg_ = cfg;
    player_.begin(nowMs);
    clock_.stop();
    applyProfile(cfg.profile);
    restoreStoredPrefs();
    wear_.setConfig(cfg_.wear);
    sensors::ArmGesture::Config gesture;
    gesture.axis = cfg_.tofAxis;
    gesture.sign = cfg_.tofAxisSign;
    arm_ = sensors::ArmGesture(gesture);
    if (cfg_.hapticThresholdPermille > 0) {   // the wearer's stored calibration
      tactonOut_.setThreshold(cfg_.hapticThresholdPermille);
      clockOut_.setThreshold(cfg_.hapticThresholdPermille);
    }
    alarms_.load(cfg_.alarms);
    for (const uint32_t left : cfg_.keptReminders.leftS)
      if (left && left <= uint32_t(agent::kRemindMaxMinutes) * 60u) remindDueMs_[remindCount_++] = nowMs + left * 1000u;
    cpuMhz_ = cfg_.cpuHighMhz;
    beganMs_ = heldAtMs_ = lastBusyMs_ = quietFromMs_ = comfortMs_ = lastWorkMs_ = cameraUsedMs_ = soundCalmUntilMs_ = nowMs;
    io_.setVolume(prefs_.volume);
    if (cfg_.keptSos) resumeSos(cfg_.keptSos, nowMs);   // spoken first: its five seconds are already running
    io_.prompt(Prompt::Ready);
    if (cfg_.obstacleWanted) io_.prompt(cfg_.tofPresent ? Prompt::ObstacleOn : Prompt::ObstacleNoSensor);
    if (!cfg_.provisioned || cfg_.setupAtBoot) openSetupWindow(nowMs);
    if (cfg_.soundWatch && cfg_.micPresent) io_.setSoundWatch(true);
    if (cfg_.micPresent) io_.setSoundMask(cfg_.soundMask);
    lastStepMs_ = nowMs;
    started_ = true;
    if (cfg_.calibrateAtBoot) startCalibration(nowMs);
  }

  void applyProfile(system::UserProfileKind kind) {
    cfg_.profile = kind;
    profile_ = system::settingsFor(kind);
    system::applyProfile(kind, prefs_);
    system::BlindUxConfig ux = profile_.ux;
    ux.talkHoldMs = cfg_.micPresent ? cfg_.talkHoldMs : 0;   // no mic: long READ keeps saying the status
    ux_.setConfig(ux);
    wait_.setTiming(profile_.wait);
    tactonOut_.setProfileScalePermille(profile_.hapticScalePermille);
    clockOut_.setProfileScalePermille(profile_.hapticScalePermille);
    fall_.setConfig(profile_.fall);
    fall_.setEnabled(cfg_.fallMode == FallMode::On || (cfg_.fallMode == FallMode::Profile && profile_.fallDetection));
    using system::UserProfileKind;
    ranger_.setConfig(kind == UserProfileKind::Child    ? sensors::ObstacleConfig::child()
                      : kind == UserProfileKind::Senior ? sensors::ObstacleConfig::senior()
                      : kind == UserProfileKind::Expert ? sensors::ObstacleConfig::expert()
                                                        : sensors::ObstacleConfig::standard());
  }

  // ---- main tick (every 5..20 ms) ----
  void step(uint32_t nowMs, const PocSensors& s) {
    // The loop was held up (Bluetooth starts and stops for some tenths of a second). The players take such a gap for a
    // stuck motor and never play again, not even the SOS: an alarm begins anew, anything else is over.
    if (uint32_t(nowMs - lastStepMs_) > 90u) {
      if (player_.busy()) {
        const haptics::TactonId cut = player_.active();
        player_.stop(nowMs);
        if (haptics::isSafetyAlarmTacton(cut)) playTacton(cut, nowMs);
      }
      if (clock_.active()) clock_.stop();
    }
    lastStepMs_ = nowMs;
    s_ = s;

    dockStep(nowMs);
    wearStep(nowMs);
    comfortStep(nowMs);
    power(nowMs);
    link(nowMs);
    if (s.drumMoving != drumLoad_) {   // the servo draws ~350 mA from the cell while it moves
      drumLoad_ = s.drumMoving;
      if (drumLoad_) load_.request(system::Load::Drum);
      else load_.release(system::Load::Drum);
    }

    // IMU: fall detector, activity, pitch, arm gestures
    sensors::ArmEvent armEvent = sensors::ArmEvent::None;
    if (s.imuFresh) {
      const float m = std::sqrt(float(s.axMg) * s.axMg + float(s.ayMg) * s.ayMg + float(s.azMg) * s.azMg);
      magMg_ = uint16_t(m > 65535.0f ? 65535.0f : m);
      const uint32_t imuDt = haveImu_ ? uint32_t(nowMs - lastImuMs_) : 20u;
      haveImu_ = true;
      lastImuMs_ = nowMs;
      activity_.update(magMg_, imuDt);
      pitch_.update(sensors::axisElevationDeg(s.axMg, s.ayMg, s.azMg, cfg_.tofAxis, cfg_.tofAxisSign), imuDt);
      att_.update(sensors::Vec3f{float(s.axMg), float(s.ayMg), float(s.azMg)}, sensors::Vec3f{s.gxDps, s.gyDps, s.gzDps},
                  float(imuDt) * 1e-3f);
      if (cfg_.armControl) {
        const sensors::Vec3f b = att_.gyroBiasDps();
        armEvent = arm_.update(nowMs, sensors::Vec3f{float(s.axMg), float(s.ayMg), float(s.azMg)},
                               sensors::Vec3f{s.gxDps - b.x, s.gyDps - b.y, s.gzDps - b.z});
      }
      fallStep(nowMs);
      if (read_ == ReadState::WaitStill) {
        const system::StillResult r = still_.update(nowMs, magMg_);
        if (r != system::StillResult::Waiting) read_ = ReadState::CapturePending;
      }
    }
    hapticContext(nowMs);

    // Keys
    if (s.keyFresh) keys_ = s.keysDirect ? pair_.sample(s.keys, nowMs) : chord_.sample(s.keyRaw, nowMs);
    if (keys_.read && !readWas_) readDownMs_ = nowMs;   // the press a read trace starts from
    readWas_ = keys_.read;
    // STOP ends the voice SOS countdown even with READ held (someone holding it to say "hayır"): to BlindButtonUx the
    // two keys are the start of the SOS chord and STOP alone is lost. Held on for the chord's time they still call.
    const bool both = keys_.read && keys_.stop;
    if (both && !bothWas_ && (sos_ == SosState::Countdown || sosQueued())) stopAll(nowMs);
    bothWas_ = both;
    practiceStep(nowMs);
    // While the keys are practised they are timed as on a silent watch: a held STOP must not end as a short one.
    const bool busy = (!practice_ && (read_ != ReadState::Idle || clock_.active() || s.audioBusy)) ||
                      fall_.state() == health::FallState::PreAlarm || sos_ == SosState::Countdown || alarmRinging();
    lastAction_ = ux_.poll(keys_.read, keys_.stop, nowMs, busy, true, s.keyFresh && !s.keysDirect ? chord_.lateMs() : 0u);
    onAction(lastAction_, nowMs);
    armStep(armEvent, nowMs);
    calibStep(nowMs);
    speechStep(nowMs);
    dropPassed(nowMs);

    if (menuOpen_ && uint32_t(nowMs - menuLastMs_) >= cfg_.menuIdleMs) closeMenu(true);
    agentStep(nowMs);
    readStep(nowMs);
    glassStep(nowMs);
    sosStep(nowMs);
    pendingStep(nowMs);
    liveStep(nowMs);
    obstacleStep(nowMs);
    pointerStep(nowMs);
    soundStep(nowMs);
    updateStep(nowMs);
    pulseStep(nowMs);
    locateStep(nowMs);
    navStep(nowMs);
    alarmStep(nowMs);
    reminderStep(nowMs);
    linkCheckStep(nowMs);

    player_.poll(nowMs);
    clock_.poll(nowMs);
    lastDrive_ = mux(nowMs);
    io_.motorAt(lastDrive_, motorSpot_);
    cpuStep(nowMs);
  }

  // ---- reports from the sketch ----
  void onPreview(uint8_t meanLuma, uint32_t nowMs) {
    if (read_ == ReadState::Seek) {
      seekPending_ = false;
      seekNextMs_ = nowMs + cfg_.seekEveryMs;
      io_.earcon(seekTone(meanLuma));
      return;
    }
    const system::RoomLightLevel level = system::classifyRoomLight(meanLuma);
    if (read_ == ReadState::LightCheck) {
      read_ = ReadState::Idle;
      event(protocol::BleEvent::LightState, uint8_t(level));
      if (!prefs_.quietMode) io_.prompt(lightPrompt(level));
      playTacton(haptics::TactonId::LightFinderPing, nowMs);
      return;
    }
    if (read_ != ReadState::Preview) return;
    plan_ = system::planCapture(meanLuma, cfg_.hasCaptureLed ? uint16_t(600) : uint16_t(0));
    switch (plan_.aid) {
      case system::CaptureAid::AskForLight:
        event(protocol::BleEvent::LightState, uint8_t(system::RoomLightLevel::Dark));
        failRead(ReadResult::Dark, Prompt::AskForLight, nowMs);
        return;
      case system::CaptureAid::LedPulse:   // the reading light goes on for the shot (the sketch); as still as in dim light
      case system::CaptureAid::HoldSteady:
        trace_.dim = true;
        handleWaitCue(wait_.setStage(system::WaitStage::HoldingSteady, nowMs), nowMs);
        still_.begin(nowMs, plan_.stillTimeoutMs, 150, profile_.stillnessBandMg);
        read_ = ReadState::WaitStill;
        return;
      default:
        read_ = ReadState::CapturePending;
        return;
    }
  }

  void onCaptureDone(bool ok, uint32_t nowMs) {
    if (read_ != ReadState::Capturing) return;
    endCamera();
    if (traceOpen_) trace_.captureMs = nowMs;
    if (!ok) {
      failRead(ReadResult::Camera, Prompt::ReadFailed, nowMs);
      return;
    }
    read_ = ReadState::Uploading;
    load_.modemBurst(true);
    handleWaitCue(wait_.setStage(system::WaitStage::Analyzing, nowMs), nowMs);
  }

  // Upload finished: Ok means an answer MP3 is ready to play (also a spoken "no text" hint).
  // `actions`: the X-Agent-Actions of a /v1/agent/look reply (only "dir=N" is taken from it: the clock
  // direction the answer spoke, played as the vibration direction code after the speech).
  void onAnswer(ReadResult r, uint32_t nowMs, const char* actions = nullptr) {
    if (read_ != ReadState::Uploading) return;
    load_.modemBurst(false);
    if (traceOpen_) trace_.answerMs = nowMs;
    if (r == ReadResult::Ok && target_ == UploadTarget::Look && actions) {
      // appended after what the agent's reply still has queued (e.g. "look,clock")
      const agent::ActionList list = agent::parseActions(actions);
      for (uint8_t i = 0; i < list.count && pendCount_ < agent::kMaxActions; ++i)
        if (list.items[i].kind == agent::ActionKind::Dir) pending_[pendCount_++] = list.items[i];
    }
    if (r != ReadResult::Ok) {
      const bool noLink = r == ReadResult::Config || (r == ReadResult::Network && !s_.wifiReady);
      failRead(r, noLink ? Prompt::ReadNoLink : Prompt::ReadFailed, nowMs);
      return;
    }
    wait_.setStage(system::WaitStage::Speaking, nowMs);
    wait_.cancel(nowMs);
    haveAnswer_ = true;
    lastReadViaPhone_ = false;
    target_ = UploadTarget::Read;
    event(protocol::BleEvent::CameraResult, uint8_t(ReadResult::Ok));
    read_ = ReadState::Playing;
    load_.request(system::Load::Speech);
    io_.stopAudio();   // a queued "still reading" must not delay the answer
    io_.playAnswer(false);
  }

  void onPlaybackDone(uint32_t nowMs) {
    if (read_ == ReadState::Playing) {
      read_ = ReadState::Idle;
      closeTrace(ReadResult::Ok, nowMs);
      io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));   // park after the WiFi burst, not during it
    } else if (read_ == ReadState::AgentPlaying) {
      read_ = ReadState::Idle;   // pendingStep() now runs the reply's flow actions
    } else if (read_ == ReadState::GlassPlaying) {
      read_ = ReadState::Idle;
      if (glassGuidePending_) startGlassGuide(nowMs);   // the direction code and the pointer, silently
    } else if (read_ == ReadState::LivePlaying) {
      afterLiveSpeech(nowMs);   // the direction code, then the wait for the next frame
    }
    load_.release(system::Load::Speech);
  }

  // ---- live look / panel guide (TELEFONSUZ_AJAN.md section 4.10) ----
  // The frame requestLiveFrame() asked for: taken (the upload follows) or not (a failed step of the loop).
  void onLiveFrame(bool ok, uint32_t nowMs) {
    if (read_ != ReadState::LiveCapture) return;
    endCamera();
    if (!ok) {
      liveFail(nowMs);
      return;
    }
    read_ = ReadState::LiveUpload;
    liveAskedMs_ = nowMs;
    load_.modemBurst(true);
  }

  // The reply to the frame: X-Live-Status, X-Live-Urgent, X-Live-Next-Ms (0 = absent), the raw X-Agent-Actions (only
  // "dir=N" is taken) and whether the sketch adopted a reply MP3 as the answer (played, and kept for 2 x READ).
  void onLiveReply(ReadResult r, agent::LiveStatus st, bool urgent, uint16_t nextMs, const char* actions,
                   bool hasAudio, uint32_t nowMs) {
    if (read_ != ReadState::LiveUpload) return;
    load_.modemBurst(false);
    if (r != ReadResult::Ok) {
      liveFail(nowMs);
      return;
    }
    liveFails_ = 0;
    if (st == agent::LiveStatus::Ended) {   // no session on the server (expired or closed): nothing more will come
      endLive(LiveEnd::Closed, nowMs);
      return;
    }
    liveNextMs_ = nextMs ? nextMs : liveDefaultNextMs();
    liveDone_ = st == agent::LiveStatus::Done;
    liveDir_ = 0;
    const agent::ActionList list = agent::parseActions(actions);
    for (uint8_t i = 0; i < list.count && !liveDir_; ++i)
      if (list.items[i].kind == agent::ActionKind::Dir) liveDir_ = uint8_t(list.items[i].value);
    if (urgent) playTacton(kLiveWarning, nowMs);   // before the speech: a step, a pole, an open door
    if (hasAudio) {
      haveAnswer_ = true;   // 2 x READ after the loop says the last sentence again (also in quiet mode)
      lastReadViaPhone_ = false;
    }
    if (hasAudio && !prefs_.quietMode && fall_.state() != health::FallState::PreAlarm && sos_ != SosState::Countdown) {
      read_ = ReadState::LivePlaying;
      load_.request(system::Load::Speech);
      io_.playAnswer(false);   // queued behind a device prompt (a reminder, a safety sound), never cutting it
      return;
    }
    afterLiveSpeech(nowMs);
  }

  // ---- agent (docs/architecture/TELEFONSUZ_AJAN.md) ----
  // The reply to stopListening(true). Ok + hasAudio: the sketch has adopted the reply MP3 as the
  // answer to play (and to repeat). `actions` is the raw X-Agent-Actions header (may be null); `asksHelp`: the speech is
  // "Acil yardım mı istiyorsun?" (X-Agent-Intent: agent::kHelpIntent), and the answer to it is still to come.
  void onAgentReply(ReadResult r, const char* actions, bool hasAudio, uint32_t nowMs, bool asksHelp = false) {
    if (read_ != ReadState::AgentWait) return;
    load_.modemBurst(false);
    wait_.cancel(nowMs);
    read_ = ReadState::Idle;
    // The words of a reminder that already went off (reminderStep): a failure stays silent, the device
    // has said "Hatırlatma zamanı." itself; in quiet mode the words are kept for 2 x READ, not played.
    const bool reminderWords = remindFetch_;
    remindFetch_ = false;
    if (reminderWords && r != ReadResult::Ok) return;
    if (r != ReadResult::Ok) {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(r == ReadResult::Config ? Prompt::AgentNoLink
                 : r == ReadResult::Unavailable ? Prompt::AgentUnavailable
                                                : Prompt::AgentFailed);
      return;
    }
    if (asksHelp) {
      helpOpen_ = true;
      helpAskedMs_ = nowMs;
    }
    const agent::ActionList list = agent::parseActions(actions);
    dropPending(nowMs);   // a "stop" in this reply still cancels the countdown this may start
    bool changed = false;
    for (uint8_t i = 0; i < list.count; ++i) {
      const agent::Action& a = list.items[i];
      if (a.kind == agent::ActionKind::Stop) {
        if (changed) io_.savePrefs(prefs());   // "quiet=1,stop": the setting stays after a reboot
        stopAll(nowMs);
        return;
      }
      if (agent::isSetting(a.kind)) changed |= applySetting(a, nowMs);
      else if (a.kind == agent::ActionKind::Remind) applyReminder(int16_t(a.value), nowMs);
      else if (a.kind == agent::ActionKind::NavStop) endNav(nowMs);
      else if (a.kind == agent::ActionKind::Practice) startPractice(nowMs);
      else if (agent::isImmediate(a.kind)) applyAlarm(a, nowMs);
      else pending_[pendCount_++] = a;
    }
    if (changed) io_.savePrefs(prefs());
    if (hasAudio) {
      haveAnswer_ = true;
      lastReadViaPhone_ = false;
      if (reminderWords && prefs_.quietMode) return;
      read_ = ReadState::AgentPlaying;
      load_.request(system::Load::Speech);
      io_.stopAudio();
      io_.playAnswer(false);
    }
  }

  // The reply to requestRoute(): X-Nav-Status, the route packet (nullptr without one) and whether the sketch adopted a reply
  // MP3 as the answer. Anything but a route leaves the way that is being walked as it is.
  void onRoute(ReadResult r, agent::NavStatus st, const uint8_t* route, size_t len, bool hasAudio, uint32_t nowMs) {
    if (read_ != ReadState::Routing) return;
    load_.modemBurst(false);
    wait_.cancel(nowMs);
    read_ = ReadState::Idle;
    const bool first = navNew_;
    const bool held = navHeld();   // "did you fall?" is being asked: nobody talks into it
    if (r == ReadResult::Ok && st == agent::NavStatus::Ok && guide_.load(route, len, nowMs)) {
      nav_ = Nav::Walk;
      navTold_ = false;
      if (first && cfg_.twoMotors) navSides_ = 3;
      navNew_ = false;
    } else {
      const bool told = r == ReadResult::Ok && st != agent::NavStatus::Ok && hasAudio;   // its words say why
      if (held) {   // asked once more when the wearer can listen
        navAsk_ = true;
        return;
      }
      if (!first && navTold_) return;   // the old way stays; why there is no new one is said once, not every half minute
      if (!first) navTold_ = told;
      if (first) endNav(nowMs);
      if (!told) {
        if (first) navFailed(r == ReadResult::Config ? Prompt::AgentNoLink : Prompt::AgentFailed, nowMs);
        return;
      }
    }
    if (!hasAudio) return;
    haveAnswer_ = true;
    lastReadViaPhone_ = false;
    if (held || (!first && prefs_.quietMode)) return;
    read_ = ReadState::AgentPlaying;
    load_.request(system::Load::Speech);
    io_.stopAudio();
    io_.playAnswer(false);
  }

  // The result of startUpdate(): ok = the new program is in place and the next start runs it.
  void onUpdateResult(bool ok, uint32_t nowMs) {
    if (read_ != ReadState::Updating) return;
    load_.modemBurst(false);
    read_ = ReadState::Idle;
    playTacton(ok ? haptics::TactonId::ReadAccepted : haptics::TactonId::ReadFailed, nowMs);
    restartPending_ = ok;
  }

  // The result of sendSos(); `request`: the number it was sent with (sosRequest() during the call).
  // A result that arrives after the send timed out (WaitRetry) still counts when it says delivered. An answer to an earlier
  // call for help never does, and a failure only when it is the last request's.
  void onSosResult(agent::SosResult r, uint32_t nowMs, uint8_t request) {
    using agent::SosResult;
    const bool delivered = r == SosResult::Sent || r == SosResult::Partial;
    if (sos_ == SosState::Idle || sos_ == SosState::Countdown) return lateResult(r, delivered, nowMs, request);
    if (sos_ != SosState::Sending && !(sos_ == SosState::WaitRetry && delivered)) return;
    if (delivered ? uint8_t(sosReq_ - request) >= sosSends_ : request != sosReq_) return;
    switch (r) {
      case SosResult::Sent:
      case SosResult::Partial:   // the server answers a repeat within 60 s as "sent" too
        sos_ = SosState::Idle;
        sosTaken_ = true;
        playTacton(haptics::TactonId::SosSent, nowMs);
        io_.prompt(Prompt::SosSentServer);
        break;
      case SosResult::NotConfigured: endSos(Prompt::SosNotConfigured, nowMs); break;
      case SosResult::RateLimited: endSos(Prompt::SosRateLimited, nowMs); break;   // nothing was delivered; the server would refuse again this hour
      default:
        scheduleSosRetry(nowMs);
        break;
    }
  }

  void onSosResult(agent::SosResult r, uint32_t nowMs) { onSosResult(r, nowMs, sosReq_); }   // the last request's
  uint8_t sosRequest() const { return sosReq_; }
  uint32_t sosId() const { return sosId_; }

  // A sound the mic heard while the sound watch is on (the sketch runs SoundAlertDetector with the
  // speaker muting it). Smoke alarm, siren and horn are safety cues: felt and said even in quiet mode.
  // A glass break is felt always (AlertGlass is recognisable without speech) and said only outside
  // quiet mode; for the next glassOfferMs a READ tap starts the floor scan instead of a read.
  void onSoundAlert(sensors::SoundAlert a, uint32_t nowMs) {
    if (!cfg_.soundWatch || survival_ || a == sensors::SoundAlert::None) return;
    const uint8_t v = uint8_t(a);
    if (!(cfg_.soundMask & agent::soundBit(v))) return;   // the wearer switched this sound off
    heard_ = v;
    heardAtMs_ = nowMs;
    if (!isSafetySound(a)) {
      // Information sound: told when the device is free (soundStep), never over a read or an answer.
      // The newest one wins; one older than soundHoldMs is dropped (it stays in "heard" for "ne duydun?").
      pendingSound_ = v;
      pendingSoundMs_ = nowMs;
      soundStep(nowMs);
      return;
    }
    playTacton(sensors::soundAlertTacton(a), nowMs);
    if (a == sensors::SoundAlert::GlassBreak) {
      glassOffer_ = true;
      glassOfferUntilMs_ = nowMs + cfg_.glassOfferMs;
      if (prefs_.quietMode) return;
      io_.prompt(Prompt::SoundGlass);
      if (read_ == ReadState::Idle) io_.prompt(Prompt::GlassOffer);
      return;
    }
    const bool safety = a != sensors::SoundAlert::Doorbell;
    if (!safety && prefs_.quietMode) return;
    io_.prompt(a == sensors::SoundAlert::SmokeAlarm ? Prompt::SoundSmoke
               : a == sensors::SoundAlert::Siren    ? Prompt::SoundSiren
               : a == sensors::SoundAlert::CarHorn  ? Prompt::SoundHorn
                                                    : Prompt::SoundDoorbell);
  }
  // "Rehber" was heard: a question starts without a key and ends by itself when the speech does (as after two turns of
  // the wrist). Nobody speaks: the recording is dropped, nothing is sent.
  void onWakeWord(uint32_t nowMs) {
    if (!cfg_.wakeWord || survival_ || read_ == ReadState::Listening || handsFreeBlocked()) return;
    uint16_t heard[kWakeLevels];
    const uint8_t n = io_.wakeLevels(heard, kWakeLevels);
    const uint32_t from = uint32_t(nowMs - n * 20u);
    wakeStart_ = true;     // felt, not heard: a tone would cover what is being said
    listenByArm(nowMs, from);
    wakeStart_ = false;
    if (armListen_)
      for (uint8_t i = 0; i < n; ++i) speechEnd_.level(uint32_t(from + (i + 1u) * 20u), heard[i]);
  }
  bool soundWatch() const { return cfg_.soundWatch && cfg_.micPresent; }
  // Voice PoC: may the sound watch take I2S0 back now? `sinceCameraMs` = time since the sketch last gave the camera a
  // job. Idle: once the camera has rested kWatchAfterCameraMs (a read's follow-up often comes within seconds). Between
  // two live frames: when the next frame is at least kLiveWatchGapMs away, so horn, siren and glass are heard during a
  // live walk; requestLiveFrame() takes I2S0 back for the frame (the camera re-init, 0.3-0.7 s, is in that gap).
  bool soundWatchMayResume(uint32_t nowMs, uint32_t sinceCameraMs) const {
    if (!soundWatch() || survival_ || camera_) return false;
    if (read_ == ReadState::Idle) return sinceCameraMs >= kWatchAfterCameraMs;
    return read_ == ReadState::LiveWait && liveOn_ && !livePaused_ &&
           int32_t(liveNextAt_ - nowMs) >= int32_t(kLiveWatchGapMs);
  }
  // Set (and persist) which recognised sounds are told, e.g. back to the default after a factory reset.
  void setSoundMask(uint16_t mask) {
    const uint16_t m = uint16_t(mask & agent::kSoundMaskAll);
    if (m == cfg_.soundMask) return;
    cfg_.soundMask = m;
    if (cfg_.micPresent) io_.setSoundMask(m);
    io_.savePrefs(prefs());
  }

  // ---- floor scan for broken glass (CAM_PARCASI_VE_SESSIZ_YON.md) ----
  // The result of requestScanFrame().
  void onScanFrame(bool ok, uint32_t nowMs) {
    if (read_ != ReadState::GlassCapture) return;
    endCamera();
    if (!ok) {
      failGlass(Prompt::GlassScanFailed, nowMs);
      return;
    }
    // The pose was taken when the frame was asked for; the sensor grabs it 0.2-1 s later (camera restart,
    // frame size switch). If the arm turned or tilted meanwhile the pose is wrong: take the frame again.
    const sensors::Vec3f ax = pointAxis();
    if (std::fabs(wrap180(att_.azimuthDeg(ax) - frameAz_[scanFrames_])) > kScanPoseDriftDeg ||
        std::fabs(att_.elevationDeg(ax) - frameEl_[scanFrames_]) > kScanPoseDriftDeg) {
      read_ = ReadState::GlassAim;
      return;
    }
    ++scanFrames_;
    lastFrameMs_ = nowMs;
    playTacton(haptics::TactonId::ScanCaptured, nowMs);   // "frame taken: turn on"
    if (scanFrames_ >= maxScanFrames()) sendScan(nowMs);
    else read_ = ReadState::GlassAim;
  }

  // The reply to sendGlassScan(): X-Glass-Status, X-Glass-Targets (may be null) and whether the sketch
  // adopted a reply MP3 as the answer. Speech plays only outside quiet mode; the vibration says it anyway:
  // found -> direction code of the nearest shard + pointer, none -> ScanNothing, else ReadFailed.
  void onGlassResult(ReadResult r, agent::GlassStatus st, const char* targets, bool hasAudio, uint32_t nowMs) {
    if (read_ != ReadState::GlassUpload) return;
    load_.modemBurst(false);
    wait_.cancel(nowMs);
    read_ = ReadState::Idle;
    io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
    if (r != ReadResult::Ok) {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      if (!prefs_.quietMode) io_.prompt(r == ReadResult::Config ? Prompt::GlassNoLink : Prompt::GlassScanFailed);
      return;
    }
    glassTargets_ = agent::parseGlassTargets(targets);
    if (st != agent::GlassStatus::Found) glassTargets_.count = 0;
    if (hasAudio) {
      haveAnswer_ = true;   // 2 x READ repeats the spoken result, also in quiet mode
      lastReadViaPhone_ = false;
    }
    glassGuidePending_ = glassTargets_.count > 0;
    soundCalmUntilMs_ = nowMs + kSoundCalmMs;
    if (st == agent::GlassStatus::None) playTacton(haptics::TactonId::ScanNothing, nowMs);
    else if (st != agent::GlassStatus::Found) playTacton(haptics::TactonId::ReadFailed, nowMs);
    if (hasAudio && !prefs_.quietMode) {
      read_ = ReadState::GlassPlaying;
      load_.request(system::Load::Speech);
      io_.stopAudio();
      io_.playAnswer(false);
      return;
    }
    if (!hasAudio && !prefs_.quietMode && st != agent::GlassStatus::Found && st != agent::GlassStatus::None)
      io_.prompt(Prompt::GlassScanFailed);
    if (glassGuidePending_) startGlassGuide(nowMs);
  }

  // ---- BLE first setup ----
  bool setupWindowOpen(uint32_t nowMs) const {
    return !cfg_.provisioned || (setupOpen_ && int32_t(setupUntilMs_ - nowMs) > 0);
  }
  void openSetupWindow(uint32_t nowMs) {
    if (!cfg_.setupLink) {
      io_.prompt(Prompt::SetupRejected);   // "Kurulum kapalı. Ayarlar kaydedilmedi."
      return;
    }
    setupOpen_ = true;
    setupUntilMs_ = nowMs + cfg_.setupWindowMs;
    io_.prompt(Prompt::SetupOpen);
  }
  // After a COMMIT: the sketch stored (or refused) the blob; tell the phone and the wearer.
  void onSetupResult(agent::SetupCode c, uint32_t nowMs) {
    event(protocol::BleEvent::SetupResult, uint8_t(c));
    if (c == agent::SetupCode::Ok) {
      setupOpen_ = false;
      playTacton(haptics::TactonId::ReadAccepted, nowMs);
      io_.prompt(Prompt::SetupSaved);
      startLinkCheck(nowMs);
    } else {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(c == agent::SetupCode::WindowClosed ? Prompt::SetupRejected : Prompt::SetupFailed);
    }
  }
  // A factory reset (setup type 0x7F, "deletes everything first"): what the wearer left outside the stored settings goes
  // too, before the new settings apply: alarms, reminders, the last answer, the waiting actions and the vibration
  // calibration. An SOS in progress is not touched, one that was accepted starts: they end by themselves. What the
  // server keeps is the server's to delete.
  void eraseWearer(uint32_t nowMs) {
    cancelCalibration(false, nowMs);
    if (ring_ != Ring::Off) {
      io_.stopAudio();
      endAlarm();
    }
    endNav(nowMs);
    alarms_.clear();
    alarmMissed_ = false;
    io_.saveAlarms(alarms_.table());
    remindCount_ = 0;
    dropPending(nowMs);
    forgetAnswer();
    cfg_.hapticThresholdPermille = 0;
    for (auto* out : {&tactonOut_, &clockOut_}) {
      out->applyCalibration(haptics::PerceptionStaircase{});
      out->setThreshold(haptics::AdaptiveHapticConfig{}.thresholdPermille);
    }
  }

  // Live-apply what a setup changed (the sketch has merged and saved it already).
  void applySettings(const agent::StoredSettings& st) {
    cfg_.provisioned = agent::serverConfigured(st);
    cfg_.wifiCount = st.wifiCount;
    cfg_.contacts = st.contactCount;
    cfg_.fallMode = st.fallMode <= 2 ? FallMode(st.fallMode) : FallMode::Profile;
    cfg_.quiet = st.quiet != 0;
    cfg_.volume = st.volume <= 2 ? int8_t(st.volume) : int8_t(-1);
    cfg_.rateWpm = st.rateWpm;
    cfg_.cloudConsent = st.cloud != 0;
    cfg_.wrist = st.wrist ? system::WristSide::Right : system::WristSide::Left;
    cfg_.obstacleWanted = st.obstacle != 0;
    if (cfg_.soundWatch != (st.soundWatch != 0)) {
      cfg_.soundWatch = st.soundWatch != 0;
      if (cfg_.micPresent) io_.setSoundWatch(cfg_.soundWatch && !survival_);
    }
    applyProfile(st.profile <= 3 ? system::UserProfileKind(st.profile) : system::UserProfileKind::Standard);
    restoreStoredPrefs();
    io_.setVolume(prefs_.volume);
  }

  // ---- link check after a phone setup (section 3.4, LinkCheck.h) ----
  // Wi-Fi first (every stored network gets its turn), then POST /v1/ping; the result is spoken and sent to the
  // phone as SETUP_RESULT 16 + link::Result. Runs beside everything else: keys, reads and SOS are not blocked.
  void startLinkCheck(uint32_t nowMs) {
    if (!cfg_.provisioned || cfg_.wifiCount == 0) {
      finishLinkCheck(link::Result::Missing, nowMs);
      return;
    }
    io_.prompt(Prompt::LinkChecking);
    beginLinkCheck(nowMs);
  }

  void beginLinkCheck(uint32_t nowMs) {
    linkState_ = LinkState::WaitWifi;
    linkDeadlineMs_ = nowMs + link::kWifiWaitMs;
  }

  bool linkChecking() const { return linkState_ != LinkState::Idle; }

  void linkCheckStep(uint32_t nowMs) {
    // An SOS that is not over goes first, also between its tries: a connection that is being made cannot be broken off.
    const bool sos = sos_ != SosState::Idle || lateSending_;
    if (linkState_ == LinkState::AfterSos && !sos) beginLinkCheck(nowMs);
    if (linkState_ == LinkState::WaitWifi) {
      if (s_.wifiReady && sos) {
        linkState_ = LinkState::AfterSos;
      } else if (s_.wifiReady) {
        linkState_ = LinkState::WaitPing;
        linkDeadlineMs_ = nowMs + link::kPingWaitMs;
        io_.pingServer();
      } else if (int32_t(nowMs - linkDeadlineMs_) >= 0) {
        finishLinkCheck(link::fromWifi(s_.wifiFail), nowMs);
      }
    } else if (linkState_ == LinkState::WaitPing && int32_t(nowMs - linkDeadlineMs_) >= 0) {
      finishLinkCheck(link::Result::Unreachable, nowMs);   // the network task never answered
    }
  }

  // The sketch's answer to pingServer(); ignored when no check is waiting for it.
  void onPingResult(link::Ping p, uint32_t nowMs) {
    if (linkState_ != LinkState::WaitPing) return;
    if (p == link::Ping::Cancelled) beginLinkCheck(nowMs);   // an alarm's message took the network: again, without a word
    else finishLinkCheck(link::fromPing(p), nowMs);
  }

  void finishLinkCheck(link::Result r, uint32_t nowMs) {
    linkState_ = LinkState::Idle;
    if (r != link::Result::Ok) {   // the helper fixes the field and sends again at once: no STOP-at-boot needed
      setupOpen_ = true;
      setupUntilMs_ = nowMs + cfg_.setupWindowMs;
    }
    event(protocol::BleEvent::SetupResult, link::setupResultCode(r));
    static constexpr Prompt kSay[link::kResultCount] = {
        Prompt::LinkOk,          Prompt::LinkMissing,     Prompt::LinkNoNetwork, Prompt::LinkBadPassword,
        Prompt::LinkWifiFailed,  Prompt::LinkNoAddress,   Prompt::LinkUnreachable, Prompt::LinkCertificate,
        Prompt::LinkToken,       Prompt::LinkServerError};
    const uint8_t i = uint8_t(r) < link::kResultCount ? uint8_t(r) : uint8_t(link::Result::ServerError);
    playTacton(r == link::Result::Ok ? haptics::TactonId::ReadAccepted : haptics::TactonId::ReadFailed, nowMs);
    io_.prompt(kSay[i]);
    if (r == link::Result::Ok) playGuide();   // the first thing a new wearer needs: the two keys
  }

  // Why there is no Wi-Fi, when the last attempt told (a wrong password, a network that is not there).
  void sayWifiProblem() {
    if (cfg_.wifiCount == 0 || s_.wifiRssi != 0) return;
    if (s_.wifiFail == link::WifiFail::NoNetwork) io_.prompt(Prompt::LinkNoNetwork);
    else if (s_.wifiFail == link::WifiFail::BadPassword) io_.prompt(Prompt::LinkBadPassword);
  }

  // ---- the spoken button guide (section 6): the device's own clips, so it also works offline ----
  void playGuide() {
    io_.prompt(Prompt::GuideRead);
    io_.prompt(cfg_.micPresent ? Prompt::GuideTalk : Prompt::GuideMenu);
    io_.prompt(Prompt::GuideStop);
  }

  // ---- what the sketch sends with every request ----
  PocPrefs prefs() const {
    PocPrefs p;
    p.profile = cfg_.profile;
    p.fallMode = cfg_.fallMode;
    p.quiet = prefs_.quietMode;
    p.volume = prefs_.volume;
    p.rateWpm = prefs_.speechRateWpm;
    p.obstacle = cfg_.obstacleWanted;
    p.cloud = cfg_.cloudConsent;
    p.wrist = prefs_.wrist;
    p.soundWatch = cfg_.soundWatch;
    p.soundMask = cfg_.soundMask;
    p.hapticThresholdPermille = cfg_.hapticThresholdPermille;
    p.fastAnswers = cfg_.fastAnswers;
    return p;
  }
  bool cloudConsent() const { return cfg_.cloudConsent; }
  uint16_t speechRate() const { return prefs_.speechRateWpm; }
  size_t deviceState(char* out, size_t cap, const char* fw = "poc") const {
    agent::DeviceState d;
    d.batteryMv = usb_ ? 0 : s_.cellMv;
    d.usb = usb_;
    d.low = low_;
    d.profile = uint8_t(cfg_.profile);
    d.quiet = prefs_.quietMode;
    d.volume = uint8_t(prefs_.volume);
    d.rateWpm = prefs_.speechRateWpm;
    d.obstacle = !cfg_.tofPresent ? int8_t(-1) : int8_t(cfg_.obstacleWanted && !tofFault_ ? 1 : 0);
    d.fall = fall_.enabled();
    d.cloud = cfg_.cloudConsent;
    d.alerts = cfg_.soundWatch && cfg_.micPresent;
    d.wifiRssi = s_.wifiReady ? s_.wifiRssi : int8_t(0);
    d.phone = s_.phoneConnected;
    d.gpsFix = s_.gpsFix;
    d.clockValid = s_.clockValid;
    d.haveAnswer = haveAnswer_;
    d.mic = d.practice = cfg_.micPresent;   // the practice is opened by voice
    d.locValid = s_.locValid;
    d.latE7 = s_.latE7;
    d.lonE7 = s_.lonE7;
    d.accM = s_.accM;
    d.locAgeS = s_.locAgeS;
    d.gpsPresent = cfg_.gpsPresent;
    d.nav = !canGuide() ? int8_t(-1) : int8_t(nav_ != Nav::Off);
    d.pulse = cfg_.pulsePresent;
    d.contacts = cfg_.contacts;
    d.reminders = remindCount_;
    for (const AlarmSlot& a : alarms_.table().slot)
      if (a.spec && a.spec != alarms_.active()) d.alarms[d.alarmCount++] = a.spec;   // one that rings its only time is over
    d.ringing = alarmPending();
    d.fw = fw;
    d.soundMask = cfg_.soundMask;
    if (heard_ && uint32_t(lastStepMs_ - heardAtMs_) <= 600000u) {
      d.heard = heard_;
      d.heardAgeS = uint16_t(uint32_t(lastStepMs_ - heardAtMs_) / 1000u);
    }
    d.fast = cfg_.fastAnswers;
    d.live = liveOn_;   // also while push-to-talk pauses the loop: the question belongs to it
    return agent::formatDeviceState(d, out, cap);
  }
  // Answer speed back to "careful" after a factory reset (kept outside StoredSettings, like the sound mask).
  void setFastAnswers(bool fast) {
    if (fast == cfg_.fastAnswers) return;
    cfg_.fastAnswers = fast;
    io_.savePrefs(prefs());
  }

  // One 4-byte BLE v1 command from the phone.
  bool onBleCommand(const uint8_t* pkt, size_t len, uint32_t nowMs) {
    using protocol::BleCommand;
    using protocol::BleEvent;
    if (!protocol::isValidBleCommandPacket(pkt, len)) return false;
    const uint8_t seq = pkt[2];
    const BleCommand cmd = static_cast<BleCommand>(pkt[1]);
    if (haveRxSeq_ && seq == lastRxSeq_ && cmd != BleCommand::StopAll) return false;   // duplicate; STOP_ALL always stops
    haveRxSeq_ = true;
    lastRxSeq_ = seq;
    // The app writes every 2 s. Written after the event, on the same link: the event is over there.
    // (7, 23 and 24 say more than that themselves.)
    if (cmd != BleCommand::StopAll && cmd != BleCommand::SosSent && cmd != BleCommand::SosFailed && phoneSos_ == PhoneSos::Waiting &&
        uint32_t(nowMs - phoneSosAtMs_) >= kPhoneSosGapMs)
      phoneSos_ = PhoneSos::Delivered;
    uint8_t result = 0;
    switch (cmd) {
      case BleCommand::Heartbeat: break;
      case BleCommand::Stop: stopRouteCue(nowMs); break;
      case BleCommand::StopAll: phoneStop(nowMs); break;
      case BleCommand::QuietOn:
        prefs_.quietMode = true;
        io_.savePrefs(prefs());
        break;
      case BleCommand::QuietOff:
        prefs_.quietMode = false;
        io_.savePrefs(prefs());
        break;
      case BleCommand::ProfileChild:
      case BleCommand::ProfileStandard:
      case BleCommand::ProfileSenior:
      case BleCommand::ProfileExpert: {
        system::UserProfileKind k = system::UserProfileKind::Standard;
        // The phone sends it at every connection. The one that is on changes nothing, or it would undo the volume of the key.
        if (system::profileFromBleOpcode(pkt[1], k) && k != cfg_.profile) applyProfile(k);
        io_.setVolume(prefs_.volume);
        io_.savePrefs(prefs());
        break;
      }
      case BleCommand::SosSent:
      case BleCommand::SosFailed: result = phoneSosResult(cmd == BleCommand::SosSent, nowMs) ? 0u : 1u; break;
      case BleCommand::HapticClock: result = hapticClock(nowMs) ? 0u : 1u; break;
      case BleCommand::LightCheck:
        if (read_ == ReadState::Idle && refuseHeavy(true, nowMs, true)) {
          result = 1;
        } else if (read_ == ReadState::Idle) {
          read_ = ReadState::LightCheck;
          previewAskedMs_ = nowMs;
          io_.requestPreview();
        } else {
          result = 1;
        }
        break;
      default: {
        const haptics::TactonId t = protocol::tactonForBleCommand(cmd);
        // One guide at a time: while the watch follows its own route, the app's left and right would contradict it.
        if (t == haptics::TactonId::None || (nav_ != Nav::Off && isRouteCue(cmd)) || !playTacton(t, nowMs)) result = 1;
        else routeCue_ = isRouteCue(cmd) ? t : haptics::TactonId::None;
        break;
      }
    }
    event(BleEvent::Ack, result, seq);
    return result == 0;
  }

  // ---- read-only state for the sketch's log and the tests ----
  ReadState readState() const { return read_; }
  SosState sosState() const { return sos_; }
  bool sosLate() const { return lateOn_; }   // the quick tries are over; once a minute it still tries (sosState() is Idle)
  bool menuOpen() const { return menuOpen_; }
  uint8_t menuIndex() const { return menuIdx_; }
  uint8_t pendingActions() const { return uint8_t(pendCount_ - pendHead_); }
  UploadTarget uploadTarget() const { return target_; }
  system::UserProfileKind profileKind() const { return cfg_.profile; }
  system::UserAction lastAction() const { return lastAction_; }
  const sensors::ObstacleCue& obstacle() const { return obstacleCue_; }
  bool obstacleActive() const { return ranger_.enabled(); }
  bool lowBattery() const { return low_; }
  bool usbPowered() const { return usb_; }
  float pitchDeg() const { return pitch_.deg(); }
  bool walking() const { return activity_.active(); }
  const health::FallDetector& fall() const { return fall_; }
  const system::BlindUserPreferences& preferences() const { return prefs_; }
  const system::UserProfileSettings& profile() const { return profile_; }
  const system::LoadArbiter& load() const { return load_; }
  const haptics::TactonPlayer& tactons() const { return player_; }
  bool clockActive() const { return clock_.active(); }
  bool cameraActive() const { return camera_; }
  uint8_t scanFrames() const { return scanFrames_; }
  bool pointerActive() const { return pointerOn_ || pointerPending_; }
  bool glassOfferOpen(uint32_t nowMs) const { return glassOffer_ && int32_t(glassOfferUntilMs_ - nowMs) > 0; }
  const agent::GlassTargets& glassTargets() const { return glassTargets_; }
  const sensors::AttitudeFilter& attitude() const { return att_; }
  uint16_t soundMask() const { return cfg_.soundMask; }
  uint8_t lastHeard() const { return heard_; }
  uint8_t pendingSound() const { return pendingSound_; }
  uint8_t reminderCount() const { return remindCount_; }
  uint8_t alarmCount() const { return alarms_.count(); }
  bool alarmPending() const { return ring_ != Ring::Off; }                 // ringing, held, or snoozed
  bool alarmRinging() const { return ring_ == Ring::On && !ringHeld_; }    // sounding now
  bool reminderFetching() const { return remindFetch_; }
  bool liveActive() const { return liveOn_; }          // running or paused for a question
  bool livePaused() const { return liveOn_ && livePaused_; }
  int16_t liveMode() const { return liveMode_; }       // agent::kLiveLook / kLivePanel
  uint8_t liveFailures() const { return liveFails_; }
  bool fastAnswers() const { return cfg_.fastAnswers; }
  // ---- wear, comfort, battery, CPU, trace, calibration (11 Dec 2026) ----
  bool guiding() const { return nav_ != Nav::Off; }    // a walking route is being asked for or followed
  const walk::WalkGuide& guide() const { return guide_; }
  MotorSpot motorSpot() const { return motorSpot_; }
  bool docked() const { return dock_.isDocked(); }
  bool worn() const { return worn_; }   // true also while unknown (no sensor, lost sensor, first readings)
  health::WearState wearState() const { return wear_.wear(); }
  // Work that needs the camera, or READ is down: most often a tap, and the sensor has a tenth of a second more to start.
  bool cameraWanted() const {
    switch (read_) {
      case ReadState::Preview: case ReadState::WaitStill: case ReadState::CapturePending: case ReadState::Capturing:
      case ReadState::LightCheck: case ReadState::Seek: case ReadState::GlassAim: case ReadState::GlassCapture: return true;
      case ReadState::Idle: return keys_.read && !keys_.stop && !cameraBlocked();
      default: return isLiveState(read_);
    }
  }
  bool cameraResting() const { return rest_ != CameraRest::None; }   // hot, or worked long: no new camera work
  // The camera has to be off: while it rests, and in a case that a rest did not cool whenever nothing uses it (one that only
  // waits still streams, and warms the case). A request wakes it (PocCamera). With cameraHoldMs it is off whenever nothing
  // needs a picture.
  bool cameraOff() const {
    if (!cfg_.chipGuard) return cameraResting() || (warm_ && read_ == ReadState::Idle);
    return !cameraWanted() && (warm_ || cameraResting() || (cfg_.cameraHoldMs && !cameraHeld_));
  }
  // It may be switched off now: no picture is being taken or waited for.
  bool cameraIdle() const { return cfg_.chipGuard ? !cameraWanted() : read_ == ReadState::Idle; }
  // Not even a single read may start. In a closed case the processor's own number decides, whether it rests or not.
  bool cameraBlocked() const {
    if (!cfg_.chipGuard) return cameraResting();
    return rest_ == CameraRest::Case || rest_ == CameraRest::Clock || chipC_ >= (oneRead_ ? cfg_.chipOnceC : cfg_.chipMaxC);
  }
  // Closed case: it rests to cool down, so Wi-Fi off and asleep in seconds (RestSleep.h).
  bool coolingDown() const { return cfg_.chipGuard && cameraResting(); }
  // No sleep in slices while the wrist moves: the fall detector gets every sample.
  bool moving(uint32_t nowMs) const { return uint32_t(nowMs - lastMoveMs_) < 5000u; }
  // Closed case: nothing is shut off while a fall is being asked about or an SOS counts down.
  bool holdCamera() const {
    return cfg_.chipGuard && (fall_.state() == health::FallState::PreAlarm || sos_ == SosState::Countdown);
  }
  bool survival() const { return survival_; }
  uint16_t cellRestMv() const { return gauge_.ready() ? gauge_.medianMv() : uint16_t(0); }   // 0 = not yet known
  int8_t cellPercent() const { return gauge_.ready() && !usb_ ? int8_t(gauge_.percent()) : int8_t(-1); }
  uint16_t cpuMhz() const { return cpuMhz_; }
  // For RestSleep.h: how long nothing has happened, whether it may rest at all, and when the next alarm is due.
  // A moving wrist puts the rest off, but does not end one: that starts Wi-Fi, which holds the loop, and the samples of a fall
  // that began as a stumble would be lost. (The hit is work: Wi-Fi is there before the question "Düştün mü?" ends.)
  // A slow try of an SOS wakes Wi-Fi for as long as it takes, and the rest goes on after it.
  uint32_t quietMs(uint32_t nowMs) const {
    if (lateSending_ || lateJoin_) return 0;
    const uint32_t q = uint32_t(nowMs - quietFromMs_);
    return rested_ && q < idleMs() ? idleMs() : q;
  }
  uint32_t idleMs() const { return coolingDown() ? 3000u : cfg_.cpuIdleMs; }   // this long quiet: rest
  // (Listening for alarms in the room counts as work: it is never quiet.)
  // In the station only the closed case rests: awake, the charge heats the cell too much. Others stay reachable there.
  bool restAllowed() const { return (cfg_.chipGuard || !dock_.isDocked()) && !s_.phoneConnected && !setupSeen_ && nav_ == Nav::Off && !navPhone_; }
  // A restart on purpose (mode change, new program, back to the old one) wipes the memory without a word. It waits for all that
  // runs, for a key that is held (three seconds make an SOS), for the answer to "Acil yardım mı istiyorsun?" and for the
  // phone that may still say SOS_FAILED on this link; then for the last words to end.
  bool mayRestart(uint32_t nowMs) const { return !restartHeld(nowMs) && uint32_t(nowMs - heldAtMs_) >= 1500u; }
  // Right before it: what waits quietly goes to flash. A snoozed alarm rings at its minute, the reminders keep their time.
  void beforeRestart(uint32_t nowMs) {
    if (ring_ == Ring::Snoozed && s_.clockValid) {
      const int32_t left = int32_t(ringAtMs_ - nowMs);
      alarms_.again(ringSpec_, s_.localMin + (left > 0 ? (uint32_t(left) + 59999u) / 60000u : 0u));
      io_.saveAlarms(alarms_.table());
    }
    if (!remindCount_) return;
    agent::ReminderNote n;
    for (uint8_t i = 0; i < remindCount_; ++i) {
      const int32_t left = int32_t(remindDueMs_[i] - nowMs);
      n.leftS[i] = left > 1000 ? uint32_t(left) / 1000u : 1u;
    }
    io_.keepReminders(n);
  }
  uint32_t minutesToAlarm() const { return s_.clockValid ? alarms_.minutesToNext(s_.localMin) : UINT32_MAX; }
  // A finished camera read (once): the sketch adds the network / audio moments and logs it.
  bool takeReadTrace(ReadTrace& out) {
    if (!traceReady_) return false;
    traceReady_ = false;
    out = traceDone_;
    return true;
  }
  bool calibrating() const { return calib_ != CalibPhase::Off; }
  bool practising() const { return practice_; }
  const haptics::PerceptionStaircase& staircase() const { return stair_; }
  uint16_t hapticThreshold() const { return tactonOut_.thresholdPermille(); }
  uint8_t flags() const {
    return uint8_t((usb_ ? 1u : 0u) | (low_ ? 2u : 0u) | (!usb_ && !low_ ? 4u : 0u) |
                   (cfg_.gpsPresent ? 8u : 0u) | (s_.gpsFix ? 16u : 0u));
  }

 private:
  struct DriveLatch final : haptics::TactonOutput {
    uint16_t drive = 0;
    bool setDrive(uint16_t p) override {
      drive = p;
      return true;
    }
  };

  // ---------------- haptics ----------------
  bool playTacton(haptics::TactonId id, uint32_t nowMs) {
    if (id == haptics::TactonId::None) return false;
    if (haptics::isSafetyAlarmTacton(id)) clock_.stop();
    if (clock_.active()) return false;   // the clock finishes first (< 7.5 s) unless safety
    // With a driver that plays Taps the one-pulse acknowledgements are braked ROM clicks: crisp and
    // exactly as long as designed, whatever the 10 ms loop does.
    const haptics::Tap tap = cfg_.hapticEffects ? tapFor(id) : haptics::Tap::None;
    if (tap != haptics::Tap::None && !player_.busy() && !camera_) {
      const haptics::CueClass c = haptics::classOf(id);
      if (tactonOut_.suppressed(c)) return false;
      const haptics::TactonPattern pat = haptics::patternFor(id);
      const uint16_t level = tactonOut_.map(pat.count ? pat.steps[0].intensityPermille : uint16_t(600), c);
      tapOn_ = false;
      if (level > 0 && io_.tap(tap, level)) return true;
    }
    return haptics::playAdaptive(player_, tactonOut_, id, nowMs);
  }

  // One-pulse acknowledgements that become a Tap when the driver can play them.
  static haptics::Tap tapFor(haptics::TactonId id) {
    using haptics::TactonId;
    switch (id) {
      case TactonId::KeyClick:
      case TactonId::LightFinderPing:
      case TactonId::WorkingTick:
      case TactonId::WaitStageStep:
        return haptics::Tap::Tick;
      case TactonId::ReadAccepted:
      case TactonId::ScanCaptured:
      case TactonId::ChargeDisconnected:
        return haptics::Tap::Click;
      default:
        return haptics::Tap::None;
    }
  }

  // A transient tick/click (pointer detents, targets, the pointer's end). Lowest priority: dropped while
  // a tacton, the clock or an obstacle pulse runs, and while the camera exposes.
  bool emitTap(haptics::Tap t, uint32_t nowMs) {
    if (t == haptics::Tap::None || camera_ || player_.busy() || clock_.active()) return false;
    if (obstacleDrive_ > 0 && int32_t(nowMs - obstacleUntil_) < 0) return false;
    const haptics::TapPulse p = haptics::fallbackPulse(t);
    const uint16_t level = tactonOut_.map(p.intensityPermille, haptics::CueClass::Normal);
    if (level == 0) return false;
    if (cfg_.hapticEffects && io_.tap(t, level)) return true;
    tapPulse_ = p;   // no ROM effects: short pulses through motor(), see tapDrive()
    tapLevel_ = level;
    tapStartMs_ = nowMs;
    tapOn_ = true;
    return true;
  }

  uint16_t tapDrive(uint32_t nowMs) {
    if (!tapOn_) return 0;
    const uint32_t el = uint32_t(nowMs - tapStartMs_);
    const uint32_t period = uint32_t(tapPulse_.onMs) + tapPulse_.gapMs;
    const uint32_t total = tapPulse_.count ? uint32_t(tapPulse_.count) * period - tapPulse_.gapMs : 0u;
    if (el >= total) {
      tapOn_ = false;
      return 0;
    }
    return el % period < tapPulse_.onMs ? tapLevel_ : uint16_t(0);
  }

  static constexpr MotorSpot spotOf(haptics::TactonId id) {
    using haptics::TactonId;
    if (id == TactonId::Left || id == TactonId::PreTurnLeft) return MotorSpot::Left;
    return id == TactonId::Right || id == TactonId::PreTurnRight ? MotorSpot::Right : MotorSpot::Main;
  }

  uint16_t mux(uint32_t nowMs) {
    const bool tacBusy = player_.busy();
    const bool safety = tacBusy && haptics::isSafetyAlarmTacton(player_.active());
    const bool obs = obstacleDrive_ > 0 && int32_t(nowMs - obstacleUntil_) < 0;
    uint16_t d = 0;
    motorSpot_ = MotorSpot::Main;
    if (!tacBusy) tapSide_ = MotorSpot::Main;
    const uint16_t tapD = tapDrive(nowMs);
    if (safety) d = tactonLatch_.drive;
    else if (calib_ != CalibPhase::Off) d = calib_ == CalibPhase::Pulse ? calibLevel_ : uint16_t(0);   // raw: the test
    else if (obs && obstacleUrgent_) d = obstacleDrive_;
    else if (tacBusy) {
      d = tactonLatch_.drive;
      motorSpot_ = player_.active() == haptics::TactonId::Straight ? tapSide_ : spotOf(player_.active());
    } else if (clock_.active()) d = clockLatch_.drive;
    else if (tapD > 0) d = tapD;
    else if (obs) d = obstacleDrive_;
    if (!obs) obstacleDrive_ = 0;
    // Image rule (LoadArbiter): the motor shakes the picture; only safety cues may run.
    if (camera_ && !safety) d = 0;
    if (d > 0) {
      if (!hapticLoad_ && load_.request(system::Load::Haptic) != system::Decision::Defer) hapticLoad_ = true;
      if (!hapticLoad_ && !safety) d = 0;
    } else if (hapticLoad_) {
      load_.release(system::Load::Haptic);
      hapticLoad_ = false;
    }
    return d;
  }

  bool hapticClock(uint32_t nowMs) {
    if (!s_.clockValid) {
      io_.prompt(Prompt::ClockUnknown);
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      return false;
    }
    if (player_.busy() && haptics::isSafetyAlarmTacton(player_.active())) return false;
    player_.stop(nowMs);
    const haptics::ClockPattern p = haptics::encodeTime(s_.hour24, s_.minute, profile_.clockTiming);
    return haptics::playAdaptiveClock(clock_, clockOut_, p, nowMs);
  }

  // ---------------- buttons ----------------
  void onAction(system::UserAction a, uint32_t nowMs) {
    using system::UserAction;
    if (practice_ && practiceAction(a, nowMs)) return;
    if (calib_ != CalibPhase::Off && calibAction(a, nowMs)) return;
    if (menuOpen_ && menuAction(a, nowMs)) return;
    if (cutByRing_ && uint32_t(nowMs - ringLockMs_) >= kRingLockMs) cutByRing_ = false;
    // That tap was still meant for the practice: it must not close an alarm the wearer has not heard yet.
    if (cutByRing_ && alarmRinging() && a != UserAction::None && a != UserAction::SosTrigger) return;
    if (alarmRinging() && alarmAction(a, nowMs)) return;
    if (read_ == ReadState::Updating && a != UserAction::None && a != UserAction::PreWarmCamera && a != UserAction::SosTrigger) {
      stopUpdate(nowMs);   // any key: the wearer comes first
      return;
    }
    if (read_ == ReadState::Pulse && a != UserAction::None && a != UserAction::StopAll && a != UserAction::SosTrigger) return;
    if (read_ == ReadState::Locating && a != UserAction::None && a != UserAction::StopAll) endLocate();   // any key: the wearer comes first
    // Who is lost and holds READ to ask for help must not wait for the map: the way is asked for again afterwards.
    if (read_ == ReadState::Routing && a != UserAction::None && a != UserAction::PreWarmCamera && a != UserAction::StopAll) postponeRoute(nowMs);
    switch (a) {
      case UserAction::StopAll: stopAll(nowMs); break;
      case UserAction::PreWarmCamera: playTacton(haptics::TactonId::KeyClick, nowMs); break;
      case UserAction::ReadOrCapture:
        // The live loop ends on a READ tap and the read runs as always (section 6).
        if (isLiveState(read_)) liveOff(nowMs, false);
        keyRead_ = true;   // the trace's press is the key edge, not this (later) action
        readOrScan(nowMs);
        keyRead_ = false;
        break;
      case UserAction::RepeatLastRead:
        if (isLiveState(read_)) liveOff(nowMs, true);   // the loop ends; its last sentence (or answer) again
        repeat(nowMs);
        break;
      case UserAction::SpeakStatus:
        // Without a mic the long READ opens the agent menu (its first entry is the status).
        if (!cfg_.micPresent) openMenu(nowMs);
        else status(nowMs);
        break;
      case UserAction::CycleVolume:
        io_.setVolume(system::cycleVolumeCapped(prefs_, profile_.maxVolume));
        playTacton(haptics::TactonId::KeyClick, nowMs);
        io_.earcon(system::earconFor(system::WaitCue::Ack, profile_.earconMinHz, profile_.earconMaxHz));
        io_.savePrefs(prefs());
        break;
      case UserAction::SosTrigger:
        if (read_ == ReadState::Listening) {   // READ was held first: the recording is not a question
          io_.stopListening(false);
          read_ = ReadState::Idle;
        }
        playTacton(haptics::TactonId::SosCountdown, nowMs);   // the pattern "sent" waits for the delivery
        sosEvent(protocol::BleEvent::SosTriggered, nowMs);
        dispatchSos(agent::SosKind::Manual, nowMs);
        break;
      case UserAction::HapticClock: hapticClock(nowMs); break;
      case UserAction::AskVoice: startListening(nowMs); break;
      default: break;
    }
  }

  // Right after a glass alert "read" means "find the pieces".
  void readOrScan(uint32_t nowMs) {
    if (glassOfferOpen(nowMs) && read_ == ReadState::Idle) startGlassScan(nowMs);
    else startRead(nowMs);
  }

  // ---------------- one-armed control (sensors/ArmGesture.h) ----------------
  // The double turn of the forearm: whatever runs stops; idle with the arm down, the watch listens; idle with the arm
  // up and then held still, it reads. In the live loop (street warnings) it asks a question and never ends the loop.
  // It cannot start, stop or answer an alarm: a tumbling arm must not cancel a fall. Nor does it act off the wrist,
  // while a key is held, or where the turning arm is the input itself (floor scan, haptic pointer).
  // Neither the arm nor the voice may come between the wearer and these.
  bool handsFreeBlocked() const {
    return practice_ || menuOpen_ || calib_ != CalibPhase::Off || keys_.read || keys_.stop || fall_.state() != health::FallState::Idle ||
           sos_ != SosState::Idle || sosQueued() || pointerOn_ || pointerPending_ || read_ == ReadState::GlassAim ||
           read_ == ReadState::GlassCapture;
  }

  void armStep(sensors::ArmEvent e, uint32_t nowMs) {
    if (e == sensors::ArmEvent::None) return;
    const bool show = armShow_;
    armShow_ = false;
    if (!worn_ || handsFreeBlocked()) return;
    if (alarmRinging()) snoozeAlarm(agent::kSnoozeMinutes, nowMs, false);   // silent, then it listens: "kapat", "on dakika ertele"
    if (e == sensors::ArmEvent::Shown) {
      if (show && read_ == ReadState::Idle && !s_.audioBusy) readOrScan(nowMs);
      return;
    }
    if (armListen_) dropArmListening(nowMs);
    else if (liveOn_) listenByArm(nowMs);
    else if (read_ != ReadState::Idle || s_.audioBusy) stopAll(nowMs, false);
    else if (!arm_.raised()) listenByArm(nowMs);
    else {
      armShow_ = true;
      playTacton(haptics::TactonId::KeyClick, nowMs);   // "seen: hold it still"
    }
  }

  void listenByArm(uint32_t nowMs) { listenByArm(nowMs, nowMs); }
  void listenByArm(uint32_t nowMs, uint32_t heardFromMs) {
    if (!cfg_.micPresent) {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      return;
    }
    startListening(nowMs);
    armListen_ = read_ == ReadState::Listening;
    speechEnd_.begin(heardFromMs);
  }

  // Nobody spoke, or the gesture came again: the recording is deleted, and a paused live loop goes on.
  void dropArmListening(uint32_t nowMs) {
    armListen_ = false;
    io_.stopListening(false);
    read_ = ReadState::Idle;
    playTacton(haptics::TactonId::Stopped, nowMs);
    if (liveOn_ && livePaused_) startLive(liveMode_, nowMs);
  }

  static constexpr bool isRouteCue(protocol::BleCommand c) {
    using protocol::BleCommand;
    return c == BleCommand::Left || c == BleCommand::Right || c == BleCommand::Straight || c == BleCommand::Arrived;
  }

  // STOP (5) of the phone is not the wearer's word: the app sends it when its route ends, is on hold or the screen goes
  // dark, also while someone lies on the ground. It takes back the phone's own direction cue and nothing else. The wearer
  // cancels with the STOP key or with STOP_ALL (7), "stop everything" in the app. (docs/architecture/PROTOKOL.md)
  void stopRouteCue(uint32_t nowMs) {
    if (routeCue_ != haptics::TactonId::None && player_.busy() && player_.active() == routeCue_) player_.stop(nowMs);
    routeCue_ = haptics::TactonId::None;
  }

  // STOP_ALL (7) is "stop everything" in the app, and also its word that it called off its message for this alarm: there, or
  // because of the STOP key here. After the key everything has stopped already, and what began since then goes on.
  void phoneStop(uint32_t nowMs) {
    const bool answer = keyStop_ && uint32_t(nowMs - keyStopMs_) <= kKeyAnswerMs;
    const bool calledOff = sosStarted_ && sosOnLink_ && !phoneAnswered_ && !sosTaken_ && uint32_t(nowMs - phoneSosAtMs_) <= kPhoneCancelMs;
    const bool told = answer ? keyStopTold_ : stopAll(nowMs);
    keyStop_ = false;
    if (!calledOff) return;
    calledOff_ = !answer;
    phoneAnswered_ = true;
    phoneSos_ = PhoneSos::Failed;
    phoneTold_ = false;
    if (sos_ == SosState::Sending || sos_ == SosState::WaitRetry) return;   // the server's path says how it ends
    if (sos_ == SosState::Phone) sos_ = SosState::Idle;
    failTold_ = true;
    if (told || sos_ == SosState::Countdown || sosQueued() || fall_.state() == health::FallState::PreAlarm) return;   // not over a new one
    if (!prefs_.quietMode) io_.prompt(Prompt::SosCancelled);
    else if (answer) playTacton(haptics::TactonId::Stopped, nowMs);   // stopAll() has just played it otherwise
  }

  // True: "Acil yardım iptal edildi." was said. `dropLate`: also an SOS in its slow phase; not by the arm's gesture.
  bool stopAll(uint32_t nowMs, bool dropLate = true) {
    bool told = false;
    io_.stopAudio();   // silence first, so the prompts below are not cut by it
    const bool live = liveOn_;   // running, or paused for a question
    cancelCalibration(true, nowMs);
    closeTrace(ReadResult::Cancelled, nowMs);
    if (fall_.cancel() == health::FallEvent::Cancelled) {
      event(protocol::BleEvent::FallCancelled, 0);
      io_.prompt(Prompt::FallCancelled);
    }
    // The cancel window. A sent alarm is not undone, also not by dropping a second wish ("sos" accepted, its answer still spoken).
    const bool late = lateOn_ && dropLate;
    if (late) {
      endLate();
      if (sosLocate_) {   // no position after it either
        sosLocate_ = false;
        releaseLocate();
      }
    }
    if (late || sos_ == SosState::Countdown || (sos_ == SosState::Idle && sosQueued())) {
      sos_ = SosState::Idle;
      told = true;
      io_.prompt(Prompt::SosCancelled);
    }
    pendCount_ = pendHead_ = 0;
    menuOpen_ = practice_ = false;
    if (dropLate) endNav(nowMs);   // the key stops the way too; two turns of the arm only what is running
    else if (read_ == ReadState::Routing) dropRequest(nowMs);
    navTell_ = false;
    glassOffer_ = false;
    glassGuidePending_ = pointerPending_ = pointerOn_ = false;
    pointer_.stop();
    tapOn_ = false;
    if (read_ == ReadState::Listening) {
      io_.stopListening(false);
      read_ = ReadState::Idle;
    } else if (isGlassState(read_)) {
      if (read_ != ReadState::GlassPlaying) io_.discardScan();
      wait_.cancel(nowMs);
      endCamera();
      load_.modemBurst(false);
      read_ = ReadState::Idle;
      io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
    } else if (read_ == ReadState::AgentWait || read_ == ReadState::Seek) {
      wait_.cancel(nowMs);
      io_.cancelRead();
      load_.modemBurst(false);
      seekPending_ = false;
      remindFetch_ = false;
      read_ = ReadState::Idle;
    } else if (read_ == ReadState::AgentPlaying) {
      read_ = ReadState::Idle;
    } else if (read_ == ReadState::Pulse) {
      endPulse();
    } else if (read_ == ReadState::Locating) {
      endLocate();
    } else if (isLiveState(read_)) {
      liveHalt(nowMs);
    } else if (read_ != ReadState::Idle) {
      const bool reading = read_ != ReadState::Playing && read_ != ReadState::LightCheck;
      wait_.cancel(nowMs);
      if (read_ != ReadState::Playing) io_.cancelRead();
      endCamera();
      load_.modemBurst(false);
      if (reading) event(protocol::BleEvent::CameraResult, uint8_t(ReadResult::Cancelled));
      read_ = ReadState::Idle;
      target_ = UploadTarget::Read;
    }
    load_.release(system::Load::Speech);
    io_.drumStop();
    clock_.stop();
    obstacleDrive_ = 0;
    player_.stop(nowMs);
    playTacton(haptics::TactonId::Stopped, nowMs);
    event(protocol::BleEvent::Stopped, 0);
    if (live) {   // the stopped tacton above, and the loop's own sentence
      liveOn_ = livePaused_ = false;
      liveDir_ = 0;
      io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
      if (!prefs_.quietMode) io_.prompt(Prompt::LiveClosed);
    }
    // The phone hears the event above, calls off a message it still counts down for, and answers with STOP_ALL.
    keyStop_ = (sosOnLink_ && !phoneAnswered_ && uint32_t(nowMs - phoneSosAtMs_) <= kPhoneCancelMs) ||
               (prevDue_ && uint32_t(nowMs - prevMs_) <= kPhoneCancelMs);
    keyStopMs_ = nowMs;
    keyStopTold_ = told;
    return told;
  }

  void repeat(uint32_t nowMs) {
    if (read_ != ReadState::Idle) return;
    if (lastReadViaPhone_ && s_.phoneConnected) {
      event(protocol::BleEvent::Repeat, 0);
      return;
    }
    if (!haveAnswer_) {
      io_.prompt(Prompt::NothingToRepeat);
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      return;
    }
    playTacton(haptics::TactonId::ReadAccepted, nowMs);
    read_ = ReadState::Playing;
    load_.request(system::Load::Speech);
    io_.playAnswer(true);
  }

  Prompt cellPrompt(uint16_t mv) const {
    return low_ || survival_ || mv < 3600 ? Prompt::BatteryLow
           : mv < 3750 ? Prompt::BatteryHalf
           : mv < 3950 ? Prompt::BatteryGood
                       : Prompt::BatteryFull;
  }
  void status(uint32_t nowMs) {
    const uint16_t mv = gauge_.ready() ? gauge_.medianMv() : s_.cellMv;   // the resting voltage, not a sag
    io_.prompt(usb_ ? Prompt::BatteryUsb : cellPrompt(mv));
    if (s_.wifiReady || !s_.wifiJoining) {   // on its way: not known yet, so nothing is said about it
      io_.prompt(s_.wifiReady ? Prompt::LinkWifi : s_.phoneConnected ? Prompt::LinkPhone : Prompt::LinkNone);
      if (!s_.wifiReady) sayWifiProblem();
    }
    if (cfg_.obstacleWanted)
      io_.prompt(!cfg_.tofPresent ? Prompt::ObstacleNoSensor : tofFault_ ? Prompt::ObstacleFault : Prompt::ObstacleOn);
    if (s_.clockValid) hapticClock(nowMs);   // the time, silently, while the status is spoken
    else if (alarms_.count()) io_.prompt(Prompt::ClockUnknown);   // they do not ring until it is known
  }

  // ---------------- read flow ----------------
  void startRead(uint32_t nowMs) {
    if (read_ != ReadState::Idle) return;
    // The phone path (no Wi-Fi, phone connected) uses the phone's camera: neither rule applies to it.
    if ((online() || !s_.phoneConnected) && refuseHeavy(true, nowMs, true)) {
      target_ = UploadTarget::Read;
      event(protocol::BleEvent::CameraResult, uint8_t(survival_ ? ReadResult::Battery : ReadResult::Thermal));
      return;
    }
    if (!online()) {
      target_ = UploadTarget::Read;
      if (s_.phoneConnected) {
        lastReadViaPhone_ = true;
        event(protocol::BleEvent::Read, 0);
        io_.prompt(Prompt::ReadPhone);
        playTacton(haptics::TactonId::ReadAccepted, nowMs);
      } else {
        io_.prompt(Prompt::ReadNoLink);
        sayWifiProblem();
        playTacton(haptics::TactonId::ReadFailed, nowMs);
        event(protocol::BleEvent::CameraResult, uint8_t(ReadResult::Config));
      }
      return;
    }
    trace_ = ReadTrace{};
    trace_.fromKey = keyRead_ && uint32_t(nowMs - readDownMs_) < kTracePressMaxMs;
    trace_.pressMs = trace_.fromKey ? readDownMs_ : nowMs;
    trace_.startMs = nowMs;
    trace_.target = target_;
    traceOpen_ = true;
    handleWaitCue(wait_.start(nowMs, system::WaitStage::Capturing), nowMs);
    read_ = ReadState::Preview;
    previewAskedMs_ = nowMs;
    const float target = prefs_.mapDrumTiltDeg(cfg_.readAngleDeg);
    io_.drumTo(target);
    io_.requestPreview();
  }

  void readStep(uint32_t nowMs) {
    if (read_ == ReadState::Seek) {
      if (int32_t(nowMs - seekUntilMs_) >= 0 || mustEnd()) {
        if (seekPending_) io_.cancelRead();
        seekPending_ = false;
        read_ = ReadState::Idle;
        playTacton(haptics::TactonId::ReadAccepted, nowMs);
        io_.prompt(Prompt::SeekEnd);
      } else if (seekPending_ && uint32_t(nowMs - previewAskedMs_) >= cfg_.previewTimeoutMs) {
        seekPending_ = false;   // a lost frame: ask again
        seekNextMs_ = nowMs;
      } else if (!seekPending_ && int32_t(nowMs - seekNextMs_) >= 0) {
        seekPending_ = true;
        previewAskedMs_ = nowMs;
        io_.requestPreview();
      }
      return;
    }
    if ((read_ == ReadState::Preview || read_ == ReadState::LightCheck) &&
        uint32_t(nowMs - previewAskedMs_) >= cfg_.previewTimeoutMs) {
      if (read_ == ReadState::LightCheck) {
        read_ = ReadState::Idle;
        io_.cancelRead();
        tellFailed(Prompt::ReadFailed, nowMs);
      } else {
        io_.cancelRead();
        failRead(ReadResult::Camera, Prompt::ReadFailed, nowMs);
      }
      return;
    }
    if (read_ == ReadState::CapturePending && !s_.drumMoving) {
      if (load_.request(system::Load::Camera) != system::Decision::Defer) {
        camera_ = true;
        read_ = ReadState::Capturing;
        captureAskedMs_ = nowMs;
        io_.requestCapture(plan_, target_);
      }
    }
    if (read_ == ReadState::Capturing && uint32_t(nowMs - captureAskedMs_) >= cfg_.captureTimeoutMs) {
      io_.cancelRead();
      endCamera();
      failRead(ReadResult::Camera, Prompt::ReadFailed, nowMs);
      return;
    }
    if (wait_.active()) handleWaitCue(wait_.poll(nowMs), nowMs);
  }

  void handleWaitCue(system::WaitCue cue, uint32_t nowMs) {
    using system::WaitCue;
    if (cue == WaitCue::None) return;
    const bool agentWait = read_ == ReadState::AgentWait || read_ == ReadState::GlassUpload || read_ == ReadState::Routing;
    if (cue == WaitCue::Timeout) {
      if (read_ == ReadState::Routing) {   // only the first request has these cues
        endNav(nowMs);
        navFailed(Prompt::AgentFailed, nowMs);
        return;
      }
      if (read_ == ReadState::GlassUpload) {
        failGlass(Prompt::GlassScanFailed, nowMs);
        return;
      }
      io_.cancelRead();
      load_.modemBurst(false);
      if (agentWait) {
        wait_.cancel(nowMs);
        read_ = ReadState::Idle;
        playTacton(haptics::TactonId::ReadFailed, nowMs);
        io_.prompt(Prompt::AgentFailed);
        return;
      }
      endCamera();
      failRead(ReadResult::Timeout, Prompt::ReadTimeout, nowMs);
      return;
    }
    playTacton(system::tactonFor(cue), nowMs);
    if (prefs_.quietMode) return;
    const system::EarconSpec e = system::earconFor(cue, profile_.earconMinHz, profile_.earconMaxHz);
    if (e.durationMs > 0) io_.earcon(e);
    switch (cue) {
      case WaitCue::Filler: io_.prompt(agentWait ? Prompt::AgentFiller : Prompt::WaitFiller); break;
      case WaitCue::StillWorking: io_.prompt(agentWait ? Prompt::AgentStillWorking : Prompt::WaitStillWorking); break;
      case WaitCue::SlowHint: io_.prompt(Prompt::WaitSlow); break;
      case WaitCue::StageNotice: io_.prompt(Prompt::WaitHoldSteady); break;
      default: break;
    }
  }

  void failRead(ReadResult r, Prompt p, uint32_t nowMs) {
    closeTrace(r, nowMs);
    wait_.cancel(nowMs);
    read_ = ReadState::Idle;
    target_ = UploadTarget::Read;
    // What stood in the way, where pressing again alone does not help: no server, a refused token, a server with a fault.
    tellFailed(p, nowMs, p != Prompt::ReadFailed ? Prompt::None : r == ReadResult::Network ? Prompt::LinkUnreachable
                         : r == ReadResult::Denied ? Prompt::LinkToken : r == ReadResult::Http ? Prompt::LinkServerError : Prompt::None);
    event(protocol::BleEvent::CameraResult, uint8_t(r == ReadResult::Denied ? ReadResult::Http : r));
    io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
  }

  void tellFailed(Prompt p, uint32_t nowMs, Prompt why = Prompt::None) {
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    if (prefs_.quietMode) return;
    io_.earcon(system::earconFor(system::WaitCue::Timeout, profile_.earconMinHz, profile_.earconMaxHz));
    if (why != Prompt::None) io_.prompt(why);
    io_.prompt(p);
  }

  // onPlaybackDone() can get lost: the sound queue was full, or the sound part did not start at power-on. Without it the
  // state, and READ with it, would wait for ever.
  void speechStep(uint32_t nowMs) {
    if (!isSpeaking(read_) || s_.audioBusy || !speechLost_) {
      speechLost_ = isSpeaking(read_) && !s_.audioBusy;
      speechLostMs_ = nowMs;
    } else if (uint32_t(nowMs - speechLostMs_) >= kSpeechLostMs) {
      onPlaybackDone(nowMs);
    }
  }

  // A deadline that has passed is dropped: to a comparison with millis() it lies ahead again 24.9 days later.
  void dropPassed(uint32_t nowMs) {
    if (setupOpen_ && int32_t(setupUntilMs_ - nowMs) <= 0) setupOpen_ = false;
    if (glassOffer_ && !glassOfferOpen(nowMs)) glassOffer_ = false;
    if (int32_t(nowMs - soundCalmUntilMs_) >= 0) soundCalmUntilMs_ = nowMs;
  }

  void endCamera() {
    if (!camera_) return;
    camera_ = false;
    load_.release(system::Load::Camera);
  }

  // ---------------- fall ----------------
  void fallStep(uint32_t nowMs) {
    const health::FallEvent e = fall_.update(nowMs, magMg_, worn_);   // a band on a table has not fallen
    switch (e) {
      case health::FallEvent::Suspected: {
        cancelCalibration(false, nowMs);
        const uint32_t left = fall_.secondsLeft(nowMs);
        playTacton(haptics::TactonId::FallWarning, nowMs);
        event(protocol::BleEvent::FallSuspected, uint8_t(left > 255u ? 255u : left));
        io_.prompt(Prompt::FallQuestion);
        break;
      }
      case health::FallEvent::CountdownTick: playTacton(haptics::TactonId::SosCountdown, nowMs); break;
      case health::FallEvent::Confirmed:
        playTacton(haptics::TactonId::SosCountdown, nowMs);
        sosEvent(protocol::BleEvent::FallConfirmed, nowMs);
        io_.prompt(Prompt::HelpCalling);
        dispatchSos(agent::SosKind::Fall, nowMs);
        break;
      default: break;
    }
  }

  // ---------------- stored preferences ----------------
  // The profile sets volume and speech rate; stored values (keys, agent, setup) win over them.
  void restoreStoredPrefs() {
    prefs_.quietMode = cfg_.quiet;
    prefs_.wrist = cfg_.wrist;
    if (cfg_.volume >= 0) prefs_.volume = clampVolume(system::VolumeLevel(cfg_.volume));
    if (cfg_.rateWpm >= 100 && cfg_.rateWpm <= 300) prefs_.speechRateWpm = cfg_.rateWpm;
  }

  system::VolumeLevel clampVolume(system::VolumeLevel v) const {
    return uint8_t(v) > uint8_t(profile_.maxVolume) ? profile_.maxVolume : v;
  }

  // One "setting" action from the agent; true when something changed.
  bool applySetting(const agent::Action& a, uint32_t nowMs) {
    using agent::ActionKind;
    switch (a.kind) {
      case ActionKind::Quiet:
        prefs_.quietMode = a.value != 0;
        cfg_.quiet = prefs_.quietMode;
        return true;
      case ActionKind::Volume: {
        uint8_t v = uint8_t(prefs_.volume);
        if (a.value == agent::kVolumeUp) v = uint8_t(v < 2 ? v + 1 : 2);
        else if (a.value == agent::kVolumeDown) v = uint8_t(v > 0 ? v - 1 : 0);
        else v = uint8_t(a.value);
        prefs_.volume = clampVolume(system::VolumeLevel(v));
        cfg_.volume = int8_t(prefs_.volume);
        io_.setVolume(prefs_.volume);
        return true;
      }
      case ActionKind::Profile:
        applyProfile(system::UserProfileKind(a.value));
        cfg_.volume = -1;   // a new profile brings its own volume and speech rate
        cfg_.rateWpm = 0;
        io_.setVolume(prefs_.volume);
        return true;
      case ActionKind::Rate:
        prefs_.speechRateWpm = uint16_t(a.value);
        cfg_.rateWpm = prefs_.speechRateWpm;
        return true;
      case ActionKind::Obstacle:
        cfg_.obstacleWanted = a.value != 0;
        if (cfg_.obstacleWanted && !cfg_.tofPresent && !prefs_.quietMode) io_.prompt(Prompt::ObstacleNoSensor);
        return true;
      case ActionKind::Fall:
        cfg_.fallMode = a.value == agent::kFallAuto ? FallMode::Profile : a.value ? FallMode::On : FallMode::Off;
        fall_.setEnabled(cfg_.fallMode == FallMode::On || (cfg_.fallMode == FallMode::Profile && profile_.fallDetection));
        // It does not end a countdown that runs (the word may be misheard; STOP does): say again how to stop it.
        if (!fall_.enabled() && fall_.state() == health::FallState::PreAlarm) io_.prompt(Prompt::FallQuestion);
        return true;
      case ActionKind::Cloud:
        cfg_.cloudConsent = a.value != 0;
        return true;
      case ActionKind::Alerts:
        cfg_.soundWatch = a.value != 0;
        if (cfg_.micPresent) io_.setSoundWatch(cfg_.soundWatch && !survival_);
        return true;
      case ActionKind::Sounds:
        cfg_.soundMask = uint16_t(a.value) & agent::kSoundMaskAll;
        if (cfg_.micPresent) io_.setSoundMask(cfg_.soundMask);
        return true;
      case ActionKind::Speed:
        cfg_.fastAnswers = a.value == agent::kSpeedFast;
        return true;
      default:
        (void)nowMs;
        return false;
    }
  }

  // ---------------- agent: push-to-talk ----------------
  void startListening(uint32_t nowMs) {
    if (!cfg_.micPresent) return;
    if (isLiveState(read_)) {   // the live loop pauses for the question; a reply with "live=" resumes it (liveStep)
      liveHalt(nowMs);
      livePaused_ = true;
    }
    if (read_ == ReadState::Playing || read_ == ReadState::AgentPlaying ||
        read_ == ReadState::GlassPlaying) {   // barge-in: ask over an answer
      io_.stopAudio();
      load_.release(system::Load::Speech);
      if (read_ == ReadState::Playing) io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
      closeTrace(ReadResult::Cancelled, nowMs);
      read_ = ReadState::Idle;
      dropPending(nowMs);
      glassGuidePending_ = false;
    }
    if (read_ != ReadState::Idle) return;
    if (refuseHeavy(false, nowMs)) return;
    if (!online()) {
      // Without the server the agent cannot answer: say why, then what the device knows itself.
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(Prompt::AgentNoLink);
      status(nowMs);
      return;
    }
    io_.stopAudio();
    // The "listening" tone is queued before the mic opens; the sketch keeps the speaker's sound out of
    // the recording (PocMic drops leading samples while the speaker is busy).
    if (!prefs_.quietMode && !wakeStart_)
      io_.earcon(system::earconFor(system::WaitCue::Ack, profile_.earconMinHz, profile_.earconMaxHz));
    if (!io_.startListening()) {
      io_.stopAudio();
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(Prompt::MicFailed);
      return;
    }
    dropPending(nowMs);
    read_ = ReadState::Listening;
    listenStartMs_ = nowMs;
    playTacton(haptics::TactonId::ReadAccepted, nowMs);   // felt even in quiet mode
  }

  void agentStep(uint32_t nowMs) {
    if (read_ != ReadState::Listening) {
      armListen_ = false;
      return;
    }
    const uint32_t held = uint32_t(nowMs - listenStartMs_);
    if (keys_.stop) {   // STOP, or the READ+STOP chord starting: drop the recording unsent
      io_.stopListening(false);
      read_ = ReadState::Idle;
      return;
    }
    if (keys_.read) armListen_ = false;   // READ takes over: letting go of it sends
    if (armListen_) {
      if (s_.micFresh) speechEnd_.level(nowMs, s_.micLevel);
      const sensors::SpeechEnd::State state = speechEnd_.state(nowMs);
      if (state == sensors::SpeechEnd::State::Nothing) dropArmListening(nowMs);
      if (state != sensors::SpeechEnd::State::Done) return;
      armListen_ = false;
    }
    if (keys_.read && held < cfg_.listenMaxMs) return;
    if (held < cfg_.listenMinMs) {
      io_.stopListening(false);
      read_ = ReadState::Idle;
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(Prompt::AgentTooShort);
      return;
    }
    io_.stopListening(true);
    read_ = ReadState::AgentWait;
    load_.modemBurst(true);
    handleWaitCue(wait_.start(nowMs, system::WaitStage::Analyzing), nowMs);
  }

  bool sosQueued() const {   // an accepted "sos" still waiting in the reply's flow actions
    for (uint8_t i = pendHead_; i < pendCount_; ++i)
      if (pending_[i].kind == agent::ActionKind::Sos) return true;
    return false;
  }

  void startSosCountdown(uint32_t nowMs) {
    sos_ = SosState::Countdown;
    sosKind_ = agent::SosKind::Voice;
    sosResumes_ = 0;
    endLate();   // the new call takes the old one's place: cancelled, nothing goes on behind it
    sosUntilMs_ = nowMs + cfg_.sosCountdownMs;
    sosTickMs_ = nowMs;
    io_.prompt(Prompt::SosCountdown);
  }

  // The reply's flow actions give way to something the user started. An accepted "sos" does not: someone in panic
  // holds READ over "Acil yardım isteniyor", so its countdown starts here. Only stopAll() (STOP, a "stop" reply) and
  // an alarm already on its way (abortForSos) drop it.
  void dropPending(uint32_t nowMs) {
    const bool sos = sosQueued();
    pendCount_ = pendHead_ = 0;
    if (sos && sos_ == SosState::Idle) startSosCountdown(nowMs);
  }

  // Flow actions of the last reply, one at a time, whenever nothing else runs.
  void pendingStep(uint32_t nowMs) {
    // Something else took over before the "sos" got its turn (a page read): it does not wait for that to end.
    if (sosQueued() && read_ != ReadState::Idle && read_ != ReadState::AgentPlaying) dropPending(nowMs);
    if (pendHead_ >= pendCount_ || read_ != ReadState::Idle || s_.audioBusy || sos_ == SosState::Countdown ||
        fall_.state() == health::FallState::PreAlarm || calib_ != CalibPhase::Off || practice_)
      return;
    if (pending_[pendHead_].kind == agent::ActionKind::NavStart && (player_.busy() || clock_.active())) return;   // Bluetooth holds the loop up
    const agent::Action a = pending_[pendHead_++];
    if (pendHead_ >= pendCount_) pendHead_ = pendCount_ = 0;
    using agent::ActionKind;
    switch (a.kind) {
      case ActionKind::Read:
        target_ = UploadTarget::Read;
        startRead(nowMs);
        break;
      case ActionKind::Look:
        target_ = UploadTarget::Look;
        startRead(nowMs);
        break;
      case ActionKind::Light:
        if (refuseHeavy(true, nowMs, true)) break;
        read_ = ReadState::LightCheck;
        previewAskedMs_ = nowMs;
        io_.requestPreview();
        break;
      case ActionKind::Seek: startSeek(nowMs); break;
      case ActionKind::Repeat: repeat(nowMs); break;
      case ActionKind::Clock: hapticClock(nowMs); break;
      case ActionKind::Status: status(nowMs); break;
      case ActionKind::Sos:
        if (sos_ == SosState::Sending || sos_ == SosState::WaitRetry || sos_ == SosState::Phone) {
          io_.prompt(Prompt::SosInProgress);   // never replace an alarm that is still being delivered
          break;
        }
        startSosCountdown(nowMs);
        break;
      case ActionKind::Setup: openSetupWindow(nowMs); break;
      case ActionKind::Glass: startGlassScan(nowMs); break;
      case ActionKind::Dir: playDirection(uint8_t(a.value), nowMs); break;
      case ActionKind::Live: startLive(a.value, nowMs); break;
      case ActionKind::Forget: forgetAnswer(); break;
      case ActionKind::Update: startUpdate(nowMs); break;
      case ActionKind::Pulse: startPulse(nowMs); break;
      case ActionKind::Locate: startLocate(nowMs); break;
      case ActionKind::NavStart: startNav(nowMs); break;
      default: break;
    }
  }

  // ---------------- pulse ----------------
  // The number is said by the watch itself (clips). No comment on it, and it never starts or stops an SOS.
  void startPulse(uint32_t nowMs) {
    if (read_ != ReadState::Idle || refuseHeavy(false, nowMs)) return;
    if (dock_.isDocked() || !worn_) { io_.prompt(Prompt::PulseNotWorn); return; }
    if (!cfg_.pulsePresent || !io_.startPulse()) { io_.prompt(Prompt::PulseNone); return; }
    read_ = ReadState::Pulse;
    pulseSinceMs_ = nowMs;
  }
  void endPulse() {
    io_.stopPulse();
    read_ = ReadState::Idle;
  }
  void pulseStep(uint32_t nowMs) {
    if (read_ != ReadState::Pulse) return;
    if (alarmRinging() || fall_.state() == health::FallState::PreAlarm) { endPulse(); return; }   // these speak instead
    if (s_.pulseBpm) {
      const uint16_t bpm = s_.pulseBpm;
      endPulse();
      playTacton(haptics::TactonId::ReadAccepted, nowMs);
      io_.prompt(Prompt::PulseIs);
      sayNumber(bpm);
    } else if (s_.pulseLost || uint32_t(nowMs - pulseSinceMs_) >= cfg_.pulseMaxMs) {
      endPulse();
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(Prompt::PulseFailed);
    }
  }
  // ---------------- position ----------------
  // The receiver sleeps until it is asked. The question goes out again only with a position in hand: it cannot loop.
  void startLocate(uint32_t nowMs) {
    if (read_ != ReadState::Idle || refuseHeavy(false, nowMs)) return;
    if (!cfg_.gpsPresent || !io_.startLocate()) { io_.prompt(Prompt::LocateFailed); return; }
    read_ = ReadState::Locating;
    locateSinceMs_ = nowMs;
  }
  void endLocate() {
    read_ = ReadState::Idle;
    releaseLocate();
  }
  // The receiver serves the question, an SOS and the walking route: the last one that needs it lets it sleep.
  void releaseLocate() {
    if (cfg_.gpsPresent && !sosLocate_ && nav_ == Nav::Off && read_ != ReadState::Locating) io_.stopLocate();
  }
  void locateStep(uint32_t nowMs) {
    if (sosLocate_ && sos_ == SosState::Idle) {   // the alert went out without a position: once more with it
      const bool found = s_.locValid, late = uint32_t(nowMs - sosSentAtMs_) >= cfg_.sosLocateMaxMs;
      if (late || (found && (lateOn_ ? !lateSending_ : canSendSos()))) {
        sosLocate_ = false;
        releaseLocate();
        if (found && !late && !lateOn_) {   // in the slow phase the next try takes it along
          ++sosReq_;
          io_.followSos(sosKind_);   // the result finds SosState::Idle: no words, no retry
        }
      }
    }
    if (read_ != ReadState::Locating) return;
    if (alarmRinging() || fall_.state() == health::FallState::PreAlarm) { endLocate(); return; }
    if (s_.locValid) {
      endLocate();
      askAgentText("Neredeyim?", nowMs);
    } else if (uint32_t(nowMs - locateSinceMs_) >= cfg_.locateMaxMs) {
      endLocate();
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(Prompt::LocateFailed);
    }
  }

  // ---------------- walking route (docs/architecture/YOL_TARIFI.md) ----------------
  // The server draws the way once, WalkGuide follows it here: "get ready" and the turn itself are felt on the side to turn to.
  // The network is needed for the first request and for a new way after leaving the old one. It never says when to cross.
  bool canGuide() const { return cfg_.gpsPresent || cfg_.phonePosition; }

  bool holdPosition(uint32_t nowMs) {
    if (cfg_.gpsPresent) return io_.startLocate();
    if (!cfg_.phonePosition) return false;
    if (navPhone_) return true;
    navPhone_ = io_.startPhonePosition();
    navWanted_ = false;
    navWantMs_ = nowMs;
    return navPhone_;
  }

  void startNav(uint32_t nowMs) {
    if (read_ != ReadState::Idle || refuseHeavy(false, nowMs)) return;
    if (!canGuide() || dock_.isDocked() || !holdPosition(nowMs)) {
      endNav(nowMs);
      navFailed(Prompt::LocateFailed, nowMs);
      return;
    }
    guide_.stop();   // another destination takes the old one's place
    nav_ = Nav::Locate;
    navAsk_ = navNew_ = true;
    navTell_ = navTold_ = false;
    navSinceMs_ = navTickMs_ = navStepMs_ = nowMs;
  }

  void navFailed(Prompt why, uint32_t nowMs) {
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    io_.prompt(why);
    if (why == Prompt::AgentNoLink) sayWifiProblem();
  }

  void postponeRoute(uint32_t nowMs) {
    wait_.cancel(nowMs);
    io_.cancelRead();
    load_.modemBurst(false);
    read_ = ReadState::Idle;
    navAsk_ = true;
  }

  // The running request ends. The first one: there is no way yet, so nothing is left to follow.
  void dropRequest(uint32_t nowMs) {
    wait_.cancel(nowMs);
    io_.cancelRead();
    load_.modemBurst(false);
    read_ = ReadState::Idle;
    if (navNew_) endNav(nowMs);
  }

  void endNav(uint32_t nowMs) {
    if (nav_ == Nav::Off) return;
    nav_ = Nav::Off;
    if (read_ == ReadState::Routing) dropRequest(nowMs);
    guide_.stop();
    navAsk_ = navNew_ = navHaveFix_ = false;
    navSides_ = 0;
    navFix_ = walk::Fix{};
    navEndMs_ = nowMs;
    if (navWanted_) event(protocol::BleEvent::LocationWanted, 0);
    navWanted_ = false;
    releaseLocate();
  }

  // Something more urgent speaks or vibrates, or a picture is being taken: the cue waits.
  bool navHeld() const {
    return sos_ != SosState::Idle || fall_.state() != health::FallState::Idle || alarmRinging() || calib_ != CalibPhase::Off ||
           camera_ || s_.drumMoving || clock_.active();
  }

  void navStep(uint32_t nowMs) {
    // Bluetooth goes off again once the phone has heard "no longer" and nothing else is waiting for it (an SOS may be).
    if (navPhone_ && nav_ == Nav::Off && uint32_t(nowMs - navEndMs_) >= 2000u && !player_.busy() && !clock_.active() && !restartHeld(nowMs)) {
      navPhone_ = false;
      io_.stopPhonePosition();
    }
    if (navTell_ && (uint32_t(nowMs - navEndMs_) >= 10000u || prefs_.quietMode)) navTell_ = false;
    // A pause first: the question's own click right behind "arrived" (. — .) would make another rhythm of it.
    if (navTell_ && uint32_t(nowMs - navEndMs_) >= 2000u && read_ == ReadState::Idle && !player_.busy() && !s_.audioBusy && !navHeld() && !survival_ && online()) {
      navTell_ = false;
      askAgentText(agent::kNavArrivedText, nowMs);
    }
    if (nav_ == Nav::Off) return;
    if (dock_.isDocked()) {
      endNav(nowMs);
      return;
    }
    if (navPhone_) {
      if (!s_.phoneConnected) {
        navWanted_ = false;   // back again: it is asked at once
      } else if (!navWanted_ || uint32_t(nowMs - navWantMs_) >= kNavWantMs) {
        navWanted_ = true;
        navWantMs_ = nowMs;
        event(protocol::BleEvent::LocationWanted, 1);
      }
    }
    if (s_.posFresh) {
      navFix_ = s_.pos;
      navFixMs_ = nowMs;
      navHaveFix_ = true;
      guide_.fix(navFix_, nowMs);
    }
    const bool held = navHeld();
    if (held || read_ == ReadState::Routing) navSinceMs_ += uint32_t(nowMs - navStepMs_);   // an alarm's time is not the search's
    navStepMs_ = nowMs;
    if (nav_ == Nav::Walk && !held && guide_.lostMs(nowMs) >= kNavLostMs) {   // indoors, or the phone is gone: it does not run on unseen
      endNav(nowMs);
      navFailed(Prompt::LocateFailed, nowMs);
      return;
    }
    if (nav_ == Nav::Locate && read_ != ReadState::Routing) {
      const bool link = navFixGood(nowMs);   // it knows where: then only the network is missing, or something else is running
      if (uint32_t(nowMs - navSinceMs_) >= cfg_.navLocateMaxMs && !held && !(link && online())) {
        endNav(nowMs);
        navFailed(link ? Prompt::AgentNoLink : Prompt::LocateFailed, nowMs);
        return;
      }
      if (uint32_t(nowMs - navTickMs_) >= kNavTickMs && !held) {   // still looking
        navTickMs_ = nowMs;
        playTacton(haptics::TactonId::WorkingTick, nowMs);
      }
    }
    if (navAsk_ && !navNew_ && !guide_.offRoute()) navAsk_ = false;   // found the way back alone
    if (navAsk_ && read_ == ReadState::Idle && !held && !s_.audioBusy && !menuOpen_ && online() && navFixGood(nowMs)) {
      navAsk_ = false;
      navAskedMs_ = nowMs;
      read_ = ReadState::Routing;
      load_.modemBurst(true);
      io_.requestRoute(navFix_, !navNew_);
      if (navNew_) {
        handleWaitCue(wait_.start(nowMs, system::WaitStage::Analyzing), nowMs);
        wait_.extend(kNavPatienceMs);   // the server asks two map services, one after the other
      }
    }
    if (read_ == ReadState::Routing && uint32_t(nowMs - navAskedMs_) >= kNavReplyMs) {
      const bool first = navNew_;
      dropRequest(nowMs);
      if (first) navFailed(Prompt::AgentFailed, nowMs);
    }
    if (nav_ == Nav::Walk && !held && !player_.busy()) {
      if (navSides_) showSides(nowMs);
      else giveCue(guide_.due(nowMs), nowMs);
    }
  }

  // Two motors, before the first cue: one tap on the left, one on the right, a pause. The watch cannot tell that the cable
  // of the second motor is broken; who feels only one tap knows.
  void showSides(uint32_t nowMs) {
    if (navSides_ < 3 && uint32_t(nowMs - navSideMs_) < 900u) return;   // far apart: not the quick ". ." of "left"
    if (navSides_ > 1) {
      if (!playTacton(haptics::TactonId::Straight, nowMs)) return;
      tapSide_ = navSides_ == 3 ? MotorSpot::Left : MotorSpot::Right;
    }
    navSideMs_ = nowMs;
    --navSides_;
  }

  bool navFixGood(uint32_t nowMs) const {
    if (!navHaveFix_ || uint32_t(nowMs - navFixMs_) > 5000u || !(navFix_.accM > 0.0f)) return false;
    return navFix_.accM <= 25.0f || (nav_ == Nav::Locate && uint32_t(nowMs - navSinceMs_) >= 20000u && navFix_.accM <= 60.0f);
  }

  void giveCue(walk::Cue c, uint32_t nowMs) {
    using haptics::TactonId;
    static constexpr TactonId kFelt[] = {TactonId::None,  TactonId::PreTurnLeft, TactonId::PreTurnRight, TactonId::Left,   TactonId::Right,
                                         TactonId::Straight, TactonId::OffRoute, TactonId::GpsWeak,      TactonId::Arrived};
    if (c == walk::Cue::None || !playTacton(kFelt[uint8_t(c)], nowMs)) return;   // not felt: it stays, or the guide replaces it
    guide_.taken(nowMs);
    routeCue_ = TactonId::None;   // the app's STOP cuts only its own
    // The same soft "— —" as "get ready": the words tell them apart (TactonPerception.h, isSpeechPairedNotice).
    if (c == walk::Cue::Weak && !prefs_.quietMode) io_.prompt(Prompt::LocateFailed);
    if (c == walk::Cue::OffRoute && uint32_t(nowMs - navAskedMs_) >= kNavAgainMs) navAsk_ = true;
    if (c == walk::Cue::Arrived) {
      endNav(nowMs);
      navTell_ = true;   // then the server says the name of the place
    }
  }

  // 1..199 from the clips: "yüz" "yirmi" "üç" (never "bir yüz")
  void sayNumber(uint16_t n) {
    if (n >= 200) return;
    if (n >= 100) io_.prompt(Prompt::Num100);
    n %= 100;
    if (n >= 10) io_.prompt(Prompt(uint8_t(Prompt::Num10) + n / 10 - 1));
    if (n % 10) io_.prompt(Prompt(uint8_t(Prompt::Num1) + n % 10 - 1));
  }

  // ---------------- wireless update (section 4.19, FirmwareUpdate.h) ----------------
  // Only in the station, and never when the restart could cost something: a call for help, an alarm in the next minutes,
  // a reminder (a program that does not start would lose it). The server says the same in words before it sends the action.
  void startUpdate(uint32_t nowMs) {
    if (read_ != ReadState::Idle) return;
    const bool may = dock_.isDocked() && sos_ == SosState::Idle && !lateOn_ && fall_.state() == health::FallState::Idle &&
                     !alarmPending() && !remindCount_ && online() && cfg_.provisioned && minutesToAlarm() > kUpdateMaxMs / 60000u;
    if (!may || !io_.startUpdate()) {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      return;
    }
    read_ = ReadState::Updating;
    updateSinceMs_ = nowMs;
    load_.modemBurst(true);
  }
  void stopUpdate(uint32_t nowMs) {
    io_.cancelRead();
    load_.modemBurst(false);
    read_ = ReadState::Idle;
    playTacton(haptics::TactonId::ReadFailed, nowMs);
  }
  void updateStep(uint32_t nowMs) {
    if (restartPending_ && mayRestart(nowMs)) {
      restartPending_ = false;
      beforeRestart(nowMs);
      io_.restart();
    }
    if (read_ != ReadState::Updating) return;
    if (!dock_.isDocked() || ring_ == Ring::On || fall_.state() == health::FallState::PreAlarm ||
        uint32_t(nowMs - updateSinceMs_) >= kUpdateMaxMs)
      stopUpdate(nowMs);
  }

  // ---------------- agent menu (no microphone) ----------------
  void openMenu(uint32_t nowMs) {
    if (read_ != ReadState::Idle) return;
    menuOpen_ = true;
    menuIdx_ = 0;
    menuLastMs_ = nowMs;
    playTacton(haptics::TactonId::ReadAccepted, nowMs);
    io_.stopAudio();
    io_.prompt(Prompt::MenuOpen);
    io_.prompt(kAgentMenu[0].name);
  }

  void closeMenu(bool say) {
    menuOpen_ = false;
    if (say) io_.prompt(Prompt::MenuClosed);
  }

  void speakMenuItem(uint32_t nowMs) {
    menuLastMs_ = nowMs;
    io_.stopAudio();   // a quick press skips the rest of the previous name
    playTacton(haptics::TactonId::KeyClick, nowMs);
    io_.prompt(kAgentMenu[menuIdx_].name);
  }

  // Keys while the menu is open: tap = next, double tap = previous, long = choose. True = consumed.
  bool menuAction(system::UserAction a, uint32_t nowMs) {
    using system::UserAction;
    switch (a) {
      case UserAction::ReadOrCapture:
        menuIdx_ = uint8_t((menuIdx_ + 1u) % kAgentMenuSize);
        speakMenuItem(nowMs);
        return true;
      case UserAction::RepeatLastRead:
        menuIdx_ = uint8_t((menuIdx_ + kAgentMenuSize - 1u) % kAgentMenuSize);
        speakMenuItem(nowMs);
        return true;
      case UserAction::SpeakStatus:
        chooseMenuItem(nowMs);
        return true;
      case UserAction::StopAll:
        stopAll(nowMs);
        io_.prompt(Prompt::MenuClosed);
        return true;
      default:
        return false;   // SOS chord, volume, clock keep working
    }
  }

  void chooseMenuItem(uint32_t nowMs) {
    const MenuEntry& e = kAgentMenu[menuIdx_];
    closeMenu(false);
    io_.stopAudio();
    switch (e.local) {
      case MenuLocal::Status: status(nowMs); return;
      case MenuLocal::Seek: startSeek(nowMs); return;
      case MenuLocal::Setup: openSetupWindow(nowMs); return;
      case MenuLocal::Glass: startGlassScan(nowMs); return;
      case MenuLocal::Guide: playGuide(); return;
      case MenuLocal::Calib: startCalibration(nowMs); return;
      case MenuLocal::Pulse: startPulse(nowMs); return;
      default: break;
    }
    askAgentText(e.text, nowMs);
  }

  // A key-chosen question for the agent: the same flow as a spoken one (wait cues, reply, actions).
  void askAgentText(const char* text, uint32_t nowMs) {
    if (read_ != ReadState::Idle || !text) return;
    if (refuseHeavy(false, nowMs)) return;
    if (!online()) {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      io_.prompt(Prompt::AgentNoLink);
      sayWifiProblem();
      return;
    }
    dropPending(nowMs);
    playTacton(haptics::TactonId::ReadAccepted, nowMs);
    io_.sendAgentText(text);
    read_ = ReadState::AgentWait;
    load_.modemBurst(true);
    handleWaitCue(wait_.start(nowMs, system::WaitStage::Analyzing), nowMs);
  }

  // ---------------- light seeking ----------------
  void startSeek(uint32_t nowMs) {
    if (refuseHeavy(true, nowMs) || refuseDocked(Prompt::SeekEnd, nowMs)) return;
    read_ = ReadState::Seek;
    seekUntilMs_ = nowMs + cfg_.seekMs;
    seekNextMs_ = nowMs;
    seekPending_ = false;
    io_.prompt(Prompt::SeekStart);
  }

  // Brighter = higher pitch, inside the profile's hearing-safe band (500..2000 Hz for Senior).
  system::EarconSpec seekTone(uint8_t luma) const {
    system::EarconSpec e{};
    const uint32_t lo = profile_.earconMinHz, hi = profile_.earconMaxHz > lo ? profile_.earconMaxHz : lo + 1;
    e.freqHz = uint16_t(lo + (hi - lo) * luma / 255u);
    e.durationMs = 120;
    return e;
  }

  // ---------------- live look and panel guide (TELEFONSUZ_AJAN.md section 4.10) ----------------
  // The reply's "live=look|panel", after its speech: the first frame at once. A reply to a question asked while the
  // loop was paused resumes it (same 10-minute clock); anything else starts it afresh.
  void startLive(int16_t mode, uint32_t nowMs) {
    const bool resume = liveOn_ && livePaused_;
    liveOn_ = livePaused_ = false;
    if (refuseHeavy(true, nowMs) || refuseDocked(Prompt::LiveClosed, nowMs)) return;   // hot or survival mode: said, no loop
    liveOn_ = true;
    liveMode_ = mode == agent::kLivePanel ? agent::kLivePanel : agent::kLiveLook;
    if (!resume) {
      liveStartMs_ = nowMs;
      playTacton(haptics::TactonId::ReadAccepted, nowMs);   // felt in quiet mode too: the loop runs
    }
    liveFails_ = 0;
    liveDir_ = 0;
    liveDone_ = false;
    liveDeferring_ = false;
    liveNextMs_ = liveDefaultNextMs();
    liveNextAt_ = nowMs;
    read_ = ReadState::LiveWait;
    io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.readAngleDeg));
  }

  uint16_t liveDefaultNextMs() const {
    return liveMode_ == agent::kLivePanel ? agent::kLiveNextPanelMs
           : cfg_.fastAnswers             ? agent::kLiveNextFastMs
                                          : agent::kLiveNextCarefulMs;
  }

  bool liveQueued() const {   // a "live=" still waiting in the reply's flow actions
    for (uint8_t i = pendHead_; i < pendCount_; ++i)
      if (pending_[i].kind == agent::ActionKind::Live) return true;
    return false;
  }

  void liveStep(uint32_t nowMs) {
    if (!liveOn_) return;
    if (livePaused_) {
      // Paused for a question: it resumes only through a reply's "live=" (pendingStep). Once the device is idle
      // with no such action left (no reply, a failed one, one without "live="), the loop is over.
      if (read_ == ReadState::Idle && !liveQueued()) {
        liveOn_ = livePaused_ = false;
        io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
      }
      return;
    }
    if (!isLiveState(read_)) {   // taken over by a path that does not end the loop itself (defensive)
      const bool speaks = read_ == ReadState::Playing || read_ == ReadState::AgentPlaying ||
                          read_ == ReadState::GlassPlaying || s_.audioBusy;
      const bool drum = read_ == ReadState::Preview || read_ == ReadState::WaitStill ||
                        read_ == ReadState::CapturePending || read_ == ReadState::Capturing ||
                        read_ == ReadState::Uploading || read_ == ReadState::Playing || isGlassState(read_);
      liveOff(nowMs, !drum);   // a camera read or a scan parks the drum itself when it ends
      if (!speaks) {
        playTacton(haptics::TactonId::ReadFailed, nowMs);
        if (!prefs_.quietMode) io_.prompt(Prompt::LiveClosed);
      }
      return;
    }
    switch (read_) {
      case ReadState::LiveWait: {
        // After the speech: the direction code ("dir=N"); a safety tacton (the warning in quiet mode) goes first.
        if (liveDir_ && !(player_.busy() && haptics::isSafetyAlarmTacton(player_.active()))) {
          playDirection(liveDir_, nowMs);
          liveDir_ = 0;
        }
        if (uint32_t(nowMs - liveStartMs_) >= agent::kLiveMaxMs) {
          endLive(LiveEnd::Closed, nowMs);
          return;
        }
        if (int32_t(nowMs - liveNextAt_) < 0 && !mustEnd()) return;
        // Never over the direction code, a tacton, a sentence, a moving drum, a fall question or a countdown.
        if (liveDir_ || clock_.active() || player_.busy() || s_.audioBusy || s_.drumMoving ||
            fall_.state() == health::FallState::PreAlarm || sos_ == SosState::Countdown || lateSending_)
          return;
        if (survival_ || cameraResting()) {   // said when it began (Cooling / CameraResting / SurvivalOn): the loop ends
          liveOff(nowMs, true);
          playTacton(haptics::TactonId::ReadFailed, nowMs);
          return;
        }
        if (mustEnd()) {   // put into the station
          endLive(LiveEnd::Closed, nowMs);
          return;
        }
        if (!s_.wifiReady) {   // no request possible: a failed step, retried like any other
          liveFail(nowMs);
          return;
        }
        if (load_.request(system::Load::Camera) == system::Decision::Defer) {
          // The motor (obstacle buzz) or the current budget holds the camera back: past kLiveDeferMs that is a
          // failed step, so a loop that cannot see never runs silently to the 10-minute end.
          if (!liveDeferring_) {
            liveDeferring_ = true;
            liveDeferSinceMs_ = nowMs;
          } else if (uint32_t(nowMs - liveDeferSinceMs_) >= kLiveDeferMs) {
            liveDeferring_ = false;
            liveFail(nowMs);
          }
          return;
        }
        liveDeferring_ = false;
        camera_ = true;
        read_ = ReadState::LiveCapture;
        liveAskedMs_ = nowMs;
        io_.requestLiveFrame();
        return;
      }
      case ReadState::LiveCapture:
        if (uint32_t(nowMs - liveAskedMs_) >= cfg_.captureTimeoutMs) {
          io_.cancelRead();
          endCamera();
          liveFail(nowMs);
        }
        return;
      case ReadState::LiveUpload:
        if (uint32_t(nowMs - liveAskedMs_) >= kLiveReplyMs) {   // no wait cues in the loop: just a deadline
          io_.cancelRead();
          load_.modemBurst(false);
          liveFail(nowMs);
        }
        return;
      default:
        return;
    }
  }

  // The frame's speech is over (or there was none to play): direction code, then the next frame after nextMs.
  void afterLiveSpeech(uint32_t nowMs) {
    read_ = ReadState::LiveWait;
    liveNextAt_ = nowMs + liveNextMs_;
    if (!liveDone_) return;
    // "done": the panel guide has finished (the finger is on the button), its sentence said so
    const uint8_t dir = liveDir_;
    endLive(LiveEnd::Done, nowMs);
    if (dir) playDirection(dir, nowMs);
  }

  // A failed step (no frame, no reply, an error reply, no Wi-Fi); the caller has already released its camera / upload.
  void liveFail(uint32_t nowMs) {
    read_ = ReadState::LiveWait;
    if (++liveFails_ >= agent::kLiveMaxFails) {
      endLive(LiveEnd::Failed, nowMs);
      return;
    }
    liveNextAt_ = nowMs + liveDefaultNextMs();   // quietly once more
  }

  enum class LiveEnd : uint8_t { Silent = 0, Done, Closed, Failed };
  void endLive(LiveEnd why, uint32_t nowMs) {
    liveOff(nowMs, true);
    switch (why) {
      case LiveEnd::Done:   // the speech said it; the tap is for quiet mode as much
        playTacton(haptics::TactonId::ReadAccepted, nowMs);
        break;
      case LiveEnd::Closed:   // "ended", or the 10 minutes
        playTacton(haptics::TactonId::ReadAccepted, nowMs);
        if (!prefs_.quietMode) io_.prompt(Prompt::LiveClosed);
        break;
      case LiveEnd::Failed:
        playTacton(haptics::TactonId::ReadFailed, nowMs);
        if (!prefs_.quietMode) io_.prompt(Prompt::LiveStopped);
        break;
      default:
        break;
    }
  }

  // Stops whatever the loop's phase is doing (frame, upload, speech); the device is idle afterwards.
  void liveHalt(uint32_t nowMs) {
    (void)nowMs;
    switch (read_) {
      case ReadState::LiveCapture:
        io_.cancelRead();
        endCamera();
        break;
      case ReadState::LiveUpload:
        io_.cancelRead();
        load_.modemBurst(false);
        break;
      case ReadState::LivePlaying:
        io_.stopAudio();
        load_.release(system::Load::Speech);
        break;
      default:
        break;
    }
    if (isLiveState(read_)) read_ = ReadState::Idle;
    liveDir_ = 0;
  }

  void liveOff(uint32_t nowMs, bool park) {
    liveHalt(nowMs);
    liveOn_ = livePaused_ = liveDone_ = liveDeferring_ = false;
    if (park) io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
  }

  // "forget" (section 4.11): the stored last answer goes (repeat, the answer kept in quiet mode). Settings,
  // reminders and the server's instructions stay.
  void forgetAnswer() {
    haveAnswer_ = false;
    lastReadViaPhone_ = false;
    io_.forgetAnswer();
  }

  // ---------------- sound recognition (SES_TANIMA.md) ----------------
  static constexpr bool isSafetySound(sensors::SoundAlert a) {
    return a == sensors::SoundAlert::SmokeAlarm || a == sensors::SoundAlert::Siren ||
           a == sensors::SoundAlert::CarHorn || a == sensors::SoundAlert::GlassBreak;
  }
  static Prompt soundPrompt(sensors::SoundAlert a) {
    using sensors::SoundAlert;
    switch (a) {
      case SoundAlert::Doorbell: return Prompt::SoundDoorbell;
      case SoundAlert::DoorKnock: return Prompt::SoundKnock;
      case SoundAlert::Cough: return Prompt::SoundCough;
      case SoundAlert::BabyCry: return Prompt::SoundBaby;
      case SoundAlert::Dog: return Prompt::SoundDog;
      case SoundAlert::Cat: return Prompt::SoundCat;
      case SoundAlert::WaterRunning: return Prompt::SoundWater;
      case SoundAlert::Beep: return Prompt::SoundBeep;
      case SoundAlert::Kettle: return Prompt::SoundKettle;
      default: return Prompt::None;
    }
  }

  // ---------------- reminders (TELEFONSUZ_AJAN.md section 4.8) ----------------
  // `remind=<minutes>`: a timer kept here, so it also goes off without Wi-Fi. 0 deletes them all.
  void applyReminder(int16_t minutes, uint32_t nowMs) {
    if (minutes <= 0) {
      remindCount_ = 0;
      return;
    }
    if (minutes > agent::kRemindMaxMinutes || remindCount_ >= agent::kReminderSlots) return;   // the server checks rem= too
    remindDueMs_[remindCount_++] = nowMs + uint32_t(minutes) * 60000u;
  }

  // A due reminder waits until the device is free (never over a read, an answer, a code, a countdown or a
  // fall pre-alarm), then: the notice tacton (felt in quiet mode too), "Hatırlatma zamanı." from the clips
  // and, with Wi-Fi, the wearer's own words from the server (X-Agent-Text kReminderDueText).
  void reminderStep(uint32_t nowMs) {
    if (remindFetch_ && read_ == ReadState::AgentWait && int32_t(nowMs - remindFetchUntilMs_) >= 0) {
      io_.cancelRead();   // no words in time: the reminder has spoken already, stay silent
      load_.modemBurst(false);
      remindFetch_ = false;
      read_ = ReadState::Idle;
    }
    if (!remindCount_) return;
    uint8_t due = remindCount_;
    for (uint8_t i = 0; i < remindCount_; ++i) {
      if (int32_t(nowMs - remindDueMs_[i]) >= 0 && (due == remindCount_ || int32_t(remindDueMs_[i] - remindDueMs_[due]) < 0))
        due = i;
    }
    if (due == remindCount_) return;
    if (practice_ && read_ == ReadState::Idle) {   // who keeps trying the keys must not miss the medicine
      practice_ = false;
      hushPractice();
      return;
    }
    // Between two live frames counts as free: a reminder must not wait up to 10 minutes.
    const bool liveWait = read_ == ReadState::LiveWait;
    const bool busy = (read_ != ReadState::Idle && !liveWait) || liveDir_ != 0 || s_.audioBusy || clock_.active() || player_.busy() ||
                      pointerOn_ || pointerPending_ || glassGuidePending_ || menuOpen_ || practice_ || pendHead_ < pendCount_ ||
                      sos_ == SosState::Countdown || sos_ == SosState::Sending ||
                      fall_.state() == health::FallState::PreAlarm || calib_ != CalibPhase::Off || ring_ == Ring::On;
    if (busy) return;
    for (uint8_t i = due; i + 1 < remindCount_; ++i) remindDueMs_[i] = remindDueMs_[i + 1];
    --remindCount_;
    playTacton(haptics::TactonId::Reminder, nowMs);
    if (!prefs_.quietMode) io_.prompt(Prompt::ReminderDue);
    // Offline, saving the battery, or between live frames: the clip is all there is.
    if (!online() || survival_ || liveWait) return;
    fetchWords(agent::kReminderDueText, nowMs);
  }

  // ---------------- alarm clock (TELEFONSUZ_AJAN.md section 4.17, AlarmClock.h) ----------------
  // `alarm=<number>`, `alarmoff=`, `snooze=`: the alarms are kept here and in flash, so they ring without Wi-Fi and after
  // a restart (once the watch knows the time again).
  void applyAlarm(const agent::Action& a, uint32_t nowMs) {
    using agent::ActionKind;
    if (a.kind == ActionKind::Snooze) {
      if (alarmPending()) snoozeAlarm(uint8_t(a.value), nowMs, false);   // the reply says it
      return;
    }
    if (a.kind == ActionKind::Alarm) {
      alarms_.add(a.value, s_.localMin);   // a seventh is dropped (the server checks alm= too)
    } else if (a.value == agent::kAlarmOffAll) {
      alarms_.clear();
      endAlarm();
    } else if (a.value == agent::kAlarmOffRinging) {
      if (!alarmPending()) return;
      endAlarm();
    } else {
      alarms_.remove(a.value);
      if (ringSpec_ == a.value) endAlarm();
    }
    io_.saveAlarms(alarms_.table());
  }

  // It rings until the wearer answers: a strong vibration and a rising tone every kRingEveryMs, the spoken line at the
  // start and every kRingSayMs, at the profile's loudest volume. One minute, five minutes' pause, three times; then
  // "Kaçan alarm var.". Quiet mode: vibration only. An SOS, a fall alarm, a read, an answer or a question comes first:
  // the alarm waits and its minute does not run meanwhile.
  void alarmStep(uint32_t nowMs) {
    AlarmClock::Due due = alarms_.step(s_.localMin);
    const bool changed = due.spec != 0;
    for (; due.missed; due = alarms_.step(s_.localMin)) alarmMissed_ = true;   // however many: said once
    if (due.spec) {
      if (ringSpec_ && ringSpec_ != due.spec) alarms_.finish(ringSpec_);   // the newer one takes over
      ringSpec_ = due.spec;
      ringRound_ = 0;
      startRing(nowMs);
    }
    if (changed) io_.saveAlarms(alarms_.table());
    if (ring_ == Ring::Snoozed && int32_t(nowMs - ringAtMs_) >= 0) startRing(nowMs);
    const bool held = (read_ != ReadState::Idle && read_ != ReadState::LiveWait) || sos_ == SosState::Countdown ||
                      sos_ == SosState::Sending || fall_.state() == health::FallState::PreAlarm ||
                      calib_ != CalibPhase::Off || menuOpen_ || camera_;   // not the key practice: a ring ends it
    if (alarmMissed_ && !held && !practice_ && !alarmPending() && !s_.audioBusy && !player_.busy()) {
      alarmMissed_ = false;
      playTacton(haptics::TactonId::Reminder, nowMs);
      if (!prefs_.quietMode) io_.prompt(Prompt::AlarmMissed);
    }
    // After a power cut only the network knows the time. Until it comes no alarm rings, and the wearer has to hear that.
    if (s_.clockValid) clockTold_ = true;
    else if (!clockTold_ && alarms_.count() && uint32_t(nowMs - beganMs_) >= kNoClockMs && !held && !practice_ && !s_.audioBusy && !player_.busy()) {
      clockTold_ = true;
      playTacton(haptics::TactonId::Reminder, nowMs);
      if (!prefs_.quietMode) io_.prompt(Prompt::ClockUnknown);
    }
    if (ring_ != Ring::On) return;
    if (held != ringHeld_) {
      ringHeld_ = held;
      if (!prefs_.quietMode) io_.setVolume(held ? prefs_.volume : profile_.maxVolume);
    }
    if (held) {   // time stands still for it
      const uint32_t dt = uint32_t(nowMs - ringLastMs_);
      ringAtMs_ += dt;
      ringSayAtMs_ += dt;
      ringLastMs_ = nowMs;
      ringPulseAtMs_ = nowMs;
      return;
    }
    ringLastMs_ = nowMs;
    if (int32_t(nowMs - ringAtMs_) >= 0) {
      if (ringRound_ < kRingRounds) {
        snoozeAlarm(agent::kSnoozeMinutes, nowMs, false);
      } else {
        endAlarm();
        io_.saveAlarms(alarms_.table());
        alarmMissed_ = true;
      }
      return;
    }
    if (int32_t(nowMs - ringPulseAtMs_) < 0) return;
    ringPulseAtMs_ = nowMs + kRingEveryMs;
    if (!clock_.active()) haptics::playAdaptive(player_, tactonOut_, haptics::TactonId::Reminder, nowMs, haptics::CueClass::Urgent);
    if (prefs_.quietMode || s_.audioBusy) return;
    io_.earcon(system::EarconSpec{system::clampEarconHz(880, profile_.earconMinHz, profile_.earconMaxHz),
                                  system::clampEarconHz(1320, profile_.earconMinHz, profile_.earconMaxHz), 220, 120, 3, 1000});
    if (int32_t(nowMs - ringSayAtMs_) < 0) return;
    ringSayAtMs_ = nowMs + kRingSayMs;
    io_.prompt(Prompt::AlarmRinging);
  }

  void startRing(uint32_t nowMs) {
    ring_ = Ring::On;
    ringHeld_ = false;
    ++ringRound_;
    ringAtMs_ = nowMs + kRingForMs;
    ringPulseAtMs_ = ringSayAtMs_ = ringLastMs_ = nowMs;
    if (!prefs_.quietMode) io_.setVolume(profile_.maxVolume);
  }

  void snoozeAlarm(uint8_t minutes, uint32_t nowMs, bool byWearer) {
    if (ring_ == Ring::On) io_.setVolume(prefs_.volume);
    ring_ = Ring::Snoozed;
    ringHeld_ = false;
    ringAtMs_ = nowMs + uint32_t(minutes) * 60000u;
    if (byWearer) {
      ringRound_ = 0;   // someone is there: three more rounds
      io_.stopAudio();
      playTacton(haptics::TactonId::ReadAccepted, nowMs);
      if (!prefs_.quietMode) io_.prompt(Prompt::AlarmSnoozed);
    }
  }

  void endAlarm() {
    if (ring_ == Ring::On) io_.setVolume(prefs_.volume);
    ring_ = Ring::Off;
    ringHeld_ = false;
    alarms_.finish(ringSpec_);
    ringSpec_ = 0;
  }

  // The keys while it sounds: STOP closes it, READ puts it off for five minutes, READ held also listens.
  bool alarmAction(system::UserAction a, uint32_t nowMs) {
    using system::UserAction;
    if (a == UserAction::StopAll) {
      const int32_t spec = ringSpec_;
      stopAll(nowMs);
      endAlarm();
      io_.saveAlarms(alarms_.table());
      if (!prefs_.quietMode) io_.prompt(Prompt::AlarmOff);
      if (!online() || survival_ || read_ != ReadState::Idle || prefs_.quietMode) return true;
      char text[32];   // "Bu alarmı ilaç için kurmuştun.": the wearer's own words are on the server
      std::snprintf(text, sizeof text, "%s %ld", agent::kAlarmClosedText, long(spec));
      fetchWords(text, nowMs);
      return true;
    }
    if (a == UserAction::ReadOrCapture || a == UserAction::RepeatLastRead) {
      snoozeAlarm(agent::kSnoozeMinutes, nowMs, true);
      return true;
    }
    if (a == UserAction::AskVoice || a == UserAction::SpeakStatus) {   // held: silence, then the question or the menu
      snoozeAlarm(agent::kSnoozeMinutes, nowMs, false);
      io_.stopAudio();
      ringRound_ = 0;
    }
    return false;
  }

  // The words that belong to a reminder or an alarm the watch has already told; a late or failed answer stays silent.
  void fetchWords(const char* text, uint32_t nowMs) {
    remindFetch_ = true;
    remindFetchUntilMs_ = nowMs + kRemindFetchMs;
    io_.sendAgentText(text);
    read_ = ReadState::AgentWait;   // no wait cues: nobody asked a question
    load_.modemBurst(true);
  }

  void soundStep(uint32_t nowMs) {
    if (!pendingSound_) return;
    if (uint32_t(nowMs - pendingSoundMs_) > cfg_.soundHoldMs) {
      pendingSound_ = 0;
      return;
    }
    // Not over a read, speech, a code, the scan's answer (direction code, pointer) or right after it:
    // a sound code there would be read as part of the answer.
    const bool busy = (read_ != ReadState::Idle && read_ != ReadState::LiveWait) || liveDir_ != 0 || s_.audioBusy ||
                      clock_.active() || player_.busy() || pointerOn_ || pointerPending_ || glassGuidePending_ || menuOpen_ ||
                      sos_ == SosState::Countdown || fall_.state() == health::FallState::PreAlarm ||
                      int32_t(nowMs - soundCalmUntilMs_) < 0 || calib_ != CalibPhase::Off;
    if (busy) return;
    const sensors::SoundAlert a = sensors::SoundAlert(pendingSound_);
    pendingSound_ = 0;
    if (prefs_.quietMode) {   // silent: the sound's number code; the wearer needs no speech
      const uint8_t number = haptics::soundCodeNumber(uint8_t(a));
      const haptics::ClockPattern p = haptics::encodeSoundCode(number, profile_.clockTiming);
      if (p.count > 0) {
        tapOn_ = false;
        haptics::playAdaptiveClock(clock_, clockOut_, p, nowMs);
        return;
      }
    }
    playTacton(sensors::soundAlertTacton(a), nowMs);
    if (!prefs_.quietMode) {
      const Prompt pr = soundPrompt(a);
      if (pr != Prompt::None) io_.prompt(pr);
    }
  }

  // ---------------- floor scan for broken glass ----------------
  uint8_t maxScanFrames() const {
    const uint8_t m = cfg_.glassMaxFrames;
    return m == 0 ? uint8_t(1) : m > agent::kGlassMaxFrames ? agent::kGlassMaxFrames : m;
  }
  uint16_t glassHeightCm() const {
    if (cfg_.glassHeightCm) return cfg_.glassHeightCm;
    return cfg_.profile == system::UserProfileKind::Child ? uint16_t(75) : uint16_t(100);
  }
  // The forearm (the ToF beam axis): what the wearer points with, like a torch.
  sensors::Vec3f pointAxis() const {
    const float v = cfg_.tofAxisSign < 0 ? -1.0f : 1.0f;
    return cfg_.tofAxis == 0 ? sensors::Vec3f{v, 0, 0} : cfg_.tofAxis == 1 ? sensors::Vec3f{0, v, 0} : sensors::Vec3f{0, 0, v};
  }
  static float wrap180(float a) {
    while (a > 180.0f) a -= 360.0f;
    while (a <= -180.0f) a += 360.0f;
    return a;
  }

  void startGlassScan(uint32_t nowMs) {
    if (read_ != ReadState::Idle) return;
    glassOffer_ = false;
    pointer_.stop();
    pointerOn_ = pointerPending_ = glassGuidePending_ = false;
    if (refuseHeavy(true, nowMs) || refuseDocked(Prompt::GlassScanFailed, nowMs)) return;
    if (!online() || !cfg_.provisioned) {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      if (!prefs_.quietMode) io_.prompt(Prompt::GlassNoLink);
      return;
    }
    // No cloud consent check: since 11 Dec 2026 the shards are found by the local model on the user's own server. A server
    // that does need consent answers `no_consent` with its own speech.
    dropPending(nowMs);
    io_.discardScan();   // a fresh set of frames
    scanFrames_ = 0;
    scanStartMs_ = lastFrameMs_ = nowMs;
    read_ = ReadState::GlassAim;
    io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.glassDrumDeg));
    playTacton(haptics::TactonId::ReadAccepted, nowMs);
    if (!prefs_.quietMode) {
      io_.stopAudio();
      io_.prompt(Prompt::GlassScanStart);
    }
  }

  void glassStep(uint32_t nowMs) {
    if (read_ == ReadState::GlassCapture) {
      if (uint32_t(nowMs - captureAskedMs_) >= cfg_.captureTimeoutMs) failGlass(Prompt::GlassScanFailed, nowMs);
      return;
    }
    if (read_ != ReadState::GlassAim) return;
    const bool timeUp = uint32_t(nowMs - scanStartMs_) >= cfg_.glassScanMs;
    const bool idle = scanFrames_ > 0 && uint32_t(nowMs - lastFrameMs_) >= cfg_.glassIdleMs;
    if (timeUp || idle || mustEnd()) {
      if (scanFrames_ > 0) sendScan(nowMs);
      else if (cameraResting()) failGlass(Prompt::None, nowMs);   // said when the rest began
      else failGlass(Prompt::GlassNoFrames, nowMs);
      return;
    }
    // The speaker's instruction is not a reason to wait, but a moving drum, an unsettled filter or a
    // moving arm is (a blurred frame and a wrong pose).
    if (s_.drumMoving || !att_.ready() || !att_.still()) return;
    const sensors::Vec3f ax = pointAxis();
    const float az = att_.azimuthDeg(ax);
    for (uint8_t i = 0; i < scanFrames_; ++i)
      if (std::fabs(wrap180(az - frameAz_[i])) < float(cfg_.glassMinSepDeg)) return;
    if (load_.request(system::Load::Camera) == system::Decision::Defer) return;
    if (scanFrames_ == 0) att_.zeroHeading(ax);   // the first frame's arm direction is "12 o'clock"
    frameAz_[scanFrames_] = att_.azimuthDeg(ax);
    frameEl_[scanFrames_] = att_.elevationDeg(ax);
    pose_[scanFrames_] = sensors::cameraToWorld(att_, cfg_.camMount, prefs_.mapDrumTiltDeg(cfg_.glassDrumDeg));
    camera_ = true;
    read_ = ReadState::GlassCapture;
    captureAskedMs_ = nowMs;
    io_.requestScanFrame(scanFrames_);
  }

  void sendScan(uint32_t nowMs) {
    agent::formatGlassPose(pose_, scanFrames_, poseHdr_, sizeof poseHdr_);
    agent::formatGlassCamera(cfg_.camMount.hfovDeg, cfg_.camMount.vfovDeg, glassHeightCm(), cameraHdr_,
                             sizeof cameraHdr_);
    read_ = ReadState::GlassUpload;
    load_.modemBurst(true);
    io_.sendGlassScan(scanFrames_, poseHdr_, cameraHdr_);
    handleWaitCue(wait_.start(nowMs, system::WaitStage::Analyzing), nowMs);
  }

  void failGlass(Prompt p, uint32_t nowMs) {
    io_.discardScan();
    wait_.cancel(nowMs);
    endCamera();
    load_.modemBurst(false);
    read_ = ReadState::Idle;
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    if (!prefs_.quietMode && p != Prompt::None) io_.prompt(p);
    io_.drumTo(prefs_.mapDrumTiltDeg(cfg_.parkAngleDeg));
  }

  // After a scan that found shards: the nearest one's clock direction as the vibration code, then the
  // pointer (pointerStep starts it once the code has finished).
  void startGlassGuide(uint32_t nowMs) {
    glassGuidePending_ = false;
    if (glassTargets_.count == 0) return;
    playDirection(haptics::clockFromAzimuth(float(glassTargets_.items[0].azimuthDeg)), nowMs);
    pointerPending_ = true;
  }

  // The silent direction code (DirectionCode.h): marker, pause, the hour as the haptic clock says it.
  bool playDirection(uint8_t hour, uint32_t nowMs) {
    const haptics::ClockPattern p = haptics::encodeDirection(hour, profile_.clockTiming);
    if (p.count == 0) return false;
    if (player_.busy() && haptics::isSafetyAlarmTacton(player_.active())) return false;
    player_.stop(nowMs);
    tapOn_ = false;
    return haptics::playAdaptiveClock(clock_, clockOut_, p, nowMs);
  }

  void pointerStep(uint32_t nowMs) {
    if (pointerPending_ && !clock_.active() && read_ == ReadState::Idle) {
      pointerPending_ = false;
      pointer_.begin(glassTargets_.items, glassTargets_.count, nowMs, cfg_.pointerMs);
      pointerOn_ = true;
    }
    if (!pointerOn_) return;
    if (read_ != ReadState::Idle) {   // a read or a question took over: end silently
      pointerOn_ = false;
      pointer_.stop();
      return;
    }
    if (!pointer_.active(nowMs)) {
      pointerOn_ = false;
      soundCalmUntilMs_ = nowMs + kSoundCalmMs;
      emitTap(haptics::Tap::Bump, nowMs);   // a soft "that was all"
      if (!prefs_.quietMode) io_.prompt(Prompt::GlassPointerEnd);
      return;
    }
    const sensors::Vec3f ax = pointAxis();
    const float el = att_.elevationDeg(ax);
    if (el > 75.0f || el < -75.0f) return;   // pointing straight up or down has no direction
    const haptics::PointerCue cue = pointer_.update(att_.azimuthDeg(ax), nowMs);
    if (cue.tap != haptics::Tap::None) emitTap(cue.tap, nowMs);
  }

  // ---------------- SOS without a phone ----------------
  // Chord and confirmed fall come here at once; the agent's "sos" after its countdown.
  void dispatchSos(agent::SosKind kind, uint32_t nowMs, uint8_t resumes = 0) {
    if (!resumes) sosId_ = io_.newSosId() & 0xFFFFFFu;   // a new event; one that a reset interrupted keeps its number
    keepSos(uint8_t(resumes << 4 | (uint8_t(kind) + 1)));   // first of all: everything below draws current
    cancelCalibration(false, nowMs);
    abortForSos(nowMs);
    sosKind_ = kind;
    sosDeadlineMs_ = nowMs + cfg_.sosRetryWindowMs;
    sosLocate_ = cfg_.gpsPresent && !s_.locValid && io_.startLocate();   // never waited for
    endLate();
    lateSending_ = false;   // its answer is not this alarm's
    sosSentAtMs_ = nowMs;
    sosSpokeRetry_ = sosUntold_ = false;
    sosSends_ = 0;
    if (canSendSos()) {
      io_.prompt(Prompt::SosSending);
      sendSosNow(nowMs);
      return;
    }
    if (s_.wifiJoining && cfg_.provisioned) {   // out of the rest: sosStep() sends it the moment Wi-Fi is there
      io_.prompt(Prompt::SosSending);
      sos_ = SosState::WaitRetry;
      sosRetryAtMs_ = nowMs;
      return;
    }
    // No server path right now: a paired phone still sends its SMS from the BLE event.
    if (phoneSos_ == PhoneSos::Waiting) io_.prompt(Prompt::SosSending);
    sos_ = SosState::WaitRetry;
    sosRetryAtMs_ = nowMs + cfg_.sosRetryMs;
    tellNoServer(nowMs);
  }

  // ---- the phone's part of an alarm ----
  // The app answers no event, so "it has it" is concluded: the event left on an encrypted link to a phone that asked for
  // events (PocIo::bleAccepted), and the app wrote something on that link afterwards. The words say "telefona gönderildi",
  // not more. Whether its message then reaches anyone the app tells later (phoneSosResult); an app before 26 Dec 2026 does not.
  void sosEvent(protocol::BleEvent e, uint32_t nowMs) {
    event(e, profile_.notifyGuardianOnSos ? 1u : 0u);
    if (sosOnLink_ && !phoneAnswered_) {   // the phone still owes a result for the alarm before this one
      prevDue_ = true;
      prevMs_ = phoneSosAtMs_;
    }
    sosOnLink_ = s_.phoneConnected && io_.bleAccepted();
    phoneSos_ = sosOnLink_ ? PhoneSos::Waiting : PhoneSos::None;
    phoneSosAtMs_ = nowMs;
    phoneTold_ = failTold_ = phoneAnswered_ = sosTaken_ = helpOpen_ = calledOff_ = false;
    sosStarted_ = true;
  }
  // SOS_SENT / SOS_FAILED: only for an alarm that still runs or began in the last five minutes, and only on the encrypted link.
  // It ends nothing: not the alarm, not a fall, not the server's tries. A failure is told once per alarm, unless the server
  // has it; a success after that takes the word back. The result has no number. An alarm whose event never left on the link
  // has none; with an earlier one still open, a success may be that one's and says nothing about this one.
  bool phoneSosResult(bool sent, uint32_t nowMs) {
    const bool runs = (sos_ != SosState::Idle && sos_ != SosState::Countdown) || lateOn_;
    if (!s_.phoneConnected) return false;
    const bool mixed = prevDue_;
    prevDue_ = false;
    if (!sosStarted_ || !sosOnLink_ || (!runs && uint32_t(nowMs - phoneSosAtMs_) > kPhoneSosResultMs)) return false;
    if (sent && mixed) return true;
    phoneAnswered_ = true;
    phoneSos_ = sent ? PhoneSos::Delivered : PhoneSos::Failed;
    if (sosTaken_) return true;
    if (sent) {
      toldByPhone(nowMs);
    } else if (!failTold_) {
      failTold_ = sosSpokeRetry_ = true;   // the server's tries go on, unpromised: they may end without a word
      phoneTold_ = sosUntold_ = false;
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      if (!prefs_.quietMode) io_.prompt(Prompt::SosFailed);
    }
    return true;
  }
  bool toldByPhone(uint32_t nowMs) {   // the phone has it: said once
    if (phoneSos_ != PhoneSos::Delivered) return false;
    if (!phoneTold_) {
      phoneTold_ = true;
      playTacton(haptics::TactonId::SosSent, nowMs);
      io_.prompt(Prompt::SosSent);
    }
    return true;
  }
  // The server did not take it (yet): "sent to the phone" or "not sent, I try again"; as long as the phone may still show
  // up, neither. Once per alarm.
  void tellNoServer(uint32_t nowMs) {
    sosUntold_ = phoneSos_ == PhoneSos::Waiting;
    if (sosUntold_ || toldByPhone(nowMs) || sosSpokeRetry_) return;
    sosSpokeRetry_ = true;
    io_.prompt(Prompt::SosRetrying);
  }
  // The quick tries are over. `why`: what is said when the phone does not have it either.
  void endSos(Prompt why, uint32_t nowMs) {
    sosWhy_ = why;
    sos_ = phoneSos_ == PhoneSos::Waiting ? SosState::Phone : SosState::Idle;
    if (sos_ == SosState::Phone) return;
    // Not reached, and no word from the phone that its message went out or was called off there: the slow phase. Not to a server
    // that never said it knows the number: it would send each try whose answer is lost to the contacts as a new alarm.
    if (why == Prompt::SosFailed && cfg_.provisioned && s_.sosIds && !calledOff_ && !phoneSmsSent()) {
      lateOn_ = true;
      lateUntilMs_ = nowMs + cfg_.sosLateMs;
      lateAtMs_ = nowMs + cfg_.sosLateEveryMs;
    }
    if (toldByPhone(nowMs) || failTold_) return;
    failTold_ = true;
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    io_.prompt(why);
  }
  bool phoneSmsSent() const { return phoneAnswered_ && phoneSos_ == PhoneSos::Delivered; }

  // ---- the slow phase: once a minute, for half an hour, without a word ----
  // sos_ is Idle in it, so reads and everything else go on. How it ends is told: delivered, refused, over, or dropped with STOP.
  void endLate() { lateOn_ = lateJoin_ = false; }
  void failLate(Prompt why, uint32_t nowMs) {
    endLate();
    if (phoneSos_ == PhoneSos::Delivered) return;   // "telefona gönderildi" was the word
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    io_.prompt(why);
  }
  void lateStep(uint32_t nowMs) {
    if (lateSending_) {
      // The network task does one thing at a time: what was asked for meanwhile waits, and so does its time limit.
      previewAskedMs_ = captureAskedMs_ = liveAskedMs_ = nowMs;
      wait_.extend(uint32_t(nowMs - lateHeldMs_));
      lateHeldMs_ = nowMs;
      if (uint32_t(nowMs - lateSentMs_) >= cfg_.sosSendTimeoutMs) lateSending_ = false;
    }
    if (!lateOn_) return;
    if (phoneSmsSent()) return endLate();
    if (lateSending_) return;
    if (int32_t(nowMs - lateUntilMs_) >= 0) return failLate(Prompt::SosFailed, nowMs);
    if (int32_t(nowMs - lateAtMs_) < 0 || linkState_ != LinkState::Idle || !s_.sosIds) return;   // set up for another server meanwhile
    // Not into the work of the camera or the network, which it would break off; right after it.
    if (read_ != ReadState::Idle && read_ != ReadState::LiveWait && !isSpeaking(read_)) return;
    lateJoin_ = !canSendSos() && s_.wifiJoining;   // resting: Wi-Fi comes for this try
    if (lateJoin_) return;
    lateAtMs_ = nowMs + cfg_.sosLateEveryMs;
    if (!canSendSos()) return;
    lateSending_ = true;
    lateSentMs_ = lateHeldMs_ = nowMs;
    ++sosSends_;
    ++sosReq_;
    io_.sendSos(sosKind_);
  }
  // "Delivered" also counts when STOP has just dropped the call or a new one is being counted down: the contacts have it,
  // and the wearer must know.
  void lateResult(agent::SosResult r, bool delivered, uint32_t nowMs, uint8_t request) {
    if (request == sosReq_) lateSending_ = false;
    if (sosTaken_ || (delivered ? uint8_t(sosReq_ - request) >= sosSends_ : !lateOn_ || request != sosReq_)) return;
    if (delivered) {
      endLate();
      sosTaken_ = true;
      playTacton(haptics::TactonId::SosSent, nowMs);
      io_.prompt(Prompt::SosSentServer);
    } else if (r == agent::SosResult::NotConfigured) {
      failLate(Prompt::SosNotConfigured, nowMs);
    } else if (r == agent::SosResult::RateLimited) {
      failLate(Prompt::SosRateLimited, nowMs);
    }
  }

  void keepSos(uint8_t code) {
    sosKept_ = code;
    io_.keepSos(code ? sosId_ << 8 | code : 0u);
  }

  // The last run ended before its SOS was settled. The countdown is said again instead of sending at once: the reset may
  // have been hours ago (switched off), and STOP must still end it. The boot is counted, so a cell that resets on every
  // send stops after kSosResumes tries and says so.
  void resumeSos(uint32_t record, uint32_t nowMs) {
    const uint8_t code = uint8_t(record), kind = uint8_t((code & 15) - 1), resumes = uint8_t((code >> 4) + 1);
    if (kind > uint8_t(agent::SosKind::Voice) || resumes > kSosResumes) {
      keepSos(0);
      if (kind <= uint8_t(agent::SosKind::Voice)) io_.prompt(Prompt::SosFailed);
      return;
    }
    sosId_ = record >> 8;
    keepSos(uint8_t(resumes << 4 | (kind + 1)));
    startSosCountdown(nowMs);
    prevDue_ = true;   // the phone may have had the event before the reset
    prevMs_ = nowMs;
    sosKind_ = agent::SosKind(kind);
    sosResumes_ = resumes;
  }

  bool canSendSos() const { return s_.wifiReady && cfg_.provisioned; }
  // Connected, or it will be in a moment (the network task waits for it before it sends).
  bool online() const { return s_.wifiReady || s_.wifiJoining; }

  // An alarm goes before a read or a question: the network task is freed (a running upload is
  // cancelled), the camera stops, any speech stops and the reply's pending actions are dropped.
  void abortForSos(uint32_t nowMs) {
    pendCount_ = pendHead_ = 0;
    menuOpen_ = practice_ = false;
    if (liveOn_) {   // the alarm first: the loop ends without a word
      if (isLiveState(read_)) liveHalt(nowMs);
      liveOn_ = livePaused_ = false;
      liveDir_ = 0;
    }
    if (read_ == ReadState::Pulse) endPulse();   // an alarm never waits for the pulse
    if (read_ == ReadState::Locating) endLocate();
    if (read_ == ReadState::Routing) postponeRoute(nowMs);   // asked again after the alarm
    if (read_ == ReadState::Idle || read_ == ReadState::Listening) return;
    const bool glass = isGlassState(read_);
    const bool reading = read_ != ReadState::Playing && read_ != ReadState::AgentPlaying &&
                         read_ != ReadState::LightCheck && read_ != ReadState::Seek && read_ != ReadState::AgentWait &&
                         !glass;
    closeTrace(ReadResult::Cancelled, nowMs);
    if (read_ == ReadState::Playing || read_ == ReadState::AgentPlaying || read_ == ReadState::GlassPlaying) {
      io_.stopAudio();
      load_.release(system::Load::Speech);
    } else if (glass) {
      io_.discardScan();
    } else {
      io_.cancelRead();
    }
    glassGuidePending_ = false;
    wait_.cancel(nowMs);
    endCamera();
    load_.modemBurst(false);
    seekPending_ = false;
    if (reading) event(protocol::BleEvent::CameraResult, uint8_t(ReadResult::Cancelled));
    read_ = ReadState::Idle;
    target_ = UploadTarget::Read;
  }

  void sendSosNow(uint32_t nowMs) {
    // The network task drops a link check for the alarm: no set-up fault to tell. It begins again after this send
    // (linkCheckStep), so the phone that waits for the result still gets one.
    if (linkState_ != LinkState::Idle) linkState_ = LinkState::AfterSos;
    sos_ = SosState::Sending;
    sosSentAtMs_ = nowMs;
    ++sosSends_;
    ++sosReq_;
    io_.sendSos(sosKind_);
  }

  void scheduleSosRetry(uint32_t nowMs) {
    if (sosSends_ >= cfg_.sosMaxSends) return endSos(Prompt::SosFailed, nowMs);   // the first send and three more: give up, say so
    sos_ = SosState::WaitRetry;
    sosRetryAtMs_ = nowMs + cfg_.sosRetryMs;
    tellNoServer(nowMs);
  }

  void sosStep(uint32_t nowMs) {
    if (phoneSos_ == PhoneSos::Waiting && (!s_.phoneConnected || uint32_t(nowMs - phoneSosAtMs_) >= kPhoneSosWaitMs))
      phoneSos_ = PhoneSos::None;
    if (sosUntold_ && phoneSos_ != PhoneSos::Waiting && sos_ == SosState::WaitRetry) tellNoServer(nowMs);
    switch (sos_) {
      case SosState::Countdown:
        if (int32_t(nowMs - sosUntilMs_) >= 0) {
          sos_ = SosState::Idle;
          playTacton(haptics::TactonId::SosCountdown, nowMs);
          sosEvent(protocol::BleEvent::SosTriggered, nowMs);
          dispatchSos(sosKind_, nowMs, sosResumes_);
        } else if (int32_t(nowMs - sosTickMs_) >= 0) {
          sosTickMs_ = nowMs + 1000;
          playTacton(haptics::TactonId::SosCountdown, nowMs);
        }
        break;
      case SosState::Sending:
        if (uint32_t(nowMs - sosSentAtMs_) >= cfg_.sosSendTimeoutMs) scheduleSosRetry(nowMs);
        break;
      case SosState::WaitRetry:
        if (int32_t(nowMs - sosRetryAtMs_) < 0) break;
        if (int32_t(nowMs - sosDeadlineMs_) >= 0) {
          endSos(Prompt::SosFailed, nowMs);
        } else if (canSendSos()) {
          sendSosNow(nowMs);
        } else if (s_.wifiJoining) {
          sosRetryAtMs_ = nowMs;
        } else {
          sosRetryAtMs_ = nowMs + cfg_.sosRetryMs;
          tellNoServer(nowMs);   // Wi-Fi was coming, and did not come
        }
        break;
      case SosState::Phone:
        if (phoneSos_ != PhoneSos::Waiting) endSos(sosWhy_, nowMs);
        break;
      default:
        break;
    }
    lateStep(nowMs);
    if (sosKept_ && sos_ == SosState::Idle && !lateOn_) keepSos(0);   // delivered, refused, cancelled or given up
    if (sos_ == SosState::Idle && !lateOn_ && uint32_t(nowMs - phoneSosAtMs_) > kPhoneSosResultMs) sosStarted_ = false;
    if (uint32_t(nowMs - phoneSosAtMs_) > kPhoneStaleMs) sosOnLink_ = false;
    if (uint32_t(nowMs - prevMs_) > kPhoneStaleMs) prevDue_ = false;
  }

  // ---------------- obstacle ----------------
  void obstacleStep(uint32_t nowMs) {
    // Off during a read and its answer: the page held in front of the wrist is not an obstacle.
    // A live look is a walk with the arm forward: the sonar stays on (not in the panel guide, the hand is at the panel).
    const bool liveLook = isLiveState(read_) && liveMode_ == agent::kLiveLook;
    const bool want = cfg_.tofPresent && cfg_.obstacleWanted && (read_ == ReadState::Idle || liveLook) && worn_ &&
                      calib_ == CalibPhase::Off;   // not on a table, not during the calibration taps
    ranger_.setEnabled(want);
    sensors::ImuPose pose{pitch_.deg(), s_.gyroDps, activity_.active()};
    obstacleCue_ = ranger_.update(nowMs, pose, s_.tofFresh ? &s_.tof : nullptr);
    // A sensor that stops answering is announced once; it comes back silently with "on".
    if (want && obstacleCue_.suppressed == sensors::ObstacleSuppress::Stale) {
      if (!stale_) {
        stale_ = true;
        staleSince_ = nowMs;
      }
      if (!tofFault_ && uint32_t(nowMs - staleSince_) >= cfg_.tofFaultMs) {
        tofFault_ = true;
        io_.prompt(Prompt::ObstacleFault);
      }
    } else if (obstacleCue_.suppressed != sensors::ObstacleSuppress::Stale) {
      stale_ = false;
      if (tofFault_ && obstacleCue_.zone != sensors::ObstacleZone::Unknown) {
        tofFault_ = false;
        io_.prompt(Prompt::ObstacleOn);
      }
    }
    if (obstacleCue_.urgentEvent) {
      // Preempt lower-priority vibration (navigation, waiting ticks, clock); never safety cues.
      if (!(player_.busy() && haptics::isSafetyAlarmTacton(player_.active()))) player_.stop(nowMs);
      clock_.stop();
      if (obstacleCue_.headHeight && !prefs_.quietMode) io_.prompt(Prompt::ObstacleHead);
    }
    if (obstacleCue_.pulse) {
      const bool urgent = obstacleCue_.zone == sensors::ObstacleZone::Urgent;
      obstacleUrgent_ = urgent;
      obstacleDrive_ = tactonOut_.map(obstacleCue_.intensityPermille,
                                      urgent ? haptics::CueClass::Urgent : haptics::CueClass::Normal);
      obstacleUntil_ = nowMs + obstacleCue_.pulseMs;
    }
  }

  void hapticContext(uint32_t nowMs) {
    haptics::HapticContext ctx{};
    // off the wrist only urgent (safety) cues vibrate, and what tells the hand that the dock took or gave back the watch
    ctx.worn = worn_ || (dockCue_ && uint32_t(nowMs - dockCueMs_) < kDockCueMs);
    ctx.quiet = prefs_.quietMode;
    ctx.motionRmsG = activity_.levelMg() * 1e-3f;
    tactonOut_.setContext(ctx);
    clockOut_.setContext(ctx);
  }

  // ---------------- wear: MAX30102 IR bursts -> WearFitMonitor ----------------
  void wearStep(uint32_t nowMs) {
    if (dock_.isDocked()) {   // on the charging station: nobody falls with it, no obstacle, no arm control
      worn_ = false;
      return;
    }
    if (!s_.wearSensor) {   // no sensor, or it stopped answering: always worn, as before
      worn_ = true;
      return;
    }
    if (s_.wearFresh) {
      health::WearSample w{};
      w.nowMs = nowMs;
      w.irDc = float(s_.wearIr) / 262143.0f;
      w.motionRmsG = activity_.levelMg() * 1e-3f;
      wear_.update(w);   // no ambient / perfusion here: only the wear state is used, not the fit advice
    }
    worn_ = wear_.wear() != health::WearState::OffWrist;   // Unknown (first readings) counts as worn
  }

  // ---------------- charging station (module watch, system/ChargeFeedback.h) ----------------
  // Told by vibration and, outside quiet mode, by a sentence. "Pil doldu" only on a board that sees the charger's
  // end-of-charge signal (v14); the module watch cannot, and the voltage under charge does not show it.
  // The module watch also watches the cell fill (ChargeWatch.h): the station is seen even while the thermal switch keeps the
  // current away. Then "in the station" is not "powered" (usb_): the charge, the low warnings and survival mode come back.
  void dockStep(uint32_t nowMs) {
    system::ChargeEvent e = dock_.poll(s_.docked, s_.chargeDone, 0, prefs_.quietMode, nowMs);
    const bool docked = dock_.isDocked(), stalled = chargeWatch_.stalled();   // stalled: this stay in the station, up to now
    const uint16_t mv = chargeWatch_.cellMv();
    const bool lifted = e.notice == system::ChargeNotice::Removed, quiet = prefs_.quietMode;
    // Not in quiet mode, at night or into something else; then it is told later, at the latest when the watch is lifted out.
    const bool due = docked && stalled && !quiet && !nightNow() && read_ == ReadState::Idle && sos_ == SosState::Idle &&
                     !s_.audioBusy && !alarmRinging() && (!stallTold_ || uint32_t(nowMs - stallToldMs_) >= cfg_.stallRepeatMs);
    if (due) {
      stallTold_ = true;
      stallToldMs_ = nowMs;
    }
    const bool notCharged = due || (lifted && stalled);   // "ready for use" would be wrong
    if (notCharged) {
      e.notice = system::ChargeNotice::PoorContact;   // the same vibration; the words below differ, the contact is there
      e.tacton = haptics::TactonId::ChargePoorContact;
    }
    if (lifted) cellTell_ = quiet || !stalled;   // power(): a low cell is said as soon as its resting voltage is known
    if (!docked) {
      chargeWatch_.reset();
      stallTold_ = false;
    } else {
      cellTell_ = false;
      if (cfg_.chargeWatch && s_.cellFresh) chargeWatch_.add(s_.cellMv, nowMs);
    }
    Prompt p = Prompt::None;
    switch (e.notice) {
      case system::ChargeNotice::Started: p = Prompt::ChargeStarted; break;
      case system::ChargeNotice::PoorContact: p = notCharged ? Prompt::NotCharging : Prompt::ChargePoor; break;
      case system::ChargeNotice::Removed: p = Prompt::ChargeRemoved; break;
      case system::ChargeNotice::Full: p = Prompt::ChargeFull; break;
      default: return;
    }
    usb_ = docked && !stalled;   // now, not at the next battery reading
    dockCue_ = true;
    dockCueMs_ = nowMs;
    hapticContext(nowMs);   // the last one still says "in the station, not worn": being taken out was never felt
    // Quiet mode drops the sentence, so the hand must still feel it: as an ordinary cue, not a background one.
    haptics::CueClass c = haptics::classOf(e.tacton);
    if (c == haptics::CueClass::Ambient) c = haptics::CueClass::Normal;
    if (!clock_.active()) haptics::playAdaptive(player_, tactonOut_, e.tacton, nowMs, c);
    if (quiet) return;
    io_.prompt(p);
    if (notCharged) io_.prompt(cellPrompt(mv));
  }

  bool nightNow() const {   // 22:00 to 07:00; without a clock it is never night
    return s_.clockValid && s_.localMin && (s_.localMin % 1440 >= 22 * 60 || s_.localMin % 1440 < 7 * 60);
  }

  // ---------------- comfort: the camera rests before the watch gets too warm ----------------
  // The camera and Wi-Fi heat the case most, so new camera work is refused, and the sketch turns the camera off, when
  //   Case   the case floor reaches hotC: MAX30102 die, or without a fresh one the MPU6050 die; ends hotHysteresisC lower.
  //          Still warm after a whole rest: the camera is not what heats it (the sun, a hot room, a sensor that reads high;
  //          no data sheet limits the offset of a single part). Then warmWorkMs of work is allowed after every whole rest,
  //          about one read, unless it reaches hotC + warmMarginC; between the reads the camera is off (cameraOff). Until 26 Dec 2026 the camera stayed off for good.
  //   Chip   the processor reaches chipHotC; ends chipHysteresisC lower, or below chipHotC after a whole rest
  //          Closed case (chipGuard, the module watch): the heat calculation says that the wrist side reaches 40 degC while the
  //          case sensor reads 33-36 and the processor 50-60. So continuous work ends at chipHotC, a single read runs up to
  //          chipMaxC, and without a believable reading the clock counts blindWorkMs instead.
  //   Clock  there is no fresh case temperature (no such part, or it stopped answering) and the camera worked cameraWorkMs.
  //          Pauses count half: the camera streams between two reads as well. Until 26 Dec 2026 this meant no guard at all.
  // SOS, falls, alarms, the haptic clock and questions by voice never wait for it. In the charging station, with nobody
  // using the watch, nothing is said about it.
  enum class CameraRest : uint8_t { None = 0, Case, Chip, Clock };

  static bool plausible(float c) { return std::isfinite(c) && c > -20.0f && c < 125.0f; }

  // A die temperature that is the same to the last step (1/340 or 0.0625 degC) through minutes of camera and network work
  // comes from a stuck part, not from a cool case: no reading. Only work counts, at rest a real one may stand still. Wrong
  // about a real one, this costs a rest by the clock, never a missed one.
  struct TempWatch {
    float last = NAN;
    uint32_t workMs = 0;
    float check(float c, bool work, uint32_t dt, uint32_t limitMs) {
      if (!plausible(c)) return NAN;   // a gap is not a change: what was stuck before it is still counted
      if (c != last) {
        last = c;
        workMs = 0;
      } else if (work) {
        workMs += std::min(dt, limitMs - workMs);
      }
      return workMs >= limitMs ? NAN : c;
    }
  };

  void comfortStep(uint32_t nowMs) {
    const uint32_t dt = uint32_t(nowMs - comfortMs_);
    comfortMs_ = nowMs;
    const bool work = camera_ || isLiveState(read_) || isGlassState(read_) || read_ == ReadState::Seek || s_.netBusy;
    const bool guard = cfg_.chipGuard;
    const float skin = skinWatch_.check(s_.skinTempC, work, dt, cfg_.cameraWorkMs);
    const float floor = caseWatch_.check(s_.caseTempC, work, dt, cfg_.cameraWorkMs);
    const float body = std::isnan(skin) ? floor : skin;
    float chip = plausible(s_.chipTempC) ? s_.chipTempC : NAN;
    if (guard) {   // here a wrong reading must not pass for a cool one: stuck, or far colder than the case around it
      chip = chipWatch_.check(chip, work, dt, cfg_.cameraWorkMs);
      if (chip < body - 10.0f) chip = NAN;
    }
    chipC_ = chip;
    const bool noCase = std::isnan(body), blind = guard ? std::isnan(chip) : noCase, docked = s_.docked || dock_.isDocked();
    const uint32_t workLimit = guard ? cfg_.blindWorkMs : cfg_.cameraWorkMs;
    if (docked && !comfortDocked_) restTold_ = false;   // put away: nobody waits for the end of this rest
    comfortDocked_ = docked;
    if (noCase || body < cfg_.hotC - cfg_.hotHysteresisC) warm_ = false;
    if (work) warmLeftMs_ -= std::min(warmLeftMs_, dt);
    cameraWork_ = work ? std::min(cameraWork_ + std::min(dt, cfg_.cameraWorkMs) * 2u, cfg_.cameraWorkMs * 2u)
                       : cameraWork_ - std::min(cameraWork_, dt);   // in half milliseconds
    restLeft_ -= std::min(restLeft_, std::min(dt, cfg_.cameraRestMs) * (dock_.isDocked() ? 1u : 2u));
    const CameraRest was = rest_;
    switch (rest_) {
      case CameraRest::Case:
        if (noCase) startClockRest();   // the reading was lost while it was hot: not cool by that
        else if (body < cfg_.hotC - cfg_.hotHysteresisC) rest_ = CameraRest::None;
        else if (!restLeft_ && body < cfg_.hotC + cfg_.warmMarginC) {
          rest_ = CameraRest::None;
          warm_ = true;
          warmLeftMs_ = cfg_.warmWorkMs;
        }
        break;
      case CameraRest::Chip:
        if (guard && blind) startClockRest();
        else if (chip < cfg_.chipHotC - cfg_.chipHysteresisC || (!restLeft_ && !(chip >= (guard ? cfg_.chipMaxC : cfg_.chipHotC))))
          rest_ = CameraRest::None;
        else if (guard && work) restLeft_ = cfg_.cameraRestMs * 2u;   // the rest begins after the work
        else if (guard && !restLeft_ && !oneRead_ && chip < cfg_.chipOnceC) {
          // Still warm after a whole rest: the camera is not what heats it (the sun, a sensor that reads high). Never to read
          // again would be worse than one read.
          oneRead_ = true;
          if (readWaits_ && !prefs_.quietMode) io_.prompt(Prompt::CameraRested);   // not "it has cooled"
          readWaits_ = restTold_ = false;
        }
        break;
      case CameraRest::Clock:
        if (!restLeft_) {
          rest_ = CameraRest::None;
          cameraWork_ = 0;
        }
        break;
      default: break;
    }
    if (rest_ == CameraRest::None && !holdCamera()) {
      if (body >= cfg_.hotC && (!warm_ || !warmLeftMs_ || body >= cfg_.hotC + cfg_.warmMarginC)) {
        rest_ = CameraRest::Case;
        restLeft_ = cfg_.cameraRestMs * 2u;
        warm_ = false;
      } else if (chip >= (guard && read_ == ReadState::Idle && !liveOn_ ? cfg_.chipMaxC : cfg_.chipHotC)) {
        startChipRest();   // closed case, nothing running: it cools as soon as no read could start
      } else if (blind && cameraWork_ >= workLimit * 2u) {
        startClockRest();
      }
    }
    if (was == CameraRest::None && rest_ != was) {
      // Closed case: the limit is low and often passed; only somebody whose work it ends hears of it (or who asks, refuseHeavy).
      const bool cut = (liveOn_ && !livePaused_) || read_ == ReadState::GlassAim || read_ == ReadState::GlassCapture ||
                       read_ == ReadState::Seek;
      restTold_ = !prefs_.quietMode && (guard && rest_ != CameraRest::Case ? cut : work || !docked);
      if (restTold_) io_.prompt(restPrompt());
    } else if (was != CameraRest::None && rest_ == CameraRest::None) {
      if (restTold_ && !prefs_.quietMode)   // "it has cooled" only when that was measured
        io_.prompt(was == CameraRest::Clock || warm_ ? Prompt::CameraRested : Prompt::Cooled);
      restTold_ = readWaits_ = oneRead_ = false;
    }
    // Somebody was refused a single read: it may start again long before the live look does.
    if (readWaits_ && rest_ == CameraRest::Chip && chip < cfg_.chipMaxC - 1.0f) {
      if (!prefs_.quietMode) io_.prompt(Prompt::Cooled);
      restTold_ = readWaits_ = false;
    }
  }

  void startChipRest() {
    rest_ = CameraRest::Chip;
    restLeft_ = cfg_.cameraRestMs * 2u;
  }

  void startClockRest() {
    rest_ = CameraRest::Clock;
    restLeft_ = cfg_.cameraRestMs * 2u;
  }

  Prompt restPrompt() const { return rest_ == CameraRest::Clock ? Prompt::CameraResting : Prompt::Cooling; }

  // Closed case, in the station: the cell warms by the charge alone, so nothing that keeps the camera on. Each has its own word.
  bool refuseDocked(Prompt p, uint32_t nowMs) {
    if (!cfg_.chipGuard || !dock_.isDocked()) return false;
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    if (!prefs_.quietMode) io_.prompt(p);
    return true;
  }
  // Continuous camera work has to end now (closed case: too warm, or put into the station).
  bool mustEnd() const { return cfg_.chipGuard && (cameraResting() || dock_.isDocked()); }

  // Camera work while the camera rests, and camera or agent work in the survival mode: refused, with the reason.
  // `single`: one picture somebody asked for; in a closed case only chipMaxC (or no believable reading) stops it.
  bool refuseHeavy(bool camera, uint32_t nowMs, bool single = false) {
    if (!survival_ && !(camera && (cameraBlocked() || (!single && cameraResting())))) {
      if (camera && oneRead_ && chipC_ >= cfg_.chipMaxC) {   // this is the one read; then a whole rest again
        oneRead_ = false;
        restLeft_ = cfg_.cameraRestMs * 2u;
      }
      return false;
    }
    if (!survival_ && rest_ == CameraRest::None) startChipRest();   // too warm at the end of other work: it starts to cool now
    readWaits_ = readWaits_ || (cfg_.chipGuard && single && !survival_);
    playTacton(haptics::TactonId::ReadFailed, nowMs);
    if (!prefs_.quietMode) {
      io_.prompt(survival_ ? Prompt::SurvivalRefused : restPrompt());
      if (!survival_) restTold_ = true;   // somebody waits: the end of the rest is told, also in the station
    }
    return true;
  }

  // ---------------- power and link ----------------
  // Battery: USB is seen on every reading; the charge only on resting readings (CellGauge.h). The low warning
  // keeps its rule (three low resting readings in a row), the survival mode follows the gauge's median.
  void power(uint32_t nowMs) {
    // Loads that sag the cell and leave it recovering for a while: camera, upload, speaker, servo, network.
    const bool heavy = (read_ != ReadState::Idle && read_ != ReadState::LiveWait) || camera_ || s_.drumMoving ||
                       s_.audioBusy || s_.netBusy || sos_ == SosState::Sending || lateSending_ ||
                       linkState_ == LinkState::WaitPing;
    if (heavy) {
      lastLoadMs_ = nowMs;
      loadSeen_ = true;
    }
    if (!s_.cellFresh) return;
    // Charging lifts the cell's voltage: no estimate from it. A station that does not charge leaves a resting voltage.
    usb_ = (dock_.isDocked() && !chargeWatch_.stalled()) || s_.cellMv < cfg_.usbBelowMv;
    if (usb_) {
      lowCount_ = 0;
      low_ = false;
      gauge_.reset();
      if (survival_) leaveSurvival(nowMs);
      return;
    }
    // Under a load (the motor only while it runs) or while the cell recovers from one: a sag, not the charge.
    if (heavy || lastDrive_ > 0 || (loadSeen_ && uint32_t(nowMs - lastLoadMs_) < cfg_.cellSettleMs)) return;
    gauge_.add(s_.cellMv);
    if (!low_) {
      lowCount_ = s_.cellMv < cfg_.lowBatteryMv ? uint8_t(lowCount_ + 1u) : uint8_t(0);
      if (lowCount_ >= 3u) {   // three readings in a row: a WiFi burst sag is not a flat cell
        low_ = true;
        lastLowWarnMs_ = nowMs;
        event(protocol::BleEvent::LowBattery, 0);
        io_.prompt(Prompt::BatteryLowWarn);
      }
    } else if (s_.cellMv > cfg_.lowBatteryClearMv) {
      low_ = false;
      lowCount_ = 0;
    } else if (uint32_t(nowMs - lastLowWarnMs_) >= cfg_.lowBatteryRepeatMs) {
      lastLowWarnMs_ = nowMs;
      event(protocol::BleEvent::LowBattery, 0);
      io_.prompt(Prompt::BatteryLowWarn);
    }
    if (!gauge_.ready()) return;
    const uint8_t pct = gauge_.percent();
    if (!survival_ && pct <= cfg_.survivalPct) enterSurvival(nowMs);
    else if (survival_ && pct >= cfg_.survivalExitPct) leaveSurvival(nowMs);
    if (cellTell_) {   // just lifted out of the station: also in quiet mode, falls and SOS live on this cell
      cellTell_ = false;
      if (!low_ && !survival_ && pct <= cfg_.survivalExitPct) io_.prompt(Prompt::BatteryLowWarn);
    }
  }

  // SOS survival mode: what is left of the cell goes to the safety functions. Camera reads, light checks,
  // seeking, the floor scan, the agent (voice and menu questions, reminder words) and the sound watch are
  // off; fall detection, the READ+STOP SOS (also over Wi-Fi), status, repeat and the haptic clock stay.
  // The sketch also parks the camera and lowers the CPU clock (survival(), cpuMhz()).
  void enterSurvival(uint32_t nowMs) {
    survival_ = true;
    endNav(nowMs);   // the receiver or Bluetooth would use up what the fall alarm and the SOS need
    glassOffer_ = false;
    cancelCalibration(false, nowMs);
    if (cfg_.soundWatch && cfg_.micPresent) io_.setSoundWatch(false);   // the stored choice is kept
    io_.prompt(Prompt::SurvivalOn);   // also in quiet mode: what still works matters
  }

  void leaveSurvival(uint32_t nowMs) {
    (void)nowMs;
    survival_ = false;
    if (cfg_.soundWatch && cfg_.micPresent) io_.setSoundWatch(true);
    if (!prefs_.quietMode) io_.prompt(Prompt::SurvivalOff);
  }

  // Something runs: no rest, no restart.
  bool working() const {
    return read_ != ReadState::Idle || sosLocate_ || s_.audioBusy || s_.netBusy || s_.drumMoving || player_.busy() ||
           clock_.active() || tapOn_ || sos_ != SosState::Idle || menuOpen_ || practice_ ||
           linkState_ != LinkState::Idle || pendHead_ < pendCount_ ||
           fall_.state() != health::FallState::Idle || pointerOn_ || pointerPending_ ||
           glassGuidePending_ || pendingSound_ != 0 || remindFetch_ || calib_ != CalibPhase::Off || liveOn_ ||
           ring_ == Ring::On;
  }
  bool restartHeld(uint32_t nowMs) const {
    const bool phoneDue = sosStarted_ && !sosTaken_ && !phoneAnswered_ && phoneSos_ == PhoneSos::Delivered && s_.phoneConnected;
    return working() || nav_ != Nav::Off || lateSending_ || keys_.read || keys_.stop || (helpOpen_ && uint32_t(nowMs - helpAskedMs_) < agent::kHelpAnswerMs) ||
           (phoneDue && uint32_t(nowMs - phoneSosAtMs_) <= kPhoneSosResultMs);
  }

  // CPU clock the sketch should run at. Fast for any key, wrist motion or job, and while the sound watch
  // classifies (it needs 240 MHz); slow when nothing happened for cpuIdleMs, at once when the band is off the
  // wrist or hot and idle, and in the survival mode except while an SOS is on its way.
  void cpuStep(uint32_t nowMs) {
    const sensors::Vec3f b = att_.gyroBiasDps();
    const float gx = s_.gxDps - b.x, gy = s_.gyDps - b.y, gz = s_.gzDps - b.z;
    const bool turning = std::sqrt(gx * gx + gy * gy + gz * gz) > cfg_.motionGyroDps;
    const bool moved = activity_.active() || turning;
    if (moved) lastMoveMs_ = nowMs;
    const bool dockEvent = cfg_.chipGuard && dockCue_ && dockCueMs_ == nowMs;   // put in or taken out: it may have been asleep
    const bool user = keys_.read || keys_.stop || (moved && !coolingDown()) || dockEvent;
    const bool work = working();
    const bool watching = cfg_.soundWatch && cfg_.micPresent && !survival_;
    if (user || work || watching) lastBusyMs_ = nowMs;
    const bool woken = keys_.read || keys_.stop || dockEvent || work || watching || nav_ != Nav::Off || navPhone_;
    if (woken || !restAllowed()) rested_ = false;
    if (woken || (user && !rested_)) quietFromMs_ = nowMs;
    else if (restAllowed() && uint32_t(nowMs - quietFromMs_) >= idleMs()) rested_ = true;
    if (keys_.read || keys_.stop || work || watching) lastWorkMs_ = nowMs;
    if (helpOpen_ && uint32_t(nowMs - helpAskedMs_) >= agent::kHelpAnswerMs) helpOpen_ = false;
    if (restartHeld(nowMs)) heldAtMs_ = nowMs;
    if (cameraWanted() && read_ != ReadState::Idle) cameraUsedMs_ = nowMs;
    cameraHeld_ = uint32_t(nowMs - cameraUsedMs_) < cfg_.cameraHoldMs;
    setupSeen_ = setupWindowOpen(nowMs);
    if (survival_ || lateSending_) {   // fast while there is an alarm to send: a TLS handshake must not keep the processor busy for
      // seconds, and the clock is not switched at each quick try. Between two slow ones, a minute apart, it is slow again.
      cpuMhz_ = sos_ != SosState::Idle || lateSending_ ? cfg_.cpuHighMhz : cfg_.cpuLowMhz;
      return;
    }
    if (cfg_.chipGuard) {   // a moving wrist keeps Wi-Fi, not the fast clock
      const uint32_t since = uint32_t(nowMs - lastWorkMs_);
      cpuMhz_ = since && (!worn_ || cameraResting() || since >= cfg_.cpuIdleMs) ? cfg_.cpuLowMhz : cfg_.cpuHighMhz;
      return;
    }
    const bool idle = !(user || work || watching);
    cpuMhz_ = idle && (!worn_ || cameraResting() || uint32_t(nowMs - lastBusyMs_) >= cfg_.cpuIdleMs) ? cfg_.cpuLowMhz
                                                                                           : cfg_.cpuHighMhz;
  }

  // ---------------- read trace (Deney B) ----------------
  void closeTrace(ReadResult r, uint32_t nowMs) {
    if (!traceOpen_) return;
    traceOpen_ = false;
    trace_.result = r;
    trace_.doneMs = nowMs;
    traceDone_ = trace_;
    traceReady_ = true;
  }

  // ---------------- vibration calibration (AdaptiveHaptics.h PerceptionStaircase) ----------------
  // Seated, once: a single pulse at the staircase level after a 1.2-2.0 s random wait; READ (tap) = felt,
  // STOP (tap) = not felt, no answer in 5 s = not felt; a long press cancels, the SOS chord always works.
  // Pulses are the raw motor drive (no profile scale, no floor): the threshold is in the same permille units
  // the AdaptiveTactonOutput maps tactons onto (floor = 1.5 x threshold). Stored via savePrefs().
  void startCalibration(uint32_t nowMs) {
    if (read_ != ReadState::Idle || survival_ || sos_ != SosState::Idle ||
        fall_.state() == health::FallState::PreAlarm) {
      playTacton(haptics::TactonId::ReadFailed, nowMs);
      if (survival_ && !prefs_.quietMode) io_.prompt(Prompt::SurvivalRefused);
      return;
    }
    menuOpen_ = false;
    dropPending(nowMs);
    pointer_.stop();
    pointerOn_ = pointerPending_ = glassGuidePending_ = false;
    clock_.stop();
    player_.stop(nowMs);
    tapOn_ = false;
    obstacleDrive_ = 0;
    stair_ = haptics::PerceptionStaircase{};
    calib_ = CalibPhase::Intro;
    calibAtMs_ = nowMs;
    io_.stopAudio();
    io_.prompt(Prompt::CalibStart);
  }

  void calibStep(uint32_t nowMs) {
    switch (calib_) {
      case CalibPhase::Off:
        return;
      case CalibPhase::Intro:   // after the spoken instructions
        if (s_.audioBusy || uint32_t(nowMs - calibAtMs_) < kCalibIntroMs) return;
        scheduleCalibPulse(nowMs);
        return;
      case CalibPhase::Wait:
        if (int32_t(nowMs - calibAtMs_) < 0) return;
        calib_ = CalibPhase::Pulse;
        calibLevel_ = stair_.level();
        calibAtMs_ = nowMs + kCalibPulseMs;
        return;
      case CalibPhase::Pulse:
        if (int32_t(nowMs - calibAtMs_) < 0) return;
        calib_ = CalibPhase::Answer;
        calibAtMs_ = nowMs + kCalibAnswerMs;
        return;
      case CalibPhase::Answer:
        if (int32_t(nowMs - calibAtMs_) >= 0) calibAnswer(false, nowMs);   // no answer: not felt
        return;
    }
  }

  void scheduleCalibPulse(uint32_t nowMs) {
    calibSeed_ = calibSeed_ * 1103515245u + 12345u;   // a random wait: the rhythm must not give it away
    calib_ = CalibPhase::Wait;
    calibAtMs_ = nowMs + kCalibGapMs + (calibSeed_ >> 16) % kCalibJitterMs;
  }

  // Keys while calibrating; true = consumed.
  bool calibAction(system::UserAction a, uint32_t nowMs) {
    using system::UserAction;
    const bool asked = calib_ == CalibPhase::Pulse || calib_ == CalibPhase::Answer;
    switch (a) {
      case UserAction::None:
      case UserAction::SosTrigger:   // the chord works as always (dispatchSos ends the calibration)
        return false;
      case UserAction::ReadOrCapture:
      case UserAction::RepeatLastRead:
      case UserAction::HapticClock:
        if (asked) calibAnswer(true, nowMs);
        return true;
      case UserAction::StopAll:
        if (asked) calibAnswer(false, nowMs);
        return true;
      case UserAction::PreWarmCamera:   // no key click: it would be felt as a test pulse
        return true;
      default:   // long READ, long STOP, push-to-talk: cancel
        cancelCalibration(true, nowMs);
        return true;
    }
  }

  void calibAnswer(bool felt, uint32_t nowMs) {
    stair_.answer(felt);
    if (!prefs_.quietMode)   // heard, not felt: the answer was taken
      io_.earcon(system::earconFor(system::WaitCue::Ack, profile_.earconMinHz, profile_.earconMaxHz));
    if (!stair_.done()) {
      scheduleCalibPulse(nowMs);
      return;
    }
    calib_ = CalibPhase::Off;
    tactonOut_.applyCalibration(stair_);
    clockOut_.applyCalibration(stair_);
    cfg_.hapticThresholdPermille = stair_.threshold();
    io_.savePrefs(prefs());
    io_.prompt(stair_.ceilingHit() ? Prompt::CalibWeak : Prompt::CalibSaved);
  }

  void cancelCalibration(bool say, uint32_t nowMs) {
    (void)nowMs;
    if (calib_ == CalibPhase::Off) return;
    calib_ = CalibPhase::Off;
    if (say) io_.prompt(Prompt::CalibCancelled);
  }

  // ---------------- key practice (section 4.22) ----------------
  // The wearer presses, the watch answers with the count of what it took (one vibration a tap, two a double, a long one
  // for a held key) and its own guide sentence, and does nothing else. No new clips: the shared sound pack is full.
  // A real emergency is never practice: the SOS keys start the countdown that STOP cancels; a fall, an alarm or anything
  // the phone starts ends the practice.
  void startPractice(uint32_t nowMs) {
    if (sos_ != SosState::Idle || fall_.state() != health::FallState::Idle || alarmRinging() || nav_ != Nav::Off ||
        calib_ != CalibPhase::Off || read_ != ReadState::Idle)
      return;
    practice_ = true;
    practiceStops_ = 0;
    practiceMs_ = nowMs;
  }

  void endPractice(uint32_t nowMs) {
    practice_ = false;
    hushPractice();
    forgetAnswer();   // the introduction: two taps would say it again
    playTacton(haptics::TactonId::ReadAccepted, nowMs);
    io_.prompt(Prompt::Ready);
  }

  void hushPractice() {   // a press goes on over the introduction or the last explanation
    io_.stopAudio();
    if (read_ != ReadState::AgentPlaying) return;
    read_ = ReadState::Idle;
    load_.release(system::Load::Speech);
  }

  void practiceStep(uint32_t nowMs) {
    if (!practice_) return;
    if (fall_.state() != health::FallState::Idle || alarmRinging() || sos_ != SosState::Idle ||
        (read_ != ReadState::Idle && read_ != ReadState::AgentPlaying)) {
      practice_ = false;   // without a word: what came instead speaks
      if (alarmRinging()) {
        hushPractice();
        cutByRing_ = true;
        ringLockMs_ = nowMs;
      }
      return;
    }
    if (s_.audioBusy || keys_.read || keys_.stop) practiceMs_ = nowMs;
    else if (uint32_t(nowMs - practiceMs_) >= kPracticeIdleMs) endPractice(nowMs);
  }

  void practiceTell(uint8_t pulses, uint16_t onMs, Prompt what, uint32_t nowMs) {
    practiceMs_ = nowMs;
    hushPractice();
    tapPulse_ = haptics::TapPulse{onMs, 160, 1000, pulses};
    tapLevel_ = tactonOut_.map(tapPulse_.intensityPermille, haptics::CueClass::Normal);
    tapStartMs_ = nowMs;
    tapOn_ = true;
    if (what != Prompt::None) io_.prompt(what);
  }

  // True = consumed.
  bool practiceAction(system::UserAction a, uint32_t nowMs) {
    using system::UserAction;
    constexpr uint16_t kShort = 100, kHeld = 400;
    const Prompt hold = cfg_.micPresent ? Prompt::GuideTalk : Prompt::GuideMenu;
    if (a == UserAction::None) return false;
    if (a == UserAction::PreWarmCamera) {   // the key's own click, without waking the camera
      playTacton(haptics::TactonId::KeyClick, nowMs);
      return true;
    }
    if (a != UserAction::StopAll) practiceStops_ = 0;
    switch (a) {
      case UserAction::ReadOrCapture: practiceTell(1, kShort, Prompt::GuideRead, nowMs); break;
      case UserAction::RepeatLastRead: practiceTell(2, kShort, Prompt::GuideRead, nowMs); break;
      case UserAction::HapticClock: practiceTell(3, kShort, Prompt::None, nowMs); break;
      case UserAction::AskVoice:
      case UserAction::SpeakStatus: practiceTell(1, kHeld, hold, nowMs); break;
      case UserAction::CycleVolume: practiceTell(1, kHeld, Prompt::GuideStop, nowMs); break;
      case UserAction::StopAll:
        if (++practiceStops_ >= 2) endPractice(nowMs);
        else practiceTell(1, kShort, Prompt::GuideStop, nowMs);
        break;
      case UserAction::SosTrigger:
        practice_ = false;
        hushPractice();
        forgetAnswer();
        playTacton(haptics::TactonId::SosCountdown, nowMs);
        startSosCountdown(nowMs);
        sosKind_ = agent::SosKind::Manual;
        break;
      default: break;
    }
    return true;
  }

  void link(uint32_t nowMs) {
    if (s_.phoneConnected && !phoneWas_) {
      phoneWas_ = true;
      haveRxSeq_ = false;
      lastStatusMs_ = nowMs;
      event(protocol::BleEvent::Status, 0);
    } else if (!s_.phoneConnected) {
      phoneWas_ = false;
    } else if (uint32_t(nowMs - lastStatusMs_) >= cfg_.statusEveryMs) {
      lastStatusMs_ = nowMs;
      event(protocol::BleEvent::Status, 0);
    }
  }

  void event(protocol::BleEvent e, uint8_t result, int16_t seq = -1) {
    uint8_t p[8];
    protocol::packBleEvent(e, seq >= 0 ? uint8_t(seq) : ++txSeq_, usb_ ? 0u : s_.cellMv, flags(), result, p);
    io_.bleEvent(p);
  }

  static Prompt lightPrompt(system::RoomLightLevel l) {
    switch (l) {
      case system::RoomLightLevel::Dark: return Prompt::LightDark;
      case system::RoomLightLevel::Dim: return Prompt::LightDim;
      case system::RoomLightLevel::Bright: return Prompt::LightBright;
      default: return Prompt::LightVeryBright;
    }
  }

  PocIo& io_;
  PocConfig cfg_{};
  PocSensors s_{};
  system::UserProfileSettings profile_ = system::settingsFor(system::UserProfileKind::Standard);
  system::BlindUserPreferences prefs_{};
  KeyChord chord_{};
  KeyPairDebounce pair_{};
  static constexpr uint32_t kDockCueMs = 2500;   // the longest dock vibration is under 1 s
  system::ChargeFeedback dock_{};
  bool dockCue_ = false;
  ChargeWatch chargeWatch_{};
  bool stallTold_ = false, cellTell_ = false;
  uint32_t stallToldMs_ = 0;
  uint32_t dockCueMs_ = 0;
  KeyPair keys_{};
  system::BlindButtonUx ux_{};
  system::UserAction lastAction_ = system::UserAction::None;
  system::AnswerWait wait_{};
  system::StillnessGate still_{};
  system::CapturePlan plan_{};
  health::FallDetector fall_{};
  sensors::ObstacleRanger ranger_{};
  sensors::ObstacleCue obstacleCue_{};
  sensors::TiltFilter pitch_{};
  MotionActivity activity_{};
  DriveLatch tactonLatch_, clockLatch_;
  haptics::AdaptiveTactonOutput tactonOut_, clockOut_;
  haptics::TactonPlayer player_;
  haptics::StepSequencePlayer clock_;
  system::LoadArbiter load_;
  ReadState read_ = ReadState::Idle;
  UploadTarget target_ = UploadTarget::Read;
  agent::Action pending_[agent::kMaxActions] = {};
  uint8_t pendCount_ = 0, pendHead_ = 0;
  uint32_t listenStartMs_ = 0;
  bool seekPending_ = false;
  uint32_t seekUntilMs_ = 0, seekNextMs_ = 0;
  SosState sos_ = SosState::Idle;
  static constexpr uint8_t kSosResumes = 3;
  agent::SosKind sosKind_ = agent::SosKind::Manual;
  uint8_t sosKept_ = 0, sosResumes_ = 0;
  uint32_t sosId_ = 0;                          // 24 bits; 0 = none
  bool lateOn_ = false, lateSending_ = false;   // the slow phase; a try of it is on its way
  bool lateJoin_ = false;                       // it waits for Wi-Fi, which the rest had switched off
  bool calledOff_ = false;                      // the wearer called this alarm's message off in the app
  uint32_t lateUntilMs_ = 0, lateAtMs_ = 0, lateSentMs_ = 0, lateHeldMs_ = 0;
  bool sosSpokeRetry_ = false, sosUntold_ = false;
  uint8_t sosSends_ = 0;
  enum class PhoneSos : uint8_t { None = 0, Waiting, Delivered, Failed };   // Failed: the phone said SOS_FAILED
  static constexpr uint32_t kPhoneSosGapMs = 300, kPhoneSosWaitMs = 6500;   // written before the event; three heartbeats
  PhoneSos phoneSos_ = PhoneSos::None;
  Prompt sosWhy_ = Prompt::SosFailed;
  static constexpr uint32_t kPhoneSosResultMs = 300000;   // so long after the event SOS_SENT / SOS_FAILED still belong to it
  static constexpr uint32_t kPhoneCancelMs = 45000;       // so long its countdown may run, and be called off
  static constexpr uint32_t kPhoneStaleMs = 660000;       // it keeps a result for a lost link: countdown + 5 min + 5 min
  static constexpr uint32_t kKeyAnswerMs = 5000;          // STOP_ALL this soon after the STOP key is the answer to it
  bool phoneTold_ = false, failTold_ = false;   // said: "telefona gönderildi"; "gönderilemedi"
  bool sosStarted_ = false, sosTaken_ = false, phoneAnswered_ = false;   // the event went out; the server has it; 23 or 24 came
  bool sosOnLink_ = false, prevDue_ = false;    // this alarm's event left on the link; an earlier one has had no result
  uint32_t prevMs_ = 0, keyStopMs_ = 0;
  bool keyStop_ = false, keyStopTold_ = false;  // stopAll() here, and the phone may answer it; "iptal edildi" was said
  uint8_t sosReq_ = 0;                          // number of the last request to the server (onSosResult)
  bool helpOpen_ = false;                       // "Acil yardım mı istiyorsun?" was asked (onAgentReply)
  uint32_t helpAskedMs_ = 0, heldAtMs_ = 0;     // heldAtMs_: the last moment that forbade a restart (mayRestart)
  uint32_t phoneSosAtMs_ = 0;
  uint32_t sosUntilMs_ = 0, sosTickMs_ = 0, sosSentAtMs_ = 0, sosRetryAtMs_ = 0, sosDeadlineMs_ = 0;
  bool setupOpen_ = false;
  enum class LinkState : uint8_t { Idle = 0, WaitWifi, WaitPing, AfterSos };
  LinkState linkState_ = LinkState::Idle;
  uint32_t linkDeadlineMs_ = 0;
  bool menuOpen_ = false;
  uint8_t menuIdx_ = 0;
  uint32_t menuLastMs_ = 0;
  uint32_t setupUntilMs_ = 0;
  bool started_ = false, haveImu_ = false, camera_ = false, hapticLoad_ = false, drumLoad_ = false;
  bool haveAnswer_ = false, lastReadViaPhone_ = false;
  bool usb_ = false, low_ = false, phoneWas_ = false, tofFault_ = false;
  bool haveRxSeq_ = false, obstacleUrgent_ = false, stale_ = false;
  haptics::TactonId routeCue_ = haptics::TactonId::None;   // the last direction the phone asked for
  static constexpr uint32_t kSpeechLostMs = 2000;
  bool speechLost_ = false;                                // an answer is "spoken", but nothing sounds (speechStep)
  uint32_t speechLostMs_ = 0;
  uint8_t lastRxSeq_ = 0, txSeq_ = 0, lowCount_ = 0;
  uint16_t magMg_ = 1000, obstacleDrive_ = 0;
  uint32_t lastStepMs_ = 0, lastImuMs_ = 0, previewAskedMs_ = 0, captureAskedMs_ = 0;
  uint32_t obstacleUntil_ = 0, staleSince_ = 0, lastLowWarnMs_ = 0, lastStatusMs_ = 0;
  // glass / Taptic
  sensors::AttitudeFilter att_{};
  sensors::ArmGesture arm_{};
  sensors::SpeechEnd speechEnd_{};
  bool armShow_ = false;     // the double turn came with the arm up: reads once it is still
  static constexpr uint8_t kWakeLevels = 30;   // 0.6 s: about what is said between the name and its recognition
  bool wakeStart_ = false;   // this question was started by the voice
  bool armListen_ = false;   // the running recording was started by the arm: SpeechEnd ends it
  haptics::HapticPointer pointer_{};
  agent::GlassTargets glassTargets_{};
  sensors::Mat3f pose_[agent::kGlassMaxFrames] = {};
  float frameAz_[agent::kGlassMaxFrames] = {};
  float frameEl_[agent::kGlassMaxFrames] = {};
  static constexpr float kScanPoseDriftDeg = 6.0f;   // pose at request vs at the frame
  char poseHdr_[256] = {};
  char cameraHdr_[40] = {};
  uint8_t scanFrames_ = 0;
  uint32_t scanStartMs_ = 0, lastFrameMs_ = 0, glassOfferUntilMs_ = 0;
  bool glassOffer_ = false, glassGuidePending_ = false, pointerPending_ = false, pointerOn_ = false;
  uint8_t heard_ = 0, pendingSound_ = 0;   // SoundAlert values
  enum class Ring : uint8_t { Off = 0, On, Snoozed };
  AlarmClock alarms_;
  Ring ring_ = Ring::Off;
  bool ringHeld_ = false, alarmMissed_ = false;
  static constexpr uint32_t kNoClockMs = 120000;   // Wi-Fi and the time server get this long after the start
  uint32_t beganMs_ = 0;
  bool clockTold_ = false;
  int32_t ringSpec_ = 0;
  uint8_t ringRound_ = 0;
  uint32_t ringAtMs_ = 0;        // On: when this round ends; Snoozed: when it rings again
  uint32_t ringPulseAtMs_ = 0, ringSayAtMs_ = 0, ringLastMs_ = 0;
  static constexpr uint8_t kRingRounds = 3;
  static constexpr uint32_t kRingForMs = 60000, kRingEveryMs = 2500, kRingSayMs = 20000;
  uint32_t remindDueMs_[agent::kReminderSlots] = {};
  uint8_t remindCount_ = 0;
  bool remindFetch_ = false;
  uint32_t remindFetchUntilMs_ = 0;
  static constexpr uint32_t kUpdateMaxMs = 600000;    // then the load is given up; no alarm may be due before
  uint32_t updateSinceMs_ = 0, pulseSinceMs_ = 0, locateSinceMs_ = 0;
  bool sosLocate_ = false;
  // walking route
  enum class Nav : uint8_t { Off = 0, Locate, Walk };
  static constexpr uint32_t kNavWantMs = 20000, kNavTickMs = 5000, kNavPatienceMs = 15000, kNavReplyMs = 45000, kNavAgainMs = 25000;
  static constexpr uint32_t kNavLostMs = 600000;   // no good position for this long: the way is over
  Nav nav_ = Nav::Off;
  bool navAsk_ = false, navNew_ = false;       // a request is due; it is (or the running one is) the first for this destination
  bool navPhone_ = false, navWanted_ = false;  // Bluetooth is on for the phone's position; the phone was asked for it
  bool navHaveFix_ = false, navTell_ = false;  // navTell_: arrived, the name is still to be said
  bool navTold_ = false;     // why there is no new way was said
  uint32_t navStepMs_ = 0;
  uint32_t navSinceMs_ = 0, navTickMs_ = 0, navAskedMs_ = 0, navWantMs_ = 0, navFixMs_ = 0, navEndMs_ = 0;
  walk::Fix navFix_{};
  walk::WalkGuide guide_{};
  MotorSpot motorSpot_ = MotorSpot::Main, tapSide_ = MotorSpot::Main;
  uint8_t navSides_ = 0;   // showSides(): 3 left, 2 right, 1 pause, 0 done
  uint32_t navSideMs_ = 0;
  bool restartPending_ = false;
  static constexpr uint32_t kRemindFetchMs = 12000;   // the words must come before the moment has passed
  uint32_t heardAtMs_ = 0, pendingSoundMs_ = 0, soundCalmUntilMs_ = 0;
  static constexpr uint32_t kSoundCalmMs = 2000;   // no sound code right after a scan answer
  haptics::TapPulse tapPulse_{};
  uint16_t tapLevel_ = 0;
  uint32_t tapStartMs_ = 0;
  bool tapOn_ = false;
  // wear, comfort, battery, CPU, trace, calibration (11 Dec 2026)
  health::WearFitMonitor wear_{};
  bool worn_ = true, survival_ = false, loadSeen_ = false;
  CameraRest rest_ = CameraRest::None;
  uint32_t comfortMs_ = 0, cameraWork_ = 0, restLeft_ = 0;   // the last two in half milliseconds
  TempWatch skinWatch_, caseWatch_;
  float chipC_ = NAN;          // the processor's temperature as comfortStep believes it
  TempWatch chipWatch_{};
  uint32_t lastMoveMs_ = 0, lastWorkMs_ = 0, cameraUsedMs_ = 0;
  bool readWaits_ = false, oneRead_ = false, cameraHeld_ = true;
  bool warm_ = false, restTold_ = false, comfortDocked_ = false;   // warm_: a whole rest did not cool the case
  uint32_t warmLeftMs_ = 0;       // camera work still allowed in a warm case
  CellGauge gauge_{};
  uint32_t lastLoadMs_ = 0, lastBusyMs_ = 0, quietFromMs_ = 0;
  bool rested_ = false;
  bool setupSeen_ = false;
  uint16_t lastDrive_ = 0, cpuMhz_ = 240;
  ReadTrace trace_{}, traceDone_{};
  bool traceOpen_ = false, traceReady_ = false, readWas_ = false, bothWas_ = false, keyRead_ = false;
  uint32_t readDownMs_ = 0;
  static constexpr uint32_t kTracePressMaxMs = 3000;   // key edge -> read start (double-tap window, holds)
  enum class CalibPhase : uint8_t { Off = 0, Intro, Wait, Pulse, Answer };
  haptics::PerceptionStaircase stair_{};
  CalibPhase calib_ = CalibPhase::Off;
  uint16_t calibLevel_ = 0;
  uint32_t calibAtMs_ = 0, calibSeed_ = 0x2545F491u;
  // key practice (1 Jan 2027)
  bool practice_ = false, cutByRing_ = false;
  uint32_t ringLockMs_ = 0;
  uint8_t practiceStops_ = 0;
  uint32_t practiceMs_ = 0;
  static constexpr uint32_t kPracticeIdleMs = 30000, kRingLockMs = 1500;
  static constexpr uint32_t kCalibIntroMs = 1500, kCalibPulseMs = 150, kCalibAnswerMs = 5000;
  static constexpr uint32_t kCalibGapMs = 1200, kCalibJitterMs = 800;
  // live look / panel guide (16 Dec 2026)
  // Warning before the speech of an urgent frame (a step, stairs, an open door, a pole): the vehicle horn's "— — —".
  // An alarm-family tacton: strong, felt in quiet mode and off the wrist, never cut by the camera or the clock;
  // the speech after it says what, as in the rest of the family (TactonHaptic.h).
  // NOTE: the same pattern as a recognised car horn (SoundAlert::CarHorn); a tacton of its own is an open design point.
  static constexpr haptics::TactonId kLiveWarning = haptics::TactonId::AlertHorn;
  // A frame's answer later than this is a failed step: PocNet waits 30 s for the reply head after the frame is sent
  // (kReplyMs), plus the TLS connection; the runtime never gives up before the network task would.
  static constexpr uint32_t kLiveReplyMs = 35000;
  static constexpr uint32_t kLiveDeferMs = 5000;      // camera held back this long: a failed step
  static constexpr uint32_t kLiveWatchGapMs = 1000;   // sound watch between live frames: next frame this far away
  static constexpr uint32_t kWatchAfterCameraMs = 3000;   // sound watch when idle: camera rested this long
  bool liveDeferring_ = false;
  uint32_t liveDeferSinceMs_ = 0;
  bool liveOn_ = false, livePaused_ = false, liveDone_ = false;
  int16_t liveMode_ = agent::kLiveLook;
  uint8_t liveFails_ = 0, liveDir_ = 0;
  uint16_t liveNextMs_ = agent::kLiveNextCarefulMs;
  uint32_t liveStartMs_ = 0, liveNextAt_ = 0, liveAskedMs_ = 0;
};

}  // namespace rehber::poc
