#pragma once
#include <cstddef>
#include <cstdint>

// All prompt clips in one LittleFS file, "/prompts.rpk" (scripts/firmware/poc_prompt_clips.py writes it).
//
// Why one file: LittleFS gives every file whole 4 KiB blocks. 93 clips of ~7 KiB lost ~190 KiB to the
// last, partly filled block of each file, and no longer fitted the 896 KiB partition at 24 kbit/s
// (9 Dec 2026). One file loses at most one block.
//
// Layout, little-endian:
//   0   4 B   magic "RPK1"
//   4   2 B   entry count N (entry n is Prompt n, n = 1..N)
//   6   2 B   reserved, 0
//   8   8 B x N   entries: u32 offset from the file start, u32 length; length 0 = no clip for that prompt
//   ...       MP3 data
// The firmware reads the header, one entry and one clip; anything out of range is "no clip" (the prompt's
// tone plays instead), never a read outside the file.
namespace rehber::poc::pack {

constexpr char kPath[] = "/prompts.rpk";
constexpr uint8_t kMagic[4] = {'R', 'P', 'K', '1'};
constexpr size_t kHeaderBytes = 8;
constexpr size_t kEntryBytes = 8;
constexpr uint16_t kMaxEntries = 255;   // Prompt is a uint8_t

struct Span {
  uint32_t offset = 0;
  uint32_t length = 0;
};

inline uint16_t le16(const uint8_t* p) { return uint16_t(p[0] | (uint16_t(p[1]) << 8)); }
inline uint32_t le32(const uint8_t* p) {
  return uint32_t(p[0]) | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24);
}

// The entry count from the 8-byte header, or 0 when this is not a pack that fits in `fileSize` bytes.
inline uint16_t entryCount(const uint8_t* header, size_t headerLen, size_t fileSize) {
  if (!header || headerLen < kHeaderBytes || fileSize < kHeaderBytes) return 0;
  for (size_t i = 0; i < sizeof kMagic; ++i) {
    if (header[i] != kMagic[i]) return 0;
  }
  const uint16_t count = le16(header + 4);
  if (count == 0 || count > kMaxEntries) return 0;
  if (kHeaderBytes + size_t(count) * kEntryBytes > fileSize) return 0;
  return count;
}

// Where prompt `n`'s entry starts in the file; false when the pack has no entry for it.
inline bool entryAt(unsigned n, uint16_t count, size_t& at) {
  if (n == 0 || n > count) return false;
  at = kHeaderBytes + size_t(n - 1) * kEntryBytes;
  return true;
}

// One 8-byte entry -> the clip's span; false for "no clip", for data inside the table, past the end of
// the file or longer than `maxClip`.
inline bool parseEntry(const uint8_t* entry, size_t fileSize, uint16_t count, size_t maxClip, Span& out) {
  if (!entry) return false;
  const uint32_t offset = le32(entry);
  const uint32_t length = le32(entry + 4);
  const size_t dataStart = kHeaderBytes + size_t(count) * kEntryBytes;
  if (length == 0 || length > maxClip) return false;
  if (offset < dataStart || offset > fileSize || length > fileSize - offset) return false;
  out.offset = offset;
  out.length = length;
  return true;
}

}  // namespace rehber::poc::pack
