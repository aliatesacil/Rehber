package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.Test;

/**
 * Contrast of the palette, computed from values/colors.xml and values-night/colors.xml with the
 * formulas of WCAG 2.2 ("relative luminance", "contrast ratio"): 4.5:1 for text (SC 1.4.3; the
 * 3:1 for large text is not used), 3:1 for what identifies a control or its state (SC 1.4.11).
 * EN 301 549 11.1.4.3 and 11.1.4.11 ask for the same. What a screen really draws is not measured.
 */
public class ContrastTest {
  private static final double TEXT = 4.5, SHAPE = 3;

  /** Text colour, then every surface it stands on. "a over b" is a translucent fill on b. */
  private static final String[][] TEXTS = {
    {"text", "bg", "surface", "surface_variant", "dialog"},
    {"text_muted", "bg", "surface", "surface_variant", "dialog"}, // hints, labels and tiles too
    {"primary", "dialog"}, // buttons of a dialog
    {"stop_text", "surface"},
    {"danger_text", "surface", "bg"},
    {"on_primary_container", "primary_container", "surface"},
    {"on_ok_container", "ok_container"},
    {"on_warn_container", "warn_container"},
    {"on_danger_container", "danger_container"},
    {"on_hero", "hero_start", "glass over hero_start"},
  };

  /** Icons without words, borders of fields, tick boxes and the keyboard focus ring. */
  private static final String[][] SHAPES = {
    {"outline_strong", "surface", "bg", "dialog"}, // the only edge of a text field
    {"primary", "surface", "bg", "dialog"}, // tick boxes, the edge of a field in use, progress
    {"text", "surface", "bg", "surface_variant", "stroke", "ok_container", "warn_container"}, // focus ring
    {"on_hero", "hero_start", "glass over hero_start"}, // focus ring on the header
    {"on_danger_container", "danger_container"}, // focus ring on a tile
  };

  private static File file(String path) {
    File f = new File("src/main/" + path);
    return f.exists() ? f : new File("app/src/main/" + path);
  }

  private static String read(File f) throws Exception {
    return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
  }

  private static Map<String, Integer> palette(String folder) throws Exception {
    Map<String, Integer> out = new HashMap<>();
    Matcher m =
        Pattern.compile("<color name=\"(\\w+)\">#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})</color>")
            .matcher(read(file("res/" + folder + "/colors.xml")));
    while (m.find()) {
      String hex = m.group(2);
      out.put(m.group(1), (int) Long.parseLong(hex.length() == 6 ? "FF" + hex : hex, 16));
    }
    return out;
  }

  private static double channel(int c) {
    double s = c / 255.0;
    return s <= 0.04045 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  }

  private static double luminance(int rgb) {
    return 0.2126 * channel(rgb >> 16 & 255) + 0.7152 * channel(rgb >> 8 & 255) + 0.0722 * channel(rgb & 255);
  }

  static double ratio(int a, int b) {
    double x = luminance(a), y = luminance(b);
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
  }

  private static int over(int top, int below) {
    int a = top >>> 24, out = 0xFF;
    for (int shift = 16; shift >= 0; shift -= 8)
      out = out << 8 | Math.round(((top >> shift & 255) * a + (below >> shift & 255) * (255 - a)) / 255f);
    return out;
  }

  private static int colour(Map<String, Integer> p, String name) {
    String[] parts = name.split(" over ");
    Integer c = p.get(parts[0]);
    assertNotNull("no colour " + parts[0], c);
    if (parts.length == 2) return over(c, colour(p, parts[1]));
    assertEquals(name + " is translucent: say over what", 255, c >>> 24);
    return c;
  }

  @Test
  public void theFormulaIsRight() {
    assertEquals(21.0, ratio(0xFF000000, 0xFFFFFFFF), 0.001);
    assertEquals(1.0, ratio(0xFF777777, 0xFF777777), 0.001);
    assertEquals(4.48, ratio(0xFF777777, 0xFFFFFFFF), 0.005); // just under the limit
    assertEquals(4.54, ratio(0xFF767676, 0xFFFFFFFF), 0.005); // just over it
  }

  @Test
  public void everyPairOfBothPalettesIsReadable() throws Exception {
    StringBuilder low = new StringBuilder();
    for (String folder : new String[] {"values", "values-night"}) {
      Map<String, Integer> p = palette(folder);
      for (String[][] set : new String[][][] {TEXTS, SHAPES}) {
        double limit = set == TEXTS ? TEXT : SHAPE;
        for (String[] row : set)
          for (int i = 1; i < row.length; i++) {
            double r = ratio(colour(p, row[0]), colour(p, row[i]));
            if (Boolean.getBoolean("contrast.table"))
              System.out.printf(Locale.ROOT, "%s | %s | %s | %.2f | %.1f%n", folder, row[0], row[i], r, limit);
            if (r < limit) low.append(String.format(Locale.ROOT, "%s: %s on %s %.2f < %.1f%n", folder, row[0], row[i], r, limit));
          }
      }
    }
    assertEquals("", low.toString());
  }

  /** A colour used for text somewhere must be one of the pairs above. */
  @Test
  public void noTextColourIsLeftOut() throws Exception {
    Set<String> known = new HashSet<>();
    for (String[] row : TEXTS) known.add(row[0]);
    Pattern use =
        Pattern.compile("(?:\\btext\\((?:[^;]*?),\\s*|setTextColor\\([^;]*?|setHintTextColor\\([^;]*?|\\bfg = (?:color\\()?)R\\.color\\.(\\w+)");
    int uses = 0;
    for (File f : file("java/org/rehber/bileklik").listFiles((d, n) -> n.endsWith(".java"))) {
      Matcher m = use.matcher(read(f));
      while (m.find()) {
        uses++;
        assertTrue(f.getName() + ": R.color." + m.group(1) + " is not in the contrast table", known.contains(m.group(1)));
      }
    }
    assertTrue(uses > 60);
  }

  /** Fading a text lowers its contrast behind the table's back. */
  @Test
  public void noTextIsFaded() throws Exception {
    for (File f : file("java/org/rehber/bileklik").listFiles((d, n) -> n.endsWith(".java")))
      assertFalse(f.getName(), Pattern.compile("\\w\\.setAlpha\\(").matcher(read(f)).find());
  }

  /** What the platform draws by itself (hints, dialogs) takes its colours from the same palette. */
  @Test
  public void hintsAndDialogsUseThePalette() throws Exception {
    for (String folder : Arrays.asList("values", "values-v27", "values-night", "values-night-v27")) {
      String s = read(file("res/" + folder + "/styles.xml"));
      assertTrue(folder, s.contains("<item name=\"android:textColorHint\">@color/text_muted</item>"));
      assertTrue(folder, s.contains("<item name=\"android:alertDialogTheme\">@style/AppDialog</item>"));
    }
    for (String folder : Arrays.asList("values", "values-night")) {
      String s = read(file("res/" + folder + "/styles.xml"));
      Matcher m = Pattern.compile("(?s)<style name=\"AppDialog\".*?</style>").matcher(s);
      assertTrue(folder, m.find());
      for (String item :
          new String[] {
            "android:colorAccent\">@color/primary", "android:textColorPrimary\">@color/text",
            "android:textColorSecondary\">@color/text_muted", "android:textColorHint\">@color/text_muted",
            "android:colorBackgroundFloating\">@color/dialog"
          }) assertTrue(folder + ": " + item, m.group().contains(item + "</item>"));
    }
  }
}
