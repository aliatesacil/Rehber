package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Random;
import javax.net.ssl.SSLHandshakeException;
import org.junit.Test;

/**
 * AgentApi against canned replies in the server's §4.1 shapes (docs/architecture/TELEFONSUZ_AJAN.md,
 * services/ocr/app.py {@code _agent_route}); no network.
 */
public class AgentApiTest {
  static final String URL = ManageApiTest.URL;
  static final String TOKEN = ManageApiTest.TOKEN;

  private static AgentApi api(ManageApiTest.FakeTransport t) {
    return new AgentApi(URL, TOKEN, "yasli", t, new Random(7));
  }

  private static ManageApiTest.FakeTransport ok(String json) {
    return new ManageApiTest.FakeTransport().reply(200, json);
  }

  /** What the server's {@code _decode_agent_text} does: latin-1 → UTF-8, then strict unquote. */
  static String serverDecode(String header) {
    String v = new String(header.getBytes(StandardCharsets.ISO_8859_1), StandardCharsets.UTF_8);
    if (!v.contains("%")) return v;
    ByteArrayOutputStream out = new ByteArrayOutputStream();
    for (int i = 0; i < v.length(); i++) {
      char c = v.charAt(i);
      if (c == '%') {
        out.write(Integer.parseInt(v.substring(i + 1, i + 3), 16));
        i += 2;
      } else {
        out.write(c);
      }
    }
    return new String(out.toByteArray(), StandardCharsets.UTF_8);
  }

  static final String ANSWER =
      "{\"transcript\":\"okunmamış mailim var mı\",\"speech\":\"İki okunmamış mailin var. İlki Ali'den.\","
          + "\"actions\":[],\"turn\":null,\"source\":\"fast\",\"intent\":\"tool\"}";

  @Test
  public void typedQuestionHeadersAndEmptyBody() throws Exception {
    ManageApiTest.FakeTransport t = ok(ANSWER);
    AgentApi.Answer a = api(t).ask("  Ali'den   gelen\nson maili oku  ");
    ManageApiTest.Sent s = t.last();
    assertEquals(URL + "/v1/agent", s.url);
    assertEquals("Bearer " + TOKEN, s.headers.get("Authorization"));
    assertTrue(s.headers.get("X-Request-Id").matches("[0-9a-f]{32}"));
    assertEquals("application/json", s.headers.get("Accept"));
    assertEquals("yasli", s.headers.get("X-Profile"));
    assertFalse("no content type without a body", s.headers.containsKey("Content-Type"));
    assertEquals(0, s.original.length);
    assertEquals(AgentApi.READ_TIMEOUT_MS, s.readTimeoutMs);
    String header = s.headers.get("X-Agent-Text");
    assertTrue("ASCII only", header.matches("[\\x21-\\x7E]+"));
    assertEquals("Ali'den gelen son maili oku", serverDecode(header));
    assertEquals("İki okunmamış mailin var. İlki Ali'den.", a.speech);
    assertEquals("okunmamış mailim var mı", a.transcript);
    assertEquals("tool", a.intent);
    assertTrue(a.actions.isEmpty());
    assertFalse(a.asksConfirmation());
  }

  @Test
  public void documentContextGoesInItsOwnHeaderNeverInTheQuestion() throws Exception {
    ManageApiTest.FakeTransport t = ok(ANSWER);
    String question = "Son ödeme tarihi ne?";
    // Words that the server's fast path would act on, if they were in X-Agent-Text.
    String doc = "Acil yardım hattı: 112.\nSesi kapat düğmesi yok.\tİmdat!\u0007 Son ödeme tarihi: 25.12.2026";
    api(t).ask(question, doc);
    ManageApiTest.Sent s = t.last();
    assertEquals("the question only", question, serverDecode(s.headers.get("X-Agent-Text")));
    String ctx = s.headers.get("X-Agent-Context");
    assertNotNull(ctx);
    assertTrue("ASCII only", ctx.matches("[A-Za-z0-9._~%-]+"));
    assertEquals(
        "Acil yardım hattı: 112. Sesi kapat düğmesi yok. İmdat! Son ödeme tarihi: 25.12.2026",
        serverDecode(ctx));
    assertEquals(0, s.original.length);

    // No or blank context: no header at all.
    ManageApiTest.FakeTransport u = ok(ANSWER);
    api(u).ask(question, "  \n ");
    assertFalse(u.last().headers.containsKey("X-Agent-Context"));
    api(ok(ANSWER)).ask(question, null);
    ManageApiTest.FakeTransport v = ok(ANSWER);
    api(v).ask(question);
    assertFalse(v.last().headers.containsKey("X-Agent-Context"));
  }

  @Test
  public void contextIsCappedAt2000CharactersAtAWord() throws Exception {
    StringBuilder doc = new StringBuilder();
    while (doc.length() < 2600) doc.append("şeker ").append("😀 ");
    ManageApiTest.FakeTransport t = ok(ANSWER);
    api(t).ask("Ne yazıyor?", doc.toString());
    String ctx = serverDecode(t.last().headers.get("X-Agent-Context"));
    assertTrue(ctx.codePointCount(0, ctx.length()) <= AgentApi.MAX_CONTEXT_CHARS);
    assertTrue(ctx.endsWith("…"));
    assertFalse(ctx.contains("  "));
    assertEquals(2000, AgentApi.MAX_CONTEXT_CHARS);
    StringBuilder exact = new StringBuilder();
    while (exact.codePointCount(0, exact.length()) < AgentApi.MAX_CONTEXT_CHARS) exact.append('a');
    assertEquals(exact.toString(), AgentApi.cleanContext(exact.toString()));
    // The question keeps its own limit; the context does not shorten or lengthen it.
    StringBuilder q = new StringBuilder();
    while (q.length() < 301) q.append('s');
    expect(AgentApi.Failure.INPUT, () -> api(new ManageApiTest.FakeTransport()).ask(q.toString(), "metin"));
  }

  @Test
  public void percentEncodingRoundTripsTurkishAndSymbols() {
    for (String text :
        new String[] {
          "Şu an saat kaç?", "100% emin misin", "a+b=c & d", "ığüşöç İĞÜŞÖÇ", "emoji 😀 de olur",
          "evet"
        }) {
      String enc = AgentApi.percentEncode(text);
      assertTrue(enc, enc.matches("[A-Za-z0-9._~%-]*"));
      assertEquals(text, serverDecode(enc));
    }
    assertEquals("a%20b", AgentApi.percentEncode("a b")); // never '+', the server uses unquote
    assertEquals("%C5%9E", AgentApi.percentEncode("Ş"));
  }

  @Test
  public void textLimitsCountCodePointsLikeTheServer() throws Exception {
    StringBuilder max = new StringBuilder();
    for (int i = 0; i < 300; i++) max.append(i % 2 == 0 ? 'ş' : '😀');
    assertEquals(300, AgentApi.cleanText(max.toString()).codePointCount(0, AgentApi.cleanText(max.toString()).length()));
    try {
      AgentApi.cleanText(max + "a");
      fail();
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage().contains("300"));
    }
    ManageApiTest.FakeTransport t = new ManageApiTest.FakeTransport();
    for (String bad : new String[] {"", "   ", "\n\t", null}) {
      try {
        api(t).ask(bad);
        fail();
      } catch (AgentApi.AgentException e) {
        assertEquals(AgentApi.Failure.INPUT, e.failure);
      }
    }
    assertTrue("nothing sent", t.sent.isEmpty());
    assertEquals("a b c", AgentApi.cleanText("a\u0000b\u007Fc"));
  }

  @Test
  public void voiceRequestSendsPcmAndWipesIt() throws Exception {
    ManageApiTest.FakeTransport t = ok(ANSWER);
    byte[] pcm = new byte[16000 * 2]; // 1 s
    Arrays.fill(pcm, (byte) 3);
    AgentApi.Answer a = api(t).listen(pcm);
    ManageApiTest.Sent s = t.last();
    assertEquals("audio/L16;rate=16000;channels=1", s.headers.get("Content-Type"));
    assertFalse(s.headers.containsKey("X-Agent-Text"));
    assertEquals("application/json", s.headers.get("Accept"));
    assertEquals(32000, s.original.length);
    for (byte b : pcm) assertEquals("the audio is wiped after sending", 0, b);
    assertEquals("okunmamış mailim var mı", a.transcript);
  }

  @Test
  public void voiceSizeLimitsAreCheckedBeforeSending() throws Exception {
    ManageApiTest.FakeTransport t = new ManageApiTest.FakeTransport();
    AgentApi c = api(t);
    expect(AgentApi.Failure.TOO_SHORT, () -> c.listen(new byte[Pcm.MIN_BYTES - 2]));
    expect(AgentApi.Failure.TOO_SHORT, () -> c.listen(null));
    expect(AgentApi.Failure.TOO_LONG, () -> c.listen(new byte[Pcm.MAX_BYTES + 2]));
    expect(AgentApi.Failure.PROTOCOL, () -> c.listen(new byte[Pcm.MIN_BYTES + 1]));
    assertTrue(t.sent.isEmpty());
    // The exact bounds pass.
    ok(ANSWER);
    assertNotNull(api(ok(ANSWER)).listen(new byte[Pcm.MIN_BYTES]));
    assertNotNull(api(ok(ANSWER)).listen(new byte[Pcm.MAX_BYTES]));
  }

  @Test
  public void parsesActionsAndConfirmation() throws Exception {
    AgentApi.Answer a =
        api(ok("{\"transcript\":\"ali'ye mail at yarın gelemiyorum\",\"speech\":\"Ali'ye şu maili"
                + " göndereyim mi: Yarın gelemiyorum. Evet ya da hayır de.\",\"actions\":[],"
                + "\"turn\":null,\"source\":\"fast\",\"intent\":\"confirm_tool\"}"))
            .ask("Ali'ye mail at: yarın gelemiyorum");
    assertTrue(a.asksConfirmation());

    AgentApi.Answer b =
        api(ok("{\"transcript\":\"sesi aç ve son kullanma tarihine bak\",\"speech\":\"Ses açıldı.\","
                + "\"actions\":[{\"name\":\"volume\",\"value\":\"up\"},{\"name\":\"look\",\"value\":null},"
                + "{\"name\":\"remind\",\"value\":\"30\"},{\"name\":\"BAD\",\"value\":null},"
                + "{\"name\":\"rate\",\"value\":\"x y\"},{\"name\":\"tooolongactionname\",\"value\":null}],"
                + "\"turn\":\"0123456789abcdef0123456789abcdef\",\"source\":\"fast\",\"intent\":\"ask_expiry\"}"))
            .ask("x");
    assertEquals("[volume=up, look, remind=30]", b.actions.toString());
    assertTrue(b.has("look"));
    assertEquals("up", b.value("volume"));
    assertNull(b.value("sos"));
    assertEquals("0123456789abcdef0123456789abcdef", b.turn);

    // Only an action, no speech ("oku").
    AgentApi.Answer c =
        api(ok("{\"transcript\":\"oku\",\"speech\":\"\",\"actions\":[{\"name\":\"read\",\"value\":null}],"
                + "\"turn\":null,\"source\":\"fast\",\"intent\":\"read\"}"))
            .ask("oku");
    assertEquals("", c.speech);
    assertTrue(c.has("read"));
    assertEquals("", c.turn);
  }

  @Test
  public void atMostEightActions() throws Exception {
    StringBuilder j = new StringBuilder("{\"speech\":\"x\",\"actions\":[");
    for (int i = 0; i < 12; i++) j.append(i == 0 ? "" : ",").append("{\"name\":\"stop\",\"value\":null}");
    j.append("]}");
    assertEquals(8, api(ok(j.toString())).ask("x").actions.size());
  }

  @Test
  public void errorMapping() throws Exception {
    Object[][] cases = {
      {401, "{\"error\":\"authorization\"}", AgentApi.Failure.TOKEN},
      {403, null, AgentApi.Failure.TOKEN},
      {404, "{\"error\":\"not_found\"}", AgentApi.Failure.MISSING},
      {400, "{\"error\":\"agent_text\"}", AgentApi.Failure.INPUT},
      {400, "{\"error\":\"audio_short\"}", AgentApi.Failure.TOO_SHORT},
      {413, "{\"error\":\"audio_long\"}", AgentApi.Failure.TOO_LONG},
      {413, "{\"error\":\"length\"}", AgentApi.Failure.TOO_LONG},
      {415, "{\"error\":\"audio_required\"}", AgentApi.Failure.PROTOCOL},
      {400, "{\"error\":\"request_id\"}", AgentApi.Failure.PROTOCOL},
      {503, "{\"error\":\"stt_unavailable\"}", AgentApi.Failure.NO_SPEECH_RECOGNITION},
      {503, "{\"error\":\"busy\"}", AgentApi.Failure.BUSY},
      {429, null, AgentApi.Failure.BUSY},
      {503, "{\"error\":\"engine\"}", AgentApi.Failure.SERVER},
      {500, "boom", AgentApi.Failure.SERVER},
      {302, null, AgentApi.Failure.SERVER},
    };
    for (Object[] c : cases) {
      ManageApiTest.FakeTransport t = new ManageApiTest.FakeTransport().reply((Integer) c[0], (String) c[1]);
      try {
        api(t).ask("saat kaç");
        fail(String.valueOf(c[0]));
      } catch (AgentApi.AgentException e) {
        assertEquals(c[0] + " " + c[1], c[2], e.failure);
        assertFalse(e.getMessage().contains(TOKEN));
        assertTrue(e.getMessage().endsWith("."));
      }
    }
  }

  /** token_guard.py: up to 60 s, so not "a few seconds"; asked once only. */
  @Test
  public void tooOftenSaysHowLongToWait() throws Exception {
    ManageApiTest.FakeTransport t =
        new ManageApiTest.FakeTransport()
            .reply(429, "{\"ok\":false,\"error\":\"rate_limited\",\"retry_after\":60}", "60")
            .reply(429, null, "16");
    for (int wait : new int[] {60, 16}) {
      try {
        api(t).ask("saat kaç");
        fail();
      } catch (AgentApi.AgentException e) {
        assertEquals(AgentApi.Failure.BUSY, e.failure);
        assertEquals("Çok sık denendi. " + wait + " saniye sonra yeniden dene.", e.getMessage());
      }
    }
  }

  @Test
  public void oldServerSendingMp3IsABadReply() throws Exception {
    ManageApiTest.FakeTransport t = new ManageApiTest.FakeTransport();
    t.replies.add(new HttpsClient.Reply(200, new byte[] {(byte) 0xFF, (byte) 0xFB, 0x10, 0x00}));
    expect(AgentApi.Failure.BAD_REPLY, () -> api(t).ask("saat kaç"));
    expect(AgentApi.Failure.BAD_REPLY, () -> api(ok("[1,2]")).ask("saat kaç"));
    expect(AgentApi.Failure.BAD_REPLY, () -> api(ok("{\"ok\":true}")).ask("saat kaç"));
  }

  @Test
  public void networkAndCertificateFailures() throws Exception {
    expect(
        AgentApi.Failure.NETWORK,
        () -> api(new ManageApiTest.FakeTransport().fail(new IOException("timeout"))).ask("x"));
    SSLHandshakeException cert = new SSLHandshakeException("bad");
    cert.initCause(new java.security.cert.CertificateException("untrusted"));
    expect(AgentApi.Failure.CERTIFICATE, () -> api(new ManageApiTest.FakeTransport().fail(cert)).ask("x"));
    expect(
        AgentApi.Failure.BAD_REPLY,
        () -> api(new ManageApiTest.FakeTransport().fail(new HttpsClient.ReplyTooLarge())).ask("x"));
  }

  @Test
  public void addressAndTokenAreCheckedAndProfileIsOptional() throws Exception {
    try {
      new AgentApi("http://rehber.ornek.org", TOKEN, null, new ManageApiTest.FakeTransport());
      fail();
    } catch (IllegalArgumentException expected) {
    }
    try {
      new AgentApi(URL, "short", null, new ManageApiTest.FakeTransport());
      fail();
    } catch (IllegalArgumentException expected) {
    }
    ManageApiTest.FakeTransport t = ok(ANSWER);
    new AgentApi(URL + "/", TOKEN, "Bad Profile!", t, new Random(1)).ask("x");
    assertFalse(t.last().headers.containsKey("X-Profile"));
    assertEquals(URL + "/v1/agent", t.last().url);
  }

  @Test
  public void typedYesWords() {
    for (String y : new String[] {"evet", "Evet.", " EVET ", "tamam", "olur", "onaylıyorum", "Evet, gönder"})
      assertTrue(y, AgentApi.isYesWord(y));
    for (String n : new String[] {"hayır", "evet ama yarın", "", null, "saat kaç"})
      assertFalse(String.valueOf(n), AgentApi.isYesWord(n));
  }

  private interface Body {
    void run() throws Exception;
  }

  private static void expect(AgentApi.Failure f, Body b) throws Exception {
    try {
      b.run();
      fail("expected " + f);
    } catch (AgentApi.AgentException e) {
      assertEquals(f, e.failure);
    }
  }
}
