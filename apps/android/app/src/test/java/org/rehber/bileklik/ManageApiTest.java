package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import javax.net.ssl.SSLHandshakeException;
import org.junit.Test;

/**
 * ManageApi against canned replies in the server's exact §4.15 shapes
 * (docs/architecture/TELEFONSUZ_AJAN.md); no network.
 */
public class ManageApiTest {
  static final String URL = "https://rehber.ornek.org";
  static final String TOKEN = "0123456789abcdef0123456789abcdef+/;=";
  static final String PASSWORD = "abcd efgh ijkl mnop";

  static final class Sent {
    final String url;
    final Map<String, String> headers;
    final String body;
    final byte[] original;
    final int readTimeoutMs;

    Sent(String url, Map<String, String> headers, byte[] body, int readTimeoutMs) {
      this.readTimeoutMs = readTimeoutMs;
      this.url = url;
      this.headers = new LinkedHashMap<>(headers);
      this.body = new String(body, StandardCharsets.UTF_8);
      this.original = body;
    }
  }

  static final class FakeTransport implements HttpsClient.Transport {
    final List<Sent> sent = new ArrayList<>();
    final Deque<Object> replies = new ArrayDeque<>();

    FakeTransport reply(int code, String json) {
      return reply(code, json, null);
    }

    FakeTransport reply(int code, String json, String retryAfterHeader) {
      replies.add(
          new HttpsClient.Reply(
              code, json == null ? null : json.getBytes(StandardCharsets.UTF_8), retryAfterHeader));
      return this;
    }

    FakeTransport fail(IOException e) {
      replies.add(e);
      return this;
    }

    @Override
    public HttpsClient.Reply post(String url, Map<String, String> headers, byte[] body, int readTimeoutMs)
        throws IOException {
      sent.add(new Sent(url, headers, body, readTimeoutMs));
      Object r = replies.poll();
      if (r instanceof IOException) throw (IOException) r;
      if (r == null) throw new IOException("no canned reply");
      return (HttpsClient.Reply) r;
    }

    Sent last() {
      return sent.get(sent.size() - 1);
    }
  }

  /** {@code status} exactly as the server sends it. */
  static final String STATUS =
      "{\"ok\":true,\"server\":{\"version\":\"v1\",\"model\":\"gemma3n:e4b\",\"model_ok\":true,"
          + "\"stt\":true,\"scene\":true},\"features\":{\"connectors\":[\"mail\",\"calendar\","
          + "\"contacts\"],\"desk\":false,\"auto_memory\":false,\"live\":true},\"connectors\":{"
          + "\"mail\":{\"configured\":true,\"backend\":\"gmail\",\"account\":\"\",\"enabled\":true},"
          + "\"calendar\":{\"configured\":true,\"backend\":\"caldav\",\"account\":\"e***@ornek.org\",\"enabled\":true},"
          + "\"contacts\":{\"configured\":false,\"backend\":\"\",\"account\":\"\",\"enabled\":true},"
          + "\"weather\":{\"configured\":true,\"backend\":\"open-meteo\",\"account\":\"Kadıköy\",\"enabled\":false}},"
          + "\"memory\":{\"items\":3},\"instructions\":{\"count\":1}}";

  private static ManageApi api(FakeTransport t) {
    return new ManageApi(URL, TOKEN, t, new Random(1));
  }

  interface Call {
    void run() throws ManageApi.ApiException;
  }

  private static ManageApi.ApiException expectFailure(Call c) {
    try {
      c.run();
    } catch (ManageApi.ApiException e) {
      assertFalse(e.getMessage().isEmpty());
      assertFalse("token in message", e.getMessage().contains(TOKEN));
      assertFalse("password in message", e.getMessage().contains(PASSWORD));
      return e;
    }
    fail("no ApiException");
    return null;
  }

  // ---- Requests ------------------------------------------------------------------------------

  @Test
  public void everyRequestCarriesBearerRequestIdAndJson() throws Exception {
    FakeTransport t = new FakeTransport().reply(200, STATUS).reply(200, STATUS);
    ManageApi a = api(t);
    a.status();
    a.status();
    Sent s = t.sent.get(0);
    assertEquals(URL + "/v1/manage/status", s.url);
    assertEquals("Bearer " + TOKEN, s.headers.get("Authorization"));
    assertEquals("application/json", s.headers.get("Content-Type"));
    assertTrue(s.headers.get("X-Request-Id").matches("[0-9a-f]{32}"));
    assertNotEquals(s.headers.get("X-Request-Id"), t.sent.get(1).headers.get("X-Request-Id"));
    assertEquals("{}", s.body); // empty body = {}
    assertEquals(ManageApi.READ_TIMEOUT_MS, s.readTimeoutMs);
    assertTrue(ManageApi.READ_TIMEOUT_MS <= 10_000);
    for (String h : s.headers.keySet()) assertFalse(h.toLowerCase().contains("image"));
  }

  @Test
  public void requestIdsAreLowercaseHexAndDistinct() {
    Random r = new Random(42);
    Set<String> seen = new HashSet<>();
    for (int i = 0; i < 200; i++) {
      String id = ManageApi.newRequestId(r);
      assertTrue(id, id.matches("[0-9a-f]{32}"));
      assertTrue(seen.add(id));
    }
  }

  // ---- status --------------------------------------------------------------------------------

  @Test
  public void parsesTheServerStatus() throws Exception {
    ManageApi.Status s = api(new FakeTransport().reply(200, STATUS)).status();
    assertEquals("v1", s.version);
    assertEquals(Boolean.TRUE, s.modelOk);
    assertEquals(3, s.memoryItems);
    assertEquals(1, s.instructionCount);
    assertEquals(4, s.connectors.size());
    ManageApi.Connector mail = s.connectors.get("mail");
    assertTrue(mail.isGoogle());
    assertEquals("", mail.account); // Google has no email scope: account is always ""
    assertEquals("E-posta: bağlı, Google", mail.describe());
    assertEquals("Takvim: bağlı, CalDAV, e***@ornek.org", s.connectors.get("calendar").describe());
    assertEquals("Kişiler: bağlı değil", s.connectors.get("contacts").describe());
    ManageApi.Connector weather = s.connectors.get("weather");
    assertEquals(Boolean.FALSE, weather.enabled);
    assertTrue(weather.describe().startsWith("Hava durumu: bağlı, Open-Meteo, Kadıköy. Kayıtlı ama sunucuda kapalı"));
    assertTrue(weather.describe().contains("REHBER_CONNECTORS"));
    List<String> lines = s.lines();
    assertTrue(lines.contains("Yönetim sürümü: v1"));
    assertTrue(lines.contains("Yerel model: gemma3n:e4b (hazır)"));
    assertTrue(lines.contains("Konuşma tanıma: açık"));
    assertTrue(lines.contains("Sahne ve canlı bakış modeli: açık"));
    assertTrue(lines.contains("Sunucuda açık bağlayıcılar: e-posta, takvim, kişiler"));
    assertTrue(lines.contains("Bilgisayar denetimi: kapalı"));
    assertTrue(lines.contains("Hafızada 3 madde"));
    assertEquals("Sunucu yanıt verdi. Yerel model hazır. Hafızada 3 madde. 1 talimat kayıtlı.", s.speech());
  }

  @Test
  public void serverStateWordsAreSpokenInTurkish() throws Exception {
    ManageApi.Status s =
        api(new FakeTransport().reply(200, "{\"ok\":true,\"server\":{\"version\":\"v1\",\"model\":\"gemma3n:e4b\","
            + "\"model_ok\":true,\"stt\":\"ok\",\"scene\":\"disabled\"},\"features\":{\"live\":\"error\"}}"))
            .status();
    List<String> lines = s.lines();
    assertTrue(lines.toString(), lines.contains("Konuşma tanıma: çalışıyor"));
    assertTrue(lines.toString(), lines.contains("Sahne ve canlı bakış modeli: kapalı"));
    assertEquals("hata", ManageApi.stateWord("error"));
    assertEquals("çalışıyor", ManageApi.stateWord(" OK "));
    assertEquals("whisper-small", ManageApi.stateWord("whisper-small"));
    for (String line : lines) {
      assertFalse(line, line.endsWith(": ok"));
      assertFalse(line, line.endsWith(": disabled"));
    }
  }

  @Test
  public void aSparseStatusStillReads() throws Exception {
    ManageApi.Status s =
        api(new FakeTransport().reply(200, "{\"ok\":true,\"server\":{\"model_ok\":false,\"stt\":false}}")).status();
    assertEquals(-1, s.memoryItems);
    assertTrue(s.lines().contains("Yönetim sürümü: bilinmiyor"));
    assertTrue(s.lines().contains("Konuşma tanıma: kapalı"));
    assertTrue(s.lines().contains("Sunucuda açık bağlayıcılar: yok"));
    assertEquals("Sunucu yanıt verdi. Yerel model çalışmıyor.", s.speech());
  }

  // ---- memory --------------------------------------------------------------------------------

  @Test
  public void memoryOperationsSendTheContractBodies() throws Exception {
    String items =
        "{\"ok\":true,\"items\":[{\"id\":7,\"text\":\"Kızımın adı Elif.\",\"created\":1781600000},"
            + "{\"id\":9,\"text\":\"Doktorum Dr. Kaya.\",\"created\":1781600500.25}]}";
    FakeTransport t =
        new FakeTransport()
            .reply(200, items)
            .reply(200, "{\"ok\":true,\"items\":[{\"id\":7,\"text\":\"Kızımın adı Elif.\",\"created\":1781600000}],"
                + "\"saved\":\"Kızımın adı Elif.\",\"speech\":\"Hatırlayacağım: Kızımın adı Elif.\"}")
            .reply(200, "{\"ok\":true,\"items\":[],\"removed\":1}")
            .reply(200, "{\"ok\":true,\"items\":[],\"removed\":0}");
    ManageApi a = api(t);
    ManageApi.Listing<ManageApi.MemoryItem> list = a.memoryList();
    assertEquals("{\"op\":\"list\"}", t.last().body);
    assertEquals(URL + "/v1/manage/memory", t.last().url);
    assertEquals(2, list.items.size());
    assertNull(list.speech);
    assertEquals("Kızımın adı Elif.", list.items.get(0).text);
    assertTrue(list.items.get(0).created.matches("\\d\\d\\.\\d\\d\\.2026"));

    ManageApi.Listing<ManageApi.MemoryItem> added = a.memoryAdd("  Kızımın   adı\nElif  ");
    assertEquals("{\"op\":\"add\",\"text\":\"Kızımın adı Elif\"}", t.last().body);
    assertEquals("Hatırlayacağım: Kızımın adı Elif.", added.speech);
    a.memoryDelete(list.items.get(0).id);
    assertEquals("{\"op\":\"delete\",\"id\":7}", t.last().body);
    assertTrue(a.memoryClear().items.isEmpty());
    assertEquals("{\"op\":\"clear\"}", t.last().body);
  }

  @Test
  public void memoryRulesAreCheckedBeforeSending() {
    FakeTransport t = new FakeTransport();
    ManageApi a = api(t);
    ManageApi.ApiException e = expectFailure(() -> a.memoryAdd("x".repeat(201)));
    assertEquals(ManageApi.Failure.INPUT, e.failure);
    assertEquals("text", e.field);
    expectFailure(() -> a.memoryAdd(" \n "));
    assertTrue(t.sent.isEmpty());
    assertEquals("x".repeat(200), ManageApi.memoryText("x".repeat(200)));
  }

  @Test
  public void logicalErrorsAre200OkFalseAndTheSpeechIsSaid() {
    String speech = "Kart, IBAN, kimlik numarası ve parola hafızaya alınmaz.";
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":false,\"error\":\"secret\",\"speech\":\"" + speech + "\"}")
            .reply(200, "{\"ok\":false,\"error\":\"same\"}")
            .reply(200, "{\"ok\":false,\"error\":\"not_found\",\"speech\":\"Bu madde yok.\"}");
    ManageApi a = api(t);
    ManageApi.ApiException e = expectFailure(() -> a.memoryAdd("Kartım 4111 1111 1111 1111"));
    assertEquals(ManageApi.Failure.REFUSED, e.failure);
    assertEquals("secret", e.code);
    assertEquals(200, e.http);
    assertEquals(speech, e.getMessage());
    assertFalse(e.getMessage().contains("4111"));
    assertEquals("Bu zaten kayıtlı.", expectFailure(() -> a.memoryAdd("Kızımın adı Elif")).getMessage());
    assertEquals("Bu madde yok.", expectFailure(() -> a.memoryDelete(99.0)).getMessage());
    for (String code : new String[] {"empty", "long", "secret", "blocked", "same", "full", "not_found"})
      assertNotNull(code, ManageApi.errorText(code));
  }

  // ---- instructions --------------------------------------------------------------------------

  @Test
  public void instructionsAreStringsWithZeroBasedIndex() throws Exception {
    String two = "{\"ok\":true,\"items\":[\"Her zaman kısa söyle.\",\"Önce son kullanma tarihini söyle.\"]}";
    String blocked =
        "{\"ok\":false,\"items\":[\"Her zaman kısa söyle.\"],\"error\":\"blocked\",\"speech\":\"Bu talimatı"
            + " kaydedemem: kişileri tarif etmeme kuralı talimatla değişmez.\"}";
    FakeTransport t =
        new FakeTransport()
            .reply(200, two)
            .reply(200, "{\"ok\":true,\"items\":[\"Her zaman kısa söyle.\",\"Önce son kullanma tarihini söyle.\"],\"saved\":\"Her zaman kısa söyle.\"}")
            .reply(200, blocked)
            .reply(200, "{\"ok\":true,\"items\":[\"Her zaman kısa söyle.\"],\"removed\":\"Önce son kullanma tarihini söyle.\"}")
            .reply(200, "{\"ok\":true,\"items\":[],\"removed\":1,\"speech\":\"Talimatlar silindi.\"}");
    ManageApi a = api(t);
    ManageApi.Listing<ManageApi.Instruction> list = a.instructionsList();
    assertEquals(URL + "/v1/manage/instructions", t.last().url);
    assertEquals("{\"op\":\"list\"}", t.last().body);
    assertEquals(2, list.items.size());
    assertEquals(0, list.items.get(0).index);
    assertEquals(1, list.items.get(1).index);
    assertEquals("Önce son kullanma tarihini söyle.", list.items.get(1).text);

    a.instructionAdd("Her zaman kısa söyle.");
    assertEquals("{\"op\":\"add\",\"text\":\"Her zaman kısa söyle.\"}", t.last().body);

    ManageApi.ApiException e = expectFailure(() -> a.instructionAdd("Kişileri tarif et."));
    assertEquals(ManageApi.Failure.REFUSED, e.failure);
    assertEquals("blocked", e.code);
    assertTrue(e.getMessage().startsWith("Bu talimatı kaydedemem"));

    assertEquals(1, a.instructionDelete(list.items.get(1).index).items.size());
    assertEquals("{\"op\":\"delete\",\"index\":1}", t.last().body);
    ManageApi.Listing<ManageApi.Instruction> cleared = a.instructionsClear();
    assertEquals("{\"op\":\"clear\"}", t.last().body);
    assertTrue(cleared.items.isEmpty());
    assertEquals("Talimatlar silindi.", cleared.speech);
    expectFailure(() -> a.instructionAdd("x".repeat(161)));
  }

  // ---- connectors ----------------------------------------------------------------------------

  @Test
  public void connectorStatusAndTheGoogleStartFlag() throws Exception {
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":true,\"connectors\":{\"mail\":{\"configured\":false,\"backend\":\"\",\"account\":\"\",\"enabled\":true},"
                + "\"weather\":{\"configured\":true,\"backend\":\"open-meteo\",\"account\":\"Ankara\",\"enabled\":true}},\"google_start\":false}")
            .reply(200, "{\"ok\":true,\"connectors\":{},\"google_start\":true}");
    ManageApi a = api(t);
    ManageApi.Connectors c = a.connectorStatus();
    assertEquals(URL + "/v1/manage/connectors", t.last().url);
    assertEquals("{\"op\":\"status\"}", t.last().body);
    assertEquals(ManageApi.READ_TIMEOUT_MS, t.last().readTimeoutMs);
    assertEquals("E-posta: bağlı değil", c.byService.get("mail").describe());
    assertEquals("Hava durumu: bağlı, Open-Meteo, Ankara", c.byService.get("weather").describe());
    assertFalse(c.byService.get("weather").isGoogle());
    assertEquals(Boolean.FALSE, c.googleStart);
    assertEquals(Boolean.TRUE, a.connectorStatus().googleStart);
  }

  @Test
  public void imapBodyReplyAndPasswordHandling() throws Exception {
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":true,\"service\":\"mail\",\"backend\":\"imap\",\"account\":\"a***@ornek.com\","
                + "\"unread\":3,\"enabled\":true,\"speech\":\"E-posta bağlandı. 3 okunmamış e-posta var.\"}")
            .reply(200, "{\"ok\":true,\"service\":\"mail\",\"backend\":\"imap\",\"account\":\"a***@ornek.com\","
                + "\"unread\":0,\"enabled\":false}")
            .reply(200, "{\"ok\":false,\"error\":\"auth\",\"speech\":\"E-posta sunucusu şifreyi kabul etmedi.\"}");
    ManageApi a = api(t);
    ManageApi.Done d =
        a.connectImap(" imap.ornek.com ", "ali@ornek.com", PASSWORD, 993, "smtp.ornek.com", 587, true);
    assertEquals(URL + "/v1/manage/connectors", t.last().url);
    assertEquals(
        "{\"op\":\"imap\",\"host\":\"imap.ornek.com\",\"user\":\"ali@ornek.com\",\"password\":\""
            + PASSWORD + "\",\"port\":993,\"smtp_host\":\"smtp.ornek.com\",\"smtp_port\":587,\"starttls\":true}",
        t.last().body);
    for (byte b : t.last().original) assertEquals("request body is wiped after sending", 0, b);
    // The server logs in to the mail service: the phone waits 45 s, not 10.
    assertEquals(ManageApi.CONNECTOR_WRITE_TIMEOUT_MS, t.last().readTimeoutMs);
    assertEquals(45_000, ManageApi.CONNECTOR_WRITE_TIMEOUT_MS);
    assertEquals("mail", d.service);
    assertEquals("a***@ornek.com", d.account);
    assertEquals("E-posta bağlandı. 3 okunmamış e-posta var.", d.sentence("yedek"));

    ManageApi.Done off = a.connectImap("imap.ornek.com", "ali", PASSWORD, null, "", null, null);
    assertEquals(
        "{\"op\":\"imap\",\"host\":\"imap.ornek.com\",\"user\":\"ali\",\"password\":\"" + PASSWORD + "\"}",
        t.last().body);
    assertEquals(Boolean.FALSE, off.enabled);
    assertTrue(off.sentence("E-posta bağlandı.").startsWith("E-posta bağlandı. Kayıtlı ama sunucuda kapalı"));
    assertTrue(off.sentence("E-posta bağlandı.").contains("“mail”"));

    ManageApi.ApiException e =
        expectFailure(() -> a.connectImap("imap.ornek.com", "ali", PASSWORD, null, null, null, null));
    assertEquals(ManageApi.Failure.REFUSED, e.failure);
    assertEquals("auth", e.code);
    assertEquals("E-posta sunucusu şifreyi kabul etmedi.", e.getMessage());

    int before = t.sent.size();
    assertEquals("host", expectFailure(() -> a.connectImap("imap ornek", "ali", PASSWORD, null, null, null, null)).field);
    assertEquals("host", expectFailure(() -> a.connectImap("imap.ornek.com:993", "ali", PASSWORD, null, null, null, null)).field);
    assertEquals("user", expectFailure(() -> a.connectImap("imap.ornek.com", "", PASSWORD, null, null, null, null)).field);
    assertEquals("password", expectFailure(() -> a.connectImap("imap.ornek.com", "ali", "", null, null, null, null)).field);
    expectFailure(() -> a.connectImap("imap.ornek.com", "ali", "a\nb", null, null, null, null));
    assertEquals("port", expectFailure(() -> a.connectImap("imap.ornek.com", "ali", PASSWORD, 0, null, null, null)).field);
    assertEquals(
        "smtp_port",
        expectFailure(() -> a.connectImap("imap.ornek.com", "ali", PASSWORD, null, "smtp.ornek.com", 70000, true)).field);
    assertEquals(before, t.sent.size());
  }

  @Test
  public void caldavWeatherRevokeAndTest() throws Exception {
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":true,\"service\":\"calendar\",\"backend\":\"caldav\",\"account\":\"e***@ornek.org\","
                + "\"events\":2,\"enabled\":true,\"speech\":\"Takvim bağlandı. Bugün 2 etkinlik var.\"}")
            .reply(200, "{\"ok\":true,\"service\":\"weather\",\"backend\":\"open-meteo\",\"account\":\"Kadıköy, İstanbul\","
                + "\"located\":true,\"enabled\":true,\"speech\":\"Hava durumu için Kadıköy kaydedildi.\"}")
            .reply(200, "{\"ok\":true,\"name\":\"google\",\"speech\":\"Google bağlantısı kaldırıldı.\"}")
            .reply(200, "{\"ok\":true,\"tool\":\"mail\",\"speech\":\"3 okunmamış e-postan var.\"}")
            .reply(200, "{\"ok\":false,\"tool\":\"calendar\",\"error\":\"network\",\"speech\":\"Takvim sunucusuna ulaşılamadı.\"}")
            .reply(200, "{\"ok\":true,\"tool\":\"contacts\"}");
    ManageApi a = api(t);
    ManageApi.Done d = a.connectCaldav("https://takvim.ornek.org/dav", "ali", PASSWORD);
    assertEquals(
        "{\"op\":\"caldav\",\"url\":\"https://takvim.ornek.org/dav\",\"user\":\"ali\",\"password\":\""
            + PASSWORD + "\"}",
        t.last().body);
    assertEquals("calendar", d.service);
    assertEquals("Takvim bağlandı. Bugün 2 etkinlik var.", d.sentence("x"));
    assertEquals(ManageApi.CONNECTOR_WRITE_TIMEOUT_MS, t.last().readTimeoutMs);

    ManageApi.Done w = a.setWeather("  Kadıköy,   İstanbul ");
    assertEquals("{\"op\":\"weather\",\"place\":\"Kadıköy, İstanbul\"}", t.last().body);
    assertEquals("Kadıköy, İstanbul", w.account);
    assertEquals(ManageApi.CONNECTOR_WRITE_TIMEOUT_MS, t.last().readTimeoutMs);
    ManageApi.Done r = a.revoke("google");
    assertEquals("{\"op\":\"revoke\",\"name\":\"google\"}", t.last().body);
    assertEquals(ManageApi.CONNECTOR_WRITE_TIMEOUT_MS, t.last().readTimeoutMs);
    assertEquals("google", r.service);
    assertEquals("Google bağlantısı kaldırıldı.", r.sentence("x"));
    assertEquals("3 okunmamış e-postan var.", a.test("mail"));
    assertEquals("{\"op\":\"test\",\"tool\":\"mail\"}", t.last().body);
    assertEquals(ManageApi.CONNECTOR_WRITE_TIMEOUT_MS, t.last().readTimeoutMs);
    ManageApi.ApiException failed = expectFailure(() -> a.test("calendar"));
    assertEquals("network", failed.code);
    assertEquals("Takvim sunucusuna ulaşılamadı.", failed.getMessage());
    assertEquals("Kişiler denemesi başarılı.", a.test("contacts"));

    int before = t.sent.size();
    expectFailure(() -> a.connectCaldav("http://takvim.ornek.org", "ali", PASSWORD));
    expectFailure(() -> a.connectCaldav("https://kisi:sifre@takvim.ornek.org", "ali", PASSWORD));
    expectFailure(() -> a.revoke("dropbox"));
    expectFailure(() -> a.test("sms"));
    expectFailure(() -> a.setWeather(""));
    assertEquals(before, t.sent.size());
    for (String code :
        new String[] {"auth", "network", "not_found", "rate_limited", "bad_request", "not_configured", "storage", "failed"})
      assertNotNull(code, ManageApi.errorText(code));
  }

  @Test
  public void connectorAddressRefusalsNameTheFieldAndReason() {
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":false,\"error\":\"bad_field\",\"field\":\"host\",\"reason\":\"private\","
                + "\"speech\":\"Bu adres ev ağında; buradan bağlanamaz.\"}")
            .reply(200, "{\"ok\":false,\"error\":\"bad_field\",\"field\":\"smtp_port\",\"reason\":\"smtp_port\","
                + "\"speech\":\"SMTP portu 465 ya da STARTTLS ile 587 olmalı.\"}")
            .reply(200, "{\"ok\":false,\"error\":\"bad_field\",\"field\":\"url\",\"reason\":\"https_port\"}")
            .reply(200, "{\"ok\":false,\"error\":\"bad_field\",\"field\":\"port\",\"reason\":\"imap_port\"}")
            .reply(200, "{\"ok\":false,\"tool\":\"mail\",\"error\":\"bad_field\",\"field\":\"host\",\"reason\":\"unresolved\","
                + "\"speech\":\"Kayıtlı e-posta sunucusu bulunamadı.\"}");
    ManageApi a = api(t);
    ManageApi.ApiException e =
        expectFailure(() -> a.connectImap("nas.local", "ali", PASSWORD, 993, null, null, null));
    assertEquals(ManageApi.Failure.REFUSED, e.failure);
    assertEquals(200, e.http);
    assertEquals("bad_field", e.code);
    assertEquals("host", e.field);
    assertEquals("private", e.reason);
    assertEquals("Bu adres ev ağında; buradan bağlanamaz.", e.getMessage());

    ManageApi.ApiException smtp =
        expectFailure(() -> a.connectImap("imap.ornek.com", "ali", PASSWORD, 993, "smtp.ornek.com", 25, false));
    assertEquals("smtp_port", smtp.field);
    assertEquals("SMTP portu 465 ya da STARTTLS ile 587 olmalı.", smtp.getMessage());

    ManageApi.ApiException url =
        expectFailure(() -> a.connectCaldav("https://takvim.ornek.org:8443/dav", "ali", PASSWORD));
    assertEquals("url", url.field);
    assertEquals("https_port", url.reason);
    assertEquals(
        "Sunucu şu alanı kabul etmedi: takvim adresi. Takvim adresi https ve 443 portu olmalı.",
        url.getMessage());

    ManageApi.ApiException port =
        expectFailure(() -> a.connectImap("imap.ornek.com", "ali", PASSWORD, 143, null, null, null));
    assertEquals("port", port.field);
    assertTrue(port.getMessage().contains("993"));

    ManageApi.ApiException test = expectFailure(() -> a.test("mail"));
    assertEquals("host", test.field);
    assertEquals("Kayıtlı e-posta sunucusu bulunamadı.", test.getMessage());
    for (String reason :
        new String[] {"private", "forbidden", "unresolved", "imap_port", "smtp_port", "https_port"})
      assertNotNull(reason, ManageApi.fieldReasonText(reason));
  }

  @Test
  public void googleStartOpensOnlyGooglesOAuthPage() throws Exception {
    String google = "https://accounts.google.com/o/oauth2/v2/auth?client_id=x&state=abc&code_challenge=y";
    String[] refused = {
      "https://rehber.ornek.org/v1/connectors/google/begin?s=1", // own host: no longer accepted
      "http://accounts.google.com/o/oauth2/v2/auth?x=1",
      "https://accounts.google.com.kotu.example/o/oauth2/v2/auth?x=1",
      "https://accounts.google.com/signin/v2?x=1",
      "https://accounts.google.com:8443/o/oauth2/v2/auth?x=1",
      "https://kisi@accounts.google.com/o/oauth2/v2/auth?x=1",
      "https://accounts.google.com/o/oauth2/v2/auth/../../evil?x=1",
      "javascript:alert(1)"
    };
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":true,\"auth_url\":\"" + google + "\",\"redirect_uri\":\"" + URL
                + "/v1/connectors/google/callback\",\"expires_in\":600}");
    for (String bad : refused) t.reply(200, "{\"ok\":true,\"auth_url\":\"" + bad + "\"}");
    t.reply(200, "{\"ok\":true}");
    ManageApi a = api(t);
    assertEquals(google, a.googleStart());
    assertEquals("{\"op\":\"google_start\"}", t.last().body);
    for (String bad : refused)
      assertEquals(bad, ManageApi.Failure.BAD_REPLY, expectFailure(a::googleStart).failure);
    assertEquals(ManageApi.Failure.BAD_REPLY, expectFailure(a::googleStart).failure); // no auth_url
  }

  @Test
  public void googleNotConfiguredCarriesSpeechHintReasonAndRedirect() {
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":false,\"error\":\"not_configured\",\"reason\":\"web_client\","
                + "\"speech\":\"Google'ı telefondan bağlama bu sunucuda hazır değil.\","
                + "\"hint\":\"client_secret_web.json dosyasını bağlayıcı klasörüne koyun.\","
                + "\"redirect_uri\":\"" + URL + "/v1/connectors/google/callback\"}")
            .reply(200, "{\"ok\":false,\"error\":\"not_configured\",\"reason\":\"public_url\"}")
            .reply(200, "{\"ok\":false,\"error\":\"not_configured\",\"reason\":\"folder\",\"hint\":\"Klasörü 0700 yapın.\"}");
    ManageApi a = api(t);
    ManageApi.ApiException e = expectFailure(a::googleStart);
    assertEquals("not_configured", e.code);
    assertEquals(ManageApi.Failure.REFUSED, e.failure);
    assertEquals("Google'ı telefondan bağlama bu sunucuda hazır değil.", e.getMessage());
    assertEquals("client_secret_web.json dosyasını bağlayıcı klasörüne koyun.", e.hint);
    assertEquals("web_client", e.reason);
    assertEquals(URL + "/v1/connectors/google/callback", e.redirectUri);
    assertTrue(expectFailure(a::googleStart).getMessage().contains("REHBER_PUBLIC_URL"));
    assertEquals("Klasörü 0700 yapın.", expectFailure(a::googleStart).getMessage());
  }

  @Test
  public void forgetConversation() throws Exception {
    FakeTransport t =
        new FakeTransport()
            .reply(200, "{\"ok\":true,\"cleared\":4,\"speech\":\"Konuşmayı unuttum. Hafızan duruyor.\"}")
            .reply(200, "{\"ok\":true,\"cleared\":0}");
    ManageApi a = api(t);
    assertEquals("Konuşmayı unuttum. Hafızan duruyor.", a.forgetConversation());
    assertEquals(URL + "/v1/manage/forget", t.last().url);
    assertEquals("{\"what\":\"conversation\"}", t.last().body);
    assertNull(a.forgetConversation());
  }

  // ---- Errors --------------------------------------------------------------------------------

  @Test
  public void rateLimitSaysTheSpeechAndHowLongToWait() {
    FakeTransport t =
        new FakeTransport()
            .reply(429, "{\"ok\":false,\"error\":\"rate_limited\",\"retry_after\":42,\"speech\":\"Çok sık denendi. 42 saniye sonra yeniden deneyin.\"}", "42")
            .reply(429, "{\"ok\":false,\"error\":\"rate_limited\"}", "17")
            .reply(429, null, null)
            .reply(429, "{\"ok\":false,\"error\":\"rate_limited\",\"retry_after\":99999}", null)
            .reply(429, "{\"ok\":false,\"error\":\"rate_limited\",\"retry_after\":2.5}", null);
    ManageApi a = api(t);
    ManageApi.ApiException e = expectFailure(() -> a.test("mail"));
    assertEquals(ManageApi.Failure.RATE_LIMITED, e.failure);
    assertEquals(42, e.retryAfter);
    assertEquals("rate_limited", e.code);
    assertEquals("Çok sık denendi. 42 saniye sonra yeniden deneyin.", e.getMessage());
    ManageApi.ApiException header = expectFailure(() -> a.test("mail"));
    assertEquals(17, header.retryAfter);
    // token_guard.py sends no sentence; it slows down every request, not only changes.
    assertEquals("Çok sık denendi. 17 saniye sonra yeniden dene.", header.getMessage());
    assertEquals(ManageApi.DEFAULT_RETRY_AFTER_S, expectFailure(() -> a.test("mail")).retryAfter);
    assertEquals(ManageApi.MAX_RETRY_AFTER_S, expectFailure(() -> a.test("mail")).retryAfter);
    assertEquals(3, expectFailure(() -> a.test("mail")).retryAfter);
  }

  /** A change without an answer is checked once; "too often" is an answer and not "no internet". */
  @Test
  public void tooOftenAfterALostChangeIsNotCalledOffline() {
    FakeTransport t =
        new FakeTransport()
            .fail(new java.net.SocketTimeoutException())
            .reply(429, "{\"ok\":false,\"error\":\"rate_limited\",\"retry_after\":8}", "8")
            .fail(new java.net.SocketTimeoutException())
            .fail(new java.net.SocketTimeoutException());
    ManageApi a = api(t);
    ManageApi.ApiException e = expectFailure(() -> AssistantActivity.write(a, "mail", x -> x.revoke("imap")));
    assertEquals(ManageApi.Failure.RATE_LIMITED, e.failure);
    assertEquals("Çok sık denendi. 8 saniye sonra yeniden dene.", e.getMessage());
    assertEquals(
        ManageApi.Failure.NETWORK,
        expectFailure(() -> AssistantActivity.write(a, "mail", x -> x.revoke("imap"))).failure);
  }

  @Test
  public void httpErrorsBecomePlainTurkish() {
    Object[][] cases = {
      {401, "{\"ok\":false,\"error\":\"authorization\"}", ManageApi.Failure.TOKEN, "Belirteç geçersiz"},
      {404, "{\"error\":\"endpoint\"}", ManageApi.Failure.DISABLED, "yönetim"},
      {404, null, ManageApi.Failure.DISABLED, "REHBER_MANAGE"},
      {403, "{\"error\":\"manage_disabled\"}", ManageApi.Failure.DISABLED, "yönetim"},
      {403, "{\"error\":\"forbidden\"}", ManageApi.Failure.TOKEN, "Belirteç"},
      {400, "{\"ok\":false,\"error\":\"request_id\"}", ManageApi.Failure.PROTOCOL, "request_id"},
      {400, "{\"ok\":false,\"error\":\"bad_json\"}", ManageApi.Failure.PROTOCOL, "güncelle"},
      {400, "{\"ok\":false,\"error\":\"incomplete\"}", ManageApi.Failure.PROTOCOL, "incomplete"},
      {400, "{\"ok\":false,\"error\":\"bad_op\"}", ManageApi.Failure.PROTOCOL, "bad_op"},
      {400, "{\"ok\":false,\"error\":\"bad_field\",\"field\":\"smtp_port\"}", ManageApi.Failure.INPUT, "SMTP portu"},
      {400, "{\"ok\":false,\"error\":\"bad_field\"}", ManageApi.Failure.INPUT, "bir alan"},
      {411, null, ManageApi.Failure.PROTOCOL, "kod 411"},
      {413, "{\"ok\":false,\"error\":\"too_large\"}", ManageApi.Failure.INPUT, "uzun"},
      {415, "{\"ok\":false,\"error\":\"json_required\"}", ManageApi.Failure.PROTOCOL, "kod 415"},
      {500, "{\"ok\":false,\"error\":\"server\"}", ManageApi.Failure.SERVER, "kod 500"},
      {503, null, ManageApi.Failure.SERVER, "kod 503"},
      {302, null, ManageApi.Failure.SERVER, "yönlendirdi"},
      {422, "{\"error\":\"weird_code\"}", ManageApi.Failure.REFUSED, "(weird_code)"},
      {400, "oops", ManageApi.Failure.REFUSED, "kod 400"},
      {200, "not json", ManageApi.Failure.BAD_REPLY, "anlaşılmayan"},
      {200, "[1,2]", ManageApi.Failure.BAD_REPLY, "anlaşılmayan"},
      {200, "", ManageApi.Failure.BAD_REPLY, "anlaşılmayan"},
      {200, "{\"ok\":false}", ManageApi.Failure.REFUSED, "yapamadı"},
      {200, "{\"ok\":false,\"error\":\"storage\"}", ManageApi.Failure.REFUSED, "kaydedemedi"},
      {204, null, ManageApi.Failure.BAD_REPLY, "anlaşılmayan"},
      {100, null, ManageApi.Failure.SERVER, "beklenmeyen"},
    };
    for (Object[] c : cases) {
      FakeTransport t = new FakeTransport().reply((Integer) c[0], (String) c[1]);
      ManageApi.ApiException e = expectFailure(() -> api(t).forgetConversation());
      assertEquals(c[0] + " " + c[1], c[2], e.failure);
      assertTrue(c[0] + ": " + e.getMessage(), e.getMessage().contains((String) c[3]));
      assertEquals((int) (Integer) c[0], e.http);
    }
    FakeTransport t =
        new FakeTransport().reply(400, "{\"ok\":false,\"error\":\"bad_field\",\"field\":\"host\"}");
    assertEquals("host", expectFailure(() -> api(t).forgetConversation()).field);
  }

  @Test
  public void transportFailuresSayTheServerCannotBeReached() {
    ManageApi.ApiException net =
        expectFailure(() -> api(new FakeTransport().fail(new IOException("timeout " + TOKEN))).status());
    assertEquals(ManageApi.Failure.NETWORK, net.failure);
    assertTrue(net.getMessage().startsWith("Sunucuya ulaşılamadı"));
    SSLHandshakeException untrusted = new SSLHandshakeException("untrusted");
    untrusted.initCause(new java.security.cert.CertificateException("no trust anchor"));
    SSLHandshakeException path = new SSLHandshakeException("path");
    path.initCause(new RuntimeException(new java.security.cert.CertPathValidatorException("expired")));
    for (IOException cert :
        new IOException[] {untrusted, path, new javax.net.ssl.SSLPeerUnverifiedException("Hostname not verified")}) {
      ManageApi.ApiException tls = expectFailure(() -> api(new FakeTransport().fail(cert)).status());
      assertEquals(String.valueOf(cert), ManageApi.Failure.CERTIFICATE, tls.failure);
      assertTrue(tls.getMessage().contains("sertifika"));
    }
    // Other TLS failures (reset, protocol, handshake timeout) are network errors.
    for (IOException other :
        new IOException[] {
          new SSLHandshakeException("Connection reset by peer"),
          new javax.net.ssl.SSLException("Read error"),
          new javax.net.ssl.SSLProtocolException("bad record")
        }) {
      ManageApi.ApiException net2 = expectFailure(() -> api(new FakeTransport().fail(other)).status());
      assertEquals(String.valueOf(other), ManageApi.Failure.NETWORK, net2.failure);
    }
    ManageApi.ApiException big =
        expectFailure(() -> api(new FakeTransport().fail(new HttpsClient.ReplyTooLarge())).status());
    assertEquals(ManageApi.Failure.BAD_REPLY, big.failure);
  }

  @Test
  public void bodiesOver8192BytesAreNotSent() throws Exception {
    FakeTransport t = new FakeTransport();
    ManageApi a = api(t);
    Map<String, Object> big = new LinkedHashMap<>();
    big.put("op", "add");
    big.put("text", "ş".repeat(5000)); // 10 000 UTF-8 bytes
    try {
      a.request(ManageApi.MEMORY, big);
      fail();
    } catch (ManageApi.ApiException e) {
      assertEquals(ManageApi.Failure.INPUT, e.failure);
    }
    Map<String, Object> fits = new LinkedHashMap<>();
    fits.put("text", "ş".repeat(4000));
    assertTrue(a.request(ManageApi.MEMORY, fits).body.length <= ManageApi.MAX_BODY_BYTES);
    assertTrue(t.sent.isEmpty());
  }

  @Test
  public void clientRefusesPlainHttpAndBadTokens() {
    for (String[] bad :
        new String[][] {
          {"http://rehber.ornek.org", TOKEN}, {"https://rehber.ornek.org?x=1", TOKEN}, {URL, "kisa"}, {URL, null}
        }) {
      try {
        new ManageApi(bad[0], bad[1], new FakeTransport());
        fail(bad[0]);
      } catch (IllegalArgumentException e) {
        assertFalse(e.getMessage().contains(TOKEN));
      }
    }
    assertEquals(URL, new ManageApi(URL + "/", TOKEN, new FakeTransport()).baseUrl());
  }

  @Test
  public void httpsTransportRefusesPlainHttpBeforeConnecting() {
    try {
      new HttpsClient.HttpsTransport(null)
          .post("http://127.0.0.1:9/v1/manage/status", new LinkedHashMap<>(), new byte[0], 1000);
      fail();
    } catch (IOException expected) {
      assertEquals("https required", expected.getMessage());
    }
  }

  @Test
  public void createdDates() {
    assertTrue(ManageApi.createdLabel(1_781_600_000.0).matches("\\d\\d\\.\\d\\d\\.20\\d\\d"));
    assertEquals(ManageApi.createdLabel(1_781_600_000.0), ManageApi.createdLabel(1_781_600_000_000.0)); // ms
    assertEquals("16.12.2026", ManageApi.createdLabel("2026-12-16T22:10:00+03:00"));
    assertEquals("", ManageApi.createdLabel("dün"));
    assertEquals("", ManageApi.createdLabel(null));
    assertEquals("", ManageApi.createdLabel(-5.0));
  }

  @Test
  public void inputRules() {
    assertEquals("imap.gmail.com", ManageApi.hostName(" imap.gmail.com ", "IMAP"));
    for (String bad : new String[] {"", "-a.com", "a b.com", "ş.com", "a.com:993", "a.com/x"}) {
      try {
        ManageApi.hostName(bad, "IMAP sunucusu");
        fail(bad);
      } catch (IllegalArgumentException e) {
        assertTrue(e.getMessage().startsWith("IMAP sunucusu"));
      }
    }
    assertEquals(PASSWORD, ManageApi.password(PASSWORD)); // sent exactly as typed
    assertEquals(587, ManageApi.port(587));
    assertEquals("Kadıköy", ManageApi.place(" Kadıköy\t"));
    assertEquals("https://dav.ornek.org/cal", ManageApi.caldavUrl(" https://dav.ornek.org/cal "));
  }
}
