// REHBER ses paketi testi: LittleFS'teki /prompts.rpk'yi kartın kendisinde okur, her sesi çözer ve çalar.
// Ayrı bir sketch: RehberPoc'a dokunmaz, NVS'e yazmaz. Çıplak ESP32-CAM yeter; hoparlör gerekmez
// (GPIO2'deki PWM boşta da güvenli; v82 kartında PAM8403 takılıysa sesler duyulur).
//   1. Okuma ve çözme: her girdi firmware/poc/PromptPack.h ile ayrıştırılır, ses PSRAM'e okunur, CRC-32'si
//      alınır ve libhelix ile baştan sona çözülür (PocAudio::playMp3 ile aynı döngü, ring yerine sayaç).
//   2. Çalma: RehberPoc'un PocAudio'su değiştirilmeden derlenir (PocAudioLink.cpp) ve her sesi sırayla çalar.
//      İstekten susmaya kadar geçen süre sesin süresiyle karşılaştırılır: okuma ya da çözme gerçek zamana
//      yetişmezse çalma uzar.
// Satırlar scripts/hardware/prompt_pack_board_check.py ile paketin bilgisayardaki kopyasıyla karşılaştırılır.
// Seri komutlar (115200): "r" testi baştan koşar, "p N" yalnız N. sesi çalar.
#include <Arduino.h>
#include <LittleFS.h>
#include <esp_heap_caps.h>
#include "mp3dec.h"   // libhelix-mp3 inside the esp32 core, as in PocAudio.cpp
#include "../../poc/PromptPack.h"
#include "../../poc/PocRuntime.h"
#include "../RehberPoc/PocAudio.h"

namespace pack = rehber::poc::pack;
namespace board = rehber::poc::espcam;
using rehber::poc::Prompt;

constexpr uint8_t CH_AUDIO = 2;           // RehberPoc.ino: LEDC channel 2, GPIO2
constexpr size_t kMaxClip = 96 * 1024;    // PocAudio.cpp kMaxClip
constexpr uint32_t kRate = 16000;

static int16_t pcm[MAX_NCHAN * MAX_NGRAN * MAX_NSAMP];
static bool fsOk = false, audioOk = false;

// Before the first function: the Arduino builder puts its generated prototypes there.
struct Decoded {
  uint32_t frames = 0, out = 0, errors = 0, underflows = 0, sr = 0;
  int32_t peak = 0;
  uint8_t ch = 0;
};

uint32_t crc32(const uint8_t* p, size_t n) {   // IEEE 802.3, the same value as Python's zlib.crc32
  uint32_t c = 0xFFFFFFFFu;
  while (n--) {
    c ^= *p++;
    for (int k = 0; k < 8; ++k) c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
  }
  return ~c;
}

// PocAudio::playMp3's loop; counts the 16 kHz samples it would push into the ring instead of pushing them.
Decoded decode(uint8_t* data, size_t len) {
  Decoded d;
  HMP3Decoder dec = MP3InitDecoder();
  if (!dec) {
    d.errors = 1;
    return d;
  }
  uint8_t* p = data;
  int left = int(len);
  uint64_t inCount = 0, outCount = 0;
  while (left > 0) {
    const int off = MP3FindSyncWord(p, left);
    if (off < 0) break;
    p += off;
    left -= off;
    const int err = MP3Decode(dec, &p, &left, pcm, 0);
    if (err == ERR_MP3_INDATA_UNDERFLOW) break;
    if (err == ERR_MP3_MAINDATA_UNDERFLOW) {
      ++d.underflows;
      continue;
    }
    if (err != ERR_MP3_NONE) {
      ++d.errors;
      if (left > 0) {
        ++p;
        --left;
      }
      continue;
    }
    MP3FrameInfo fi;
    MP3GetLastFrameInfo(dec, &fi);
    ++d.frames;
    const int ch = fi.nChans > 1 ? 2 : 1;
    d.ch = uint8_t(ch);
    d.sr = fi.samprate > 0 ? uint32_t(fi.samprate) : 0;
    const uint32_t sr = d.sr ? d.sr : kRate;
    for (int i = 0; i + ch - 1 < fi.outputSamps; i += ch) {
      const int32_t s = ch == 2 ? (int32_t(pcm[i]) + pcm[i + 1]) / 2 : pcm[i];
      const int32_t a = s < 0 ? -s : s;
      if (a > d.peak) d.peak = a;
      ++inCount;
      while (outCount * sr < inCount * kRate) ++outCount;
    }
  }
  MP3FreeDecoder(dec);
  d.out = uint32_t(outCount);
  return d;
}

// Phase 1. Opens the pack per clip as PocAudio::playPackClip does, so read_us is the delay before decoding.
uint16_t checkClips() {
  if (!fsOk) {
    Serial.println("PACK fs=0");
    return 0;
  }
  File f = LittleFS.open(pack::kPath, "r");
  if (!f) {
    Serial.printf("PACK fs=1 file=0 used=%u total=%u\n", unsigned(LittleFS.usedBytes()), unsigned(LittleFS.totalBytes()));
    return 0;
  }
  const size_t size = f.size();
  uint8_t head[pack::kHeaderBytes];
  const uint16_t count = f.read(head, sizeof head) == sizeof head ? pack::entryCount(head, sizeof head, size) : 0;
  f.close();
  Serial.printf("PACK fs=1 file=1 size=%u entries=%u fw=%u used=%u total=%u\n", unsigned(size), unsigned(count),
                unsigned(uint8_t(Prompt::Count) - 1u), unsigned(LittleFS.usedBytes()), unsigned(LittleFS.totalBytes()));
  uint16_t ok = 0;
  for (unsigned n = 1; n <= count; ++n) {
    const uint32_t t0 = micros();
    File g = LittleFS.open(pack::kPath, "r");
    uint8_t h[pack::kHeaderBytes], entry[pack::kEntryBytes];
    size_t at = 0;
    pack::Span span;
    uint8_t* buf = nullptr;
    const size_t gs = g ? g.size() : 0;
    const uint16_t c = g && g.read(h, sizeof h) == sizeof h ? pack::entryCount(h, sizeof h, gs) : 0;
    const bool parsed = c && pack::entryAt(n, c, at) && g.seek(at) && g.read(entry, sizeof entry) == sizeof entry &&
                        pack::parseEntry(entry, gs, c, kMaxClip, span);
    if (parsed && g.seek(span.offset)) {
      buf = static_cast<uint8_t*>(heap_caps_malloc(span.length, MALLOC_CAP_SPIRAM));
      if (buf && g.read(buf, span.length) != span.length) {
        heap_caps_free(buf);
        buf = nullptr;
      }
    }
    if (g) g.close();
    const uint32_t t1 = micros();
    if (!buf) {
      Serial.printf("CLIP n=%u parsed=%u read=0\n", n, parsed ? 1u : 0u);
      continue;
    }
    const uint32_t crc = crc32(buf, span.length);
    const uint32_t t2 = micros();
    const Decoded d = decode(buf, span.length);
    const uint32_t t3 = micros();
    heap_caps_free(buf);
    Serial.printf("CLIP n=%u off=%u len=%u crc=%08x frames=%u out=%u sr=%u ch=%u peak=%d err=%u under=%u "
                  "read_us=%u dec_us=%u\n",
                  n, unsigned(span.offset), unsigned(span.length), unsigned(crc), unsigned(d.frames), unsigned(d.out),
                  unsigned(d.sr), unsigned(d.ch), int(d.peak), unsigned(d.errors), unsigned(d.underflows),
                  unsigned(t1 - t0), unsigned(t3 - t2));
    if (d.frames && !d.errors) ++ok;
    delay(1);
  }
  Serial.printf("DECODED ok=%u entries=%u\n", unsigned(ok), unsigned(count));
  return count;
}

uint32_t playOne(unsigned n) {
  const uint32_t t0 = millis();
  poc_audio::prompt(Prompt(n));
  while (poc_audio::busy() && millis() - t0 < 30000u) delay(1);
  return millis() - t0;
}

// Phase 2: the real PocAudio, one prompt after another.
void playAll(uint16_t count) {
  if (!audioOk) {
    Serial.println("PLAYDONE audio=0");
    return;
  }
  for (unsigned n = 1; n <= count; ++n) Serial.printf("PLAY n=%u ms=%u\n", n, unsigned(playOne(n)));
  Serial.printf("PLAYDONE audio=1 count=%u\n", unsigned(count));
}

void runAll() {
  Serial.printf("BOOT sketch=RehberSesPaketiTest psram=%u free_psram=%u heap=%u cpu_mhz=%u\n",
                psramFound() ? 1u : 0u, unsigned(ESP.getFreePsram()), unsigned(ESP.getFreeHeap()),
                unsigned(getCpuFrequencyMhz()));
  const uint16_t count = checkClips();
  playAll(count);
  Serial.println("END");
}

void setup() {
  Serial.begin(115200);
  delay(300);
  // PocAudio::begin mounts LittleFS itself (format on failure off); mounting here first is harmless.
  audioOk = poc_audio::begin(board::AUDIO, CH_AUDIO);
  fsOk = LittleFS.begin(false);
  poc_audio::setVolume(rehber::system::VolumeLevel::Low);
  runAll();
}

void loop() {
  static String line;
  while (Serial.available()) {
    const char ch = char(Serial.read());
    if (ch != '\n' && ch != '\r') {
      if (line.length() < 32) line += ch;
      continue;
    }
    line.trim();
    if (line == "r") {
      runAll();
    } else if (line.startsWith("p ")) {
      const long n = line.substring(2).toInt();
      if (n > 0 && n < 256) Serial.printf("PLAY n=%ld ms=%u\n", n, unsigned(playOne(unsigned(n))));
    }
    line = "";
  }
  delay(5);
}
