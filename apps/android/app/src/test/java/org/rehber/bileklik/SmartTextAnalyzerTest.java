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

  private static String ask(String text, SmartTextAnalyzer.QuestionIntent q, UserProfile p) {
    return SmartTextAnalyzer.answerQuestion(text, q, p, TODAY);
  }

  @Test
  public void anUnreadableDateIsNeverCalledValid() {
    // "Son kullanma tarihi 45.13.2027. Tarihi geçerli." was the answer before.
    for (String text : new String[] {"SKT: 45.13.2027", "SKT: 08.20", "ÜT:\nSKT:\n01.2024\n01.2027"}) {
      String s = ask(text, SmartTextAnalyzer.QuestionIntent.EXPIRY, UserProfile.STANDARD);
      assertTrue(s, s.startsWith("Emin olamadım: son kullanma tarihi"));
      assertFalse(s, s.contains("geçerli") || s.matches(".*\\d.*"));
    }
    assertEquals(
        "Son kullanma tarihi: emin değilim.",
        ask("SKT: 08.20", SmartTextAnalyzer.QuestionIntent.EXPIRY, UserProfile.EXPERT));
    // Not in the spoken text either, and the listener is told why.
    String read = SmartTextAnalyzer.formatForSpeech("PAROL\nSKT: 08.20", true, TODAY);
    assertEquals("Emin olamadım: son kullanma tarihi. PAROL. SKT: (emin değilim).", read);
  }

  @Test
  public void unitPriceIsNeverThePrice() {
    String tag = "Domates\nBirim fiyat: 443,37 TL/kg\nFİYAT: 221,69 TL";
    assertEquals(
        "Tutar 221,69 TL.", ask(tag, SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.STANDARD));
    String unitOnly = ask("Domates 443,37 TL/kg", SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.STANDARD);
    assertTrue(unitOnly, unitOnly.startsWith("Emin olamadım: fiyat") && !unitOnly.matches(".*\\d.*"));
  }

  @Test
  public void aPriceWithoutADecimalMarkIsToldWithThatDoubt() {
    // 1000 TL was cut down to "100 TL"; 33,45 with a lost comma reads "3345".
    assertEquals(
        "Tutar 1000 TL. Kuruş virgülü görünmedi; virgül silinmişse tutar daha küçüktür.",
        ask("TOPLAM: 1000 TL", SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.STANDARD));
    assertEquals(
        "Tutar 1.000 TL.", ask("TOPLAM: 1.000 TL", SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.STANDARD));
    assertEquals("45 TL.", ask("FİYAT: 45 TL", SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.EXPERT));
    assertTrue(
        SmartTextAnalyzer.formatForSpeech("TOPLAM: 3345 TL", true, TODAY)
            .startsWith("Önemli bilgiler: Tutar 3345 TL; kuruş virgülü görünmedi."));
  }

  @Test
  public void amountsAreComparedByValue() {
    assertEquals(0, SmartTextAnalyzer.canonAmount("1.250,00 TL").compareTo(SmartTextAnalyzer.canonAmount("1250")));
    assertEquals(0, SmartTextAnalyzer.canonAmount("45,5").compareTo(SmartTextAnalyzer.canonAmount("45.50")));
    assertNotEquals(0, SmartTextAnalyzer.canonAmount("12,50").compareTo(SmartTextAnalyzer.canonAmount("1250")));
    assertNull(SmartTextAnalyzer.canonAmount("12,5050"));
    assertNull(SmartTextAnalyzer.canonAmount("TL"));
    assertNull(SmartTextAnalyzer.canonAmount("1.2,3.4"));
  }

  @Test
  public void dosesAreComparedByValue() {
    // "0.125" is no thousands group: read as "0,125" in the next frame it is the same dose.
    String dose = doseOf("Digoksin 0.125 mg tablet");
    assertEquals("0.125mg", dose);
    assertEquals(dose, doseOf("Digoksin 0,125 mg tablet"));
    assertEquals("1000mg", doseOf("Metformin 1.000 mg tablet"));
    assertNotEquals(doseOf("Tiroksin 1.250 mg"), doseOf("Tiroksin 1,250 mg"));
  }

  /** Same rule as the server's whole_number_test.py: a whole printed number, or "emin olamadım". */
  @Test
  public void aNumberThatMayBeAPieceIsNamedAndNeverRead() {
    String[] doses = {
      "XYZ 12 5 mg", "2 50 mg tablet", "PARASETAMOL\n5 00 mg tablet", ".5 mg tablet", "O,5 mg tablet", "05 mg",
      "1.2.3 mg", "v1.500 mg", "500/125 mg", "5-10 mg", "2x1 25 mg", "0, 5 mg", "1/2 tablet", "1-2 tablet",
      "Günde 2,5 ölçek", "Günde 2-3 kez", "2,5 ölçek", "1 2 saatte bir"
    };
    String[] prices = {
      "TV 1 250 TL", "FİYAT: 12 50 TL", "TOPLAM: 12 50", "TV 12345.678 TL", "TOPLAM: 1.2.3 TL", "TOPLAM .50 TL",
      "Kablo 10-15 TL", "TOPLAM: 12O,50 TL", "TOPLAM 12 TL 50 kuruş"
    };
    String[] dates = {
      "ÜT:\nSKT:\n01.2024\n01.2027", "ÜT / SKT: 01.2024 / 01.2027", "SKT / ÜT: 01.2027 / 01.2024", "ÜT/SKT: 01.2027",
      "SKT: 01.2024 01.2027", "SKT\n01.2024\n01.2027", "SKT: 08.2027\nSKT: 03.2026", "08.2027 SKT 08.2024 ÜT",
      "SKT: 08/27 / 01/24", "SKT: 08.20", "TETT: 12.01", "SKT: 08.20 27", "SKT: OCAK 20", "SKT: 12.2O27", "SKT: 08.202"
    };
    for (String label : doses) neverRead(label, SmartTextAnalyzer.Field.DOSAGE, SmartTextAnalyzer.QuestionIntent.DOSAGE);
    for (String label : prices) neverRead(label, SmartTextAnalyzer.Field.PRICE, SmartTextAnalyzer.QuestionIntent.PRICE);
    for (String label : dates) neverRead(label, SmartTextAnalyzer.Field.EXPIRY, SmartTextAnalyzer.QuestionIntent.EXPIRY);
  }

  private static void neverRead(
      String label, SmartTextAnalyzer.Field field, SmartTextAnalyzer.QuestionIntent question) {
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(label, TODAY);
    assertNull(label, a.canonical(field));
    assertTrue(label, a.uncertain.contains(field));
    for (String said :
        new String[] {
          SmartTextAnalyzer.answerQuestion(label, question, UserProfile.STANDARD, TODAY),
          SmartTextAnalyzer.answerQuestion(label, SmartTextAnalyzer.QuestionIntent.FULL, UserProfile.STANDARD, TODAY),
          SmartTextAnalyzer.answerQuestion(label, SmartTextAnalyzer.QuestionIntent.SUMMARY, UserProfile.STANDARD, TODAY),
          SmartTextAnalyzer.formatForSpeech(label, true, TODAY),
          SmartTextAnalyzer.formatForSpeech(label, false, TODAY)
        }) assertFalse(label + " -> " + said, said.matches("(?s).*\\d.*"));
  }

  @Test
  public void aMultiplierOrANameIsNotPartOfTheNumber() {
    // Two of them are taken: "0.125 mg" alone would be half the dose.
    assertEquals("2x0.125 mg", SmartTextAnalyzer.analyze("DIGOXIN\n2x0.125 mg", TODAY).dosage);
    assertEquals("3 X 0,5 mg", SmartTextAnalyzer.analyze("3 X 0,5 mg", TODAY).dosage);
    assertEquals("1000 mg", SmartTextAnalyzer.analyze("Omega-3 1000 mg", TODAY).dosage);
    // Pharmacy labels are often all capitals.
    assertEquals("2X1 TOK KARNINA", SmartTextAnalyzer.analyze("2X1 TOK KARNINA", TODAY).dosage);
    assertNull("37,50 is to be paid", SmartTextAnalyzer.analyze("3x12,50 TL", TODAY).price);
    assertEquals("221,69 TL", SmartTextAnalyzer.analyze("FİYAT.221,69 TL", TODAY).price);
    assertEquals("08.2027", SmartTextAnalyzer.analyze("SKT: 08.2027 20 tablet", TODAY).expiry);
    assertEquals("08.27", SmartTextAnalyzer.analyze("SKT 08.27 12.50 ₺", TODAY).expiry);
  }

  @Test
  public void aCountAfterTheLabelIsNotThePrice() {
    assertEquals("120,00 TL", SmartTextAnalyzer.analyze("TOPLAM 5 ADET 120,00 TL", TODAY).price);
    assertEquals("45,00 TL", SmartTextAnalyzer.analyze("TOPLAM 3 ÜRÜN\nÖDENECEK 45,00 TL", TODAY).price);
    assertEquals("45,00 TL", SmartTextAnalyzer.analyze("TOPLAM 1,250 KG 45,00 TL", TODAY).price);
    assertEquals("120,00 TL", SmartTextAnalyzer.analyze("TOPLAM 12 KİŞİ: *120,00", TODAY).price);
    assertNull("litres, or what is left of TL", SmartTextAnalyzer.analyze("TOPLAM 45,00 L", TODAY).price);
    for (String count : new String[] {"TOPLAM 5 ADET", "Toplam 60 tablet", "TOPLAM 1,250 kg"})
      assertNull(count, SmartTextAnalyzer.analyze(count, TODAY).price);
  }

  @Test
  public void amountsThatAreNotThePriceAreReadAsPrintedAndNeverCalledThePrice() {
    for (String label : new String[] {
          "TOPLAM 2 x 45,00 TL", "Kahve 25 €", "Çay 15,00 TL\nKahve 45,00 TL", "Domates 443,37 TL/kg"
        }) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(label, TODAY);
      assertNull(label, a.price);
      assertTrue(label, a.uncertain.contains(SmartTextAnalyzer.Field.PRICE));
      assertNull(label, a.canonical(SmartTextAnalyzer.Field.PRICE));
      String read = SmartTextAnalyzer.formatForSpeech(label, true, TODAY);
      assertTrue(read, read.startsWith("Emin olamadım: fiyat.") && read.matches("(?s).*\\d.*"));
      // When the camera did not read them twice they are left out of the text too.
      String out = SmartTextAnalyzer.withhold(label, java.util.EnumSet.of(SmartTextAnalyzer.Field.PRICE));
      assertFalse(out, out.matches("(?s).*\\d\\d.*"));
    }
  }

  @Test
  public void aMaskedDateDoesNotLetTheNextDoubtfulNumberThrough() {
    // The date is masked already in the kept text; the price after it is still not a whole number.
    String kept = "SKT: (emin değilim)\nFİYAT: 12 50 TL\nParol 2 50 mg";
    assertEquals(
        "SKT: (emin değilim). FİYAT: (emin değilim) TL. Parol (emin değilim).",
        SmartTextAnalyzer.formatForSpeech(kept, false, TODAY));
  }

  @Test
  public void aPageFullOfNumbersIsReadWithoutCrashing() {
    StringBuilder table = new StringBuilder("TOPLAM ");
    for (int i = 0; i < 3000; i++) table.append("12 34 ");
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(table + "TL", TODAY);
    assertNull(a.price);
    assertFalse(SmartTextAnalyzer.formatForSpeech(table + "TL", false, TODAY).isEmpty());
  }

  @Test
  public void aStreetIsNoExpiryLabel() {
    for (String address : new String[] {"Lale Sk. T. 12/2025", "Gül Sk. T: 12-2025", "Gül Sk. : 12-2025"}) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(address, TODAY);
      assertNull(address, a.expiry);
      assertFalse(address, a.uncertain.contains(SmartTextAnalyzer.Field.EXPIRY));
    }
    assertEquals("12.2027", SmartTextAnalyzer.analyze("S. K. T. 12.2027", TODAY).expiry);
  }

  @Test
  public void kurusIsNotLira() {
    // "75 kuruş" was told as 75 TL.
    assertEquals(
        "Tutar 75 kuruş.", ask("Fiyat 75 kuruş", SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.STANDARD));
    assertEquals(
        "Tutar 250 kuruş.", ask("Fiyat 250 kuruş", SmartTextAnalyzer.QuestionIntent.PRICE, UserProfile.STANDARD));
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze("Fiyat 75 kuruş", TODAY);
    assertEquals("0.75", a.canonical(SmartTextAnalyzer.Field.PRICE));
    assertEquals("75", a.printed(SmartTextAnalyzer.Field.PRICE));
  }

  @Test
  public void howADoseIsTakenIsSaidWholeOrNotAtAll() {
    SmartTextAnalyzer.QuestionIntent dose = SmartTextAnalyzer.QuestionIntent.DOSAGE;
    // "4 tablet" out of "Haftada 1 kez 4 tablet" and "aç karnına" out of "alınmamalıdır" were spoken.
    assertEquals(
        "Dozaj bilgisi: 2,5 mg, Haftada 1 kez 4 tablet.",
        ask("METOTREKSAT 2,5 mg\nHaftada 1 kez 4 tablet", dose, UserProfile.STANDARD));
    assertEquals(
        "Dozaj bilgisi: 500 mg, Aç karnına alınmamalıdır.",
        ask("NAPROKSEN 500 mg\nAç karnına\nalınmamalıdır", dose, UserProfile.STANDARD));
    String half = "PAROL 500 mg\nGünde 1-2 tablet";
    assertEquals(
        "Dozaj bilgisi: 500 mg. Kullanım şeklini doğrulayamadım, bu yüzden söylemiyorum.",
        ask(half, dose, UserProfile.STANDARD));
    assertEquals("Dozaj: 500 mg. Kullanım şekli doğrulanamadı.", ask(half, dose, UserProfile.EXPERT));
    assertEquals(
        "Dozaj bilgisi: 500 mg. Nasıl kullanılacağını tam okuyamadım. Bir büyüğüne sor.",
        ask(half, dose, UserProfile.CHILD));
    assertEquals(
        "Önemli bilgiler: Dozaj 500 mg. Emin olamadım: kullanım şekli. PAROL 500 mg. Günde (emin değilim) tablet.",
        SmartTextAnalyzer.formatForSpeech(half, true, TODAY));
  }

  @Test
  public void aUsageInOtherWordsIsNotPassedOver() {
    // The same table as on the server: red_team_labels_test.py.
    String[][] said = {
      {"EUTHYROX 75 mcg\nSabah kahvaltıdan 30 dakika önce 1 tablet", "75 mcg, Sabah kahvaltıdan 30 dakika önce 1 tablet"},
      {"COUMADIN 5 mg\nPzt-Çar-Cum 1 tablet diğer günler yarım tablet", "5 mg, Pzt-Çar-Cum 1 tablet diğer günler yarım tablet"},
      {"X 10 mg\nPazartesi 1 tablet", "10 mg, Pazartesi 1 tablet"},
      {"ASPİRİN 300 mg\n12 yaşından küçüklere verilmez", "300 mg, 12 yaşından küçüklere verilmez"},
      {"X 500 mg\n30 tablet\nAçıldıktan sonra 6 ay", "500 mg, Açıldıktan sonra 6 ay"},
      {"X 500 mg\n2 blister 20 tablet", "500 mg"},
      {"18 yaşından küçüklere satılamaz", null},
      {"MASA\n36 aydan küçükler için uygun değildir", null},
    };
    for (String[] c : said) assertEquals(c[0], c[1], SmartTextAnalyzer.analyze(c[0], TODAY).dosage);
    for (String usage :
        new String[] {
          "Haftanın 1. ve 4. günü 1 tablet", "Tek doz 2 tablet", "Bir seferde 2 tablet", "İki öğünde birer tablet",
          "8 saat arayla", "8 saat ara ile 1 tablet", "0,4 ml enjekte edilir", "15 kg: 5 ml, 20 kg: 7,5 ml",
          "Hamilelerde kullanılmaz", "Her burun deliğine 2 püskürtme", "Üç günde bir 1 yama",
          "Ağızdan kullanılır"
        })
      assertEquals("5 mg, " + usage, SmartTextAnalyzer.analyze("X 5 mg\n" + usage, TODAY).dosage);
    for (String other :
        new String[] {
          "Çocukların ulaşamayacağı yerde saklayınız", "28 film kaplı tablet", "Çiğneme tableti",
          "Her tablet 5 mg etkin madde içerir", "Kullanma talimatını okuyunuz", "Reçete ile satılır"
        })
      assertEquals(other, "5 mg", SmartTextAnalyzer.analyze("X 5 mg\n" + other, TODAY).dosage);
  }

  @Test
  public void whatIsInThePackIsNotHowItIsTaken() {
    // The same table as on the server: red_team_labels_test.py.
    for (String pack :
        new String[] {
          "140 doz burun spreyi\n140 püskürtme", "Yama 10 adet\n10 yama", "7 yama içerir", "Diğer ambalaj: 30 tablet",
          "Diğer formları: 20 tablet", "Tek doz 30 flakon", "Tek dozluk 20 flakon",
          "3 blister, 30 tablet", "Her kutu 10 ampul içerir", "1 flakon + 1 ampul"
        }) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze("X 50 mcg\n" + pack, TODAY);
      assertEquals(pack, "50 mcg", a.dosage);
      assertTrue(pack, a.uncertain.isEmpty());
    }
    // Ten tablets or more, with no word that settles it: neither said nor passed over.
    for (String either : new String[] {"Yetişkinler için 30 tablet", "Sabah 12 tablet", "Çocuklar için kutuda 20 tablet"}) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze("X 5 mg\n" + either, TODAY);
      assertEquals(either, "5 mg", a.dosage);
      assertEquals(either, java.util.EnumSet.of(SmartTextAnalyzer.Field.USAGE), a.uncertain);
    }
    for (String usage :
        new String[] {
          "Günde en fazla 12 tablet", "Haftada bir gün 10 tablet", "Sabah 10 damla", "Akşam 12 ünite", "Tek doz 2 tablet",
          "Tek doz olarak alınır", "Kutudan çıkarıp 1 tablet alınız", "Her iki göze 1 damla"
        }) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze("X 5 mg\n" + usage, TODAY);
      assertEquals("5 mg, " + usage, a.dosage);
      assertTrue(usage, a.uncertain.isEmpty());
    }
  }

  @Test
  public void aBanknoteValueIsNotCutOutOfALongerNumber() {
    assertEquals("200 Türk Lirası", SmartTextAnalyzer.analyze("200 TÜRK LİRASI", TODAY).banknote);
    assertNull(SmartTextAnalyzer.analyze("1.200 TÜRK LİRASI", TODAY).banknote);
    assertNull(SmartTextAnalyzer.analyze("E 12 200 TÜRK LİRASI", TODAY).banknote);
  }

  @Test
  public void anotherAmountIsNoAnswerOnceThePriceWasWithheld() {
    java.util.EnumSet<SmartTextAnalyzer.Field> price = java.util.EnumSet.of(SmartTextAnalyzer.Field.PRICE);
    for (String label : new String[] {
          "TV 1 250 TL\nKablo 30 TL", "TOPLAM: 12 50 TL\nFİYAT: 10,00 TL", "TOPLAM 5 ADET\nKablo 30 TL",
          "Ekmek 12 TL 50 kuruş\nKablo 30 TL", "TOPLAM 85,00\nGENEL TOPLAM 102,00",
          "TOPLAM 100,00\nİNDİRİM 20,00\nÖDENECEK 80,00", "ADET 2 FİYAT 45,90 TUTAR 91,80", "TOPLAM: 12 50\nFİYAT: 10,00 TL"
        }) {
      String out = SmartTextAnalyzer.withhold(label, price);
      assertTrue(out, out.contains(LabelValues.WITHHELD));
      assertNull(out, SmartTextAnalyzer.analyze(out, TODAY).price);
    }
  }

  @Test
  public void everyValueThatIsSaidCanBeComparedBetweenFrames() {
    // A null or shared key would let two frames with different numbers count as the same reading.
    assertNotEquals(doseOf("1.200,5 mg"), doseOf("1.300,5 mg"));
    assertEquals(doseOf("1.200.000 IU"), doseOf("1,200,000 IU"));
    assertEquals(doseOf("250 mg/2,5 ml"), doseOf("250 mg/2.5 ml"));
    assertNotEquals(doseOf("250 mg/2,5 ml"), doseOf("250 mg/5 ml"));
    assertEquals("1000.50", SmartTextAnalyzer.canonAmount("1.000.50").toPlainString());
  }

  private static String doseOf(String label) {
    return SmartTextAnalyzer.analyze(label).canonical(SmartTextAnalyzer.Field.DOSAGE);
  }

  @Test
  public void doorNumbersAreNotPiecesOfOtherWordsOrLongerNumbers() {
    assertNull(SmartTextAnalyzer.analyze("Dikkat 3 basamak", TODAY).transitOrDoor);
    assertNull("a lot number cut to four digits", SmartTextAnalyzer.analyze("Parti No: 39180", TODAY).transitOrDoor);
    assertEquals("Kat: 3", SmartTextAnalyzer.analyze("Kat: 3", TODAY).transitOrDoor);
  }

  @Test
  public void withheldValuesLeaveTheTextAndStayOut() {
    String text = "Parol 500 mg günde 2 kez\nSKT: 08.2027\nTOPLAM: 145,50 TL\nEkmek 15,00 TL";
    java.util.EnumSet<SmartTextAnalyzer.Field> all =
        java.util.EnumSet.of(
            SmartTextAnalyzer.Field.EXPIRY, SmartTextAnalyzer.Field.DOSAGE, SmartTextAnalyzer.Field.PRICE);
    String out = SmartTextAnalyzer.withhold(text, all);
    assertEquals(
        "Parol (emin değilim) (emin değilim)\nSKT: (emin değilim)\nTOPLAM: (emin değilim) TL\nEkmek 15,00 TL", out);
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(out, TODAY);
    assertNull(a.expiry);
    assertNull(a.dosage);
    assertNull("the bread is not the total", a.price);
    // The kept text still tells that they were there: "emin olamadım", not "bulunamadı".
    assertEquals(
        java.util.EnumSet.of(SmartTextAnalyzer.Field.EXPIRY, SmartTextAnalyzer.Field.PRICE), a.uncertain);
  }

  private static String ask(SmartTextAnalyzer.QuestionIntent q, String label) {
    return SmartTextAnalyzer.answerQuestion(label, q, UserProfile.STANDARD, TODAY);
  }

  @Test
  public void noLineOfAMedicineLabelIsPassedOverInSilence() {
    // "10 mg" was all that was heard of the first one.
    for (String label : new String[] {
          "METOTREKSAT 10 mg\nHer pazartesi 1 enjektör cilt altına", "KOLSİN 0,5 mg\nGünde 2 kez 1 draje\nİshal olursa kesiniz",
          "X 10 mg\nGüneşe çıkmayınız"
        }) {
      String said = ask(SmartTextAnalyzer.QuestionIntent.DOSAGE, label);
      for (String line : label.substring(label.indexOf('\n') + 1).split("\n")) assertTrue(said, said.contains(line));
    }
    // What is on every box is no warning of this one.
    assertEquals(
        "Dozaj bilgisi: 10 mg.",
        ask(SmartTextAnalyzer.QuestionIntent.DOSAGE, "X 10 mg\nDoktorunuza danışınız\nBuzdolabında saklayınız"));
    // More lines than can be said, or a number that may be a piece: the listener is told that there is more.
    StringBuilder many = new StringBuilder("X 10 mg\nGünde 2 kez 1 tablet");
    for (String organ : "böbrek karaciğer kalp akciğer mide bağırsak tiroit prostat deri göz".split(" "))
      many.append("\nAğır ").append(organ).append(" yetmezliğinde kullanmayınız");
    String more = "Etikette başka uyarılar da var; tamamı için 'hepsini oku' de.";
    assertEquals(
        "Dozaj bilgisi: 10 mg, Günde 2 kez 1 tablet. " + more,
        ask(SmartTextAnalyzer.QuestionIntent.DOSAGE, many.toString()));
    String summary = ask(SmartTextAnalyzer.QuestionIntent.SUMMARY, many.toString());
    assertTrue(summary, summary.endsWith(more));
    // ... and that command reads the whole label.
    assertEquals(VoiceCommandParser.parse("oku"), VoiceCommandParser.parse("hepsini oku"));
  }

  @Test
  public void aDateUnderAnUnknownLabelIsNotDenied() {
    String seen = "Bir tarih gördüm ama etiketini tanıyamadım; son kullanma tarihi olup olmadığını bilmiyorum.";
    assertEquals(seen, ask(SmartTextAnalyzer.QuestionIntent.EXPIRY, "PASTA\nDa consumarsi entro 10/2027"));
    for (String label : new String[] {"Üretim tarihi: 10.2024", "Fatura tarihi\n12.05.2026", "PAROL 500 mg"}) {
      String said = ask(SmartTextAnalyzer.QuestionIntent.EXPIRY, label);
      assertTrue(said, said.contains("bulunamadı"));
    }
  }

  @Test
  public void askingHowMuchToTakeIsAQuestionAboutTheDose() {
    for (String q : new String[] {"Bundan ne kadar içeyim?", "Çocuğa kaç damla verilir?", "Kaç tane yutmalıyım"})
      assertEquals(q, SmartTextAnalyzer.QuestionIntent.DOSAGE, SmartTextAnalyzer.detectIntent(q));
    assertEquals(SmartTextAnalyzer.QuestionIntent.PRICE, SmartTextAnalyzer.detectIntent("Fiyatı ne kadar?"));
  }

  /** A shared file may be one paragraph of 20.000 letters, a pattern on a box thousands of digits. */
  @Test(timeout = 60000)
  public void aTextThatIsNoLabelDoesNotHoldUpTheScreen() {
    StringBuilder text = new StringBuilder("PAROL 500 mg film tablet");
    while (text.length() < 20000) text.append(" bu metin uzun bir paragraf olarak yazıldı");
    SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(text + " günde 2 kez 1 tablet", TODAY);
    assertTrue(a.uncertain.toString(), a.uncertain.contains(SmartTextAnalyzer.Field.USAGE));
    for (String unit : new String[] {"7", "1 ", "1."}) {
      String run = "PAROL 500 mg\n" + new String(new char[20000 / unit.length()]).replace("\0", unit);
      SmartTextAnalyzer.analyze(run, TODAY); // a StackOverflowError closed the app
      SmartTextAnalyzer.readable(run);
    }
    // The text that is read stays whole when nothing in it is doubtful.
    String story = new String(new char[300]).replace("\0", "uzun bir cümle ");
    assertEquals(story, SmartTextAnalyzer.readable(story));
  }

  @Test
  public void aMarkThatMayBeALostDigitMakesTheStrengthDoubtful() {
    // "75 mg" was read as "/5 mg" and "5 mg" was said. The same table as on the server: red_team_labels_test.py.
    for (String mark : "/ \\ | ! ? ] [ ) ( - – ~ ' \" ’ ‘ “ « < > : ; _ l I i Z S B".split(" "))
      for (String label :
          new String[] {
            "LEVOZİN\n" + mark + "5 mg tablet", "LEVOZİN " + mark + "5 mg tablet",
            "LEVOZİN\n" + mark + "5 mg tablet\nAğızdan kullanılır",
            "LEVOZİN\nGünde 1 kez " + mark + "5 mg alınız"
          }) {
        SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(label, TODAY);
        assertTrue(
            label,
            a.uncertain.contains(SmartTextAnalyzer.Field.DOSAGE) || a.uncertain.contains(SmartTextAnalyzer.Field.USAGE));
        for (SmartTextAnalyzer.QuestionIntent q :
            new SmartTextAnalyzer.QuestionIntent[] {
              SmartTextAnalyzer.QuestionIntent.DOSAGE, SmartTextAnalyzer.QuestionIntent.SUMMARY,
              SmartTextAnalyzer.QuestionIntent.FULL
            }) assertFalse(label + ": " + ask(q, label), ask(q, label).contains("5 mg"));
      }
    String[][] said = {
      {"CALPOL\n120 mg/5 ml", "120 mg/5 ml"}, {"PAROL (500 mg)", "500 mg"}, {"PAROL (500 mg tablet)", "500 mg"},
      {"PAROL [500 mg]", "500 mg"}, {"PAROL (500 mg\nfilm tablet)", "500 mg"},
      {"AUGMENTİN 1000 mg (875 mg/125 mg)", "1000 mg, 875 mg/125 mg"}, {"Etken madde: 500 mg", "500 mg"},
      {"Etken madde:500 mg", "500 mg"}, {"Etken madde - 500 mg", "500 mg"}, {"PAROL\n- 500 mg tablet", "500 mg"},
      {"PAROL\n•500 mg tablet", "500 mg"}, {"PAROL-500 mg", "500 mg"}, {"B12-1000 mcg", "1000 mcg"},
      {"D3:1000 IU", "1000 IU"}, {"Parasetamol 500 mg+30 mg kafein", "500 mg, 30 mg"}, {"PAROL®500 mg", "500 mg"},
      {"X 500 mg\nGünde 2 kez 1 ölçek (5 ml)", "500 mg, Günde 2 kez 1 ölçek (5 ml)"},
      {"X 500 mg\nGünde 2 kez 1 ölçek/5 ml", "500 mg, Günde 2 kez 1 ölçek/5 ml"},
      {"AUGMENTİN 875/125 mg", null}, {"7/5 mg", null}, {"PAROL (500 mg", null},
      // Digits of a decorated font in a shared text: two chars each in Java, "5 mg" was said.
      {"X \uD835\uDFD35 mg", null}, {"X \uD835\uDFD3-5 mg", null},
    };
    for (String[] c : said) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(c[0], TODAY);
      assertEquals(c[0], c[1], a.dosage);
      assertEquals(c[0], c[1] == null, a.uncertain.contains(SmartTextAnalyzer.Field.DOSAGE));
    }
  }

  @Test
  public void aStrengthThatWasSeenAndNotReadIsTold() {
    for (String unit : new String[] {"mgfilm tablet", "mgtablet", "mgkapsül", "mgşurup", "MGFİLM TABLET"})
      assertEquals(
          unit, "75 " + unit.substring(0, 2) + ", Ağızdan kullanılır",
          SmartTextAnalyzer.analyze("FERROVİT\n75 " + unit + "\nAğızdan kullanılır", TODAY).dosage);
    String note = "Gücünü okuyamadım.";
    for (String line :
        new String[] {
          "200 ıng efervesan tablet", "200 ma film tablet", "200 mag film tablet", "200 mgfilin tablet"
        }) {
      String label = "MAGNEZİT\n" + line + "\nAğızdan kullanılır";
      for (UserProfile profile : UserProfile.values()) {
        String answer = SmartTextAnalyzer.answerQuestion(label, SmartTextAnalyzer.QuestionIntent.DOSAGE, profile, TODAY);
        assertTrue(line + ": " + answer, answer.startsWith(note) && answer.contains("Ağızdan kullanılır"));
        assertFalse(line + ": " + answer, answer.contains("200"));
        String summary = SmartTextAnalyzer.answerQuestion(label, SmartTextAnalyzer.QuestionIntent.SUMMARY, profile, TODAY);
        assertTrue(line + ": " + summary, summary.contains(note + " Dozaj Ağızdan kullanılır"));
      }
      // The same after two readings.
      CriticalValueLock.Decision d = CriticalValueLock.ofTwoReadings(label, label, TODAY);
      String said =
          SmartTextAnalyzer.answer(
              d.text, d.analysis, SmartTextAnalyzer.QuestionIntent.DOSAGE, UserProfile.STANDARD, true);
      assertTrue(line + ": " + said, said.startsWith(note));
    }
    for (String label :
        new String[] {
          "MAGNEZİT\n200 mg tablet\nAğızdan kullanılır", "MAGNEZİT\n28 tablet\nAğızdan kullanılır",
          "MAGNEZİT\n28 günlük\nAğızdan kullanılır", "MAGNEZİT\nGünde en fazla 400 mg alınız",
          "MAGNEZİT\nSodyum 23 mg içerir\nAğızdan kullanılır", "MAGNEZİT\n200 ıng tablet", "Lot 25 my\nMAGNEZİT"
        }) assertFalse(label, ask(SmartTextAnalyzer.QuestionIntent.DOSAGE, label).contains(note));
  }
}
