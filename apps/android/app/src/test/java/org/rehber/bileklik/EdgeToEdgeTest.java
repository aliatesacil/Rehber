package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;
import org.junit.Test;

/**
 * Targeting Android 16 every window draws behind the bars and the cutout (no opt-out), large
 * screens ignore the portrait lock, and back is predictive (onBackPressed and KEYCODE_BACK no longer
 * arrive). The pure edge rule of {@link Ui.Edges}, and on the sources: every screen pads through
 * {@code Ui.onEdges}, and every legacy back path has its Android 16 twin.
 */
public class EdgeToEdgeTest {
  private static final Map<String, String> SOURCES = load();

  private static Map<String, String> load() {
    File dir = new File("src/main/java/org/rehber/bileklik");
    if (!dir.exists()) dir = new File("app/src/main/java/org/rehber/bileklik");
    File[] files = dir.listFiles((d, n) -> n.endsWith(".java"));
    Map<String, String> out = new LinkedHashMap<>();
    if (files == null) return out;
    Arrays.sort(files);
    for (File f : files) {
      try {
        out.put(f.getName(), new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
      } catch (java.io.IOException e) {
        throw new AssertionError(e);
      }
    }
    return out;
  }

  private static Ui.Edges e(int l, int t, int r, int b) {
    return new Ui.Edges(l, t, r, b);
  }

  @Test
  public void barsAndCutoutOverlapTheyDoNotAddUp() {
    // Portrait phone: a 40 px notch inside a 63 px status bar, 48 px navigation bar.
    assertEquals(e(0, 63, 0, 48), e(0, 63, 0, 48).union(e(0, 40, 0, 0)));
    // Landscape: the cutout on the left, the navigation bar on the right.
    assertEquals(e(90, 24, 48, 0), e(0, 24, 48, 0).union(e(90, 0, 0, 0)));
    // Negative values (never expected) count as 0.
    assertEquals(e(0, 0, 0, 0), e(-5, -1, -2, -3));
  }

  @Test
  public void keyboardOnlyAtTheBottomAndNotOnTopOfTheNavigationBar() {
    // The keyboard's inset is measured from the screen edge, navigation bar included.
    assertEquals(e(0, 63, 0, 900), e(0, 63, 0, 48).withKeyboard(900));
    assertEquals(e(0, 63, 0, 48), e(0, 63, 0, 48).withKeyboard(0));
  }

  @Test
  public void wideWindowsKeepAReadableColumn() {
    int max = 720;
    // Phone width: nothing changes.
    assertEquals(e(0, 63, 0, 48), e(0, 63, 0, 48).readable(412, max));
    assertEquals(e(0, 63, 0, 48), e(0, 63, 0, 48).readable(max, max));
    // Tablet in landscape, 1280 wide: 280 on each side, the column is 720.
    Ui.Edges wide = e(0, 24, 0, 48).readable(1280, max);
    assertEquals(e(280, 24, 280, 48), wide);
    assertEquals(max, 1280 - wide.left - wide.right);
    // A larger inset still wins on its side (cutout or navigation bar in landscape).
    assertEquals(e(300, 24, 60, 0), e(300, 24, 0, 0).readable(840, max));
    // Unknown width: unchanged.
    assertEquals(e(1, 2, 3, 4), e(1, 2, 3, 4).readable(0, max));
    assertEquals(720, Ui.MAX_CONTENT_DP);
  }

  @Test
  public void everyScreenPadsThroughOnEdges() {
    int screens = 0;
    for (Map.Entry<String, String> s : SOURCES.entrySet()) {
      String src = s.getValue();
      if (!src.contains("extends Activity") || !src.contains("setContentView(")) continue;
      screens++;
      assertTrue(s.getKey() + ": pads the bars and cutout (Ui.onEdges)", src.contains("ui.onEdges("));
    }
    assertTrue(screens >= 8);
    for (Map.Entry<String, String> s : SOURCES.entrySet()) {
      if (s.getKey().equals("Ui.java")) continue;
      assertFalse(s.getKey() + ": insets only through Ui.onEdges", s.getValue().contains("getSystemWindowInset"));
      assertFalse(s.getKey(), s.getValue().contains("setOnApplyWindowInsetsListener"));
    }
  }

  @Test
  public void everyLegacyBackPathHasItsAndroid16Twin() {
    for (Map.Entry<String, String> s : SOURCES.entrySet()) {
      if (s.getKey().equals("Ui.java")) continue; // defines holdBack
      String src = s.getValue();
      boolean legacy = src.contains("void onBackPressed()") || src.contains("KEYCODE_BACK");
      if (legacy) assertTrue(s.getKey() + ": Android 16 delivers back only to OnBackInvokedCallback", src.contains("Ui.holdBack("));
    }
    // The main screen's countdown dialog: back never cancels it.
    String main = SOURCES.get("MainActivity.java");
    int at = main.indexOf("private void showSosDialog(");
    String dialog = main.substring(at, main.indexOf("private void dismissSosDialog(", at));
    assertTrue(dialog.contains(".setCancelable(false)"));
    assertFalse(dialog.contains("setOnCancelListener"));
    assertTrue(dialog.contains("Ui.holdBack(dialog.getWindow()"));
    assertTrue(SOURCES.get("EmergencyAlertActivity.java").contains("HeadlessPolicy.backClosesAlert("));
  }
}
