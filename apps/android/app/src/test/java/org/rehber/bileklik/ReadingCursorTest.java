package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

/** Going through a read text sentence by sentence, and letter by letter. */
public class ReadingCursorTest {
  @Test
  public void stepsForwardAndBackAndSaysTheEnds() {
    ReadingCursor c = new ReadingCursor("Sayın veli, yarın okul yok. Toplantı salı günü! Gelecek misiniz?");
    assertEquals(3, c.size());
    assertEquals("Sayın veli, yarın okul yok.", c.next());
    assertEquals("Toplantı salı günü!", c.next());
    assertEquals("Sayın veli, yarın okul yok.", c.previous());
    assertEquals("Baştasın. Sayın veli, yarın okul yok.", c.previous());
    c.next();
    assertEquals("Gelecek misiniz?", c.next());
    assertEquals("Yazı bitti. Son cümle: Gelecek misiniz?", c.next());
    assertEquals("Gelecek misiniz?", c.current());
    assertEquals("3. cümle, toplam 3.", c.position());
  }

  @Test
  public void numbersDatesAndAbbreviationsStayWhole() {
    ReadingCursor c = new ReadingCursor("Dr. Ayşe Kaya 3. katta. Randevu 30.12.2026 saat 14.30. Tel. 0212 555 11 22. Tutar 1.250,50 TL.");
    assertEquals(4, c.size());
    assertEquals("Dr. Ayşe Kaya 3. katta.", c.next());
    assertEquals("Randevu 30.12.2026 saat 14.30.", c.next());
    assertEquals("Tel. 0212 555 11 22.", c.next());
  }

  @Test
  public void aSentenceBrokenOverLinesIsOneAndSeparateLinesStaySeparate() {
    ReadingCursor c = new ReadingCursor("Bu ilaç yemekten sonra\nbir bardak suyla alınır.\nEczane Güneş\n\nAtatürk Cad. No. 5");
    assertEquals("Bu ilaç yemekten sonra bir bardak suyla alınır.", c.next());
    assertEquals("Eczane Güneş", c.next());
    assertEquals("Atatürk Cad. No. 5", c.next());
  }

  @Test
  public void emptyTextSaysSo() {
    ReadingCursor c = new ReadingCursor("  \n ");
    assertEquals(0, c.size());
    assertEquals(ReadingCursor.NOTHING, c.next());
    assertEquals(ReadingCursor.NOTHING, c.previous());
    assertEquals(ReadingCursor.NOTHING, c.spell());
  }

  @Test
  public void spellsWithTurkishLetterNames() {
    ReadingCursor c = new ReadingCursor("Şifre: Ğ7-ıi@");
    c.next();
    assertEquals("şe, i, fe, re, e, iki nokta, boşluk, yumuşak ge, 7, tire, ı, i, et işareti", c.spell());
    String longOne = new ReadingCursor("a".repeat(200)).spell();
    assertTrue(longOne, longOne.endsWith("devamı var"));
    assertTrue(longOne.length() < 400);
  }
}
