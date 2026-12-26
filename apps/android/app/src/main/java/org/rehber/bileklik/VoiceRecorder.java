package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.Handler;
import android.os.Looper;
import java.util.Arrays;

/**
 * Records one spoken question for the phone assistant: 16 kHz mono 16-bit PCM in memory, at most
 * 15 s ({@link Pcm#MAX_BYTES}). Nothing is written to a file; {@link #stop} hands the bytes over and
 * wipes its own buffer, {@link #cancel} drops them. The caller checks RECORD_AUDIO first.
 *
 * <p>Threads: the reader thread owns its {@link AudioRecord} (it releases it when its loop ends, so
 * a release never races a blocked {@code read}); the buffer is written and taken only under {@link
 * #lock}, and the reader writes only while {@link #capturing} — checked under the lock — so once
 * {@link #stop} or {@link #cancel} holds the lock nothing more is written.
 */
final class VoiceRecorder {
  interface Listener {
    /** Main thread: 15 s are full, recording stopped by itself; call {@link #stop}. */
    void onFull();

    /** Main thread: the speaker has finished ({@code spoke}) or said nothing for seven seconds. */
    void onQuiet(boolean spoke);

    /** Main thread: the microphone stopped delivering audio. */
    void onFailed();
  }

  private final Handler main = new Handler(Looper.getMainLooper());
  private final Listener listener;
  private final Object lock = new Object();
  private final byte[] buffer = new byte[Pcm.MAX_BYTES];
  /** Between start and stop/cancel (stays true after 15 s fill up until the caller stops). */
  private volatile boolean active;
  /** The reader may still write; changed only under {@link #lock}. */
  private boolean capturing;
  private int length;
  private AudioRecord record;
  private Thread reader;

  VoiceRecorder(Listener listener) {
    this.listener = listener;
  }

  /** True from {@link #start} until {@link #stop} or {@link #cancel}, also once 15 s are full. */
  boolean isRunning() {
    return active;
  }

  /** False when the microphone could not be opened (busy, no permission, no device). */
  @SuppressLint("MissingPermission") // the caller checks RECORD_AUDIO just before
  boolean start() {
    if (active) return true;
    int min =
        AudioRecord.getMinBufferSize(
            Pcm.SAMPLE_RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
    if (min <= 0) return false;
    AudioRecord r = open(MediaRecorder.AudioSource.VOICE_RECOGNITION, min);
    if (r == null) r = open(MediaRecorder.AudioSource.MIC, min);
    if (r == null) return false;
    try {
      r.startRecording();
    } catch (IllegalStateException | SecurityException e) {
      r.release();
      return false;
    }
    if (r.getRecordingState() != AudioRecord.RECORDSTATE_RECORDING) {
      r.release();
      return false;
    }
    synchronized (lock) {
      length = 0;
      capturing = true;
    }
    record = r;
    active = true;
    final AudioRecord rec = r;
    reader = new Thread(() -> readLoop(rec), "rehber-voice-question");
    reader.start();
    return true;
  }

  @SuppressLint("MissingPermission")
  private static AudioRecord open(int source, int min) {
    AudioRecord r = null;
    try {
      r =
          new AudioRecord(
              source,
              Pcm.SAMPLE_RATE,
              AudioFormat.CHANNEL_IN_MONO,
              AudioFormat.ENCODING_PCM_16BIT,
              Math.max(min, 8192));
      if (r.getState() != AudioRecord.STATE_INITIALIZED) {
        r.release();
        return null;
      }
      return r;
    } catch (IllegalArgumentException | SecurityException | UnsupportedOperationException e) {
      if (r != null) r.release();
      return null;
    }
  }

  private void readLoop(AudioRecord rec) {
    short[] chunk = new short[1024];
    SpeechEnd end = new SpeechEnd();
    boolean told = false;
    try {
      while (true) {
        int n = rec.read(chunk, 0, chunk.length);
        synchronized (lock) {
          if (!capturing) break;
          if (n < 0) {
            capturing = false;
            main.post(listener::onFailed);
            break;
          }
          length += Pcm.putLittleEndian(chunk, n, buffer, length);
          SpeechEnd.State heard = told ? SpeechEnd.State.LISTENING : end.add(chunk, n);
          if (heard != SpeechEnd.State.LISTENING) {
            told = true;
            boolean spoke = heard == SpeechEnd.State.DONE;
            main.post(() -> { if (reader != null && record == rec) listener.onQuiet(spoke); });
          }
          if (length >= buffer.length) {
            capturing = false;
            main.post(listener::onFull);
            break;
          }
        }
      }
    } finally {
      Arrays.fill(chunk, (short) 0);
      rec.release(); // stops it too; here, on the reader thread: never while a read is blocked
    }
  }

  /** Stops and returns what was recorded (whole samples, ≤ 15 s); the internal buffer is wiped. */
  byte[] stop() {
    halt();
    synchronized (lock) {
      byte[] out = Pcm.take(buffer, length);
      Arrays.fill(buffer, (byte) 0);
      length = 0;
      return out;
    }
  }

  /** Stops and drops the recording. */
  void cancel() {
    halt();
    synchronized (lock) {
      Arrays.fill(buffer, (byte) 0);
      length = 0;
    }
  }

  /** Ends capturing (under the lock), unblocks the reader and waits briefly for it to finish. */
  private void halt() {
    active = false;
    synchronized (lock) {
      capturing = false;
    }
    AudioRecord r = record;
    record = null;
    if (r != null) {
      try {
        r.stop(); // returns a blocked read at once; the reader thread releases the record
      } catch (IllegalStateException ignored) {
        // already stopped or released by the reader
      }
    }
    Thread t = reader;
    reader = null;
    if (t != null) {
      long until = System.currentTimeMillis() + 2000;
      while (t.isAlive() && System.currentTimeMillis() < until) {
        try {
          t.join(100);
        } catch (InterruptedException e) {
          Thread.currentThread().interrupt();
          break;
        }
      }
    }
  }
}
