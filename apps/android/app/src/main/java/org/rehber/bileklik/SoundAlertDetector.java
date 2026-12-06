package org.rehber.bileklik;

/**
 * Pure-Java 16 kHz environmental sound recognition engine (mirrors firmware SoundAlertDetector.h).
 * Runs 100% on-device on rolling 20 ms RAM frames with zero audio storage or cloud upload:
 *   - SMOKE_ALARM: UL 217 / ISO 8201 3.0-3.3 kHz Temporal-3 pulsing alarm
 *   - SIREN:       Emergency vehicle sweeping tonal modulation across 660-1450 Hz
 *   - CAR_HORN:    Loud sustained low-mid harmonic blast (420-960 Hz, >= 320 ms)
 *   - DOORBELL:    Distinct 2-note residential chime transition (ding-dong)
 */
public final class SoundAlertDetector {
  public static final int SAMPLE_RATE_HZ = 16000;
  public static final int FRAME_SAMPLES = 320; // 20 ms @ 16 kHz
  public static final int FRAME_MS = 20;
  private static final long COOLDOWN_MS = 4000L;

  public enum Alert {
    NONE("", -1),
    SMOKE_ALARM("Dikkat! Duman veya yangın alarmı algılandı.", Protocol.ALERT_SMOKE),
    SIREN("Dikkat! Siren sesi algılandı.", Protocol.ALERT_SIREN),
    CAR_HORN("Dikkat! Yakında araç kornası algılandı.", Protocol.ALERT_HORN),
    DOORBELL("Kapı zili algılandı.", Protocol.ALERT_DOORBELL);

    public final String turkishMessage;
    public final int bleCue;

    Alert(String turkishMessage, int bleCue) {
      this.turkishMessage = turkishMessage;
      this.bleCue = bleCue;
    }
  }

  private static final float[] FREQS = {
    420f, 523f, 660f, 784f, 960f, 1180f, 1450f, 3050f, 3150f, 3250f
  };
  private final float[] coeff = new float[FREQS.length];
  private final float[] hann = new float[FRAME_SAMPLES];

  private float noiseRms = 120f;
  private long echoMuteUntilMs = 0;
  private long lastAlertAtMs = -COOLDOWN_MS;
  private Alert lastAlertType = Alert.NONE;

  private boolean smokeInOn = false;
  private int smokeOnFrames = 0, smokeOffFrames = 0, smokePulses = 0;
  private int sirenFrames = 0, sirenQuietFrames = 0, sirenTransitions = 0;
  private int sirenLastBin = -1;
  private int hornFrames = 0;
  private int doorStage = 0, doorNote1Frames = 0, doorNote2Frames = 0, doorGapFrames = 0;
  private int doorNote1Bin = -1, doorNote2Bin = -1;

  public SoundAlertDetector() {
    for (int i = 0; i < FREQS.length; i++) {
      double omega = 2.0 * Math.PI * FREQS[i] / SAMPLE_RATE_HZ;
      coeff[i] = (float) (2.0 * Math.cos(omega));
    }
    for (int n = 0; n < FRAME_SAMPLES; n++) {
      hann[n] = (float) (0.5 * (1.0 - Math.cos(2.0 * Math.PI * n / (FRAME_SAMPLES - 1))));
    }
  }

  public void reset() {
    noiseRms = 120f;
    echoMuteUntilMs = 0;
    lastAlertAtMs = -COOLDOWN_MS;
    lastAlertType = Alert.NONE;
    clearTrackers();
  }

  public Alert processFrame(short[] samples, int offset, long nowMs, boolean speakerActive) {
    if (samples == null || offset < 0 || offset + FRAME_SAMPLES > samples.length) return Alert.NONE;
    if (speakerActive) {
      echoMuteUntilMs = nowMs + 200L;
      clearTrackers();
      return Alert.NONE;
    }
    if (nowMs < echoMuteUntilMs) {
      clearTrackers();
      return Alert.NONE;
    }

    float totalPower = 0f;
    int bins = FREQS.length;
    float[] s1 = new float[bins];
    float[] s2 = new float[bins];
    for (int n = 0; n < FRAME_SAMPLES; n++) {
      float x = samples[offset + n];
      totalPower += x * x;
      float xw = x * hann[n];
      for (int b = 0; b < bins; b++) {
        float s0 = xw + coeff[b] * s1[b] - s2[b];
        s2[b] = s1[b];
        s1[b] = s0;
      }
    }
    float meanPower = totalPower / FRAME_SAMPLES;
    float rms = (float) Math.sqrt(meanPower);
    if (meanPower < 1e-3f) {
      updateNoiseFloor(rms);
      advanceSilence();
      return Alert.NONE;
    }

    float[] binPower = new float[bins];
    float invN2 = 8.0f / (FRAME_SAMPLES * (float) FRAME_SAMPLES);
    for (int b = 0; b < bins; b++) {
      float p = (s1[b] * s1[b] + s2[b] * s2[b] - coeff[b] * s1[b] * s2[b]) * invN2;
      binPower[b] = Math.max(0f, p);
    }

    float smokeRatio = (binPower[7] + binPower[8] + binPower[9]) / meanPower;
    float hornRatio = (binPower[0] + binPower[1] + binPower[3] + binPower[4]) / meanPower;

    int bestMidBin = -1;
    float bestMidPower = 0f;
    for (int b = 1; b <= 6; b++) {
      if (binPower[b] > bestMidPower) {
        bestMidPower = binPower[b];
        bestMidBin = b;
      }
    }
    float midTonalRatio = bestMidPower / meanPower;

    if (rms < noiseRms * 2.5f && smokeRatio < 0.30f && midTonalRatio < 0.30f) {
      updateNoiseFloor(rms);
    }

    Alert detected = Alert.NONE;

    // 1. UL 217 Smoke Alarm
    boolean smokeActive = smokeRatio >= 0.40f && rms >= 550f && rms >= noiseRms * 1.8f;
    if (smokeActive) {
      if (!smokeInOn) {
        if (smokeOffFrames > 45) smokePulses = 0;
        smokeInOn = true;
        smokeOnFrames = 1;
        smokeOffFrames = 0;
      } else {
        smokeOnFrames++;
        if (smokeOnFrames == 10) {
          smokePulses++;
          if (smokePulses >= 2) {
            detected = Alert.SMOKE_ALARM;
            smokePulses = 0;
          }
        } else if (smokeOnFrames > 45) {
          smokePulses = 0;
        }
      }
    } else {
      if (smokeInOn) {
        if (smokeOnFrames < 8 && smokePulses > 0) smokePulses--;
        smokeInOn = false;
        smokeOnFrames = 0;
      }
      if (++smokeOffFrames > 60) smokePulses = 0;
    }

    // 2. Emergency Siren
    boolean sirenTone = bestMidBin >= 2 && bestMidBin <= 6 && midTonalRatio >= 0.32f && rms >= 450f;
    if (sirenTone) {
      sirenFrames++;
      sirenQuietFrames = 0;
      if (sirenLastBin != -1 && bestMidBin != sirenLastBin) sirenTransitions++;
      sirenLastBin = bestMidBin;
      if (detected == Alert.NONE && sirenFrames >= 35 && sirenTransitions >= 3) {
        detected = Alert.SIREN;
        sirenFrames = 0;
        sirenTransitions = 0;
      }
    } else if (++sirenQuietFrames > 10) {
      sirenFrames = 0;
      sirenTransitions = 0;
      sirenLastBin = -1;
    }

    // 3. Doorbell chime
    boolean chimeTone =
        bestMidBin >= 1 && bestMidBin <= 5 && midTonalRatio >= 0.48f && rms >= 420f
            && smokeRatio < 0.15f;
    if (chimeTone) {
      if (doorStage == 0) {
        if (doorNote1Bin == bestMidBin) {
          if (++doorNote1Frames >= 6) doorStage = 1;
        } else {
          doorNote1Bin = bestMidBin;
          doorNote1Frames = 1;
        }
      } else if (doorStage == 1) {
        if (bestMidBin == doorNote1Bin) {
          if (++doorNote1Frames > 35) {
            doorStage = 0;
            doorNote1Frames = 0;
          }
          doorGapFrames = 0;
        } else {
          doorNote2Bin = bestMidBin;
          doorNote2Frames = 1;
          doorStage = 2;
        }
      } else if (doorStage == 2) {
        if (bestMidBin == doorNote2Bin) {
          if (++doorNote2Frames >= 6 && sirenTransitions < 3) {
            if (detected == Alert.NONE) detected = Alert.DOORBELL;
            doorStage = 0;
            doorNote1Frames = doorNote2Frames = doorGapFrames = 0;
          }
        } else {
          doorStage = 0;
          doorNote1Frames = doorNote2Frames = 0;
        }
      }
    } else if (doorStage == 1) {
      if (++doorGapFrames > 15) {
        doorStage = 0;
        doorGapFrames = 0;
      }
    } else {
      doorStage = 0;
      doorNote1Frames = doorNote2Frames = doorGapFrames = 0;
    }

    // 4. Vehicle Horn
    boolean hornActive =
        hornRatio >= 0.42f && rms >= 1300f && rms >= noiseRms * 2.5f
            && smokeRatio < 0.15f && sirenTransitions < 2;
    if (hornActive) {
      if (++hornFrames >= 16) {
        if (detected == Alert.NONE) detected = Alert.CAR_HORN;
        hornFrames = 0;
      }
    } else {
      hornFrames = 0;
    }

    if (detected != Alert.NONE) {
      boolean inCooldown = (nowMs - lastAlertAtMs) < COOLDOWN_MS;
      if (!inCooldown || (detected == Alert.SMOKE_ALARM && lastAlertType != Alert.SMOKE_ALARM)) {
        lastAlertAtMs = nowMs;
        lastAlertType = detected;
        return detected;
      }
    }
    return Alert.NONE;
  }

  private void updateNoiseFloor(float rms) {
    noiseRms = Math.max(60f, 0.98f * noiseRms + 0.02f * rms);
  }

  private void advanceSilence() {
    if (smokeInOn) {
      smokeInOn = false;
      smokeOnFrames = 0;
    }
    if (++smokeOffFrames > 60) smokePulses = 0;
    if (++sirenQuietFrames > 10) {
      sirenFrames = 0;
      sirenTransitions = 0;
      sirenLastBin = -1;
    }
    hornFrames = 0;
    if (doorStage == 1) {
      if (++doorGapFrames > 15) doorStage = 0;
    } else {
      doorStage = 0;
    }
  }

  private void clearTrackers() {
    smokeInOn = false;
    smokeOnFrames = smokeOffFrames = smokePulses = 0;
    sirenFrames = sirenQuietFrames = sirenTransitions = 0;
    sirenLastBin = -1;
    hornFrames = 0;
    doorStage = doorNote1Frames = doorNote2Frames = doorGapFrames = 0;
    doorNote1Bin = doorNote2Bin = -1;
  }
}
