package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class WearGuideTest {
  @Test
  public void stepsAreShortEnoughToSpeakInOneBreath() {
    assertTrue(WearGuide.size() >= 6);
    for (UserProfile p : UserProfile.values()) {
      for (String s : WearGuide.stepsFor(p)) {
        assertFalse(s.trim().isEmpty());
        // One TTS chunk (SpeechChunker keeps the first chunk short for fast audio start).
        assertTrue("Too long for " + p + ": " + s, s.length() <= 200);
        assertTrue(s.endsWith("."));
      }
    }
  }

  @Test
  public void navigatesForwardBackwardAndWraps() {
    WearGuide g = new WearGuide();
    assertEquals(-1, g.position());
    assertTrue(g.repeat().startsWith("Adım 1 / "));
    String first = g.next();
    assertTrue(first.startsWith("Adım 2 / "));
    assertTrue(g.previous().startsWith("Adım 1 / "));
    assertTrue(g.previous().startsWith("Adım " + WearGuide.size() + " / "));
    assertTrue(g.next().startsWith("Adım 1 / "));
    g.reset();
    assertTrue(g.next().startsWith("Adım 1 / "));
    for (int i = 1; i < WearGuide.size(); i++) g.next();
    assertTrue(g.next().startsWith("Adım 1 / "));
  }

  @Test
  public void coversPositionTightnessChargingPrivacyAndAgeTips() {
    String all = String.join(" ", WearGuide.STEPS);
    assertTrue(all.contains("bir parmak eni"));
    assertTrue(all.contains("bir parmağınız"));
    assertTrue(all.contains("mahremiyet"));
    assertTrue(all.contains("kaymamalı"));
    assertTrue(all.contains("manyetik yuvaya"));

    String childAll = String.join(" ", WearGuide.stepsFor(UserProfile.CHILD));
    assertTrue(childAll.contains("önkolun"));
    assertTrue(childAll.contains("Güvenli kayış"));

    String seniorAll = String.join(" ", WearGuide.stepsFor(UserProfile.SENIOR));
    assertTrue(seniorAll.contains("Hassas veya ince cilt"));
    assertTrue(seniorAll.contains("gevşek"));
  }
}
