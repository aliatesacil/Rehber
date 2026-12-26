package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.BeforeClass;
import org.junit.Test;

/**
 * The phone's port of the wristband sound model against the firmware C++ itself:
 * src/test/resources/sound_model_golden.txt was produced by compiling firmware/sensors/LogMel.h and
 * SoundClassifier.h with g++ and running them on the integer test signals generated below.
 */
public class SoundModelTest {
  private static SoundModel model;

  @BeforeClass
  public static void load() throws Exception {
    // Unit tests run in the module directory; the asset ships in the APK from the same file.
    File f = new File("src/main/assets/" + SoundModel.ASSET);
    assertTrue("missing " + f.getAbsolutePath(), f.isFile());
    try (InputStream in = new FileInputStream(f)) {
      model = SoundModel.read(in);
    }
  }

  /** Same integer generators as the C++ golden program. */
  static final class Signal {
    final int kind;
    int lcg = 2026, phase = 0, n = 0;

    Signal(int kind) {
      this.kind = kind;
    }

    short next() {
      int i = n++;
      switch (kind) {
        case 0:
          return 0;
        case 1:
          lcg = lcg * 1103515245 + 12345;
          return (short) ((((lcg >>> 16) & 0xFFFF) - 32768) / 8);
        case 2:
          return (short) (Integer.remainderUnsigned(i, 16) < 8 ? 8000 : -8000);
        case 3:
          phase = (phase + 1802) & 0xFFFF;
          return (short) ((phase - 32768) / 4);
        case 4:
          return (short) ((i / 1600) % 2 == 0 ? (i % 8 < 4 ? 10000 : -10000) : 0);
        default:
          lcg = lcg * 1103515245 + 12345;
          int s = (i % 32) < 16 ? 6000 : -6000;
          s += (((lcg >>> 16) & 0xFFFF) - 32768) / 16;
          return (short) s;
      }
    }

    short[] hop() {
      short[] h = new short[LogMel.HOP];
      for (int k = 0; k < h.length; k++) h[k] = next();
      return h;
    }
  }

  private static final String[] NAMES = {"silence", "noise", "square1k", "saw440", "beeps2k", "square500noise"};

  /** signal -> ("mel 60" | "probs 50" ...) -> values */
  private static Map<String, Map<String, float[]>> golden() throws Exception {
    Map<String, Map<String, float[]>> out = new LinkedHashMap<>();
    InputStream in = SoundModelTest.class.getClassLoader().getResourceAsStream("sound_model_golden.txt");
    assertNotNull(in);
    try (BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
      String line, current = null;
      while ((line = r.readLine()) != null) {
        if (line.startsWith("#") || line.trim().isEmpty()) continue;
        String[] p = line.trim().split(" ");
        if (p[0].equals("signal")) {
          current = p[1];
          out.put(current, new LinkedHashMap<>());
          continue;
        }
        float[] v = new float[p.length - 2];
        for (int i = 2; i < p.length; i++) v[i - 2] = Float.parseFloat(p[i]);
        out.get(current).put(p[0] + " " + p[1], v);
      }
    }
    return out;
  }

  @Test
  public void assetMatchesTheFirmwareModel() {
    assertEquals("final1-022b966825f5", model.modelId);
    assertEquals(50, model.frames);
    assertEquals(40, model.mels);
    assertEquals(11, model.classes);
    assertEquals(3, model.confirmN);
    // Output order: Other, DoorKnock, Cough, BabyCry, Dog, Cat, WaterRunning, Beep, GlassBreak, Siren, CarHorn.
    SoundKind[] order = {
      null, SoundKind.DOOR_KNOCK, SoundKind.COUGH, SoundKind.BABY_CRY, SoundKind.DOG, SoundKind.CAT,
      SoundKind.WATER_RUNNING, SoundKind.BEEP, SoundKind.GLASS_BREAK, SoundKind.SIREN, SoundKind.CAR_HORN
    };
    for (int k = 1; k < model.classes; k++) assertEquals(order[k], SoundKind.ofCode(model.labelAlert[k]));
    assertEquals(0.95f, model.thresholds[7], 1e-6f);
  }

  @Test
  public void logMelAndClassifierMatchTheFirmwareCpp() throws Exception {
    Map<String, Map<String, float[]>> g = golden();
    assertEquals(NAMES.length, g.size());
    float[] mel = new float[LogMel.MELS];
    float[] probs = new float[model.classes];
    int windows = 0;
    for (int kind = 0; kind < NAMES.length; kind++) {
      Map<String, float[]> want = g.get(NAMES[kind]);
      assertNotNull(NAMES[kind], want);
      Signal s = new Signal(kind);
      LogMel lm = new LogMel();
      List<float[]> frames = new ArrayList<>();
      for (int hop = 1; hop <= 100; hop++) {
        lm.push(s.hop(), 0, mel);
        frames.add(mel.clone());
        if (hop == 60) {
          float[] m = want.get("mel 60");
          for (int b = 0; b < LogMel.MELS; b++)
            assertEquals(NAMES[kind] + " band " + b, m[b], mel[b], 2e-3f + 1e-4f * Math.abs(m[b]));
        }
        if (hop >= 50 && hop % 25 == 0) {
          float[] window = new float[model.windowFloats()];
          for (int i = 0; i < 50; i++) System.arraycopy(frames.get(hop - 50 + i), 0, window, i * 40, 40);
          model.classify(window, probs);
          float[] p = want.get("probs " + hop);
          float sum = 0;
          for (int k = 0; k < model.classes; k++) {
            assertEquals(NAMES[kind] + " window " + hop + " class " + k, p[k], probs[k], 1e-4f);
            sum += probs[k];
          }
          assertEquals(1f, sum, 1e-4f);
          windows++;
        }
      }
    }
    assertEquals(18, windows);
  }

  @Test
  public void pipelineClassifiesTheSameWindowsAndStaysQuietOnSilenceAndNoise() throws Exception {
    Map<String, Map<String, float[]>> g = golden();
    for (int kind = 0; kind < NAMES.length; kind++) {
      SoundModelDecider decider = new SoundModelDecider(model);
      decider.setMask(0x1FFF); // everything on
      SoundModelDecider.Pipeline pipe = new SoundModelDecider.Pipeline(model, decider);
      Signal s = new Signal(kind);
      List<SoundKind> heard = new ArrayList<>();
      for (int hop = 1; hop <= 100; hop++) {
        SoundKind k = pipe.push(s.hop(), 0, hop * 20L, false);
        if (k != null) heard.add(k);
        if (hop >= 50 && hop % 25 == 0) {
          float[] p = g.get(NAMES[kind]).get("probs " + hop);
          for (int c = 0; c < model.classes; c++) assertEquals(p[c], pipe.lastProbs[c], 1e-4f);
        } else if (hop < 50) {
          assertNull(pipe.lastProbs);
        }
      }
      if (kind <= 1) assertTrue(NAMES[kind] + " " + heard, heard.isEmpty());
    }
  }

  // ---- decision layer (SoundRecognizer::onModelWindow) ----

  private static float[] probs(int index, float p) {
    float[] v = new float[11];
    v[0] = 1f - p;
    v[index] = p;
    return v;
  }

  @Test
  public void kOfNThresholdMaskAndCooldown() {
    SoundModelDecider d = new SoundModelDecider(model);
    // Beep: threshold 0.95, 2 of the last 3 windows; off in the default mask.
    assertNull(d.onModelWindow(probs(7, 0.99f), 0, 1, false)); // 1 of 3
    assertNull(d.onModelWindow(probs(7, 0.99f), 500, 2, false)); // 2 of 3, but switched off
    d.setMask(SoundKind.DEFAULT_MASK | SoundKind.BEEP.bit());
    assertEquals(SoundKind.BEEP, d.onModelWindow(probs(7, 0.99f), 1000, 3, false));
    // 30 s cooldown.
    for (int i = 0; i < 6; i++) assertNull(d.onModelWindow(probs(7, 0.99f), 1500 + i * 500L, 4 + i, false));
    // After a gap the history starts again; a window under the threshold does not count.
    assertNull(d.onModelWindow(probs(7, 0.99f), 40_000, 20, false));
    assertNull(d.onModelWindow(probs(7, 0.94f), 40_500, 21, false));
    assertEquals(SoundKind.BEEP, d.onModelWindow(probs(7, 0.99f), 41_000, 22, false));
  }

  @Test
  public void gapsAndOwnSpeechNeverConfirm() {
    SoundModelDecider d = new SoundModelDecider(model);
    d.setMask(0x1FFF);
    assertNull(d.onModelWindow(probs(1, 0.99f), 0, 1, false)); // door knock 2 of 3
    assertNull(d.onModelWindow(probs(1, 0.99f), 500, 3, false)); // window 2 was dropped
    assertNull(d.onModelWindow(probs(1, 0.99f), 1000, 4, true)); // REHBER was speaking
    assertNull(d.onModelWindow(probs(1, 0.99f), 1500, 5, false));
    assertEquals(SoundKind.DOOR_KNOCK, d.onModelWindow(probs(1, 0.99f), 2000, 6, false));
  }

  @Test
  public void safetyFirstAndRuleAlertsShareTheCooldown() {
    SoundModelDecider d = new SoundModelDecider(model);
    d.setMask(0x1FFF);
    float[] both = new float[11];
    both[9] = 0.92f; // siren (safety), 2 of 3
    both[4] = 0.97f; // dog, more probable but not safety
    assertNull(d.onModelWindow(both, 0, 1, false));
    assertEquals(SoundKind.SIREN, d.onModelWindow(both, 500, 2, false));
    assertEquals(SoundKind.DOG, d.onModelWindow(both, 1000, 3, false));
    // The phone's rule detector heard a horn: the model's horn is not announced again within 4 s.
    assertTrue(d.onRuleAlert(SoundKind.CAR_HORN, 10_000));
    assertFalse(d.onRuleAlert(SoundKind.CAR_HORN, 11_000));
    assertNull(d.onModelWindow(probs(10, 0.99f), 12_000, 4, false)); // horn: 1 of 3 suffices, cooling
    assertEquals(SoundKind.CAR_HORN, d.onModelWindow(probs(10, 0.99f), 14_500, 5, false));
    // A switched-off sound is never raised, by either source.
    d.setMask(SoundKind.DEFAULT_MASK & ~SoundKind.DOORBELL.bit());
    assertFalse(d.onRuleAlert(SoundKind.DOORBELL, 100_000));
  }

  @Test
  public void soundKindsMirrorTheFirmwareNumbering() {
    assertEquals(13, SoundKind.values().length);
    for (int c = 1; c <= 13; c++) assertEquals(c, SoundKind.ofCode(c).code);
    assertEquals(0x3F, SoundKind.SMOKE_ALARM.bit() | SoundKind.SIREN.bit() | SoundKind.CAR_HORN.bit()
        | SoundKind.DOORBELL.bit() | SoundKind.GLASS_BREAK.bit() | SoundKind.DOOR_KNOCK.bit());
    assertEquals(SoundKind.DEFAULT_MASK, 0x3F);
    assertFalse(SoundKind.KETTLE.onPhone());
    assertEquals(SoundKind.DOORBELL, SoundKind.of(SoundAlertDetector.Alert.DOORBELL));
    assertNull(SoundKind.of(SoundAlertDetector.Alert.NONE));
    for (SoundKind k : SoundKind.values()) assertFalse(k.message.isEmpty());
    assertEquals(
        "Duman veya yangın alarmı, siren, araç kornası, kapı zili, cam kırılması ve kapı tıklatma"
            + " dinlenecek.",
        SoundKind.describe(SoundKind.DEFAULT_MASK));
    assertEquals("Bebek ağlaması dinlenecek.", SoundKind.describe(SoundKind.BABY_CRY.bit()));
    assertEquals("Hiçbir ses seçili değil.", SoundKind.describe(SoundKind.KETTLE.bit()));
  }
}
