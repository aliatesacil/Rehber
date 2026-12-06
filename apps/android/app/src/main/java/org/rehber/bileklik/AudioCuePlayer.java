package org.rehber.bileklik;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.os.Build;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Accessibility-first earcon, audio-focus ducking, and phone-haptic player shared by
 * {@link MainActivity} and {@link InstantReadActivity}.
 *
 * <ul>
 *   <li>Uses {@link AudioAttributes#USAGE_ASSISTANCE_ACCESSIBILITY} and transient ducking focus
 *       ({@link AudioManager#AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK}) so music/podcasts dip gently
 *       instead of colliding with REHBER cues.
 *   <li>Synthesizes profile-tuned sine earcons strictly inside {@link UserProfile#earconMinHz}..
 *       {@link UserProfile#earconMaxHz} (500-1800 Hz for presbycusis-friendly Senior mode) and
 *       caps loudness by {@link UserProfile#maxVolumePercent}.
 *   <li>In quiet/school mode, suppresses non-urgent audio earcons while keeping haptic feedback.
 * </ul>
 */
final class AudioCuePlayer {
  enum Earcon {
    ACK,
    TICK,
    DONE,
    WARN
  }

  private static final int SAMPLE_RATE = 16000;
  private final Context context;
  private final AudioManager audioManager;
  private final AudioFocusRequest focusRequest;
  private final ExecutorService audioExec = Executors.newSingleThreadExecutor();
  private volatile boolean closed = false;
  private volatile boolean focusHeld = false;

  AudioCuePlayer(Context ctx) {
    this.context = ctx.getApplicationContext();
    this.audioManager = this.context.getSystemService(AudioManager.class);
    AudioAttributes attrs =
        new AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build();
    this.focusRequest =
        new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
            .setAudioAttributes(attrs)
            .setWillPauseWhenDucked(false)
            .build();
  }

  void requestSpeechDuckFocus() {
    if (audioManager == null || focusHeld) return;
    try {
      if (audioManager.requestAudioFocus(focusRequest) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED) {
        focusHeld = true;
      }
    } catch (RuntimeException ignored) {
    }
  }

  void abandonSpeechDuckFocus() {
    if (audioManager == null || !focusHeld) return;
    focusHeld = false;
    try {
      audioManager.abandonAudioFocusRequest(focusRequest);
    } catch (RuntimeException ignored) {
    }
  }

  /** Plays a soft profile-tuned earcon off the UI thread. Silent when {@code quietMode} is on. */
  void playEarcon(Earcon kind, UserProfile profile, boolean quietMode) {
    if (closed || quietMode) return;
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    final int hz;
    final int durationMs;
    final float baseGain;
    switch (kind) {
      case ACK:
        hz = p.clampEarconHz(p.earconAckHz);
        durationMs = 40;
        baseGain = 0.28f;
        break;
      case DONE:
        hz = p.clampEarconHz(Math.min(p.earconMaxHz, p.earconAckHz + 160));
        durationMs = 55;
        baseGain = 0.26f;
        break;
      case WARN:
        hz = p.clampEarconHz(Math.max(p.earconMinHz, p.earconTickHz - 120));
        durationMs = 70;
        baseGain = 0.30f;
        break;
      case TICK:
      default:
        hz = p.clampEarconHz(p.earconTickHz);
        durationMs = 26;
        baseGain = 0.16f;
        break;
    }
    final float gain = baseGain * p.ttsVolumeFraction();
    audioExec.execute(() -> playPcm(LightSeeker.tone(hz, durationMs, SAMPLE_RATE, gain)));
  }

  private void playPcm(short[] pcm) {
    if (closed || pcm == null || pcm.length == 0) return;
    AudioTrack track = null;
    try {
      int minBuf =
          AudioTrack.getMinBufferSize(
              SAMPLE_RATE, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
      int bytes = Math.max(minBuf, pcm.length * 2);
      track =
          new AudioTrack.Builder()
              .setAudioAttributes(
                  new AudioAttributes.Builder()
                      .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                      .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                      .build())
              .setAudioFormat(
                  new AudioFormat.Builder()
                      .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                      .setSampleRate(SAMPLE_RATE)
                      .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                      .build())
              .setTransferMode(AudioTrack.MODE_STATIC)
              .setBufferSizeInBytes(bytes)
              .build();
      track.write(pcm, 0, pcm.length);
      track.play();
      long waitMs = Math.max(30L, (pcm.length * 1000L) / SAMPLE_RATE + 15L);
      try {
        Thread.sleep(waitMs);
      } catch (InterruptedException ignored) {
        Thread.currentThread().interrupt();
      }
    } catch (RuntimeException ignored) {
    } finally {
      if (track != null) {
        try {
          track.stop();
        } catch (RuntimeException ignored) {
        }
        track.release();
      }
    }
  }

  /** Plays a short scaled phone vibration pulse (scaled by {@link UserProfile#hapticScalePermille}). */
  void vibrateTap(long durationMs, UserProfile profile) {
    Vibrator v = getVibrator();
    if (v == null || !v.hasVibrator()) return;
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    int amp = Math.max(50, Math.min(255, Math.round(160f * p.hapticScalePermille / 1000f)));
    try {
      v.vibrate(VibrationEffect.createOneShot(Math.max(15L, durationMs), amp));
    } catch (RuntimeException ignored) {
    }
  }

  /** Plays a silent {@link HapticClock.Pattern} directly on the phone's vibration motor. */
  boolean vibrateClock(HapticClock.Pattern pattern, UserProfile profile) {
    if (pattern == null || pattern.count() == 0) return false;
    Vibrator v = getVibrator();
    if (v == null || !v.hasVibrator()) return false;
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    long[] timings = pattern.toVibrationTimings();
    int[] amps = pattern.toVibrationAmplitudes(p.hapticScalePermille);
    try {
      v.vibrate(VibrationEffect.createWaveform(timings, amps, -1));
      return true;
    } catch (RuntimeException ignored) {
      return false;
    }
  }

  void cancelVibration() {
    Vibrator v = getVibrator();
    if (v != null) {
      try {
        v.cancel();
      } catch (RuntimeException ignored) {
      }
    }
  }

  @SuppressWarnings("deprecation")
  private Vibrator getVibrator() {
    if (Build.VERSION.SDK_INT >= 31) {
      VibratorManager vm = context.getSystemService(VibratorManager.class);
      return vm == null ? null : vm.getDefaultVibrator();
    }
    return context.getSystemService(Vibrator.class);
  }

  void close() {
    closed = true;
    abandonSpeechDuckFocus();
    cancelVibration();
    audioExec.shutdownNow();
  }
}
