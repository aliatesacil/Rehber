package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.time.LocalDate;
import java.util.List;
import org.junit.Test;

/** Same payloads as tests/service/gs1_test.py: the phone and the server must say the same thing. */
public class Gs1CodeTest {
  private static final LocalDate TODAY = LocalDate.of(2026, 12, 11);
  private static final String GTIN = "08690123456789";
  private static final String ITS_RAW = "\u001d01" + GTIN + "2112345ABC\u001d17270331\u001d10LOT42";
  private static final String ITS_HRI = "(01)" + GTIN + "(21)SN1(17)261229(10)A1";
  /** Built and CRC'd by services/ocr/gs1.py (CRC-16/CCITT-FALSE). */
  private static final String TR_KAREKOD =
      "00020101021226390012tr.gov.tcmb0119TR3300061005197864575204581253039495406125.505802TR"
          + "5910KAFE ORNEK6008ISTANBUL63046339";

  @Test
  public void checkDigitsAndCrcVector() {
    for (String good : new String[] {GTIN, "8690123456789", "86905046", "9786051234564", "036000291452"}) {
      assertTrue(good, Gs1Code.checkDigitOk(good));
    }
    for (String bad : new String[] {"08690123456788", "8690123456780", "", "abc", "5"}) {
      assertFalse(bad, Gs1Code.checkDigitOk(bad));
    }
    assertEquals(0x29B1, Gs1Code.crc16("123456789"));
  }

  @Test
  public void gs1DatesFollowTheCenturyRule() {
    assertEquals(LocalDate.of(2027, 3, 31), Gs1Code.gs1Date("270331", TODAY));
    assertEquals(LocalDate.of(2027, 2, 28), Gs1Code.gs1Date("270200", TODAY));
    assertEquals(LocalDate.of(2028, 2, 29), Gs1Code.gs1Date("280200", TODAY));
    assertEquals(LocalDate.of(1999, 1, 1), Gs1Code.gs1Date("990101", TODAY));
    assertEquals(LocalDate.of(2076, 1, 1), Gs1Code.gs1Date("760101", TODAY));
    assertEquals(LocalDate.of(1977, 1, 1), Gs1Code.gs1Date("770101", TODAY));
    assertEquals(LocalDate.of(2110, 1, 1), Gs1Code.gs1Date("100101", LocalDate.of(2080, 6, 1)));
    for (String bad : new String[] {"271301", "270230", "2703", "27033a", ""}) {
      assertNull(bad, Gs1Code.gs1Date(bad, TODAY));
    }
  }

  @Test
  public void itsDataMatrixWithSeparatorsAndHri() {
    for (String payload : new String[] {ITS_RAW, "]d2" + ITS_RAW.substring(1), ITS_RAW.replace("\u001d", "<GS>")}) {
      Gs1Code.Fields f = Gs1Code.parse(payload, TODAY);
      assertNotNull(payload, f);
      assertEquals(GTIN, f.gtin);
      assertEquals("12345ABC", f.serial);
      assertEquals("LOT42", f.lot);
      assertEquals(LocalDate.of(2027, 3, 31), f.expiry);
      assertTrue(f.its && f.gtinOk && !f.ambiguous);
    }
    Gs1Code.Fields hri = Gs1Code.parse(ITS_HRI, TODAY);
    assertEquals("SN1", hri.serial);
    assertEquals(LocalDate.of(2026, 12, 29), hri.expiry);
    assertEquals(
        "İlaç takip karekodu. Son kullanma tarihi 31.03.2027. Parti numarası: L O T 4 2.",
        Gs1Code.describe(ITS_RAW, TODAY));
    assertTrue(
        Gs1Code.describe(ITS_HRI, TODAY)
            .contains("Dikkat! Son kullanma tarihi yaklaşıyor: 29.12.2026, 18 gün kaldı."));
  }

  @Test
  public void missingSeparatorsAreNeverGuessed() {
    String glued = "01" + GTIN + "211234517270331" + "10LOT42";
    Gs1Code.Fields f = Gs1Code.parse(glued, TODAY);
    assertTrue(f.ambiguous);
    assertNull(f.expiry);
    assertNull(f.serial);
    String speech = Gs1Code.describe(glued, TODAY);
    assertTrue(speech, speech.contains("güvenle ayıramadım"));
    assertFalse(speech.contains("2027"));
    assertTrue(Gs1Code.parse("01" + GTIN + "21" + "XXXXXXXXXXXXXXXXXXXXXXXXX", TODAY).ambiguous);
    Gs1Code.Fields lone = Gs1Code.parse("01" + GTIN + "17270331" + "10AB12", TODAY);
    assertEquals("AB12", lone.lot);
    assertFalse(lone.ambiguous);
    assertTrue(Gs1Code.parse("\u001d01" + GTIN + "8005123456", TODAY).ambiguous);
    assertTrue(
        Gs1Code.describe("\u001d01" + GTIN.substring(0, 13) + "0" + "17270331", TODAY)
            .contains("ürün kodu hatalı"));
    for (String text : new String[] {"merhaba", "8690123456789", "https://ornek.com", "0108690123456788", ""}) {
      assertNull(text, Gs1Code.parse(text, TODAY));
    }
  }

  @Test
  public void expiryWordingMatchesTheServer() {
    String expired = Gs1Code.describe("(01)" + GTIN + "(17)261130(10)A1", TODAY);
    assertTrue(expired, expired.startsWith("Ürün karekodu. Dikkat! Son kullanma tarihi geçmiş: 30.11.2026."));
    assertTrue(Gs1Code.describe("(01)" + GTIN + "(17)261211", TODAY).contains("bugün"));
    assertTrue(Gs1Code.describe("(01)" + GTIN + "(17)261340", TODAY).contains("karekodda bozuk"));
    assertTrue(Gs1Code.describe("(01)" + GTIN + "(10)A1", TODAY).contains("Karekodda son kullanma tarihi yok"));
    assertTrue(
        Gs1Code.describe("(01)" + GTIN + "(15)270331", TODAY).contains("Tavsiye edilen tüketim tarihi 31.03.2027"));
    // Same sentence as gs1.best_before_sentence: a passed date is a warning, not a bare date.
    assertEquals(
        "Ürün karekodu. Dikkat! Tavsiye edilen tüketim tarihi geçmiş: 31.03.2026.",
        Gs1Code.describe("(01)" + GTIN + "(15)260331", TODAY));
  }

  @Test
  public void linearBarcodesNeedTheirSymbology() {
    assertEquals(
        "Ürün barkodu: 8690 1234 5678 9. Ürün adı barkodda yazmaz.",
        Gs1Code.describe("]E08690123456789", TODAY));
    assertEquals("Ürün barkodu: 8690 5046. Ürün adı barkodda yazmaz.", Gs1Code.describe("]E486905046", TODAY));
    assertEquals("Kitap barkodu, ISBN 9786 0512 3456 4.", Gs1Code.describe("]E09786051234564", TODAY));
    assertTrue(Gs1Code.describe("]E08690123456780", TODAY).contains("hatalı"));
    assertNull(Gs1Code.describe("8690123456789", TODAY));
  }

  @Test
  public void trKarekodIsCrcChecked() {
    Gs1Code.Payment p = Gs1Code.parseEmv(TR_KAREKOD);
    assertTrue(p.valid && p.crcOk && p.dynamic);
    assertEquals(
        "Ödeme karekodu. Alıcı: KAFE ORNEK, ISTANBUL. Tutar: 125,50 Türk lirası. Ödeme yapılmadı.",
        Gs1Code.describe(TR_KAREKOD, TODAY));
    assertEquals(
        "Ödeme karekodu. Alıcı: BAKKAL. Tutar karekodda yok. Ödeme yapılmadı.",
        Gs1Code.describe("00020101021153039495802TR5906BAKKAL63046DA0", TODAY));
    String tampered = TR_KAREKOD.replace("KAFE ORNEK", "KAFE 0RNEK");
    assertTrue(Gs1Code.describe(tampered, TODAY).contains("değiştirilmiş olabilir"));
    assertFalse(Gs1Code.describe(tampered, TODAY).contains("KAFE"));
  }

  @Test
  public void qrContentRoutesProductAndPaymentCodes() {
    QrContent.Description its = QrContent.describe(ITS_RAW, TODAY);
    assertEquals(QrContent.Kind.PRODUCT, its.kind);
    assertTrue(its.speech.startsWith("İlaç takip karekodu."));
    assertEquals(QrContent.Kind.PRODUCT, QrContent.describe("]E08690123456789", TODAY).kind);
    // A bare number in a QR code stays text; the redacted copy drops the prefix and the separators.
    assertEquals(QrContent.Kind.TEXT, QrContent.describe("8690123456789", TODAY).kind);
    assertEquals("8690123456789", QrContent.redact("]E08690123456789"));
    assertFalse(QrContent.redact(ITS_RAW).contains("\u001d"));
    assertEquals(QrContent.Kind.PAYMENT, QrContent.describe(TR_KAREKOD, TODAY).kind);
  }

  @Test
  public void anExpiryQuestionIsAnsweredFromTheMedicineCode() {
    Gs1Code.CodeExpiry e = Gs1Code.expiryOf(java.util.Arrays.asList("https://example.com", ITS_RAW), TODAY);
    assertEquals(LocalDate.of(2027, 3, 31), e.date);
    assertEquals("Karekoda göre: Son kullanma tarihi 31.03.2027.", e.speech(TODAY));
    assertTrue(e.speech(LocalDate.of(2027, 4, 1)).contains("geçmiş: 31.03.2027. Kullanmayın."));
    // The kept text answers the same question again later.
    assertEquals(e.date, SmartTextAnalyzer.analyze(e.text(), TODAY).expiryDate);

    // AI 15 (food, best before) only when there is no AI 17.
    String food = "\u001d01" + GTIN + "15270630";
    Gs1Code.CodeExpiry best = Gs1Code.expiryOf(java.util.Arrays.asList(food), TODAY);
    assertTrue(best.bestBefore);
    assertEquals("Karekoda göre: Tavsiye edilen tüketim tarihi 30.06.2027.", best.speech(TODAY));
    assertEquals(best.date, SmartTextAnalyzer.analyze(best.text(), TODAY).expiryDate);
    assertFalse(
        Gs1Code.expiryOf(java.util.Arrays.asList("\u001d01" + GTIN + "15270331", ITS_RAW), TODAY).bestBefore);

    // An unreadable date is not replaced by AI 15.
    assertNull(Gs1Code.expiryOf(java.util.Arrays.asList("\u001d01" + GTIN + "17271331" + "15270630"), TODAY));
    // Lost separators, a wrong check digit, a plain EAN or a link give no date.
    assertNull(Gs1Code.expiryOf(java.util.Arrays.asList(
        "01" + GTIN + "211234517270331" + "10LOT42",
        "\u001d01086901234567881727033110A1",
        Gs1Code.EAN13_PREFIX + "8690123456789",
        "https://example.com/17270331"), TODAY));
    assertNull(Gs1Code.expiryOf(java.util.Collections.<String>emptyList(), TODAY));
  }

  /** Server: gs1.code_date. Two packs in view: the date of one was told for the other. */
  @Test
  public void codesWithDifferentDatesGiveNone() {
    String food = "\u001d01" + GTIN + "15270630";
    // The second code's check digit is wrong, but it is a second pack all the same.
    String broken = "\u001d01086901234567881727043010A1";
    for (String other : new String[] {ITS_HRI, food, broken}) {
      Gs1Code.CodeExpiry e = Gs1Code.expiryOf(java.util.Arrays.asList(ITS_RAW, other), TODAY);
      assertNull(other, e.date);
      assertEquals(Gs1Code.CODES_DIFFER, e.speech(TODAY));
      assertFalse(e.text().matches(".*\\d.*"));
      // The kept text says "emin olamadım", not "bulunamadı".
      assertTrue(SmartTextAnalyzer.analyze(e.text(), TODAY).uncertain.contains(SmartTextAnalyzer.Field.EXPIRY));
    }
    assertNotNull(Gs1Code.expiryOf(java.util.Arrays.asList(ITS_RAW, ITS_RAW), TODAY).date);
    assertNull("no clear code at all", Gs1Code.expiryOf(java.util.Arrays.asList(broken), TODAY));
  }

  /** Server: app._printed_against. */
  @Test
  public void theCodesDateIsComparedWithThePrintedOne() {
    LocalDate code = LocalDate.of(2027, 3, 31);
    for (String same : new String[] {"SKT: 03.2027", "PAROL 500 mg\nSKT 31.03.2027", "SKT: MART 2027", "PAROL", "", "SKT: 03.20"})
      assertFalse(same, LabelValues.printContradicts(same, code));
    for (String other : new String[] {
          "SKT: 03.2028", "SKT: 30.03.2027", "SKT: 15 MART 2027", "SKT: 03.2027\nSKT: 08.2026", "SKT: 08.2026\nSKT: 01.2025"
        }) assertTrue(other, LabelValues.printContradicts(other, code));
  }

  @Test
  public void aDateOnOneOfTwoProductsSaysNotWhichBoxItIsOn() {
    String its = "\u001d01" + GTIN + "17271231", ean = Gs1Code.EAN13_PREFIX + GTIN.substring(1);
    assertNotNull("the same box", Gs1Code.expiryOf(java.util.Arrays.asList(its, ean), TODAY).date);
    String other = null;
    for (char d = '0'; d <= '9'; d++)
      if (Gs1Code.checkDigitOk("869954609002" + d)) other = Gs1Code.EAN13_PREFIX + "869954609002" + d;
    for (List<String> codes : java.util.Arrays.asList(java.util.Arrays.asList(its, other), java.util.Arrays.asList(other, its))) {
      Gs1Code.CodeExpiry e = Gs1Code.expiryOf(codes, TODAY);
      assertNull(e.date);
      assertEquals(Gs1Code.WHICH_BOX, e.speech(TODAY));
      assertEquals(Gs1Code.NO_DATE_TEXT, e.text());
    }
    // A web link on the box is no product.
    assertNotNull(Gs1Code.expiryOf(java.util.Arrays.asList("https://example.com", its), TODAY).date);
  }
}
