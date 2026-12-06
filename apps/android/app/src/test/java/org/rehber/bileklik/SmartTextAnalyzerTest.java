package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.time.LocalDate;
import org.junit.Test;

public class SmartTextAnalyzerTest {
  private static final LocalDate TODAY = LocalDate.of(2026, 12, 5);

  @Test
  public void extractsExpiryPriceAndPhoneForBlindUsers() {
    String receipt =
        "ECZANE REHBER\nParol 500 mg\nSKT: 08.2027\nTOPLAM: 145,50 TL\nTel: 0532 123 45 67";
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(receipt, TODAY);
    assertTrue(a.hasHighlights());
    assertEquals("08.2027", a.expiry);
    assertEquals(SmartTextAnalyzer.ExpiryStatus.OK, a.expiryStatus);
    assertFalse(a.isExpired());
    assertEquals("145,50 TL", a.price);
    assertEquals("0532 123 45 67", a.phone);
    assertEquals("500 mg", a.dosage);

    String smartSpeech = SmartTextAnalyzer.formatForSpeech(receipt, true, TODAY);
    assertTrue(
        smartSpeech,
        smartSpeech.startsWith(
            "Önemli bilgiler: Son kullanma tarihi 08.2027. Tutar 145,50 TL. Telefon 0532 123 45 67."));
    String plainSpeech = SmartTextAnalyzer.formatForSpeech(receipt, false, TODAY);
    assertFalse(plainSpeech.startsWith("Önemli bilgiler:"));
  }

  @Test
  public void detectsCurrencySymbolWithoutTotalKeyword() {
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze("Süt 1 Litre 39,90 ₺", TODAY);
    assertEquals("39,90 TL", a.price);
    assertNull(a.expiry);
    assertNull(a.phone);
  }

  @Test
  public void leadsWithUrgentWarningForExpiredAndExpiringSoonMedicine() {
    String expiredBox = "Ağrı Kesici 500 mg\nGünde 2 kez tok karnına\nSKT: 01.2024";
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(expiredBox, TODAY);
    assertTrue(a.isExpired());
    assertEquals(SmartTextAnalyzer.ExpiryStatus.EXPIRED, a.expiryStatus);
    assertTrue(a.dosage.contains("500 mg"));
    assertTrue(a.dosage.toLowerCase().contains("günde 2 kez"));
    String speech = SmartTextAnalyzer.formatForSpeech(expiredBox, true, TODAY);
    assertTrue(speech, speech.startsWith("Dikkat! Son kullanma tarihi geçmiş: 01.2024."));

    String soonBox = "Yoğurt\nTETT: 20.12.2026";
    SmartTextAnalyzer.Analysis b = SmartTextAnalyzer.analyze(soonBox, TODAY);
    assertTrue(b.isExpiringSoon());
    assertEquals(SmartTextAnalyzer.ExpiryStatus.EXPIRING_SOON, b.expiryStatus);
    assertTrue(b.leadSummary().startsWith("Uyarı: Son kullanma tarihi yaklaşıyor: 20.12.2026."));
  }

  @Test
  public void detectsAllergensWhileIgnoringTurkishNegations() {
    SmartTextAnalyzer.Analysis has =
        SmartTextAnalyzer.analyze("İçindekiler: Buğday unu (gluten), süt tozu, yer fıstığı.", TODAY);
    assertNotNull(has.allergens);
    assertTrue(has.allergens.contains("gluten"));
    assertTrue(has.allergens.contains("süt"));
    assertTrue(has.allergens.contains("yer fıstığı"));

    SmartTextAnalyzer.Analysis free =
        SmartTextAnalyzer.analyze(
            "Gluten içermez. Laktozsuz ürün. Süt ürünü bulunmaz. Gluten bulunmamaktadır.", TODAY);
    assertNull(
        "Negated allergen claims must not trigger warnings: " + free.allergens, free.allergens);

    SmartTextAnalyzer.Analysis inflectedMilk =
        SmartTextAnalyzer.analyze("Sütlü çikolata gofret", TODAY);
    assertEquals("süt", inflectedMilk.allergens);

    SmartTextAnalyzer.Analysis columnWord =
        SmartTextAnalyzer.analyze("Tablo sütun başlığı", TODAY);
    assertNull("Unrelated word 'sütun' must not match milk", columnWord.allergens);
  }

  @Test
  public void extractsBusGateNumbersBanknotesAndAnswersQuestionsDirectly() {
    SmartTextAnalyzer.Analysis bus = SmartTextAnalyzer.analyze("İETT Hat 500T Tuzla - Cevizlibağ", TODAY);
    assertNotNull(bus.transitOrDoor);
    assertTrue(bus.transitOrDoor.contains("500T"));

    SmartTextAnalyzer.Analysis note =
        SmartTextAnalyzer.analyze("TÜRKİYE CUMHURİYET MERKEZ BANKASI\n200\nİKİ YÜZ TÜRK LİRASI", TODAY);
    assertEquals("200 Türk Lirası", note.banknote);

    String med = "Parol 500 mg\nSKT: 02.2025\nTOPLAM: 85 TL\nGluten içerir";
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.EXPIRY,
        SmartTextAnalyzer.detectIntent("Son kullanma tarihi geçmiş mi?"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.DOSAGE,
        SmartTextAnalyzer.detectIntent("İlacın dozu kaç miligram?"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.ALLERGEN,
        SmartTextAnalyzer.detectIntent("İçinde alerjen var mı?"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.PRICE,
        SmartTextAnalyzer.detectIntent("Fiyatı kaç lira?"));

    String kidAns =
        SmartTextAnalyzer.answerQuestion(
            med, SmartTextAnalyzer.QuestionIntent.EXPIRY, UserProfile.CHILD, TODAY);
    assertTrue(kidAns, kidAns.contains("tarihi geçmiş") && kidAns.contains("Kullanma"));

    String expertAns =
        SmartTextAnalyzer.answerQuestion(
            med, SmartTextAnalyzer.QuestionIntent.EXPIRY, UserProfile.EXPERT, TODAY);
    assertEquals("SKT geçmiş: 02.2025.", expertAns);

    String dosageAns =
        SmartTextAnalyzer.answerQuestion(
            med, SmartTextAnalyzer.QuestionIntent.DOSAGE, UserProfile.SENIOR, TODAY);
    assertTrue(dosageAns, dosageAns.contains("500 mg") && dosageAns.contains("geçmiş"));

    String priceAns =
        SmartTextAnalyzer.answerQuestion(
            med, SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.EXPERT, TODAY);
    assertEquals("85 TL.", priceAns);
  }

  @Test
  public void intentDetectionRespectsTurkishWordBoundaries() {
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.FULL,
        SmartTextAnalyzer.detectIntent("Bu paragrafı oku"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.FULL,
        SmartTextAnalyzer.detectIntent("Dikkat edin lütfen"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.FULL,
        SmartTextAnalyzer.detectIntent("Otelin adı ne?"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.NUMBER,
        SmartTextAnalyzer.detectIntent("Kaçıncı kat?"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.NUMBER,
        SmartTextAnalyzer.detectIntent("Hangi hat?"));
    assertEquals(
        SmartTextAnalyzer.QuestionIntent.PHONE,
        SmartTextAnalyzer.detectIntent("Tel?"));
  }
}
