#pragma once
#include <Arduino.h>
#include "../../poc/AgentLink.h"
// Everything the wristband keeps between power cycles: one agent::StoredSettings in NVS (Preferences
// namespace "rehber"), written by the phone's first setup over BLE and by preference changes (keys, BLE
// commands, the agent). A field group that was never saved comes from Config.h / ConfigPrivate.h, so a
// developer build without a phone still works; once the phone has saved a group, NVS wins.
//
// Threads: the loop task owns the settings (the only writer, reads without locking). Every write on the
// loop task and every read on the network task happens between lock() and unlock().
// Secrets (Wi-Fi passwords, token, CA) are never logged.
namespace poc_settings {

using Settings = rehber::poc::agent::StoredSettings;

// Loads NVS, falling back per group to the build defaults. Returns the number of groups found in NVS.
uint8_t begin();
Settings& get();
void lock();
void unlock();
// Whole settings -> NVS (after a setup merge). False if any group failed to write.
bool save();
// Preference fields only (profile, fall mode, quiet, volume, rate, obstacle, cloud, wrist, sound watch,
// sound mask, answer speed); skips the flash write when nothing changed since the last save.
bool savePrefs();

// Sound recognition mask (docs/architecture/SES_TANIMA.md section 3; bit = SoundAlert value - 1): its own
// NVS key "snd" (uint16) in the same namespace, agent::kSoundMaskDefault while absent. StoredSettings has no
// field for it, so a phone setup leaves it alone; RehberPoc.ino sets it back to the default after a factory reset. Loop
// task only; set() is written by the next savePrefs() / save().
uint16_t soundMask();
void setSoundMask(uint16_t mask);

// Answer speed (TELEFONSUZ_AJAN.md section 4.11, agent "speed=fast|careful", sent as "spd"): its own NVS key "spd"
// (uint8, 1 = fast) in the same namespace, like the sound mask, so the packed "prefs" layout stays as it is. Absent =
// careful. A phone setup leaves it alone; RehberPoc.ino sets it back to careful after a factory reset. Loop task
// only; set() is written by the next savePrefs() / save().
bool fastAnswers();
void setFastAnswers(bool fast);

// The haptic driver's auto-calibration (LRA build, PocHaptic): its own NVS key "hcal" in the same namespace, not part
// of the setup groups above (a factory reset by the phone keeps it: it belongs to the actuator, not to the user).
// Exactly len bytes; false = none stored, a different length, or NVS unavailable. Loop task only.
bool loadHapticCal(uint8_t* out, size_t len);
bool saveHapticCal(const uint8_t* in, size_t len);

// The wearer's vibration threshold from the PerceptionStaircase calibration (PocRuntime, permille of the motor
// drive): its own NVS key "hthr" (uint16). 0 = never calibrated (the factory default applies). It belongs to the
// wearer but is not part of the phone's setup groups, so a phone setup keeps it. Loop task only.
uint16_t loadHapticThreshold();
bool saveHapticThreshold(uint16_t permille);

// A factory reset (firmware/poc/FactoryWipe.h): every key of the wearer is deleted, also the ones outside the setup groups
// (alarms, vibration threshold, sound mask, answer speed), then the settings in memory are written. A power cut in between
// leaves a mark, and begin() finishes the deleting at the next boot. The motor's calibration "hcal" stays (it belongs to
// the part) and so does "sos" (an alarm being sent ends by itself).
bool resetAndSave();

// An SOS that is being sent (PocRuntime keepSos record): its own NVS key "sos", outside the setup groups, so a reset in
// the middle does not lose the alarm. 0 = none (the key is removed). Loop task only.
uint32_t keptSos();
bool keepSos(uint32_t record);

// The server that knows the number of an SOS (poc_net::sosIdServer): its own NVS key "sid", written when it changes. An SOS
// may come before the first reply after a power-on, and only such a server gets the slow tries. Loop task only.
uint32_t sosIdServer();
void keepSosIdServer(uint32_t mark);

// The alarms (TELEFONSUZ_AJAN.md section 4.17): their own NVS key "alm", outside the setup groups, written after every
// change and when one rings. An unknown length or version reads as none. Loop task only.
void loadAlarms(rehber::poc::AlarmTable& out);
bool saveAlarms(const rehber::poc::AlarmTable& t);

// The reminders over a restart on purpose (PocRuntime::beforeRestart): key "rem". take = read and clear. Loop task only.
void takeReminders(rehber::poc::agent::ReminderNote& out);
bool keepReminders(const rehber::poc::agent::ReminderNote& n);

// The next boot starts in setup mode (Bluetooth on, camera off): RehberPoc.ino. take = read and clear.
bool takeSetupBoot();
bool setSetupBoot();

}  // namespace poc_settings
