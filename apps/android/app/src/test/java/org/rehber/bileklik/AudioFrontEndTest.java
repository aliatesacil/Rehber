package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class AudioFrontEndTest {
  private static short[] synthSine(double freqHz, double amp, int samples) {
    short[] out = new short[samples];
    for (int i = 0; i < samples; i++) {
      double t = (double) i / AudioFrontEnd.SAMPLE_RATE_HZ;
      out[i] = (short) Math.max(-32000.0, Math.min(32000.0, amp * Math.sin(2.0 * Math.PI * freqHz * t)));
    }
    return out;
  }

  private static double rms(short[] s) {
    double p = 0;
    for (short v : s) p += (double) v * v;
    return Math.sqrt(p / s.length);
  }

  @Test
  public void rejectsWindRumbleAndLiftsFaintVoiceWithFastVad() {
    AudioFrontEnd afe = new AudioFrontEnd();
    short[] rumble = synthSine(30.0, 12000.0, 30 * AudioFrontEnd.SUBFRAME_SAMPLES);
    short[] out = new short[AudioFrontEnd.SUBFRAME_SAMPLES];
    long now = 0;
    for (int f = 0; f < 30; f++) {
      afe.processSubFrame(rumble, f * 160, out, 0, now, false);
      now += 10;
    }
    assertTrue("30 Hz wind rumble must be strongly attenuated", rms(out) < 400.0);

    afe.reset();
    short[] silence = new short[10 * 160];
    for (int f = 0; f < 10; f++) {
      AudioFrontEnd.Status st = afe.processSubFrame(silence, f * 160, out, 0, now, false);
      assertFalse(st.speechActive);
      now += 10;
    }
    long voiceStart = now;
    short[] faintVoice = synthSine(650.0, 420.0, 25 * 160);
    long onsetMs = -1;
    for (int f = 0; f < 25; f++) {
      AudioFrontEnd.Status st = afe.processSubFrame(faintVoice, f * 160, out, 0, now, false);
      if (st.speechStarted && onsetMs < 0) onsetMs = now - voiceStart;
      now += 10;
    }
    assertTrue("VAD must trigger within <= 30 ms", onsetMs >= 0 && onsetMs <= 30);
    assertTrue("AGC must lift faint speech cleanly", rms(out) >= 1800.0);
  }
}
