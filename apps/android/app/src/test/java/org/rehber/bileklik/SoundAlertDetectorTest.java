package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class SoundAlertDetectorTest {
  private static short[] tone(double freq, double amp, int frames, double freq2, double amp2) {
    short[] pcm = new short[frames * SoundAlertDetector.FRAME_SAMPLES];
    for (int i = 0; i < pcm.length; i++) {
      double t = i / (double) SoundAlertDetector.SAMPLE_RATE_HZ;
      double v = amp * Math.sin(2.0 * Math.PI * freq * t);
      if (freq2 > 0) v += amp2 * Math.sin(2.0 * Math.PI * freq2 * t);
      pcm[i] = (short) Math.max(-32000, Math.min(32000, v));
    }
    return pcm;
  }

  private static SoundAlertDetector.Alert feed(
      SoundAlertDetector det, short[] pcm, long[] clockMs, boolean speaking) {
    SoundAlertDetector.Alert hit = SoundAlertDetector.Alert.NONE;
    for (int off = 0; off + SoundAlertDetector.FRAME_SAMPLES <= pcm.length;
        off += SoundAlertDetector.FRAME_SAMPLES) {
      SoundAlertDetector.Alert r = det.processFrame(pcm, off, clockMs[0], speaking);
      clockMs[0] += SoundAlertDetector.FRAME_MS;
      if (r != SoundAlertDetector.Alert.NONE) hit = r;
    }
    return hit;
  }

  @Test
  public void detectsSmokeAlarmSirenHornAndDoorbell() {
    // 1. Smoke Alarm (3150 Hz T3)
    SoundAlertDetector det = new SoundAlertDetector();
    long[] t = {0};
    short[] beep = tone(3150, 4500, 20, 0, 0);
    short[] gap = new short[20 * SoundAlertDetector.FRAME_SAMPLES];
    assertEquals(SoundAlertDetector.Alert.NONE, feed(det, beep, t, false));
    assertEquals(SoundAlertDetector.Alert.NONE, feed(det, gap, t, false));
    assertEquals(SoundAlertDetector.Alert.SMOKE_ALARM, feed(det, beep, t, false));

    // 2. Sweeping Siren
    det.reset();
    t[0] = 0;
    short[] siren = new short[80 * SoundAlertDetector.FRAME_SAMPLES];
    double phase = 0;
    for (int i = 0; i < siren.length; i++) {
      double freq = 1075.0 + 375.0 * Math.sin(2.0 * Math.PI * 1.1 * (i / 16000.0));
      phase += 2.0 * Math.PI * freq / 16000.0;
      siren[i] = (short) (3200.0 * Math.sin(phase));
    }
    assertEquals(SoundAlertDetector.Alert.SIREN, feed(det, siren, t, false));

    // 3. Car Horn
    det.reset();
    t[0] = 0;
    assertEquals(
        SoundAlertDetector.Alert.CAR_HORN, feed(det, tone(420, 4200, 23, 840, 2200), t, false));

    // 4. Doorbell (ding-dong)
    det.reset();
    t[0] = 0;
    assertEquals(SoundAlertDetector.Alert.NONE, feed(det, tone(660, 2400, 12, 0, 0), t, false));
    assertEquals(
        SoundAlertDetector.Alert.DOORBELL, feed(det, tone(523, 2400, 14, 0, 0), t, false));
  }

  @Test
  public void suppressesAlertsWhileTtsIsSpeaking() {
    SoundAlertDetector det = new SoundAlertDetector();
    long[] t = {0};
    short[] beep = tone(3150, 5000, 20, 0, 0);
    short[] gap = new short[20 * SoundAlertDetector.FRAME_SAMPLES];
    assertEquals(SoundAlertDetector.Alert.NONE, feed(det, beep, t, true));
    assertEquals(SoundAlertDetector.Alert.NONE, feed(det, gap, t, true));
    assertEquals(SoundAlertDetector.Alert.NONE, feed(det, beep, t, true));
  }
}
