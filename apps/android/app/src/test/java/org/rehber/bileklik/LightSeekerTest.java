package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Arrays;
import org.junit.Test;

public class LightSeekerTest {
  @Test
  public void brighterMeansHigherPitchAndFasterBeeps() {
    LightSeeker.Cue prev = LightSeeker.cueFor(0);
    assertEquals(LightSeeker.MIN_HZ, prev.frequencyHz);
    assertEquals(LightSeeker.SLOW_MS, prev.intervalMs);
    for (int luma = 5; luma <= 255; luma += 5) {
      LightSeeker.Cue cue = LightSeeker.cueFor(luma);
      assertTrue(cue.frequencyHz > prev.frequencyHz);
      assertTrue(cue.intervalMs < prev.intervalMs);
      prev = cue;
    }
    assertEquals(LightSeeker.MAX_HZ, prev.frequencyHz);
    assertEquals(LightSeeker.FAST_MS, prev.intervalMs);
    // Out-of-range input is clamped, never thrown.
    assertEquals(LightSeeker.MIN_HZ, LightSeeker.cueFor(-20).frequencyHz);
    assertEquals(LightSeeker.MAX_HZ, LightSeeker.cueFor(999).frequencyHz);
  }

  @Test
  public void seniorCueStaysStrictlyWithinPresbycusisBand() {
    for (int luma = 0; luma <= 255; luma += 5) {
      LightSeeker.Cue senior = LightSeeker.cueFor(luma, UserProfile.SENIOR);
      assertTrue(
          "Senior frequency must stay in 500..1800 Hz: " + senior.frequencyHz,
          senior.frequencyHz >= 500 && senior.frequencyHz <= 1800);
      assertTrue(senior.intervalMs >= LightSeeker.SENIOR_FAST_MS);

      LightSeeker.Cue child = LightSeeker.cueFor(luma, UserProfile.CHILD);
      assertTrue(child.frequencyHz >= 330 && child.frequencyHz <= 1400);
    }
  }

  @Test
  public void pitchIsLogarithmicSoEqualLightStepsSoundEqual() {
    double a = LightSeeker.cueFor(64).frequencyHz / (double) LightSeeker.cueFor(0).frequencyHz;
    double b = LightSeeker.cueFor(128).frequencyHz / (double) LightSeeker.cueFor(64).frequencyHz;
    double c = LightSeeker.cueFor(192).frequencyHz / (double) LightSeeker.cueFor(128).frequencyHz;
    assertEquals(a, b, 0.02);
    assertEquals(b, c, 0.02);
  }

  @Test
  public void levelIsSpokenOnlyAfterItHoldsForThreeFrames() {
    LightSeeker seeker = new LightSeeker();
    assertNull(seeker.update(20));
    assertNull(seeker.update(20));
    assertEquals(LightSeeker.Level.DARK, seeker.update(20));
    assertNull(seeker.update(20));
    // One bright flicker (a reflection) is ignored.
    assertNull(seeker.update(230));
    assertNull(seeker.update(20));
    assertNull(seeker.update(230));
    assertNull(seeker.update(230));
    assertEquals(LightSeeker.Level.VERY_BRIGHT, seeker.update(230));
    assertEquals(LightSeeker.Level.VERY_BRIGHT, seeker.current());
    assertTrue(LightSeeker.Level.VERY_BRIGHT.turkish.contains("bu yönde"));
  }

  @Test
  public void levelsMatchTheLightMeterThresholds() {
    assertEquals(LightSeeker.Level.DARK, LightSeeker.levelFor(39));
    assertEquals(LightSeeker.Level.DIM, LightSeeker.levelFor(40));
    assertEquals(LightSeeker.Level.BRIGHT, LightSeeker.levelFor(105));
    assertEquals(LightSeeker.Level.VERY_BRIGHT, LightSeeker.levelFor(215));
  }

  @Test
  public void toneIsABoundedSineThatStartsAndEndsSilent() {
    short[] pcm = LightSeeker.tone(880, 60, 16000, 0.5f);
    assertEquals(960, pcm.length);
    assertEquals(0, pcm[0]);
    assertEquals(0, pcm[pcm.length - 1]);
    int peak = 0;
    int crossings = 0;
    for (int i = 1; i < pcm.length; i++) {
      peak = Math.max(peak, Math.abs(pcm[i]));
      if ((pcm[i - 1] < 0) != (pcm[i] < 0)) crossings++;
    }
    assertTrue(peak > 15000 && peak <= 16384);
    // 880 Hz for 60 ms = 52.8 cycles -> about 105 zero crossings.
    assertEquals(105, crossings, 4);
    assertEquals(1, LightSeeker.tone(440, 0, 16000, 2f).length >= 1 ? 1 : 0);
  }

  @Test
  public void preflightDetectsCoveredDarkGlareBlurryAndSharpFrames() {
    int w = 80, h = 60;
    byte[] frame = new byte[w * h];

    // 1. Covered lens (near-black, flat)
    Arrays.fill(frame, (byte) 4);
    LightSeeker.FrameQuality covered = LightSeeker.assessYPlane(frame, w, w, h);
    assertEquals(LightSeeker.QualityCode.COVERED, covered.code);
    assertTrue(covered.torchRecommended);

    // 2. Dark room with faint texture
    for (int i = 0; i < frame.length; i++) frame[i] = (byte) ((i % 2 == 0) ? 20 : 30);
    LightSeeker.FrameQuality dark = LightSeeker.assessYPlane(frame, w, w, h);
    assertEquals(LightSeeker.QualityCode.DARK, dark.code);
    assertTrue(dark.torchRecommended);

    // 3. Blurry flat mid-gray
    Arrays.fill(frame, (byte) 120);
    LightSeeker.FrameQuality blurry = LightSeeker.assessYPlane(frame, w, w, h);
    assertEquals(LightSeeker.QualityCode.BLURRY, blurry.code);

    // 4. Glossy medicine-pack glare hotspot (25% saturated >=245 at normal mean luma)
    Arrays.fill(frame, (byte) 100);
    for (int y = 0; y < h / 4; y++) {
      for (int x = 0; x < w; x++) frame[y * w + x] = (byte) 252;
    }
    LightSeeker.FrameQuality glare = LightSeeker.assessYPlane(frame, w, w, h);
    assertEquals(LightSeeker.QualityCode.GLARE, glare.code);
    assertTrue(glare.glareFraction >= 0.14f);

    // 5. Crisp readable page (alternating text-like contrast stripes)
    for (int y = 0; y < h; y++) {
      for (int x = 0; x < w; x++) frame[y * w + x] = (byte) (((x / 2 + y / 2) % 2 == 0) ? 200 : 40);
    }
    LightSeeker.FrameQuality ok = LightSeeker.assessYPlane(frame, w, w, h);
    assertEquals(LightSeeker.QualityCode.OK, ok.code);
    assertFalse(ok.torchRecommended);
  }

  /** Print-like page: letters of vertical and level strokes, on a sensor-sized luma plane. */
  static byte[] page(int w, int h, int letter, int paper, int ink) {
    byte[] y = new byte[w * h];
    Arrays.fill(y, (byte) paper);
    java.util.Random r = new java.util.Random(4);
    for (int top = h / 4; top + letter < h * 3 / 4; top += letter * 2)
      for (int left = w / 5; left + letter < w * 4 / 5; left += letter) {
        int stroke = Math.max(2, letter / 6);
        boolean bar = r.nextBoolean();
        for (int yy = 0; yy < letter; yy++)
          for (int xx = 0; xx < letter * 3 / 4; xx++)
            if (xx < stroke || (bar && yy < stroke) || (!bar && yy >= letter - stroke))
              y[(top + yy) * w + left + xx] = (byte) ink;
      }
    return y;
  }

  /** Box blur over {@code n} pixels, along the row or down the column (a shaking hand). */
  static byte[] shaken(byte[] y, int w, int h, int n, boolean sideways) {
    byte[] out = new byte[y.length];
    for (int yy = 0; yy < h; yy++)
      for (int x = 0; x < w; x++) {
        int sum = 0;
        for (int k = 0; k < n; k++)
          sum += y[sideways ? yy * w + Math.min(w - 1, x + k) : Math.min(h - 1, yy + k) * w + x] & 0xFF;
        out[yy * w + x] = (byte) (sum / n);
      }
    return out;
  }

  private static float sharp(byte[] y, int w, int h) {
    return LightSeeker.sharpness(java.nio.ByteBuffer.wrap(y), w, w, h);
  }

  @Test
  public void cameraBufferIsJudgedInPlaceLikeACopy() {
    int w = 640, h = 480, stride = 704;
    byte[] tight = page(w, h, 24, 200, 40);
    byte[] padded = new byte[stride * (h - 1) + w]; // the last row of a camera plane has no padding
    for (int y = 0; y < h; y++) System.arraycopy(tight, y * w, padded, y * stride, w);
    java.nio.ByteBuffer direct = java.nio.ByteBuffer.allocateDirect(padded.length);
    direct.put(padded);
    direct.rewind();
    LightSeeker.FrameQuality a = LightSeeker.assessYPlane(tight, w, w, h);
    LightSeeker.FrameQuality b = LightSeeker.assessYPlane(direct, stride, w, h);
    assertEquals(a.code, b.code);
    assertEquals(a.meanLuma, b.meanLuma, 0.01f);
    assertEquals(a.edgeSharpness, b.edgeSharpness, 0.01f);
    assertEquals("the buffer is left as it was", 0, direct.position());
    assertEquals(sharp(tight, w, h), LightSeeker.sharpness(direct, stride, w, h), 0.01f);
    assertEquals(LightSeeker.QualityCode.COVERED, LightSeeker.assessYPlane((java.nio.ByteBuffer) null, w, w, h).code);
    assertEquals(0f, LightSeeker.sharpness(null, w, w, h), 0f);
  }

  @Test
  public void sharpnessSeesBlurInEitherDirection() {
    int w = 640, h = 480;
    byte[] crisp = page(w, h, 24, 200, 40);
    float sharp = sharp(crisp, w, h);
    for (boolean sideways : new boolean[] {true, false}) {
      byte[] soft = shaken(crisp, w, h, 13, sideways);
      assertTrue(sharp + " > 2 x " + sharp(soft, w, h), sharp > 2f * sharp(soft, w, h));
      // The coarse grid (samples 16 px apart) still calls the smeared page fine.
      assertEquals(LightSeeker.QualityCode.OK, LightSeeker.assessYPlane(soft, w, w, h).code);
    }
    byte[] wall = new byte[w * h];
    Arrays.fill(wall, (byte) 180);
    assertTrue(sharp(wall, w, h) < LightSeeker.BlurGate.FLAT);
  }

  @Test
  public void blurGateWaitsForASharperFrameButNeverForLong() {
    LightSeeker.BlurGate gate = new LightSeeker.BlurGate();
    assertFalse(gate.skip(80f, 0));
    assertTrue("half as sharp as a moment ago", gate.skip(30f, 140));
    assertFalse("sharp again", gate.skip(78f, 280));
    // The whole scene stays soft (small contrast, dim light): read it anyway, at least twice a second.
    long lastRead = 280;
    for (long t = 313; t < 6000; t += 33) {
      if (!gate.skip(30f, t)) lastRead = t;
      assertTrue("starved at " + t, t - lastRead <= LightSeeker.BlurGate.MAX_SKIP_MS + 66);
    }
    // ...and after two seconds it is the new normal: nothing is skipped any more.
    assertFalse(gate.skip(30f, 6000));
    assertFalse(gate.skip(30f, 6033));
    // A blank wall has no print to read.
    assertTrue(gate.skip(3f, 9000));
  }
}
