package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.junit.Test;

/** The arm movement recording: file format shared with scripts/tests/eval_arm_recordings.py, plan and quality check. */
public class ArmRecordingTest {
  private static String repo(String path) throws Exception {
    for (String up : new String[] {"../../../", "../../", ""}) {
      File f = new File(up + path);
      if (f.exists()) return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
    }
    throw new AssertionError(path);
  }

  @Test
  public void writesTheFileTheComputerReads() throws Exception {
    StringBuilder s = new StringBuilder(ArmRecording.header(ArmRecording.Kind.STANDING, true, true));
    ArmRecording.acceleration(s, 1_000_000_000L, 0.11768f, -9.78703f, 0.392266f);
    ArmRecording.rotation(s, 1_000_100_000L, 0.0087266f, -0.0541052f, 0f);
    ArmRecording.mark(s, 1_010_000_000L, ArmRecording.Motion.TWIST_DOWN, 1);
    ArmRecording.acceleration(s, 1_010_200_000L, -0.06865f, -9.83607f, 0.372653f);
    ArmRecording.rotation(s, 1_010_300_000L, -0.2094395f, 5.2359878f, 0.7941248f);
    ArmRecording.mark(s, 1_500_000_000L, ArmRecording.Motion.JAR, 2);
    ArmRecording.end(s, 1_600_000_000L);
    assertEquals(repo("tests/media/fixtures/kol-kaydi-ornek.csv"), s.toString());
    String right = ArmRecording.header(ArmRecording.Kind.DAILY, false, false);
    assertTrue(right.contains("tur=gunluk") && right.contains("kol=sag") && right.contains("yuz=ic"));
  }

  @Test
  public void nothingPersonalIsWritten() {
    String h = ArmRecording.header(ArmRecording.Kind.WALKING, true, true);
    for (String word : new String[] {"ad=", "telefon", "konum", "model", "tarih"}) assertFalse(word, h.contains(word));
  }

  @Test
  public void guidedPlansAskForEveryMovementAndSpeakPlainly() {
    List<ArmRecording.Step> standing = ArmRecording.plan(ArmRecording.Kind.STANDING);
    assertEquals(6, count(standing, ArmRecording.Motion.TWIST_DOWN));
    assertEquals(6, count(standing, ArmRecording.Motion.TWIST_UP));
    assertEquals(4, count(standing, ArmRecording.Motion.JAR));
    assertEquals(3, count(standing, ArmRecording.Motion.EAR));
    List<ArmRecording.Step> walking = ArmRecording.plan(ArmRecording.Kind.WALKING);
    assertEquals(8, count(walking, ArmRecording.Motion.TWIST_WALK));
    assertEquals(8, walking.size());
    assertTrue(ArmRecording.plan(ArmRecording.Kind.DAILY).isEmpty());
    ArmRecording.Motion before = null;
    for (ArmRecording.Step s : standing) {
      assertFalse(s.say.isEmpty());
      // The whole instruction once, then only "Bir daha."
      assertEquals(s.motion == before, s.say.equals("Bir daha."));
      // The photo gesture is followed by a second of holding still, which needs room before the next prompt.
      assertTrue(s.windowMs >= (s.motion == ArmRecording.Motion.TWIST_UP ? 5000 : 3500));
      before = s.motion;
    }
  }

  private static int count(List<ArmRecording.Step> plan, ArmRecording.Motion m) {
    int n = 0;
    for (ArmRecording.Step s : plan) if (s.motion == m) n++;
    return n;
  }

  @Test
  public void fileNamesAreSafeAndReadBack() {
    String name = ArmRecording.fileName(ArmRecording.Kind.DAILY, 2026, 12, 24, 9, 5, 7);
    assertEquals("kol-gunluk-20261224-090507.csv", name);
    assertEquals("Günlük kayıt, 24.12.2026 09:05", ArmRecording.title(name));
    Set<String> kinds = new HashSet<>();
    for (ArmRecording.Kind k : ArmRecording.Kind.values()) {
      assertTrue(k.code.matches("[a-z]+"));
      kinds.add(k.code);
    }
    assertEquals(3, kinds.size());
    for (String bad : new String[] {"../x.csv", "kol-gunluk.csv", "kol-baska-20261224-090507.csv", "", null})
      assertNull(ArmRecording.title(bad));
  }

  @Test
  public void aSlowOrHoleySensorIsSaid() {
    ArmRecording.Quality good = new ArmRecording.Quality();
    ArmRecording.Quality slow = new ArmRecording.Quality();
    ArmRecording.Quality hole = new ArmRecording.Quality();
    ArmRecording.Quality noGyro = new ArmRecording.Quality();
    for (int i = 0; i < 500; i++) {
      long t = i * 10_000_000L;
      good.acceleration(t);
      good.rotation(t);
      slow.acceleration(t * 5);
      slow.rotation(t * 5);
      hole.acceleration(t + (i > 250 ? 600_000_000L : 0));
      hole.rotation(t);
      noGyro.acceleration(t);
    }
    assertTrue(good.usable());
    assertFalse(slow.usable());
    assertFalse(hole.usable());
    assertFalse(noGyro.usable());
    assertFalse(new ArmRecording.Quality().usable());
    assertTrue(good.sentence().contains("kullanılabilir"));
    assertTrue(hole.sentence().contains("boşluk"));
    assertTrue(slow.sentence().contains("yavaş"));
    assertEquals(4990, good.durationMs());
  }

  @Test
  public void marksUseTheSensorsOwnClock() {
    // Most phones stamp samples with the time since boot; some use another clock.
    assertEquals(0L, ArmRecording.clockOffsetNs(5_000_000_000L, 4_998_000_000L));
    assertEquals(4_000_000_000_000L, ArmRecording.clockOffsetNs(5_000_000_000_000L, 1_000_000_000_000L));
  }

  @Test
  public void theScreenRecordsMotionOnly() throws Exception {
    String src = repo("apps/android/app/src/main/java/org/rehber/bileklik/ArmRecorderActivity.java");
    for (String no : new String[] {"HttpsClient", "AudioRecord", "MediaRecorder", "LocationManager", "Camera", "vibrate"})
      assertFalse(no, src.contains(no));
    assertTrue(src.contains("TYPE_GYROSCOPE") && src.contains("getFilesDir()"));
    assertTrue(src.contains("ShareChooser.create("));
    String manifest = repo("apps/android/app/src/main/AndroidManifest.xml");
    int at = manifest.indexOf("android:name=\".ArmRecorderActivity\"");
    assertTrue(at > 0 && manifest.substring(at, at + 60).contains("android:exported=\"false\""));
    assertTrue(repo("apps/android/app/src/main/java/org/rehber/bileklik/MainActivity.java").contains("ArmRecorderActivity.class"));
  }
}
