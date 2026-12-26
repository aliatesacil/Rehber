package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeSet;
import org.junit.Test;

/**
 * The phone and the server read a label the same way: both tables are also checked against
 * services/ocr by tests/service/android_text_parity_test.py.
 */
public class TextParityTest {
  private static final LocalDate TODAY = LocalDate.of(2026, 12, 5);
  /** The server's allergen groups for the phone's more exact words. */
  private static final Map<String, String> GROUP =
      Map.of(
          "buğday", "gluten", "arpa", "gluten", "çavdar", "gluten", "yulaf", "gluten", "laktoz", "süt",
          "badem", "fındık", "ceviz", "fındık", "kaju", "fındık", "kabuklu deniz ürünü", "balık");

  static List<String[]> rows(String name) throws Exception {
    InputStream in = TextParityTest.class.getClassLoader().getResourceAsStream(name);
    assertNotNull(name + " missing from test resources", in);
    List<String[]> out = new ArrayList<>();
    try (BufferedReader r = new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8))) {
      for (String line; (line = r.readLine()) != null; ) {
        if (line.startsWith("#") || line.trim().isEmpty()) continue;
        String[] cells = line.split("\t", -1);
        for (int i = 0; i < cells.length; i++)
          cells[i] = cells[i].replace("\\n", "\n").replace("\\t", "\t").replace("\\\\", "\\");
        out.add(cells);
      }
    }
    return out;
  }

  @Test
  public void ocrNumberRepairGivesTheServersText() throws Exception {
    List<String[]> rows = rows("ocr_number_repair_golden.tsv");
    assertTrue(rows.size() > 200);
    for (String[] row : rows) {
      assertEquals(row[0], row[1], OcrNumberRepair.normalize(row[0]));
      // Repairing twice changes nothing: the kept text is analysed again for later questions.
      assertEquals(row[0], row[1], OcrNumberRepair.normalize(row[1]));
    }
  }

  @Test
  public void repairNeverInventsOrDropsADigitExceptTheMisreadSlash() throws Exception {
    for (String[] row : rows("ocr_number_repair_golden.tsv")) {
      String before = row[0].replaceAll("\\D", ""), after = row[1].replaceAll("\\D", "");
      if (row[0].matches("(?s).*(?:SKT|EXP)[: ]+\\d{7}(?!\\d).*") || row[0].contains("0cak")
          || row[0].contains("0CAK") || row[0].contains("T1/kg")) continue; // "0412029", "0CAK", "T1/kg"
      assertEquals(row[0], before, after);
    }
  }

  @Test
  public void labelsMeanTheSameOnThePhoneAndOnTheServer() throws Exception {
    List<String[]> rows = rows("smart_text_golden.tsv");
    assertTrue(rows.size() > 70);
    for (String[] row : rows) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(row[1], TODAY);
      assertEquals(row[1], row[2], a.expiryDate == null ? "-" : a.expiryDate.toString());
      assertEquals(row[1], a.expiryDate == null, a.expiry == null);
      assertEquals(row[1], row[3], a.price == null ? "-" : a.price.replace(" TL", ""));
      assertEquals(row[1], row[4], a.dosage == null ? "-" : a.dosage);
      TreeSet<String> groups = new TreeSet<>();
      if (a.allergens != null)
        for (String one : a.allergens.split(", ")) groups.add(GROUP.getOrDefault(one, one));
      TreeSet<String> want = new TreeSet<>();
      if (!row[5].equals("-")) want.addAll(List.of(row[5].split(",")));
      assertEquals(row[1], want, groups);
      assertEquals(row[1], row[6], a.phone == null ? "-" : a.phone.replaceAll("\\D", ""));
    }
  }

  /** Labels written by somebody who had not seen the rules, with what the server says about them. */
  @Test
  public void independentLabelsMeanTheSameOnThePhoneAndOnTheServer() throws Exception {
    List<String[]> rows = rows("label_golden.tsv");
    assertTrue(rows.size() > 340);
    List<String> different = new ArrayList<>();
    for (String[] row : rows) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(row[0], TODAY);
      TreeSet<String> unsure = new TreeSet<>();
      for (SmartTextAnalyzer.Field f : a.uncertain) unsure.add(f.name().toLowerCase(Locale.ROOT));
      String phone =
          String.join(
              "\t",
              a.expiryDate == null ? "-" : a.expiryDate.toString(),
              a.price == null ? "-" : a.price,
              a.dosage == null ? "-" : a.dosage,
              unsure.isEmpty() ? "-" : String.join(",", unsure));
      String server = String.join("\t", row[1], row[2], row[3], row[4]);
      if (!phone.equals(server)) different.add(row[0] + "\n  server " + server + "\n  phone  " + phone);
    }
    assertEquals(String.join("\n", different), 0, different.size());
  }
}
