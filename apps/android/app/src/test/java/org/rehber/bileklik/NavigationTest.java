package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.*;
import org.junit.Test;

public class NavigationTest {
  Navigation route() {
    return new Navigation(
        Arrays.asList(
            new Navigation.Point(41, 29, "Başla", 3),
            new Navigation.Point(41.0005, 29, "Varış", 4)));
  }

  @Test
  public void twoFixesAndArrival() {
    Navigation n = route();
    assertEquals(-1, n.update(41, 29, 5, 0, 1, 1).cue);
    assertEquals(3, n.update(41, 29, 5, 0, 2, 1).cue);
    assertEquals(-1, n.update(41, 29, 5, 0, 3, 1).cue);
    n.update(41.0005, 29, 5, 0, 4, 1);
    assertTrue(n.update(41.0005, 29, 5, 0, 5, 1).finished);
  }

  @Test
  public void staleAndInaccurate() {
    Navigation n = route();
    assertTrue(n.update(41, 29, 30, 0, 1, 1).hold);
    assertTrue(n.update(41, 29, 5, 10001, 2, 1).hold);
    assertTrue(n.update(Double.NaN, 29, 5, 0, 3, 1).hold);
    assertEquals(0, n.index());
  }

  @Test
  public void duplicateFixDoesNotAdvance() {
    Navigation n = route();
    n.update(41, 29, 5, 0, 1, 1);
    n.update(41, 29, 5, 0, 1, 1);
    assertEquals(0, n.index());
  }

  @Test
  public void offRoute() {
    Navigation n = route();
    n.update(41, 29, 5, 0, 1, 1);
    n.update(41, 29, 5, 0, 2, 1);
    assertTrue(n.update(41.00025, 29.001, 5, 0, 3, 1).hold);
  }

  @Test
  public void tooFast() {
    assertTrue(route().update(41, 29, 5, 0, 1, 15).hold);
  }

  @Test(expected = IllegalArgumentException.class)
  public void invalidRoute() {
    new Navigation(
        Arrays.asList(new Navigation.Point(41, 29, "x", 3), new Navigation.Point(41, 29, "y", 4)));
  }

  @Test
  public void wireFormat() {
    byte[] p = Protocol.command(1, 255);
    assertEquals((byte) (0xA5 ^ 1 ^ 1 ^ 255), p[3]);
    assertFalse(Protocol.validEvent(p));
  }

  @Test
  public void preWarningEmitsOnceBetween15And30Meters() {
    Navigation n =
        new Navigation(
            Arrays.asList(
                new Navigation.Point(41.0, 29.0, "Başla", Protocol.STRAIGHT),
                new Navigation.Point(41.0005, 29.0, "Sola dön", Protocol.LEFT),
                new Navigation.Point(41.0005, 29.0006, "Hedefe ulaştın", Protocol.ARRIVED)));
    // Advance past waypoint 0
    n.update(41.0, 29.0, 5, 0, 1, 1);
    assertEquals(Protocol.STRAIGHT, n.update(41.0, 29.0, 5, 0, 2, 1).cue);
    // ~22 m before waypoint 1 (41.0003 vs 41.0005 is ~22.2 m)
    Navigation.Result pre = n.update(41.0003, 29.0, 5, 0, 3, 1);
    assertFalse(pre.hold);
    assertEquals(-1, pre.cue);
    assertTrue("Expected spoken pre-warning", pre.speech.contains("metre sonra: Sola dön"));
    // Second fix at ~20 m should NOT spam pre-warning again
    Navigation.Result repeat = n.update(41.00032, 29.0, 5, 0, 4, 1);
    assertEquals("", repeat.speech);
  }

  @Test
  public void softOffRouteCautionBeforeHardHold() {
    Navigation n = route();
    n.update(41.0, 29.0, 5, 0, 1, 1);
    n.update(41.0, 29.0, 5, 0, 2, 1);
    // ~18 m east of the segment (0.00022 deg lon at lat 41 is ~18.5 m) -> soft caution, not hold
    Navigation.Result soft = n.update(41.00025, 29.00022, 5, 0, 3, 1);
    assertFalse(soft.hold);
    assertEquals(-1, soft.cue);
    assertTrue(soft.speech.contains("hafifçe uzaklaşıyorsun"));
    // >25 m off track -> hard hold with off-route message
    Navigation.Result hard = n.update(41.00025, 29.001, 5, 0, 4, 1);
    assertTrue(hard.hold);
    assertTrue(hard.speech.contains("Rotadan uzaklaştın"));
  }

  @Test
  public void weakGpsDistinguishedFromOffRoute() {
    Navigation n = route();
    Navigation.Result weak = n.update(41.0, 29.0, 24, 0, 1, 1);
    assertTrue(weak.hold);
    assertTrue(weak.speech.contains("GPS sinyali zayıfladı"));
  }
}
