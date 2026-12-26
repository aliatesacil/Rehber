package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class WifiHintTest {
  @Test
  public void readsTheNameAndRefusesPlaceholders() {
    assertEquals("Ev Ağı", WifiHint.ssid("\"Ev Ağı\""));
    assertEquals("kafe", WifiHint.ssid("kafe"));
    for (String none : new String[] {null, "", "\"\"", "<unknown ssid>", "\"<unknown ssid>\"", "0x"})
      assertNull(none, WifiHint.ssid(none));
  }

  @Test
  public void bandsAndWhatTheBraceletCanJoin() {
    assertEquals(WifiHint.Band.GHZ_2_4, WifiHint.band(2437));
    assertEquals(WifiHint.Band.GHZ_5, WifiHint.band(5180));
    assertEquals(WifiHint.Band.GHZ_6, WifiHint.band(5955));
    assertEquals(WifiHint.Band.UNKNOWN, WifiHint.band(-1));
    assertFalse(WifiHint.advice("Ev", 2412).contains("GHz"));
    assertTrue(WifiHint.advice("Ev", 2412).contains("şifresini yaz"));
    assertTrue(WifiHint.advice("Ev", 5500).contains("5 GHz'den bağlı"));
    assertTrue(WifiHint.advice("Ev", 5500).contains("2,4 GHz"));
    assertTrue(WifiHint.advice("Ev", 6115).contains("6 GHz'den bağlı"));
  }
}
