package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class RouteRecorderTest {
  @Test
  public void recordsValidRouteAndExportsVersion1Json() {
    RouteRecorder rec = new RouteRecorder();
    assertFalse(rec.isComplete());

    // North (0 deg) -> turn RIGHT to East (+90 deg) -> turn LEFT to North (0 deg) -> ARRIVED
    rec.addWaypoint(41.0000, 29.0000, 5.0f, Protocol.STRAIGHT, "Okul kapısından çık.");
    rec.addWaypoint(41.0005, 29.0000, 6.0f, Protocol.RIGHT, null);
    rec.addWaypoint(41.0005, 29.0006, 5.0f, Protocol.LEFT, null);
    rec.addWaypoint(41.0010, 29.0006, 4.5f, Protocol.ARRIVED, "Durak \"A\" önü");

    assertTrue(rec.isComplete());
    assertEquals(4, rec.size());
    assertEquals("Sağa dön.", rec.points().get(1).instruction);
    assertEquals("Sola dön.", rec.points().get(2).instruction);

    // Must validate cleanly in Navigation and RouteBinary
    Navigation nav = new Navigation(rec.finish());
    assertEquals(0, nav.index());
    assertTrue(RouteBinary.encode(rec.finish()).length > 16);

    String json = rec.toJson("Evden \"Okula\"");
    assertTrue(json.contains("\"version\": 1"));
    assertTrue(json.contains("\"walked_and_reviewed\": true"));
    assertTrue(json.contains("\"name\": \"Evden \\\"Okula\\\"\""));
    assertTrue(json.contains("\"instruction\": \"Durak \\\"A\\\" önü\""));
    assertTrue(json.contains("\"cue\": 4"));
  }

  @Test
  public void rejectsInvertedTurnDirectionOnFinish() {
    RouteRecorder rec = new RouteRecorder();
    rec.addWaypoint(41.0000, 29.0000, 5.0f, Protocol.STRAIGHT, null);
    // Geometry turns RIGHT (North -> East), but companion mistakenly tapped LEFT
    rec.addWaypoint(41.0005, 29.0000, 5.0f, Protocol.LEFT, null);
    rec.addWaypoint(41.0005, 29.0006, 5.0f, Protocol.ARRIVED, null);
    try {
      rec.finish();
      fail("Should reject cue mismatching physical bearing");
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage().contains("uyuşmuyor"));
    }
  }

  @Test
  public void rejectsPoorAccuracyTooCloseAndTooFar() {
    RouteRecorder rec = new RouteRecorder();
    try {
      rec.addWaypoint(41.0, 29.0, 18.0f, Protocol.STRAIGHT, null);
      fail("Should reject accuracy > 12 m");
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage().contains("12 metre"));
    }

    rec.addWaypoint(41.0, 29.0, 5.0f, Protocol.STRAIGHT, null);
    try {
      // ~11 m away (< 25 m)
      rec.addWaypoint(41.0001, 29.0, 5.0f, Protocol.RIGHT, null);
      fail("Should reject spacing < 25 m");
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage().contains("25 metre"));
    }

    try {
      // ~333 m away (> 200 m)
      rec.addWaypoint(41.003, 29.0, 5.0f, Protocol.RIGHT, null);
      fail("Should reject spacing > 200 m");
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage().contains("200 metre"));
    }

    // Undo and re-record
    assertNotNull(rec.undoLast());
    assertEquals(0, rec.size());
  }

  @Test(expected = IllegalArgumentException.class)
  public void rejectsArrivalAsFirstPoint() {
    new RouteRecorder().addWaypoint(41.0, 29.0, 5.0f, Protocol.ARRIVED, null);
  }
}
