package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

/** The user's own names for things, found again by the code printed on them. */
public class LabelBookTest {
  @Rule public final TemporaryFolder dir = new TemporaryFolder();

  private static final String MILK = Gs1Code.EAN13_PREFIX + "8690504012344";

  @Test
  public void aNamedCodeIsKnownAgainAfterARestart() throws Exception {
    LabelBook b = new LabelBook(dir.getRoot());
    String key = LabelBook.keyOf(MILK);
    assertNull(b.nameOf(key));
    assertTrue(b.put(key, "  yarım yağlı   süt "));
    assertEquals("yarım yağlı süt", b.nameOf(key));
    assertEquals("yarım yağlı süt", new LabelBook(dir.getRoot()).nameOf(key));
    assertTrue(b.put(key, "Tam yağlı süt"));
    assertEquals("a second name replaces the first", 1, b.all().size());
    assertTrue(b.remove(key));
    assertNull(new LabelBook(dir.getRoot()).nameOf(key));
  }

  @Test
  public void anotherBoxOfTheSameProductKeepsTheName() {
    char gs = Gs1Code.GS;
    String one = "]d20108699536090115211234567890" + gs + "17271231" + "10ABC";
    String two = "]d20108699536090115219999999999" + gs + "17280131" + "10XYZ";
    assertNotNull(LabelBook.keyOf(one));
    assertEquals(LabelBook.keyOf(one), LabelBook.keyOf(two));
    assertNotEquals(LabelBook.keyOf(one), LabelBook.keyOf(MILK));
  }

  @Test
  public void secretsInACodeAreNeverStored() throws Exception {
    LabelBook b = new LabelBook(dir.getRoot());
    b.put(LabelBook.keyOf("WIFI:T:WPA;S:Ev;P:cokgizli99;;"), "Evin interneti");
    for (File f : dir.getRoot().listFiles()) {
      String s = new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
      assertFalse(s, s.contains("cokgizli99") || s.contains("WIFI"));
    }
  }

  @Test
  public void emptyNamesAndADamagedFileAreHandled() throws Exception {
    LabelBook b = new LabelBook(dir.getRoot());
    String key = LabelBook.keyOf(MILK);
    assertFalse(b.put(key, "   "));
    assertFalse(b.put(null, "süt"));
    assertNull(LabelBook.keyOf(" "));
    assertTrue(b.put(key, "x".repeat(500)));
    assertTrue(b.nameOf(key).length() <= LabelBook.MAX_NAME);
    Files.write(new File(dir.getRoot(), LabelBook.FILE).toPath(), "{bozuk".getBytes(StandardCharsets.UTF_8));
    LabelBook again = new LabelBook(dir.getRoot());
    assertEquals(0, again.all().size());
    assertTrue("the damaged file is set aside, not lost", new File(dir.getRoot(), LabelBook.FILE + ".bozuk").exists());
    assertTrue(again.put(key, "süt"));
  }

  @Test
  public void theNameIsSpokenAsTheUsersOwn() {
    assertEquals("Senin verdiğin ad: süt. Ürün kodu 869.", LabelBook.speech("süt", "Ürün kodu 869."));
    assertEquals("Ürün kodu 869. " + LabelBook.OFFER, LabelBook.speech(null, "Ürün kodu 869."));
  }

  @Test
  public void aSpokenSentenceGivesTheName() {
    assertEquals("biber salçası", LabelBook.nameIn("Bunun adı biber salçası"));
    assertEquals("salça", LabelBook.nameIn("buna salça de"));
    assertEquals("siyah gömlek", LabelBook.nameIn("bunu siyah gömlek diye kaydet"));
    assertEquals("annemin ilacı", LabelBook.nameIn("buna annemin ilacı adını ver"));
    assertNull(LabelBook.nameIn("bunun adı ne"));
    assertNull(LabelBook.nameIn("buna bak"));
    assertNull(LabelBook.nameIn("bunun adı"));
  }

  @Test
  public void aStickerMadeForNamingSaysSo() {
    String raw = LabelBook.STICKER + "K7QX2M4A", printed = QrContent.describe(raw).speech;
    assertEquals("Boş etiket. " + LabelBook.OFFER, LabelBook.speech(null, printed));
    assertEquals("Senin verdiğin ad: tuz.", LabelBook.speech("tuz", printed));
    assertNotEquals(LabelBook.keyOf(raw), LabelBook.keyOf(LabelBook.STICKER + "K7QX2M4B"));
  }
}
