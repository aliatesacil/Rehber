package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Random;
import org.junit.Test;

/** "REHBER ile oku" text pipeline: cleaning, links, which URIs open, the excerpt for a question. */
public class SharedTextTest {
  static final String INVOICE =
      "ABC Elektrik Dağıtım A.Ş.\n"
          + "Sayın Ayşe Yılmaz\n"
          + "Fatura No: 2026-118812\n"
          + "Dönem: Kasım 2026\n"
          + "Tüketim: 212 kWh\n"
          + "Toplam tutar: 1.284,60 TL\n"
          + "Son ödeme tarihi: 25.12.2026\n"
          + "Müşteri hizmetleri: 0850 123 45 67\n"
          + "Faturanızı internetten ödeyebilirsiniz: https://www.abc-elektrik.example/odeme?no=118812\n"
          + "Geç ödemede gecikme bedeli uygulanır. Sorularınız için bize yazın.";

  @Test
  public void cleanKeepsLinesAndDropsControlAndInvisibleCharacters() {
    SharedText.Cleaned c = SharedText.clean("  Merhaba\u200B dünya\r\n\r\n\r\n\tikinci\u0007 satır \u202Eters\uFEFF  ");
    assertEquals("Merhaba dünya\n\nikinci satır ters", c.text);
    assertFalse(c.truncated);
    assertEquals("", SharedText.clean(null).text);
    assertEquals("a\nb", SharedText.clean("a\u2028b").text);
  }

  @Test
  public void cleanCapsLongTextAtAWord() {
    StringBuilder b = new StringBuilder();
    while (b.length() < SharedText.MAX_CHARS + 500) b.append("kelime ");
    SharedText.Cleaned c = SharedText.clean(b);
    assertTrue(c.truncated);
    assertTrue(c.text.length() <= SharedText.MAX_CHARS);
    assertTrue(c.text.endsWith("kelime"));
  }

  @Test
  public void linksAreSpokenByTheirHost() {
    assertEquals(
        "Ödeme için bağlantı: abc-elektrik.example adresine gir.",
        SharedText.forSpeech("Ödeme için https://www.abc-elektrik.example/odeme?no=1 adresine gir."));
    assertEquals("bağlantı: ornek.org", SharedText.forSpeech("www.ornek.org/a/b"));
    assertEquals("bağlantı: kotu.example", SharedText.forSpeech("http://kullanici:parola@kotu.example/x"));
    assertEquals("Yazı bağlantısız.", SharedText.forSpeech("Yazı bağlantısız."));
  }

  private static boolean allowed(String uri) {
    java.net.URI u = java.net.URI.create(uri);
    return SharedText.allowedUri(u.getScheme(), u.getAuthority(), u.getHost(), "org.rehber.bileklik.files");
  }

  @Test
  public void onlyOtherAppsContentUrisOpen() {
    assertTrue(allowed("content://com.android.providers.media.documents/document/image%3A12"));
    assertTrue(allowed("content://com.whatsapp.provider.media/item/1"));
    assertFalse("our own private files", allowed("content://org.rehber.bileklik.files/ocr/capture.jpg"));
    assertFalse("case does not hide it", allowed("content://ORG.Rehber.Bileklik.FILES/ocr/capture.jpg"));
    // The resolver drops a user id before "@" and would serve our own provider.
    assertFalse(allowed("content://0@org.rehber.bileklik.files/ocr/capture.jpg"));
    assertFalse(allowed("content://10@com.android.providers.media.documents/document/1"));
    assertFalse(allowed("content://org.rehber.bileklik.files:80/ocr/capture.jpg"));
    assertFalse(allowed("file:///data/data/org.rehber.bileklik/shared_prefs/rehber_server_vault.xml"));
    assertFalse(allowed("http://ornek.org/a.pdf"));
    assertFalse(SharedText.allowedUri("content", "0%40org.rehber.bileklik.files".replace("%40", "@"), "x", null));
    assertFalse(SharedText.allowedUri(null, "a", "a", null));
    assertFalse(SharedText.allowedUri("content", null, null, null));
  }

  @Test
  public void kinds() {
    assertEquals("text", SharedText.kindOf("text/plain"));
    assertEquals("text", SharedText.kindOf("text/plain; charset=utf-8"));
    assertEquals("image", SharedText.kindOf("image/jpeg"));
    assertEquals("pdf", SharedText.kindOf("APPLICATION/PDF"));
    assertNull(SharedText.kindOf("application/zip"));
    assertNull(SharedText.kindOf(null));
    assertEquals("Sayfa 2 / 5", SharedText.pageMarker(2, 5));
    assertEquals("3 sayfalık PDF", SharedText.pdfLabel(3));
    assertTrue(SharedText.pdfLabel(25).contains("ilk 10"));
  }

  @Test
  public void contextPicksTheLinesTheQuestionIsAbout() {
    String due = SharedText.contextFor("Bu faturada son ödeme tarihi ne?", INVOICE);
    assertTrue(due, due.contains("Son ödeme tarihi: 25.12.2026"));
    String total = SharedText.contextFor("Toplam tutar ne kadar?", INVOICE);
    assertTrue(total, total.contains("1.284,60 TL"));
    String phone = SharedText.contextFor("Müşteri hizmetlerinin telefon numarası ne?", INVOICE);
    assertTrue(phone, phone.contains("0850 123 45 67"));
    String summary = SharedText.contextFor("Kısaca özetle.", INVOICE);
    assertTrue("a summary starts at the top", summary.startsWith("ABC Elektrik"));
    // The whole invoice fits the 2000-character budget: nothing relevant is left out.
    assertTrue(summary.contains("Geç ödemede"));
    assertEquals("", SharedText.contextFor("Ne yazıyor?", "   "));
  }

  @Test
  public void contextNeverExceedsTheHeaderLimitAndIsOneLine() {
    Random r = new Random(11);
    String alphabet = "abcçdefgğhıijklmnoöprsştuüvyz 0123456789.,:\n₺😀«»";
    for (int run = 0; run < 300; run++) {
      StringBuilder doc = new StringBuilder();
      int len = r.nextInt(9000);
      for (int i = 0; i < len; i++) doc.append(alphabet.charAt(r.nextInt(alphabet.length())));
      StringBuilder q = new StringBuilder();
      int ql = 1 + r.nextInt(120);
      for (int i = 0; i < ql; i++) q.append(alphabet.charAt(r.nextInt(alphabet.length() - 4)));
      String ctx = SharedText.contextFor(q.toString(), SharedText.clean(doc).text);
      assertTrue(SharedText.cp(ctx) + "", SharedText.cp(ctx) <= AgentApi.MAX_CONTEXT_CHARS);
      assertFalse(ctx.contains("\n"));
      assertEquals(ctx, AgentApi.cleanContext(ctx)); // goes out unchanged
    }
  }

  @Test
  public void theExcerptIsNeverPackedIntoTheQuestion() {
    for (java.lang.reflect.Method m : SharedText.class.getDeclaredMethods())
      assertNotEquals("the old pack(question, document) must not come back", "pack", m.getName());
  }

  @Test
  public void aLongSingleLineIsCutAroundTheMatch() {
    StringBuilder doc = new StringBuilder();
    for (int i = 0; i < 300; i++) doc.append("dolgu kelimeler burada ");
    doc.append("vade tarihi 03.01.2027 olarak belirlendi ");
    for (int i = 0; i < 300; i++) doc.append("başka dolgu ");
    String ex = SharedText.contextFor("Vade tarihi ne zaman?", doc.toString());
    assertTrue(ex, ex.contains("03.01.2027"));
    assertTrue(ex.startsWith("…"));
    assertTrue(SharedText.cp(ex) <= AgentApi.MAX_CONTEXT_CHARS);
  }
}
