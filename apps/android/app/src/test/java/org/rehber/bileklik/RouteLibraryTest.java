package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

public class RouteLibraryTest {
  @Rule public TemporaryFolder tmp = new TemporaryFolder();

  private static List<Navigation.Point> route(String note) {
    List<Navigation.Point> p = new ArrayList<>();
    p.add(new Navigation.Point(39.9200000, 32.8500000, "Düz devam et.", Protocol.STRAIGHT));
    p.add(new Navigation.Point(39.9204500, 32.8500000, RouteRecorder.instructionWithNote(Protocol.RIGHT, note), Protocol.RIGHT));
    p.add(new Navigation.Point(39.9204500, 32.8506000, "Hedefe ulaştın.", Protocol.ARRIVED));
    return p;
  }

  private RouteLibrary library() throws IOException {
    return new RouteLibrary(new File(tmp.getRoot(), "routes"));
  }

  @Test
  public void saveListLoadRoundTripKeepsNotesAndCoordinates() throws Exception {
    RouteLibrary lib = library();
    RouteLibrary.Entry e = lib.save("  Ev   - market ", route("fırının önündeki \"yaya\" geçidi"));
    assertEquals("Ev - market", e.name);
    assertEquals(3, e.points);
    List<RouteLibrary.Entry> all = lib.list();
    assertEquals(1, all.size());
    assertEquals("Ev - market • 3 nokta", all.get(0).label());
    RouteJson.Route r = lib.load(e.id);
    assertEquals("Ev - market", r.name);
    assertEquals("Sağa dön. Fırının önündeki \"yaya\" geçidi.", r.points.get(1).instruction);
    assertEquals(39.92045, r.points.get(1).lat, 1e-9);
    assertEquals(Protocol.ARRIVED, r.points.get(2).cue);
  }

  @Test
  public void namesStayUniqueAndListIsSortedTurkish() throws Exception {
    RouteLibrary lib = library();
    lib.save("Okul", route(null));
    lib.save("çarşı", route(null));
    lib.save("Ağaçlı yol", route(null));
    RouteLibrary.Entry dup = lib.save("okul", route(null));
    assertEquals("okul (2)", dup.name);
    List<String> names = new ArrayList<>();
    for (RouteLibrary.Entry e : lib.list()) names.add(e.name);
    assertEquals(4, names.size());
    assertEquals("Ağaçlı yol", names.get(0));
    assertEquals("çarşı", names.get(1)); // Turkish order: a < c < ç < d … o
    assertTrue(names.containsAll(java.util.Arrays.asList("Okul", "okul (2)")));
  }

  @Test
  public void renameAndDelete() throws Exception {
    RouteLibrary lib = library();
    RouteLibrary.Entry a = lib.save("A", route(null));
    RouteLibrary.Entry b = lib.save("B", route(null));
    RouteLibrary.Entry renamed = lib.rename(a.id, "B");
    assertEquals("B (2)", renamed.name); // never two routes with one name
    assertEquals("B (2)", lib.load(a.id).name);
    assertEquals(3, lib.load(a.id).points.size());
    assertTrue(lib.delete(b.id));
    assertFalse(lib.delete(b.id));
    assertEquals(1, lib.list().size());
    try {
      lib.rename(a.id, "   ");
      fail();
    } catch (IllegalArgumentException expected) {
      // empty name refused
    }
  }

  @Test
  public void idsCannotEscapeTheFolder() throws Exception {
    RouteLibrary lib = library();
    lib.save("A", route(null));
    for (String bad : new String[] {"../secret", "route-1/../../x", "", null, "route-1.json"}) {
      try {
        lib.load(bad);
        fail(String.valueOf(bad));
      } catch (IOException expected) {
        // refused
      }
      assertFalse(lib.delete(bad));
    }
  }

  @Test
  public void damagedFilesAreSkippedAndInvalidRoutesRefused() throws Exception {
    RouteLibrary lib = library();
    lib.save("İyi", route(null));
    File bad = new File(tmp.getRoot(), "routes/route-99.json");
    try (FileOutputStream out = new FileOutputStream(bad)) {
      out.write("{\"version\": 1, \"points\": [".getBytes(StandardCharsets.UTF_8));
    }
    assertEquals(1, lib.list().size());
    try {
      lib.exportJson("route-99");
      fail();
    } catch (IllegalArgumentException expected) {
      // damaged file is never exported
    }
    List<Navigation.Point> tooClose = new ArrayList<>();
    tooClose.add(new Navigation.Point(39.92, 32.85, "Düz devam et.", Protocol.STRAIGHT));
    tooClose.add(new Navigation.Point(39.92001, 32.85, "Hedefe ulaştın.", Protocol.ARRIVED));
    try {
      lib.save("Yakın", tooClose);
      fail();
    } catch (IllegalArgumentException expected) {
      // Navigation rules apply
    }
    // A new save gets a fresh id above the damaged one; nothing is overwritten.
    assertEquals("route-100", lib.save("Yeni", route(null)).id);
  }

  @Test
  public void exportIsTheSameFormatTheImporterReads() throws Exception {
    RouteLibrary lib = library();
    RouteLibrary.Entry e = lib.save("Ev → iş", route("ışıklı geçit"));
    String json = lib.exportJson(e.id);
    RouteJson.Route r = RouteJson.parse(json);
    assertEquals("Ev → iş", r.name);
    assertEquals(3, r.points.size());
    assertEquals("rehber-rota-ev-is.json", RouteLibrary.fileNameFor(e.name));
    assertEquals("rehber-rota-kayit.json", RouteLibrary.fileNameFor("→ ←"));
  }

  @Test
  public void routeJsonReadsTheRecorderFormatAndTheOldLoaderInputs() {
    RouteRecorder rec = new RouteRecorder();
    rec.addWaypoint(39.92, 32.85, 5f, Protocol.STRAIGHT, null);
    rec.addWaypoint(39.92045, 32.85, 5f, Protocol.LEFT, RouteRecorder.instructionWithNote(Protocol.LEFT, "köşe"));
    rec.addWaypoint(39.92045, 32.8494, 5f, Protocol.ARRIVED, null);
    RouteJson.Route r = RouteJson.parse(rec.toJson("Kayıt"));
    assertEquals("Kayıt", r.name);
    assertEquals("Sola dön. Köşe.", r.points.get(1).instruction);
    // Numbers given as strings, like org.json used to accept.
    String loose =
        "{\"version\":\"1\",\"name\":\"x\",\"walked_and_reviewed\":true,\"points\":["
            + "{\"lat\":\"39.92\",\"lon\":32.85,\"instruction\":\"a\",\"cue\":3},"
            + "{\"lat\":39.92045,\"lon\":32.85,\"instruction\":\"b\",\"cue\":4.0}]}";
    assertEquals(2, RouteJson.parse(loose).points.size());
    for (String bad :
        new String[] {
          "", "[]", "{\"version\":1}", "{\"version\":2,\"walked_and_reviewed\":true,\"points\":[]}",
          "{\"version\":1,\"walked_and_reviewed\":false,\"points\":[]}",
          "{\"version\":1,\"walked_and_reviewed\":true,\"name\":\"x\",\"points\":[{\"lat\":1}]}",
        }) {
      try {
        RouteJson.parse(bad);
        fail(bad);
      } catch (IllegalArgumentException expected) {
        assertNotNull(expected.getMessage());
      }
    }
  }

  @Test
  public void instructionWithNote() {
    assertEquals("Sağa dön.", RouteRecorder.instructionWithNote(Protocol.RIGHT, "  "));
    assertEquals("Düz devam et. Merdiven var!", RouteRecorder.instructionWithNote(Protocol.STRAIGHT, "merdiven var!"));
    StringBuilder longNote = new StringBuilder();
    for (int i = 0; i < 60; i++) longNote.append("uzun not ");
    String s = RouteRecorder.instructionWithNote(Protocol.LEFT, longNote.toString());
    assertTrue(s.length() <= 250);
    new Navigation.Point(39.9, 32.8, s, Protocol.LEFT); // still a valid point
  }

  @Test
  public void miniJsonParsesStandardJsonAndRejectsGarbage() throws Exception {
    Object v = MiniJson.parse("{\"a\":[1,-2.5e2,true,false,null,\"\\u00e7\\n\\\"\"],\"b\":{}}");
    Map<?, ?> m = (Map<?, ?>) v;
    List<?> a = (List<?>) m.get("a");
    assertEquals(1.0, (Double) a.get(0), 0);
    assertEquals(-250.0, (Double) a.get(1), 0);
    assertEquals(Boolean.TRUE, a.get(2));
    assertSame(MiniJson.NULL, a.get(4));
    assertEquals("ç\n\"", a.get(5));
    assertEquals("\"a\\\"b\\\\c\\n\\u0001\"", MiniJson.quote("a\"b\\c\n\u0001"));
    assertEquals("x\u2028", MiniJson.parse(MiniJson.quote("x\u2028")));
    StringBuilder deep = new StringBuilder();
    for (int i = 0; i < 100; i++) deep.append('[');
    for (String bad : new String[] {"{", "[1,]", "{\"a\" 1}", "01", "1.", "\"\\x\"", "tru", "1 2", deep.toString()}) {
      try {
        MiniJson.parse(bad);
        fail(bad);
      } catch (MiniJson.ParseException expected) {
        // refused
      }
    }
  }
}
