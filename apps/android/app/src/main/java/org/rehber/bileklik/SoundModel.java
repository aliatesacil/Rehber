package org.rehber.bileklik;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * The wristband's sound classifier on the phone: a small depthwise-separable CNN over a 1 s
 * log-mel window (50 frames x 40 bands) with 11 outputs (0 = other; door knock, cough, baby, dog,
 * cat, water, beep, glass, siren, horn). Weights and decision thresholds come from the asset
 * {@code sound_model.bin}, written from {@code firmware/sensors/SoundModelWeights.h} by
 * {@code apps/android/tools/export_sound_model.py}. {@link #classify} is a port of
 * {@code SoundClassifier::classify} (same loops, same float order); SoundModelTest compares its
 * output with the firmware C++.
 */
public final class SoundModel {
  public static final String ASSET = "sound_model.bin";

  public final int frames, mels, classes, stem;
  public final int[] blockOut, blockStride;
  public final float[] thresholds;
  public final int[] confirmK;
  public final int confirmN;
  /** Output index -> firmware SoundAlert value (= {@link SoundKind#code}); 0 for "other". */
  public final int[] labelAlert;
  public final String modelId;
  private final float[] w;
  private final float[][] region = new float[2][];
  private final float[] row;
  private final float[] pooled;

  private SoundModel(ByteBuffer b) throws IOException {
    byte[] magic = new byte[4];
    b.get(magic);
    if (magic[0] != 'R' || magic[1] != 'S' || magic[2] != 'M' || magic[3] != '1')
      throw new IOException("Ses modeli dosyası tanınmadı.");
    frames = b.getInt();
    mels = b.getInt();
    classes = b.getInt();
    stem = b.getInt();
    int blocks = b.getInt();
    if (frames <= 0 || mels <= 0 || classes <= 1 || stem <= 0 || blocks <= 0 || blocks > 16 || classes > 64)
      throw new IOException("Ses modeli boyutları geçersiz.");
    blockOut = new int[blocks];
    blockStride = new int[blocks];
    for (int i = 0; i < blocks; i++) blockOut[i] = b.getInt();
    for (int i = 0; i < blocks; i++) blockStride[i] = b.getInt();
    int count = b.getInt();
    thresholds = new float[classes];
    for (int i = 0; i < classes; i++) thresholds[i] = b.getFloat();
    confirmK = new int[classes];
    for (int i = 0; i < classes; i++) confirmK[i] = b.get() & 0xFF;
    confirmN = b.get() & 0xFF;
    labelAlert = new int[classes];
    for (int i = 0; i < classes; i++) labelAlert[i] = b.get() & 0xFF;
    byte[] id = new byte[b.get() & 0xFF];
    b.get(id);
    modelId = new String(id, java.nio.charset.StandardCharsets.US_ASCII);
    // Shapes as in SoundClassifier.h: the weight count must match the architecture.
    int t = frames, f = mels;
    long weights = 2L * mels;
    int t1 = outDim(t, 2), f1 = outDim(f, 2);
    long r0 = (long) t * f, r1 = (long) t1 * f1 * stem, rowMax = 0;
    weights += 9L * stem + stem;
    t = t1;
    f = f1;
    int c = stem;
    for (int i = 0; i < blocks; i++) {
      int co = blockOut[i], st = blockStride[i];
      int t2 = outDim(t, st), f2 = outDim(f, st);
      long out = (long) t2 * f2 * co;
      if (i % 2 == 0) r0 = Math.max(r0, out);
      else r1 = Math.max(r1, out);
      rowMax = Math.max(rowMax, (long) f2 * c);
      weights += 9L * c + c + (long) co * c + co;
      t = t2;
      f = f2;
      c = co;
    }
    weights += (long) classes * c + classes;
    if (weights != count || b.remaining() != 4L * count)
      throw new IOException("Ses modeli ağırlık sayısı mimariyle uyuşmuyor.");
    w = new float[count];
    b.asFloatBuffer().get(w);
    region[0] = new float[(int) r0];
    region[1] = new float[(int) r1];
    row = new float[(int) rowMax];
    pooled = new float[c];
  }

  public static SoundModel read(InputStream in) throws IOException {
    ByteArrayOutputStream out = new ByteArrayOutputStream(1 << 17);
    byte[] buf = new byte[8192];
    int n;
    while ((n = in.read(buf)) != -1) {
      out.write(buf, 0, n);
      if (out.size() > 4 << 20) throw new IOException("Ses modeli dosyası çok büyük.");
    }
    try {
      return new SoundModel(ByteBuffer.wrap(out.toByteArray()).order(ByteOrder.LITTLE_ENDIAN));
    } catch (java.nio.BufferUnderflowException e) {
      throw new IOException("Ses modeli dosyası eksik.");
    }
  }

  static int outDim(int n, int stride) {
    return (n + 2 - 3) / stride + 1;
  }

  public int windowFloats() {
    return frames * mels;
  }

  /**
   * One window ([frame][band], oldest frame first) in, {@link #classes} softmax probabilities out.
   * Not thread-safe (reuses its activation buffers); call from one thread.
   */
  public void classify(float[] window, float[] probs) {
    int wo = 0;
    float[] x = region[0];
    for (int t = 0; t < frames; t++)
      for (int b = 0; b < mels; b++) x[t * mels + b] = (window[t * mels + b] - w[b]) * w[mels + b];
    wo += 2 * mels;
    int t = frames, f = mels;
    {
      int to = outDim(t, 2), fo = outDim(f, 2);
      int wk = wo, bias = wo + 9 * stem;
      float[] in = region[0], out = region[1];
      for (int i = 0; i < to; i++) {
        for (int j = 0; j < fo; j++) {
          int o = (i * fo + j) * stem;
          for (int ch = 0; ch < stem; ch++) out[o + ch] = w[bias + ch];
          for (int kt = 0; kt < 3; kt++) {
            int ti = 2 * i - 1 + kt;
            if (ti < 0 || ti >= t) continue;
            for (int kf = 0; kf < 3; kf++) {
              int fi = 2 * j - 1 + kf;
              if (fi < 0 || fi >= f) continue;
              float v = in[ti * f + fi];
              int wt = wk + (kt * 3 + kf) * stem;
              for (int ch = 0; ch < stem; ch++) out[o + ch] += w[wt + ch] * v;
            }
          }
          for (int ch = 0; ch < stem; ch++) out[o + ch] = out[o + ch] > 0f ? out[o + ch] : 0f;
        }
      }
      wo += 9 * stem + stem;
      t = to;
      f = fo;
    }
    int c = stem;
    int blocks = blockOut.length;
    for (int blk = 0; blk < blocks; blk++) {
      int co = blockOut[blk], st = blockStride[blk];
      int to = outDim(t, st), fo = outDim(f, st);
      int dwW = wo, dwB = wo + 9 * c, pwW = dwB + c, pwB = pwW + co * c;
      float[] in = region[(blk + 1) % 2], out = region[blk % 2];
      for (int i = 0; i < to; i++) {
        for (int j = 0; j < fo; j++) {
          int r = j * c;
          for (int ch = 0; ch < c; ch++) row[r + ch] = w[dwB + ch];
          for (int kt = 0; kt < 3; kt++) {
            int ti = st * i - 1 + kt;
            if (ti < 0 || ti >= t) continue;
            for (int kf = 0; kf < 3; kf++) {
              int fi = st * j - 1 + kf;
              if (fi < 0 || fi >= f) continue;
              int src = (ti * f + fi) * c;
              int wt = dwW + (kt * 3 + kf) * c;
              for (int ch = 0; ch < c; ch++) row[r + ch] += w[wt + ch] * in[src + ch];
            }
          }
          for (int ch = 0; ch < c; ch++) row[r + ch] = row[r + ch] > 0f ? row[r + ch] : 0f;
        }
        for (int oc = 0; oc < co; oc++) {
          int wr = pwW + oc * c;
          float bias = w[pwB + oc];
          for (int j = 0; j < fo; j++) {
            int src = j * c;
            float acc = bias;
            for (int ch = 0; ch < c; ch++) acc += w[wr + ch] * row[src + ch];
            out[(i * fo + j) * co + oc] = acc > 0f ? acc : 0f;
          }
        }
      }
      wo = pwB + co;
      t = to;
      f = fo;
      c = co;
    }
    float[] in = region[(blocks + 1) % 2];
    for (int ch = 0; ch < c; ch++) pooled[ch] = 0f;
    for (int p = 0; p < t * f; p++) {
      int src = p * c;
      for (int ch = 0; ch < c; ch++) pooled[ch] += in[src + ch];
    }
    float invN = 1.f / (float) (t * f);
    for (int ch = 0; ch < c; ch++) pooled[ch] *= invN;
    int fcW = wo, fcB = wo + classes * c;
    float mx = -1e30f;
    for (int k = 0; k < classes; k++) {
      float acc = w[fcB + k];
      int wr = fcW + k * c;
      for (int ch = 0; ch < c; ch++) acc += w[wr + ch] * pooled[ch];
      probs[k] = acc;
      if (acc > mx) mx = acc;
    }
    float sum = 0f;
    for (int k = 0; k < classes; k++) {
      probs[k] = (float) Math.exp(probs[k] - mx);
      sum += probs[k];
    }
    float inv = 1.f / sum;
    for (int k = 0; k < classes; k++) probs[k] *= inv;
  }
}
