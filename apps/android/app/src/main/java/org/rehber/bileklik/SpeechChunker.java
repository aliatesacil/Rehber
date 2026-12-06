package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.List;

/**
 * Splits Turkish OCR text into sentence-bounded utterances so Android TextToSpeech
 * starts speaking the first sentence in ~80-150 ms instead of synthesizing a long
 * paragraph before producing the first audio sample.
 */
public final class SpeechChunker {
  private static final int FIRST_SENTENCE_TARGET = 140;
  private static final int SUBSEQUENT_CHUNK_TARGET = 420;

  /** Normalizes raw multi-line OCR text into natural spoken sentences. */
  public static String normalizeForSpeech(String raw) {
    if (raw == null) return "";
    String[] lines = raw.replace("\r\n", "\n").replace('\r', '\n').split("\n");
    StringBuilder sb = new StringBuilder(raw.length() + 16);
    for (String line : lines) {
      String clean = line.trim().replaceAll("\\s+", " ");
      if (clean.isEmpty()) continue;
      if (sb.length() > 0) sb.append(' ');
      sb.append(clean);
      char last = clean.charAt(clean.length() - 1);
      if (last != '.' && last != '!' && last != '?' && last != ':' && last != ';' && last != ',') {
        sb.append('.');
      }
    }
    return sb.toString().trim();
  }

  /**
   * Splits text into low-latency chunks. The first chunk is kept short (first sentence, <= 140
   * chars) for fastest Time-To-First-Audio; subsequent chunks respect sentence boundaries and
   * {@code maxLen}.
   */
  public static List<String> splitForLowLatency(String raw, int maxLen) {
    ArrayList<String> chunks = new ArrayList<>();
    String text = normalizeForSpeech(raw);
    if (text.isEmpty()) return chunks;
    int cap = Math.max(40, maxLen);
    int pos = 0;
    boolean first = true;
    while (pos < text.length()) {
      int limit = Math.min(cap, first ? FIRST_SENTENCE_TARGET : SUBSEQUENT_CHUNK_TARGET);
      int remaining = text.length() - pos;
      if (remaining <= limit) {
        String tail = text.substring(pos).trim();
        if (!tail.isEmpty()) chunks.add(tail);
        break;
      }
      int cut = findBreak(text, pos, pos + limit, first);
      String part = text.substring(pos, cut).trim();
      if (!part.isEmpty()) chunks.add(part);
      pos = cut;
      while (pos < text.length() && Character.isWhitespace(text.charAt(pos))) pos++;
      first = false;
    }
    return chunks;
  }

  private static int findBreak(String text, int start, int end, boolean preferEarliestSentence) {
    int minBreak = Math.min(end, start + 18);
    if (preferEarliestSentence) {
      for (int i = minBreak; i < end; i++) {
        char c = text.charAt(i);
        if ((c == '.' || c == '!' || c == '?') && (i + 1 >= text.length() || text.charAt(i + 1) == ' ')) {
          return i + 1;
        }
      }
    } else {
      for (int i = end - 1; i >= minBreak; i--) {
        char c = text.charAt(i);
        if ((c == '.' || c == '!' || c == '?') && (i + 1 >= text.length() || text.charAt(i + 1) == ' ')) {
          return i + 1;
        }
      }
    }
    for (int i = end - 1; i >= minBreak; i--) {
      if (text.charAt(i) == ' ') return i;
    }
    return end;
  }

  private SpeechChunker() {}
}
