package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Pattern;
import org.junit.Test;

/**
 * Same inputs, same outputs as tests/service/tr_speech_test.py, plus a golden file written by the
 * Python module itself (src/test/resources/tr_speech_golden.tsv) so the two cannot drift silently.
 */
public class TrSpeechNormalizerTest {
  private static void check(Map<String, String> cases) {
    for (Map.Entry<String, String> e : cases.entrySet())
      assertEquals(e.getKey(), e.getValue(), TrSpeechNormalizer.normalize(e.getKey()));
  }

  private static Map<String, String> cases(String... pairs) {
    Map<String, String> m = new LinkedHashMap<>();
    for (int i = 0; i < pairs.length; i += 2) m.put(pairs[i], pairs[i + 1]);
    return m;
  }

  // ---- NumberWords (Python: NumberWords.test_numbers / test_digits_and_letters) ----

  @Test
  public void numbers() {
    Object[][] c = {
      {0L, "sıfır"}, {1L, "bir"}, {10L, "on"}, {11L, "on bir"}, {19L, "on dokuz"},
      {20L, "yirmi"}, {99L, "doksan dokuz"}, {100L, "yüz"}, {101L, "yüz bir"},
      {200L, "iki yüz"}, {999L, "dokuz yüz doksan dokuz"}, {1000L, "bin"}, {1001L, "bin bir"},
      {1250L, "bin iki yüz elli"}, {2000L, "iki bin"}, {2026L, "iki bin yirmi altı"},
      {10000L, "on bin"}, {100000L, "yüz bin"}, {1000000L, "bir milyon"},
      {2500000L, "iki milyon beş yüz bin"}, {1000000000L, "bir milyar"}, {-3L, "eksi üç"},
    };
    for (Object[] row : c)
      assertEquals(String.valueOf(row[0]), row[1], TrSpeechNormalizer.numberWords((Long) row[0]));
  }

  @Test
  public void digitsAndLetters() {
    assertEquals("sıfır beş üç iki", TrSpeechNormalizer.digitsWords("0532"));
    assertEquals("pe te te", TrSpeechNormalizer.spellLetters("PTT"));
    assertEquals("kü re", TrSpeechNormalizer.spellLetters("qr"));
  }

  // ---- Normalize (Python: Normalize.*) ----

  @Test
  public void medicineLabel() {
    check(
        cases(
            "SKT: 12.2027. Doz: 500 mg, günde 2x1.",
            "son kullanma tarihi: Aralık iki bin yirmi yedi. Doz: beş yüz miligram, günde iki kere bir.",
            "S.K.T. 03/2028", "son kullanma tarihi Mart iki bin yirmi sekiz",
            "EXP 03/27", "son kullanma Mart iki bin yirmi yedi",
            "Son kullanma tarihi: 09/26", "Son kullanma tarihi: Eylül iki bin yirmi altı",
            "PARASETAMOL 500 MG", "parasetamol beş yüz miligram",
            "2,5 ml şurup", "iki virgül beş mililitre şurup",
            "5 mg/ml", "beş miligram bölü mililitre",
            "1/2 tablet", "yarım tablet",
            "3/4 tablet", "dörtte üç tablet",
            "3-5 gün", "üç ile beş gün",
            "Ateş 37,5°C", "Ateş otuz yedi virgül beş derece"));
  }

  /** The most dangerous line of a box: a dose that can be read two ways says how it is printed. */
  @Test
  public void anAmbiguousDoseAlsoSaysHowItIsWritten() {
    String written = ", yazılışı bir nokta iki yüz elli";
    check(
        cases(
            "1.250 mg", "bin iki yüz elli miligram" + written,
            "1.250 MİLİGRAM", "bin iki yüz elli miligram" + written,
            "1.250 mg'lık", "bin iki yüz elli miligramlık" + written,
            "1.250-2 mg", "bin iki yüz elli" + written + ", ile iki miligram",
            "1.250/125 mg", "bin iki yüz elli" + written + ", bölü yüz yirmi beş miligram",
            "0.5 mg", "sıfır virgül beş miligram",
            "0.125 mg", "sıfır virgül yüz yirmi beş miligram",
            ".5 mg", "nokta beş miligram",
            "5/2000 mg", "beş bölü iki bin miligram",
            "1.500 mg", "bin beş yüz miligram"));
  }

  @Test
  public void datesAndTimes() {
    check(
        cases(
            "15.03.2027 tarihinde", "on beş Mart iki bin yirmi yedi tarihinde",
            "2027-03-15", "on beş Mart iki bin yirmi yedi",
            "Bugün 10 Aralık 2026, Perşembe.", "Bugün on Aralık iki bin yirmi altı, Perşembe.",
            "Saat 23:50.", "Saat yirmi üç elli.",
            "Saat 09:05", "Saat dokuz sıfır beş",
            "Saat 10:00", "Saat on",
            "saat 14.30 gibi", "saat on dört otuz gibi"));
  }

  @Test
  public void moneyAndPercent() {
    check(
        cases(
            "Fiyat 12,50 TL", "Fiyat on iki lira elli kuruş",
            "₺1.250,00", "bin iki yüz elli lira",
            "Toplam: 1.250,90 TL", "Toplam: bin iki yüz elli lira doksan kuruş",
            "Bu 50 TL banknot.", "Bu elli lira banknot.",
            "12,5 TL", "on iki lira elli kuruş",
            "%20 indirim", "yüzde yirmi indirim",
            "%2,5 faiz", "yüzde iki virgül beş faiz",
            "KDV dahil", "ka de ve dahil"));
  }

  @Test
  public void numbersInText() {
    check(
        cases(
            "1.000.000 kişi", "bir milyon kişi",
            "2027'de", "iki bin yirmi yedide",
            "4'e kadar", "dörde kadar",
            "24'te", "yirmi dörtte",
            "3. kat", "üçüncü kat",
            "100 yaşında", "yüz yaşında",
            "Hava -5 derece", "Hava eksi beş derece",
            "Barkod 8690504012345",
            "Barkod sekiz altı dokuz sıfır beş sıfır dört sıfır bir iki üç dört beş",
            "No: 007", "numara sıfır sıfır yedi",
            "Telefon: 0532 123 45 67",
            "Telefon: sıfır beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi",
            "+90 532 123 45 67",
            "artı doksan, beş yüz otuz iki, yüz yirmi üç, kırk beş, altmış yedi"));
  }

  @Test
  public void abbreviationsLinksAndCapitals() {
    check(
        cases(
            "PTT'ye git", "pe te teye git",
            "USB kablo", "u se be kablo",
            "QR kod", "kü ar kod",
            "Dr. Ayşe, Cad. No: 5", "doktor Ayşe, caddesi numara beş",
            "ornek.com.tr", "ornek nokta kom nokta te re",
            "https://www.saglik.gov.tr/ilac", "saglik nokta gov nokta te re",
            "ELLİ TÜRK LİRASI", "elli türk lirası",
            "Ekmek & su", "Ekmek ve su",
            "Kapak (500 mg)", "Kapak, beş yüz miligram,"));
  }

  @Test
  public void plainProseIsUntouched() {
    for (String text :
        new String[] {
          "Kim var? Ali.",
          "Görüntü bulanık. Biraz daha uzaklaştırın.",
          "Hâlâ çalışıyorum, az kaldı.",
          "Işık açık mı?",
          "Koyu gri."
        }) assertEquals(text, TrSpeechNormalizer.normalize(text));
  }

  @Test
  public void noDigitSurvivesCommonAnswers() {
    for (String text :
        new String[] {
          "SKT 12.2027, 500 mg, 2x1, %10, 12,50 TL, 23:50, 15.03.2027, 0532 123 45 67, 3-5, 1/2, 4'e",
          "Saat 23:50. Bugün 11 Aralık 2026.",
          "Tutar 1.250,90 TL. KDV %20."
        }) {
      String spoken = TrSpeechNormalizer.normalize(text);
      for (char ch : spoken.toCharArray()) assertFalse(spoken, Character.isDigit(ch));
    }
  }

  @Test
  public void empty() {
    assertEquals("", TrSpeechNormalizer.normalize(""));
    assertEquals("", TrSpeechNormalizer.normalize(null));
  }

  // ---- Java-only checks ----

  /**
   * Every line of the golden file must match the Python module's output exactly, and what was said
   * once is not changed by a second pass.
   */
  @Test
  public void goldenFileFromPythonModule() throws Exception {
    InputStream in = getClass().getClassLoader().getResourceAsStream("tr_speech_golden.tsv");
    assertNotNull("tr_speech_golden.tsv missing from test resources", in);
    int checked = 0;
    try (BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
      String line;
      while ((line = r.readLine()) != null) {
        if (line.startsWith("#")) continue;
        int tab = line.indexOf('\t');
        assertTrue(line, tab >= 0);
        String written = unescape(line.substring(0, tab));
        String spoken = unescape(line.substring(tab + 1));
        assertEquals("input: " + written, spoken, TrSpeechNormalizer.normalize(written));
        assertEquals("twice: " + written, spoken, TrSpeechNormalizer.normalize(spoken));
        checked++;
      }
    }
    assertTrue("golden file too small: " + checked, checked >= 400);
  }

  private static String unescape(String s) {
    StringBuilder out = new StringBuilder(s.length());
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if (c == '\\' && i + 1 < s.length()) {
        char n = s.charAt(++i);
        out.append(n == 'n' ? '\n' : n == 't' ? '\t' : n);
      } else out.append(c);
    }
    return out.toString();
  }

  @Test
  public void pythonWordClassesAreUnicodeAware() {
    // \b and \w must treat Turkish letters as word characters, as Python does.
    Pattern p = Pattern.compile(TrSpeechNormalizer.py("\\b\\w+\\b"));
    java.util.regex.Matcher m = p.matcher("çğış öü");
    assertTrue(m.find());
    assertEquals("çğış", m.group());
    // \b between a Turkish letter and a digit is no boundary ("Ş5" is one word).
    assertFalse(Pattern.compile(TrSpeechNormalizer.py("\\b5")).matcher("Ş5").find());
    // \s covers the no-break space like Python.
    assertTrue(Pattern.compile(TrSpeechNormalizer.py("a\\sb")).matcher("a\u00A0b").find());
    // $ stands before one last line feed, never before another line end; "a letter" is no digit.
    Pattern end = Pattern.compile(TrSpeechNormalizer.py("a$"));
    assertTrue(end.matcher("a\n").find());
    assertFalse(end.matcher("a\u2028").find());
    assertFalse(Pattern.compile(TrSpeechNormalizer.py("[^\\W\\d_]")).matcher("5_").find());
  }

  @Test
  public void anyCaseSpellsOutTheTurkishLetters() {
    // Android's engine does not match i with ı or İ by itself; Python and the JVM do.
    Pattern p = Pattern.compile(TrSpeechNormalizer.anyCase("tarih\\.io"));
    for (String text : new String[] {"tarih.io", "TARIH.IO", "TARİH.İO", "tarıh.ıo"})
      assertTrue(text, p.matcher(text).matches());
    assertEquals("on beş Mart iki bin yirmi sekiz", TrSpeechNormalizer.normalize("15.03.28"));
    assertEquals("son kullanma tarihi Mart iki bin yirmi sekiz", TrSpeechNormalizer.normalize("skt 03/28"));
    assertEquals("tarihi: Mart iki bin yirmi sekiz", TrSpeechNormalizer.normalize("TARIHI: 03/28"));
  }

  @Test
  public void idempotentOnItsOwnOutput() {
    for (String text :
        new String[] {
          "SKT: 12.2027. Doz: 500 mg, günde 2x1.",
          "Toplam: 1.250,90 TL",
          "Telefon: 0532 123 45 67",
          "Saat 23:50."
        }) {
      String once = TrSpeechNormalizer.normalize(text);
      assertEquals(once, TrSpeechNormalizer.normalize(once));
    }
  }

  @Test
  public void forTtsKeepsLineBreaksForTheChunker() {
    String spoken = TrSpeechNormalizer.forTts("PAROL 500 mg\nGünde 2x1\n\nSKT: 08.2027");
    assertEquals(
        "parol beş yüz miligram\nGünde iki kere bir\n\nson kullanma tarihi: Ağustos iki bin yirmi yedi",
        spoken);
    // The chunker still turns each line into its own sentence.
    assertEquals(
        "parol beş yüz miligram. Günde iki kere bir. son kullanma tarihi: Ağustos iki bin yirmi yedi.",
        SpeechChunker.normalizeForSpeech(spoken));
    assertEquals("", TrSpeechNormalizer.forTts(null));
  }

  @Test
  public void hugeNumbersDoNotOverflow() {
    String spoken = TrSpeechNormalizer.normalize("Toplam 1.000.000.000.000.000.000.000 TL");
    for (char ch : spoken.toCharArray()) assertFalse(spoken, Character.isDigit(ch));
    assertEquals("Toplam bir milyar trilyon lira", spoken);
  }
}
