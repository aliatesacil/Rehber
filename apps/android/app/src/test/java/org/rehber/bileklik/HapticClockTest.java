package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class HapticClockTest {
  @Test
  public void roundTripsEveryMinuteOfTheDayForStandardAndSeniorTimings() {
    HapticClock.Timing std = HapticClock.Timing.standard();
    HapticClock.Timing senior = HapticClock.Timing.senior();
    assertTrue(senior.gapMs > std.gapMs);
    assertTrue(senior.groupGapMs > std.groupGapMs);

    for (int h = 0; h < 24; h++) {
      for (int m = 0; m < 60; m++) {
        HapticClock.Reading expected = HapticClock.roundedReading(h, m);

        HapticClock.Pattern pStd = HapticClock.encodeTime(h, m, std);
        assertTrue(pStd.count() >= 1 && pStd.count() <= HapticClock.MAX_STEPS);
        assertTrue("Standard pattern must fit under 6 s", pStd.totalDurationMs() < 6000);
        HapticClock.Reading dStd = HapticClock.decodeTime(pStd, std);
        assertEquals(h + ":" + m, expected.hour12, dStd.hour12);
        assertEquals(h + ":" + m, expected.minute, dStd.minute);

        HapticClock.Pattern pSen = HapticClock.encodeTime(h, m, senior);
        HapticClock.Reading dSen = HapticClock.decodeTime(pSen, senior);
        assertEquals(expected.hour12, dSen.hour12);
        assertEquals(expected.minute, dSen.minute);
      }
    }
  }

  @Test
  public void producesValidAndroidVibrationWaveformArrays() {
    HapticClock.Pattern pat = HapticClock.encodeTime(14, 40, HapticClock.Timing.forProfile(UserProfile.SENIOR));
    long[] timings = pat.toVibrationTimings();
    int[] amps = pat.toVibrationAmplitudes(UserProfile.SENIOR.hapticScalePermille);
    assertEquals(timings.length, amps.length);
    assertEquals(pat.count() * 2, timings.length);
    assertEquals(0L, timings[0]);
    assertEquals(0, amps[0]);
    for (int i = 1; i < amps.length; i += 2) {
      assertTrue(timings[i] > 0);
      assertTrue(amps[i] >= 40 && amps[i] <= 255);
    }
  }
}
