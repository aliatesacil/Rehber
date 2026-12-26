package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class QrContentTest {
  @Test
  public void linksAreReadAsDomainAndNeverOpened() {
    QrContent.Description d = QrContent.describe("https://www.example.com.tr/menu?masa=4");
    assertEquals(QrContent.Kind.URL, d.kind);
    assertTrue(d.speech.contains("Alan adı: example.com.tr."));
    assertFalse(d.speech.contains("menu"));
    assertTrue(d.speech.contains("otomatik açılmadı"));
    assertFalse(d.speech.contains("Güvenli olmayan"));

    assertTrue(QrContent.describe("http://site.org").speech.contains("Güvenli olmayan"));
    assertTrue(QrContent.describe("http://192.168.1.1:8080/x").speech.contains("IP adresi"));
    String spoof = QrContent.describe("https://bank.com@evil.example/login").speech;
    assertTrue(spoof.contains("Alan adı: evil.example."));
    assertTrue(spoof.contains("yanıltıcı"));
    assertTrue(QrContent.describe("www.tcmb.gov.tr").speech.contains("tcmb.gov.tr"));
  }

  @Test
  public void wifiSaysNetworkNameButNeverThePassword() {
    QrContent.Description d = QrContent.describe("WIFI:S:Ev Ağı;T:WPA;P:gizli123;;");
    assertEquals(QrContent.Kind.WIFI, d.kind);
    assertTrue(d.speech.contains("Ağ adı: Ev Ağı."));
    assertTrue(d.speech.contains("Şifreli"));
    assertFalse(d.speech.contains("gizli123"));
    assertTrue(QrContent.describe("WIFI:T:nopass;S:Kafe;;").speech.contains("Şifresiz"));
    assertEquals("a;b", QrContent.field("WIFI:S:a\\;b;T:WPA;;", "S"));
    assertNull(QrContent.field("WIFI:;;", "S"));
  }

  @Test
  public void redactDropsTheWifiPasswordField() {
    assertEquals("WIFI:T:WPA;S:Home;;", QrContent.redact("WIFI:T:WPA;S:Home;P:secret123;;"));
    // Any field order, lowercase scheme and key.
    assertEquals("wifi:s:Ev;t:WPA;;", QrContent.redact("wifi:p:gizli123;s:Ev;t:WPA;;"));
    // Escaped ';' ':' and '\' inside the password never leak a tail of it.
    String escaped = QrContent.redact("WIFI:S:Kafe;T:WPA;P:ab\\;cd\\:ef\\\\;H:false;;");
    assertEquals("WIFI:S:Kafe;T:WPA;H:false;;", escaped);
    // Escaped separators inside other fields are kept untouched.
    assertEquals(
        "WIFI:S:a\\;b;T:WPA;;", QrContent.redact("WIFI:S:a\\;b;T:WPA;P:x\\;y;;"));
    // Enterprise: PH2 is the phase-2 method, not the password.
    assertEquals(
        "WIFI:T:WPA2-EAP;S:Kurum;E:PEAP;PH2:MSCHAPV2;I:ali;;",
        QrContent.redact("WIFI:T:WPA2-EAP;S:Kurum;E:PEAP;PH2:MSCHAPV2;I:ali;P:pw;;"));
    // Missing terminator.
    assertEquals("WIFI:S:Ev;", QrContent.redact("WIFI:S:Ev;P:abc"));
    // The redacted payload still describes the same network, without the password.
    String raw = "WIFI:S:Ev Ağı;T:WPA;P:gizli123;;";
    assertEquals(QrContent.describe(raw).speech, QrContent.describe(QrContent.redact(raw)).speech);
    assertFalse(QrContent.describe(raw).speech.contains("ekranda görünür"));
  }

  @Test
  public void redactRemovesOtherSecretsAndKeepsOrdinaryCodes() {
    assertEquals("", QrContent.redact(null));
    assertEquals("Masa 12", QrContent.redact("  Masa 12 "));
    assertEquals(
        "https://www.example.com.tr/menu?masa=4",
        QrContent.redact("https://www.example.com.tr/menu?masa=4"));
    // Credentials in the link: user-info password and token-like query parameters.
    assertEquals(
        "https://ali@site.com/x?masa=4#top",
        QrContent.redact("https://ali:parola@site.com/x?token=abc&masa=4&Password=p#top"));
    assertEquals("http://site.com/giris", QrContent.redact("http://site.com/giris?sifre=1234"));
    // Two-factor (TOTP) seeds and authenticator export codes.
    String otp = "otpauth://totp/Banka:ali?secret=JBSWY3DPEHPK3PXP&issuer=Banka";
    assertEquals("otpauth://totp/Banka:ali?issuer=Banka", QrContent.redact(otp));
    QrContent.Description d = QrContent.describe(otp);
    assertEquals(QrContent.Kind.OTP, d.kind);
    assertTrue(d.speech.contains("Banka"));
    assertFalse(d.speech.contains("JBSWY3DPEHPK3PXP"));
    assertEquals(
        "otpauth-migration://offline",
        QrContent.redact("otpauth-migration://offline?data=CjEKCkhlbGxvId6tvu8"));
    assertFalse(
        QrContent.describe("OTPAUTH-MIGRATION://offline?data=CjEKCkhlbGxvId6tvu8")
            .speech
            .contains("CjEK"));
    String pay = "000201" + "010212" + "5303949" + "540525.50" + "5802TR" + "5909KAFE ORNK" + "6304ABCD";
    assertEquals(pay, QrContent.redact(pay));
  }

  @Test
  public void phoneSmsMailGeoContactAndText() {
    assertTrue(QrContent.describe("tel:+905321234567").speech.contains("0, 532, 123, 45, 67"));
    assertTrue(QrContent.describe("SMSTO:05321234567:merhaba").speech.contains("gönderilmedi"));
    assertTrue(QrContent.describe("mailto:info@ornek.com?subject=x").speech.contains("info@ornek.com."));
    assertEquals(QrContent.Kind.GEO, QrContent.describe("geo:41.0,29.0").kind);
    assertTrue(
        QrContent.describe("BEGIN:VCARD\nVERSION:3.0\nFN:Ayşe Yılmaz\nEND:VCARD")
            .speech
            .contains("Ayşe Yılmaz"));
    assertTrue(QrContent.describe("MECARD:N:Yılmaz,Ali;TEL:0532;;").speech.contains("Yılmaz Ali"));
    QrContent.Description text = QrContent.describe("Masa 12");
    assertEquals(QrContent.Kind.TEXT, text.kind);
    assertEquals("Karekod metni: Masa 12", text.speech);
    StringBuilder longText = new StringBuilder();
    for (int i = 0; i < 400; i++) longText.append('a');
    assertTrue(QrContent.describe(longText.toString()).speech.endsWith("…"));
    assertEquals(QrContent.Kind.EMPTY, QrContent.describe("  ").kind);
  }

  @Test
  public void turkishPaymentQrReadsMerchantAndAmountOnly() {
    // CRC computed by services/ocr/gs1.py (CRC-16/CCITT-FALSE over everything up to "6304").
    String emv = "000201" + "010212" + "5303949" + "540525.50" + "5802TR" + "5909KAFE ORNK" + "63045C3B";
    QrContent.Description d = QrContent.describe(emv);
    assertEquals(QrContent.Kind.PAYMENT, d.kind);
    assertTrue(d.speech, d.speech.contains("Alıcı: KAFE ORNK."));
    assertTrue(d.speech.contains("Tutar: 25,50 Türk lirası."));
    assertTrue(d.speech.contains("Ödeme yapılmadı"));
    // A well-formed code with a wrong CRC was changed (sticker over the shop's code): say so.
    QrContent.Description forged = QrContent.describe(emv.replace("5C3B", "ABCD"));
    assertEquals(QrContent.Kind.PAYMENT, forged.kind);
    assertTrue(forged.speech.contains("değiştirilmiş olabilir"));
    assertFalse(forged.speech.contains("KAFE"));
    // Broken TLV falls back to plain text.
    assertEquals(QrContent.Kind.TEXT, QrContent.describe("000201XX").kind);
  }
}
