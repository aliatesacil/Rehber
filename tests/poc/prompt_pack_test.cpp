// Prompt clip pack (firmware/poc/PromptPack.h): the one-file LittleFS layout PocAudio reads.
// Valid packs, every way an entry can point outside the file, and the header checks.
// With `--dump FILE` it prints "n offset length" for each prompt the firmware would play from FILE:
// tests/poc/prompt_clips_test.py runs that on a pack written by scripts/firmware/poc_prompt_clips.py.
#include "../../firmware/poc/PromptPack.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
using namespace rehber::poc::pack;
static unsigned checks = 0, cases = 0;
#define CHECK(v) do{++checks;if(!(v)){std::fprintf(stderr,"line %d: %s\n",__LINE__,#v);assert(v);}}while(0)

static void put16(std::vector<uint8_t>& b, size_t at, uint16_t v) { b[at] = uint8_t(v); b[at + 1] = uint8_t(v >> 8); }
static void put32(std::vector<uint8_t>& b, size_t at, uint32_t v) {
  for (int i = 0; i < 4; ++i) b[at + size_t(i)] = uint8_t(v >> (8 * i));
}

// A pack with clips of the given lengths (0 = no clip), data filled with the prompt number.
static std::vector<uint8_t> makePack(const std::vector<uint32_t>& lengths) {
  const uint16_t count = uint16_t(lengths.size());
  std::vector<uint8_t> b(kHeaderBytes + kEntryBytes * count, 0);
  std::memcpy(b.data(), kMagic, 4);
  put16(b, 4, count);
  for (uint16_t i = 0; i < count; ++i) {
    const size_t at = kHeaderBytes + kEntryBytes * i;
    if (lengths[i] == 0) continue;
    put32(b, at, uint32_t(b.size()));
    put32(b, at + 4, lengths[i]);
    b.insert(b.end(), lengths[i], uint8_t(i + 1));
  }
  return b;
}

// What PocAudio does: header -> entry -> span; false = play the tone.
static bool lookup(const std::vector<uint8_t>& file, unsigned n, Span& s, size_t maxClip = 96 * 1024) {
  const uint16_t count = entryCount(file.data(), file.size() < 8 ? file.size() : 8, file.size());
  size_t at = 0;
  if (!count || !entryAt(n, count, at) || at + kEntryBytes > file.size()) return false;
  return parseEntry(file.data() + at, file.size(), count, maxClip, s);
}

static int dump(const char* path) {
  std::FILE* f = std::fopen(path, "rb");
  if (!f) return 2;
  std::vector<uint8_t> file;
  for (int c; (c = std::fgetc(f)) != EOF;) file.push_back(uint8_t(c));
  std::fclose(f);
  const uint16_t count = entryCount(file.data(), file.size(), file.size());
  if (!count) return 3;
  for (unsigned n = 1; n <= count; ++n) {
    Span s;
    if (lookup(file, n, s)) std::printf("%u %u %u\n", n, unsigned(s.offset), unsigned(s.length));
  }
  return 0;
}

int main(int argc, char** argv) {
  if (argc == 3 && std::strcmp(argv[1], "--dump") == 0) return dump(argv[2]);

  {++cases;  // a valid pack: every clip is found where it was written; missing clips are "no clip"
   const auto p = makePack({5, 0, 3});
   Span s;
   CHECK(entryCount(p.data(), p.size(), p.size()) == 3);
   CHECK(lookup(p, 1, s) && s.offset == 32 && s.length == 5 && p[s.offset] == 1 && p[s.offset + 4] == 1);
   CHECK(!lookup(p, 2, s));
   CHECK(lookup(p, 3, s) && s.offset == 37 && s.length == 3 && p[s.offset] == 3);
   CHECK(s.offset + s.length == p.size());}

  {++cases;  // prompts outside the table: 0 (Prompt::None) and past the count (older pack, newer firmware)
   const auto p = makePack({4, 4});
   Span s;
   size_t at = 99;
   CHECK(!entryAt(0, 2, at) && at == 99);
   CHECK(!lookup(p, 0, s) && !lookup(p, 3, s) && !lookup(p, 255, s));
   CHECK(entryAt(2, 2, at) && at == 16);}

  {++cases;  // the header: magic, count, table inside the file
   auto p = makePack({4});
   CHECK(entryCount(p.data(), 7, p.size()) == 0);           // short read
   CHECK(entryCount(nullptr, 8, p.size()) == 0);
   CHECK(entryCount(p.data(), 8, 15) == 0);                 // table runs past the end
   CHECK(entryCount(p.data(), 8, 16) == 1);
   auto bad = p; bad[3] = '2';
   CHECK(entryCount(bad.data(), 8, bad.size()) == 0);       // "RPK2": a future format is not guessed at
   bad = p; put16(bad, 4, 0);
   CHECK(entryCount(bad.data(), 8, bad.size()) == 0);
   bad = p; put16(bad, 4, 256);
   CHECK(entryCount(bad.data(), 8, 1u << 20) == 0);         // more than a uint8_t Prompt can name
   std::vector<uint8_t> loose = {0xFF, 0xF3, 0x40, 0xC4, 0, 0, 0, 0, 0, 0};   // an MP3, not a pack
   CHECK(entryCount(loose.data(), 8, loose.size()) == 0);}

  {++cases;  // entries that point anywhere but inside the data are refused
   auto p = makePack({8, 8});
   Span s;
   const size_t e1 = kHeaderBytes;
   auto bad = p; put32(bad, e1 + 4, 9);                      // one byte past the end of clip 1 is still in clip 2
   CHECK(lookup(bad, 1, s) && s.length == 9);
   bad = p; put32(bad, e1 + 4, uint32_t(p.size()));          // runs past the end of the file
   CHECK(!lookup(bad, 1, s));
   bad = p; put32(bad, e1, 0);                               // offset inside the header/table
   CHECK(!lookup(bad, 1, s));
   bad = p; put32(bad, e1, uint32_t(kHeaderBytes + 2 * kEntryBytes - 1));
   CHECK(!lookup(bad, 1, s));
   bad = p; put32(bad, e1, uint32_t(p.size()));              // starts at the end, length 8
   CHECK(!lookup(bad, 1, s));
   bad = p; put32(bad, e1, 0xFFFFFFF0u); put32(bad, e1 + 4, 0x20);   // offset + length would wrap
   CHECK(!lookup(bad, 1, s));
   bad = p; put32(bad, e1 + 4, 0);                           // length 0: no clip
   CHECK(!lookup(bad, 1, s));
   CHECK(!lookup(p, 1, s, 7) && lookup(p, 1, s, 8));        // longer than the PSRAM buffer limit
   CHECK(!parseEntry(nullptr, p.size(), 2, 96 * 1024, s));}

  {++cases;  // the firmware's real limits: 93 prompts of up to 96 KiB still fit the u32 fields
   std::vector<uint32_t> lengths(93, 7000);
   const auto p = makePack(lengths);
   Span s;
   CHECK(entryCount(p.data(), 8, p.size()) == 93);
   CHECK(lookup(p, 93, s) && s.offset + s.length == p.size() && p[s.offset] == 93);}

  std::printf("prompt_pack_test: %u scenarios, %u checks passed\n", cases, checks);
  return 0;
}
