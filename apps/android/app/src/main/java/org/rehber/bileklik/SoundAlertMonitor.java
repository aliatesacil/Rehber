package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.media.audiofx.AcousticEchoCanceler;
import android.media.audiofx.AutomaticGainControl;
import android.media.audiofx.NoiseSuppressor;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;
import android.os.SystemClock;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Low-latency on-device 16 kHz AudioRecord loop feeding {@link AudioFrontEnd} (4th-order 120 Hz
 * HPF + adaptive AGC + fast VAD) and {@link SoundAlertDetector}.
 * Attaches Android hardware NoiseSuppressor, AcousticEchoCanceler, and AutomaticGainControl when
 * available, runs at URGENT_AUDIO priority so concurrent camera OCR never starves audio, writes
 * zero audio to disk/network, and automatically mutes during REHBER TTS playback.
 */
public final class SoundAlertMonitor {
  public interface Callback {
    boolean isTtsSpeaking();

    void onSoundAlert(SoundAlertDetector.Alert alert);

    /** A sound recognised by the wristband's model (door knock, baby, glass, …); main thread. */
    default void onModelSound(SoundKind kind) {}
  }

  /** Wristband sound model (SoundModel); null = rule detector only. Picked up by a running loop. */
  private volatile SoundModel model;
  /** Per-sound on/off mask, bit (SoundKind.code - 1); applies to rule and model sounds. */
  private volatile int mask = SoundKind.DEFAULT_MASK;

  public void setModel(SoundModel m) {
    model = m;
  }

  public void setMask(int m) {
    mask = m;
  }

  private final Callback callback;
  private final Handler main = new Handler(Looper.getMainLooper());
  private final AtomicBoolean running = new AtomicBoolean(false);
  private volatile AudioRecord activeRecord;
  private Thread worker;

  public SoundAlertMonitor(Callback callback) {
    this.callback = callback;
  }

  public boolean isRunning() {
    return running.get();
  }

  @SuppressLint("MissingPermission")
  public boolean start() {
    if (!running.compareAndSet(false, true)) return true;
    int minBuf =
        AudioRecord.getMinBufferSize(
            SoundAlertDetector.SAMPLE_RATE_HZ,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT);
    if (minBuf <= 0) {
      running.set(false);
      return false;
    }
    int bufBytes = Math.max(minBuf, SoundAlertDetector.FRAME_SAMPLES * 8);
    AudioRecord rec = openAudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION, bufBytes);
    if (rec == null) rec = openAudioRecord(MediaRecorder.AudioSource.MIC, bufBytes);
    if (rec == null) {
      running.set(false);
      return false;
    }

    final AudioRecord recordRef = rec;
    activeRecord = recordRef;
    final int sessionId = recordRef.getAudioSessionId();
    final NoiseSuppressor ns = attachNoiseSuppressor(sessionId);
    final AcousticEchoCanceler aec = attachEchoCanceler(sessionId);
    final AutomaticGainControl agc = attachHardwareAgc(sessionId);

    worker =
        new Thread(
            () -> {
              try {
                Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO);
              } catch (RuntimeException ignored) {
              }
              AudioFrontEnd frontEnd = new AudioFrontEnd();
              SoundAlertDetector detector = new SoundAlertDetector();
              short[] rawSub = new short[AudioFrontEnd.SUBFRAME_SAMPLES];
              short[] cleanFrame = new short[SoundAlertDetector.FRAME_SAMPLES];
              // The model was trained on unprocessed audio: it gets the raw frame, not the AGC'd one.
              short[] rawFrame = new short[SoundAlertDetector.FRAME_SAMPLES];
              SoundModelDecider decider = null;
              SoundModelDecider.Pipeline pipeline = null;
              long lastSpeakingAt = Long.MIN_VALUE / 2;
              int halfIndex = 0;
              int consecutiveErrors = 0;
              try {
                while (running.get()) {
                  int filled = 0;
                  boolean readError = false;
                  while (filled < rawSub.length && running.get()) {
                    int n = recordRef.read(rawSub, filled, rawSub.length - filled);
                    if (n < 0) {
                      readError = true;
                      break;
                    }
                    if (n == 0) {
                      // Brief backoff so repeated 0-sample reads never spin at URGENT_AUDIO.
                      SystemClock.sleep(5);
                      break;
                    }
                    filled += n;
                  }
                  if (readError) {
                    if (++consecutiveErrors >= 5) {
                      running.set(false);
                      break;
                    }
                    continue;
                  }
                  if (filled != rawSub.length || !running.get()) continue;
                  consecutiveErrors = 0;
                  long now = SystemClock.elapsedRealtime();
                  boolean speaking = callback.isTtsSpeaking();
                  int outOff = halfIndex * AudioFrontEnd.SUBFRAME_SAMPLES;
                  System.arraycopy(rawSub, 0, rawFrame, outOff, rawSub.length);
                  frontEnd.processSubFrame(rawSub, 0, cleanFrame, outOff, now, speaking);
                  if (halfIndex == 0) {
                    halfIndex = 1;
                    continue;
                  }
                  halfIndex = 0;
                  SoundAlertDetector.Alert hit =
                      detector.processFrame(cleanFrame, 0, now, speaking);
                  SoundModel m = model;
                  if (pipeline == null && m != null) {
                    decider = new SoundModelDecider(m);
                    pipeline = new SoundModelDecider.Pipeline(m, decider);
                  }
                  int currentMask = mask;
                  if (hit != SoundAlertDetector.Alert.NONE) {
                    SoundKind kind = SoundKind.of(hit);
                    // One cooldown for both sources (a siren heard by rules and model is one alert).
                    boolean announce =
                        kind == null
                            || (decider != null
                                ? setMaskAndFire(decider, currentMask, kind, now)
                                : kind.enabledIn(currentMask));
                    if (announce) main.post(() -> callback.onSoundAlert(hit));
                  }
                  if (pipeline != null) {
                    if (speaking) lastSpeakingAt = now;
                    decider.setMask(currentMask);
                    // Our own speech and its echo tail must not be classified as a sound.
                    SoundKind heard =
                        pipeline.push(rawFrame, 0, now, speaking || now - lastSpeakingAt < 500);
                    if (heard != null) main.post(() -> callback.onModelSound(heard));
                  }
                }
              } finally {
                releaseEffect(ns);
                releaseEffect(aec);
                releaseEffect(agc);
                try {
                  recordRef.stop();
                } catch (IllegalStateException ignored) {
                }
                recordRef.release();
                if (activeRecord == recordRef) activeRecord = null;
              }
            },
            "rehber-sound-monitor");
    worker.start();
    return true;
  }

  private static boolean setMaskAndFire(
      SoundModelDecider decider, int mask, SoundKind kind, long now) {
    decider.setMask(mask);
    return decider.onRuleAlert(kind, now);
  }

  public void stop() {
    if (!running.compareAndSet(true, false)) return;
    AudioRecord rec = activeRecord;
    if (rec != null) {
      try {
        rec.stop();
      } catch (IllegalStateException ignored) {
      }
    }
    Thread t = worker;
    worker = null;
    if (t != null) {
      try {
        t.join(250);
      } catch (InterruptedException ignored) {
      }
    }
  }

  @SuppressLint("MissingPermission")
  private static AudioRecord openAudioRecord(int source, int bufBytes) {
    AudioRecord rec = null;
    try {
      rec =
          new AudioRecord(
              source,
              SoundAlertDetector.SAMPLE_RATE_HZ,
              AudioFormat.CHANNEL_IN_MONO,
              AudioFormat.ENCODING_PCM_16BIT,
              bufBytes);
      if (rec.getState() != AudioRecord.STATE_INITIALIZED) {
        rec.release();
        return null;
      }
      rec.startRecording();
      return rec;
    } catch (RuntimeException e) {
      if (rec != null) {
        try {
          rec.release();
        } catch (RuntimeException ignored) {
        }
      }
      return null;
    }
  }

  private static NoiseSuppressor attachNoiseSuppressor(int sessionId) {
    try {
      if (!NoiseSuppressor.isAvailable()) return null;
      NoiseSuppressor ns = NoiseSuppressor.create(sessionId);
      if (ns != null) ns.setEnabled(true);
      return ns;
    } catch (RuntimeException e) {
      return null;
    }
  }

  private static AcousticEchoCanceler attachEchoCanceler(int sessionId) {
    try {
      if (!AcousticEchoCanceler.isAvailable()) return null;
      AcousticEchoCanceler aec = AcousticEchoCanceler.create(sessionId);
      if (aec != null) aec.setEnabled(true);
      return aec;
    } catch (RuntimeException e) {
      return null;
    }
  }

  private static AutomaticGainControl attachHardwareAgc(int sessionId) {
    try {
      if (!AutomaticGainControl.isAvailable()) return null;
      AutomaticGainControl agc = AutomaticGainControl.create(sessionId);
      if (agc != null) agc.setEnabled(true);
      return agc;
    } catch (RuntimeException e) {
      return null;
    }
  }

  private static void releaseEffect(android.media.audiofx.AudioEffect fx) {
    if (fx == null) return;
    try {
      fx.release();
    } catch (RuntimeException ignored) {
    }
  }
}
