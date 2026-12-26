#pragma once
#include "../../poc/PocRuntime.h"
#include "PocNet.h"
// Wireless update of the module watch (poc/FirmwareUpdate.h, TELEFONSUZ_AJAN.md section 4.19): the free program slot,
// the signature check and the trial start. Without REHBER_POC_OTA every call does nothing. NOT TRIED ON A BOARD.
namespace poc_update {

bool available();        // built with the public key, two slots in the flash
// Network task: POST /v1/firmware into the free slot. True: the next start runs the new program, on trial.
bool load(const poc_net::Meta& m, poc_net::CancelFn cancelled);

// Loop task. `parts`: a bit for each part that answered at boot; stored before the restart and compared by the trial.
void begin(uint32_t nowMs);
void restart(uint8_t parts);
bool onTrial();
void serverAnswered();
bool step(uint32_t nowMs, uint8_t parts, bool quiet);   // true: the trial failed, goBack() now
void goBack();                                          // the old program, with a restart

}  // namespace poc_update
