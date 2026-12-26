package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import org.junit.Test;

/** The page map: few choices per page, short distinct names, nothing lost, always a way back. */
public class AppMapTest {
  private static final Locale TR = Locale.forLanguageTag("tr-TR");

  @Test
  public void aPageNeverOffersMoreThanEightChoicesInOneGroup() {
    for (AppMap.Page p : AppMap.Page.values()) {
      List<AppMap.Group> groups = AppMap.groups(p);
      assertFalse(p + " is empty", groups.isEmpty());
      for (AppMap.Group g : groups) assertTrue(p + " / " + g.title, g.items.size() <= 8);
    }
    assertEquals("the home page is one list, no headings to learn", 1, AppMap.groups(AppMap.Page.HOME).size());
  }

  @Test
  public void namesAreShortDistinctAndPlain() {
    Set<String> seen = new HashSet<>();
    for (AppMap.Item i : AppMap.Item.values()) {
      assertTrue(i + " twice: " + i.title, seen.add(i.title.toLowerCase(TR)));
      assertTrue(i.title + " is long to listen to", i.title.length() <= 28);
      assertTrue(i.hint + " is long to listen to", i.hint.length() <= 60);
      assertFalse(i.title, i.title.contains("(") || i.title.contains("/") || i.title.contains(":"));
      for (String jargon : new String[] {"JSON", "USB", "GPS", "OCR", "SKT", "BLE", "eSIM", "RSSI"})
        assertFalse(i.title + " / " + i.hint, (i.title + " " + i.hint).contains(jargon));
    }
  }

  @Test
  public void rowsOfOneGroupStartWithDifferentSounds() {
    // A listener decides on the first sound and swipes on: two rows must not begin the same way.
    for (AppMap.Page p : AppMap.Page.values())
      for (AppMap.Group g : AppMap.groups(p)) {
        Set<String> first = new HashSet<>();
        for (AppMap.Item i : g.items)
          assertTrue(p + ": " + i.title, first.add(i.title.toLowerCase(TR).substring(0, 3)));
      }
  }

  @Test
  public void everyPageIsReachableAndHasAWayBack() {
    for (AppMap.Page p : AppMap.Page.values()) {
      if (p == AppMap.Page.HOME) {
        assertNull(p.parent);
        continue;
      }
      boolean opened = false;
      for (AppMap.Item i : AppMap.Item.values()) {
        if (i.opens != p) continue;
        opened |= i.page == p.parent;
        assertEquals("the page has the name of the row that opens it", p.title, i.title);
      }
      assertTrue(p + " is not opened from its parent", opened);
      int depth = 0;
      for (AppMap.Page q = p; q != AppMap.Page.HOME; q = q.parent) assertTrue(++depth <= 2);
    }
  }

  @Test
  public void readingAndHelpAreOnTheHomePage() {
    List<AppMap.Item> home = AppMap.groups(AppMap.Page.HOME).get(0).items;
    assertSame("the most used action opens the camera at once", AppMap.Item.READ_NOW, home.get(0));
    assertNull(AppMap.Item.READ_NOW.opens);
    // Last row, right above the two fixed buttons: found by touch without counting.
    assertSame(AppMap.Page.EMERGENCY, home.get(home.size() - 1).opens);
    assertSame("the call for help comes first there", AppMap.Item.SOS, AppMap.groups(AppMap.Page.EMERGENCY).get(0).items.get(0));
  }

  @Test
  public void aPageCanTellWhatItOffers() {
    String s = AppMap.describe(AppMap.Page.EMERGENCY);
    assertTrue(s, s.startsWith("Acil yardım sayfası. "));
    for (AppMap.Item i : AppMap.groups(AppMap.Page.EMERGENCY).get(0).items) assertTrue(s, s.contains(i.title));
    assertTrue(s, s.contains("Geri"));
    assertFalse(AppMap.describe(AppMap.Page.HOME).contains("Geri düğmesi"));
    // Groups are named, so a long page is heard in parts.
    String b = AppMap.describe(AppMap.Page.SETTINGS);
    for (AppMap.Group g : AppMap.groups(AppMap.Page.SETTINGS)) assertTrue(b, b.contains(g.title + ": "));
  }

  @Test
  public void theMainScreenAnswersEveryItem() throws Exception {
    Path src = Paths.get("src/main/java/org/rehber/bileklik/MainActivity.java");
    if (!Files.exists(src)) src = Paths.get("app").resolve(src);
    String s = new String(Files.readAllBytes(src), StandardCharsets.UTF_8);
    for (AppMap.Item i : AppMap.Item.values())
      assertTrue(i + " does nothing", i.opens != null || s.contains("case " + i.name() + ":"));
  }
}
