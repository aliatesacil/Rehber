package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import org.junit.Test;

/** PCM/WAV helpers of the assistant's voice questions (§4.1: 16 kHz mono s16le, 0.3–15 s). */
public class PcmTest {
  @Test
  public void boundsMatchTheServer() {
    assertEquals(300, Pcm.durationMs(Pcm.MIN_BYTES));
    assertEquals(15_000, Pcm.durationMs(Pcm.MAX_BYTES));
    assertEquals(0, Pcm.durationMs(-5));
    assertEquals("2,4 saniye", Pcm.secondsText(2400));
  }

  @Test
  public void littleEndianSamples() {
    byte[] out = new byte[8];
    int n = Pcm.putLittleEndian(new short[] {1, -1, 0x1234, Short.MIN_VALUE}, 4, out, 0);
    assertEquals(8, n);
    assertArrayEquals(new byte[] {1, 0, -1, -1, 0x34, 0x12, 0, (byte) 0x80}, out);
    // Never past the end of the buffer.
    byte[] small = new byte[5];
    assertEquals(4, Pcm.putLittleEndian(new short[] {7, 8, 9}, 3, small, 0));
    assertEquals(2, Pcm.putLittleEndian(new short[] {7, 8, 9}, 3, small, 2));
    assertEquals(0, Pcm.putLittleEndian(new short[] {7}, 1, small, 4));
  }

  @Test
  public void peakAndSilence() {
    byte[] pcm = new byte[Pcm.MIN_BYTES];
    assertTrue(Pcm.isSilent(pcm, pcm.length));
    Pcm.putLittleEndian(new short[] {200, -250}, 2, pcm, 100);
    assertEquals(250, Pcm.peak(pcm, pcm.length));
    assertTrue("hiss is silence", Pcm.isSilent(pcm, pcm.length));
    Pcm.putLittleEndian(new short[] {Short.MIN_VALUE}, 1, pcm, 400);
    assertEquals(Short.MAX_VALUE, Pcm.peak(pcm, pcm.length));
    assertFalse(Pcm.isSilent(pcm, pcm.length));
    assertEquals("only the given length counts", 250, Pcm.peak(pcm, 400));
  }

  @Test
  public void takeCutsToWholeSamplesAndFifteenSeconds() {
    byte[] buf = new byte[Pcm.MAX_BYTES];
    buf[0] = 9;
    assertEquals(10, Pcm.take(buf, 11).length);
    assertEquals(9, Pcm.take(buf, 11)[0]);
    assertEquals(Pcm.MAX_BYTES, Pcm.take(buf, Pcm.MAX_BYTES + 100).length);
    assertEquals(0, Pcm.take(buf, 0).length);
  }

  @Test
  public void wavHeaderIsWhatTheServerParses() {
    byte[] pcm = new byte[Pcm.MIN_BYTES];
    pcm[0] = 1;
    byte[] wav = Pcm.wav(pcm);
    assertEquals(44 + pcm.length, wav.length);
    ByteBuffer b = ByteBuffer.wrap(wav).order(ByteOrder.LITTLE_ENDIAN);
    assertEquals("RIFF", new String(wav, 0, 4));
    assertEquals(36 + pcm.length, b.getInt(4));
    assertEquals("WAVE", new String(wav, 8, 4));
    assertEquals("fmt ", new String(wav, 12, 4));
    assertEquals(16, b.getInt(16));
    assertEquals(1, b.getShort(20)); // PCM
    assertEquals(1, b.getShort(22)); // mono
    assertEquals(16000, b.getInt(24));
    assertEquals(32000, b.getInt(28));
    assertEquals(2, b.getShort(32));
    assertEquals(16, b.getShort(34));
    assertEquals("data", new String(wav, 36, 4));
    assertEquals(pcm.length, b.getInt(40));
    assertEquals(1, wav[44]);
  }
}
