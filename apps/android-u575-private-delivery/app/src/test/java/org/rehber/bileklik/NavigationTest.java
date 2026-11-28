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
}
