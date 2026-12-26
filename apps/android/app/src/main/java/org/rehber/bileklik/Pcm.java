package org.rehber.bileklik;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Locale;

/**
 * 16 kHz mono 16-bit PCM helpers for the phone assistant's voice questions (TELEFONSUZ_AJAN.md
 * §4.1: {@code audio/L16;rate=16000;channels=1}, 0.3–15 s). Pure Java.
 */
final class Pcm {
  static final int SAMPLE_RATE = 16_000, BYTES_PER_SAMPLE = 2;
  /** 0.3 s and 15 s, as the server checks them. */
  static final int MIN_BYTES = 9_600, MAX_BYTES = 480_000;
  /**
   * Below this peak (about −40 dBFS) a recording holds no speech worth sending: the user hears why
   * at once instead of after a round trip.
   */
  static final int SILENCE_PEAK = 330;

  /** Duration of {@code bytes} of PCM in milliseconds. */
  static int durationMs(int bytes) {
    return (int) (Math.max(0, bytes) * 1000L / (SAMPLE_RATE * BYTES_PER_SAMPLE));
  }

  /** Writes {@code count} samples little-endian into {@code out} at {@code offset}; returns bytes. */
  static int putLittleEndian(short[] samples, int count, byte[] out, int offset) {
    int n = Math.max(0, Math.min(count, (out.length - offset) / BYTES_PER_SAMPLE));
    for (int i = 0; i < n; i++) {
      short s = samples[i];
      out[offset + 2 * i] = (byte) (s & 0xFF);
      out[offset + 2 * i + 1] = (byte) ((s >> 8) & 0xFF);
    }
    return n * BYTES_PER_SAMPLE;
  }

  /** Largest absolute sample value of little-endian PCM. */
  static int peak(byte[] pcm, int length) {
    int max = 0;
    int n = Math.min(length, pcm.length) & ~1;
    for (int i = 0; i < n; i += 2) {
      int s = (short) ((pcm[i] & 0xFF) | (pcm[i + 1] << 8));
      int a = s == Short.MIN_VALUE ? Short.MAX_VALUE : Math.abs(s);
      if (a > max) max = a;
    }
    return max;
  }

  static boolean isSilent(byte[] pcm, int length) {
    return peak(pcm, length) < SILENCE_PEAK;
  }

  /** The first {@code length} bytes, cut to whole samples and to at most 15 s. */
  static byte[] take(byte[] buffer, int length) {
    int n = Math.min(Math.min(length, buffer.length), MAX_BYTES) & ~1;
    byte[] out = new byte[Math.max(0, n)];
    System.arraycopy(buffer, 0, out, 0, out.length);
    return out;
  }

  /**
   * The same PCM as a RIFF/WAVE file (PCM, 16 kHz, mono, 16-bit) — what the server's {@code
   * audio/wav} form expects.
   */
  static byte[] wav(byte[] pcm) {
    ByteBuffer b = ByteBuffer.allocate(44 + pcm.length).order(ByteOrder.LITTLE_ENDIAN);
    b.put(new byte[] {'R', 'I', 'F', 'F'}).putInt(36 + pcm.length).put(new byte[] {'W', 'A', 'V', 'E'});
    b.put(new byte[] {'f', 'm', 't', ' '}).putInt(16).putShort((short) 1).putShort((short) 1);
    b.putInt(SAMPLE_RATE).putInt(SAMPLE_RATE * BYTES_PER_SAMPLE).putShort((short) BYTES_PER_SAMPLE);
    b.putShort((short) 16);
    b.put(new byte[] {'d', 'a', 't', 'a'}).putInt(pcm.length).put(pcm);
    return b.array();
  }

  /** "2,4 saniye" for the screen and speech. */
  static String secondsText(int ms) {
    return String.format(Locale.forLanguageTag("tr-TR"), "%.1f saniye", ms / 1000.0);
  }

  private Pcm() {}
}
