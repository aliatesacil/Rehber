package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

/** The gestures of the app's own voice; they match TalkBack's, so nothing has to be unlearned. */
public class TouchReaderTest {
  private final TouchReader r = new TouchReader(60, 12);

  private static void is(TouchReader.Kind k, TouchReader.Act a) {
    assertNotNull(k + " expected", a);
    assertEquals(k, a.kind);
  }

  @Test
  public void aRestingFingerReadsWhatIsUnderIt() {
    assertNull(r.down(100, 200, 0));
    assertNull(r.move(101, 200, 60));
    TouchReader.Act a = r.tick(150);
    is(TouchReader.Kind.EXPLORE, a);
    assertEquals(100, a.x, 2);
    is(TouchReader.Kind.EXPLORE, r.move(100, 320, 400));
    assertNull("lifting the finger activates nothing", r.up(100, 320, 500));
    assertNull(r.tick(2000));
  }

  @Test
  public void aSingleTapReadsAndADoubleTapActivates() {
    r.down(50, 50, 0);
    assertNull(r.up(50, 50, 60));
    is(TouchReader.Kind.EXPLORE, r.tick(420));

    r.down(300, 700, 1000);
    assertNull(r.up(300, 700, 1060));
    r.down(302, 703, 1200);
    is(TouchReader.Kind.ACTIVATE, r.up(302, 703, 1260));
    assertNull("a double tap is not also a single tap", r.tick(3000));
  }

  @Test
  public void twoSlowTapsAreTwoReadings() {
    r.down(50, 50, 0);
    r.up(50, 50, 60);
    is(TouchReader.Kind.EXPLORE, r.tick(400));
    r.down(50, 50, 700);
    assertNull(r.up(50, 50, 760));
    is(TouchReader.Kind.EXPLORE, r.tick(1200));
  }

  @Test
  public void quickSwipesStepThroughTheScreen() {
    r.down(100, 500, 0);
    assertNull("too early to call it a reading", r.move(160, 502, 60));
    assertNull(r.tick(80));
    is(TouchReader.Kind.NEXT, r.up(260, 505, 140));
    r.down(400, 500, 1000);
    is(TouchReader.Kind.PREVIOUS, r.up(250, 510, 1150));
    r.down(400, 500, 2000);
    is(TouchReader.Kind.NEXT_HEADING, r.up(405, 700, 2150));
    r.down(400, 500, 3000);
    is(TouchReader.Kind.PREVIOUS_HEADING, r.up(405, 300, 3150));
    assertNull(r.tick(5000));
  }

  @Test
  public void twoFingersScrollOrSilence() {
    r.down(100, 500, 0);
    r.pointerDown(300, 500, 20);
    TouchReader.Act a = r.moveTwo(200, 440, 120);
    is(TouchReader.Kind.SCROLL, a);
    assertEquals(60, a.y, 1);
    a = r.moveTwo(200, 430, 140);
    assertEquals(10, a.y, 1);
    assertNull(r.up(200, 430, 200));

    r.down(100, 500, 1000);
    r.pointerDown(300, 500, 1010);
    is(TouchReader.Kind.HUSH, r.up(100, 500, 1090));
    assertNull(r.tick(4000));
  }

  @Test
  public void holdingTwoFingersTurnsTheVoiceOnAndOff() {
    r.down(100, 500, 0);
    r.pointerDown(300, 500, 20);
    assertNull(r.tick(900));
    is(TouchReader.Kind.TOGGLE, r.tick(1600));
    assertNull("once per hold", r.tick(3000));
    assertNull(r.up(100, 500, 3100));
    // A scroll that rests is no hold.
    r.down(100, 500, 5000);
    r.pointerDown(300, 500, 5010);
    r.moveTwo(200, 400, 5100);
    assertNull(r.tick(9000));
  }

  @Test
  public void speechNamesTheKindAndTheState() {
    assertEquals("Oku, düğme", TouchReader.speech("Oku", "android.widget.Button", false, true, true, false, false, false));
    assertEquals("Ses, başlık", TouchReader.speech("Ses", "android.widget.TextView", true, false, true, false, false, false));
    assertEquals("Sessiz mod, kapalı, anahtar", TouchReader.speech("Sessiz mod", "android.widget.Switch", false, true, true, true, false, false));
    assertEquals("Yavaş, seçili", TouchReader.speech("Yavaş", "android.widget.CheckedTextView", false, true, true, true, true, false));
    assertEquals("Ad, yazı alanı", TouchReader.speech("Ad", "android.widget.EditText", false, true, true, false, false, false));
    assertEquals("Gönder, düğme, şu an kapalı", TouchReader.speech("Gönder", "android.widget.Button", false, true, false, false, false, false));
    assertEquals("Konuşma hızı, Normal, liste", TouchReader.speech("Konuşma hızı, Normal", "android.widget.Spinner", false, true, true, false, false, false));
    assertEquals("Merhaba", TouchReader.speech("Merhaba", "android.widget.TextView", false, false, true, false, false, false));
  }
}
