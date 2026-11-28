#pragma once
#include <atomic>
namespace rehber_v10 {
// Called only by the capture worker, except requestCancel(). Uses the existing
// IDF bus created by Wire; never installs/deletes that shared bus.
void cameraSccbBeginRequest();
void cameraSccbCancel();
bool cameraSccbCancelled();
bool cameraSccbFailed();
bool cameraSccbCleanup();
}
