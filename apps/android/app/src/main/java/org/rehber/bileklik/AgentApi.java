package org.rehber.bileklik;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;

/**
 * Client of the server assistant, {@code POST /v1/agent} (docs/architecture/TELEFONSUZ_AJAN.md
 * §4.1): the same assistant, memory (§4.13) and connectors (§4.14) the wristband uses, asked from
 * the phone. Pure Java over {@link HttpsClient.Transport}.
 *
 * <p>Two request forms: a typed question in {@code X-Agent-Text} (percent-encoded UTF-8, at most
 * 300 characters, empty body), optionally with a shared document's excerpt in its own header
 * {@code X-Agent-Context} (same encoding, at most 2000 characters; the server treats it as data
 * only, never as the user's words), or the user's voice as {@code audio/L16;rate=16000;channels=1}
 * (16-bit little-endian mono PCM, 0.3–15 s). Always {@code Accept: application/json}, so the reply
 * is {@code {transcript, speech, actions:[{name,value}], turn, source, intent}} and the phone speaks
 * it with its own TTS. The audio buffer is wiped once sent; no image is ever part of a request.
 * Every failure is an {@link AgentException} whose message is a speakable Turkish sentence without
 * the token.
 */
final class AgentApi {
  static final String PATH = "/v1/agent";
  static final String AUDIO_TYPE = "audio/L16;rate=16000;channels=1";
  static final String JSON = "application/json";
  static final String HEADER_TEXT = "X-Agent-Text", HEADER_CONTEXT = "X-Agent-Context";
  static final int MAX_TEXT_CHARS = 300, MAX_CONTEXT_CHARS = 2000;
  /** The assistant may log in to mail or calendar and run the local model: it gets time. */
  static final int READ_TIMEOUT_MS = 35_000;
  /** §5 grammar: at most 8 actions, names {@code [a-z]{1,12}}, values {@code [a-z0-9+-]{0,16}}. */
  static final int MAX_ACTIONS = 8;

  enum Failure {
    /** No answer: offline, DNS, timeout, refused. */
    NETWORK,
    /** TLS: the server's certificate is not trusted. */
    CERTIFICATE,
    /** 401 / 403. */
    TOKEN,
    /** 404: the server does not know {@code /v1/agent}. */
    MISSING,
    /** 503 busy (one question at a time on the server) or 429 after too many wrong tokens. */
    BUSY,
    /** 503 stt_unavailable: speech recognition is not installed on the server. */
    NO_SPEECH_RECOGNITION,
    /** Recording shorter than 0.3 s (checked here, or the server's audio_short). */
    TOO_SHORT,
    /** Recording longer than 15 s, or 413. */
    TOO_LONG,
    /** The typed question is empty or too long; nothing was sent. */
    INPUT,
    /** 400 / 415 about the request form: app and server disagree. */
    PROTOCOL,
    /** 5xx, redirects and other statuses. */
    SERVER,
    /** 200 with something that is not the JSON answer (an older server sends MP3). */
    BAD_REPLY
  }

  /** A failed question. {@link #getMessage()} is the sentence to show and say. */
  static final class AgentException extends Exception {
    final Failure failure;
    final int http;
    /** The server's short {@code error} code, or null. */
    final String code;

    AgentException(Failure failure, int http, String code, String message) {
      super(message);
      this.failure = failure;
      this.http = http;
      this.code = code;
    }
  }

  /** One §5 action: {@code name} or {@code name=value} ({@code value} "" when none). */
  static final class Action {
    final String name, value;

    Action(String name, String value) {
      this.name = name;
      this.value = value == null ? "" : value;
    }

    @Override
    public String toString() {
      return value.isEmpty() ? name : name + "=" + value;
    }
  }

  /** The assistant's answer. */
  static final class Answer {
    /** What the server heard (voice) or the typed text as the server cleaned it; may be "". */
    final String transcript;
    /** The sentence to say; "" when the answer is only an action (for example "oku"). */
    final String speech;
    final List<Action> actions;
    final String turn, source, intent;

    Answer(String transcript, String speech, List<Action> actions, String turn, String source, String intent) {
      this.transcript = transcript == null ? "" : transcript;
      this.speech = speech == null ? "" : speech;
      this.actions = Collections.unmodifiableList(new ArrayList<>(actions));
      this.turn = turn == null ? "" : turn;
      this.source = source == null ? "" : source;
      this.intent = intent == null ? "" : intent;
    }

    /**
     * The server waits for a spoken, explicit "evet" (sending mail, calendar changes, forgetting,
     * SOS …): its intent starts with {@code confirm_}.
     */
    boolean asksConfirmation() {
      return intent.startsWith("confirm_");
    }

    boolean has(String name) {
      for (Action a : actions) if (a.name.equals(name)) return true;
      return false;
    }

    /** The value of the first action {@code name}, or null. */
    String value(String name) {
      for (Action a : actions) if (a.name.equals(name)) return a.value;
      return null;
    }
  }

  // ---- Client --------------------------------------------------------------------------------

  private final String baseUrl, token, profile;
  private final HttpsClient.Transport transport;
  private final Random ids;

  /**
   * {@code baseUrl} and {@code token} are checked as {@link ServerVault} checks them; {@code
   * profile} is the server's profile name ({@link UserProfile#apiCode}) or null.
   */
  AgentApi(String baseUrl, String token, String profile, HttpsClient.Transport transport, Random ids) {
    this.baseUrl = ServerVault.checkBaseUrl(baseUrl);
    byte[] t = ServerVault.checkToken(token);
    Arrays.fill(t, (byte) 0);
    this.token = token.trim();
    this.profile = profile == null || !profile.matches("[a-z]{1,16}") ? null : profile;
    this.transport = transport;
    this.ids = ids;
  }

  AgentApi(String baseUrl, String token, String profile, HttpsClient.Transport transport) {
    this(baseUrl, token, profile, transport, new SecureRandom());
  }

  String baseUrl() {
    return baseUrl;
  }

  private Map<String, String> commonHeaders() {
    Map<String, String> h = new LinkedHashMap<>();
    h.put("Authorization", "Bearer " + token);
    h.put(OcrServiceContract.HEADER_REQUEST_ID, HttpsClient.newRequestId(ids));
    h.put("Accept", JSON);
    if (profile != null) h.put(OcrServiceContract.HEADER_PROFILE, profile);
    return h;
  }

  /** A typed question: no body, the text percent-encoded in {@code X-Agent-Text}. */
  HttpsClient.Request textRequest(String text) throws AgentException {
    return textRequest(text, null);
  }

  /**
   * A typed question about a shared text: {@code X-Agent-Text} carries ONLY the question;
   * {@code context} (an excerpt of the document) goes in {@code X-Agent-Context}, so words in the
   * document can never be taken for the user's command. Null or blank context: no header.
   */
  HttpsClient.Request textRequest(String text, String context) throws AgentException {
    String clean;
    try {
      clean = cleanText(text);
    } catch (IllegalArgumentException e) {
      throw new AgentException(Failure.INPUT, 0, null, e.getMessage());
    }
    Map<String, String> h = commonHeaders();
    h.put(HEADER_TEXT, percentEncode(clean));
    String data = cleanContext(context);
    if (!data.isEmpty()) h.put(HEADER_CONTEXT, percentEncode(data));
    return new HttpsClient.Request(baseUrl + PATH, h, new byte[0]);
  }

  /** A spoken question: the PCM itself (not copied; {@link #listen} wipes it after sending). */
  HttpsClient.Request voiceRequest(byte[] pcm) throws AgentException {
    if (pcm == null || pcm.length < Pcm.MIN_BYTES)
      throw new AgentException(Failure.TOO_SHORT, 0, null, tooShortText());
    if (pcm.length > Pcm.MAX_BYTES) throw new AgentException(Failure.TOO_LONG, 0, null, tooLongText());
    if (pcm.length % Pcm.BYTES_PER_SAMPLE != 0)
      throw new AgentException(Failure.PROTOCOL, 0, null, "Ses kaydı bozuk geldi. Yeniden konuş.");
    Map<String, String> h = commonHeaders();
    h.put("Content-Type", AUDIO_TYPE);
    return new HttpsClient.Request(baseUrl + PATH, h, pcm);
  }

  /** Asks with typed text. */
  Answer ask(String text) throws AgentException {
    return send(textRequest(text, null));
  }

  /** Asks with typed text about a shared document ({@code context}: its excerpt, data only). */
  Answer ask(String text, String context) throws AgentException {
    return send(textRequest(text, context));
  }

  /** Asks with the user's voice; {@code pcm} is zeroed afterwards, whatever happens. */
  Answer listen(byte[] pcm) throws AgentException {
    try {
      return send(voiceRequest(pcm));
    } finally {
      if (pcm != null) Arrays.fill(pcm, (byte) 0);
    }
  }

  private Answer send(HttpsClient.Request r) throws AgentException {
    HttpsClient.Reply reply;
    try {
      reply = transport.post(r.url, r.headers, r.body, READ_TIMEOUT_MS);
    } catch (HttpsClient.ReplyTooLarge e) {
      throw new AgentException(Failure.BAD_REPLY, 0, null, "Sunucunun cevabı çok büyük geldi.");
    } catch (IOException | RuntimeException e) {
      if (HttpsClient.isCertificateFailure(e))
        throw new AgentException(
            Failure.CERTIFICATE, 0, null,
            "Sunucunun sertifikası doğrulanamadı. Adresin doğru olduğunu ve sunucunun geçerli bir"
                + " sertifika kullandığını kontrol et.");
      throw new AgentException(
          Failure.NETWORK, 0, null,
          "Sunucuya ulaşılamadı. Telefonun internete bağlı olduğunu ve sunucunun açık olduğunu"
              + " kontrol et.");
    }
    return parseAnswer(reply);
  }

  // ---- Input ---------------------------------------------------------------------------------

  /**
   * The typed question as the server accepts it: control characters and runs of white space become
   * one space; 1–300 characters (Unicode code points, as the server counts them).
   */
  static String cleanText(String raw) {
    StringBuilder b = new StringBuilder(raw == null ? 0 : raw.length());
    if (raw != null)
      for (int i = 0; i < raw.length(); i++) {
        char c = raw.charAt(i);
        b.append(Character.isISOControl(c) || Character.isWhitespace(c) ? ' ' : c);
      }
    String s = b.toString().replaceAll(" +", " ").trim();
    if (s.isEmpty()) throw new IllegalArgumentException("Sorunu yaz ya da Konuş düğmesiyle söyle.");
    int n = s.codePointCount(0, s.length());
    if (n > MAX_TEXT_CHARS)
      throw new IllegalArgumentException(
          "Soru en çok " + MAX_TEXT_CHARS + " harf olabilir; şu an " + n + ". Kısaltıp yeniden gönder.");
    return s;
  }

  /**
   * The document excerpt as {@code X-Agent-Context} takes it: control characters and white space
   * runs become one space; at most {@link #MAX_CONTEXT_CHARS} code points, cut at a word ("…"); ""
   * when there is nothing.
   */
  static String cleanContext(String raw) {
    if (raw == null) return "";
    StringBuilder b = new StringBuilder(Math.min(raw.length(), MAX_CONTEXT_CHARS * 2));
    for (int i = 0; i < raw.length(); i++) {
      char c = raw.charAt(i);
      b.append(Character.isISOControl(c) || Character.isWhitespace(c) ? ' ' : c);
    }
    String s = b.toString().replaceAll(" +", " ").trim();
    if (s.codePointCount(0, s.length()) <= MAX_CONTEXT_CHARS) return s;
    int end = s.offsetByCodePoints(0, MAX_CONTEXT_CHARS - 1);
    int space = s.lastIndexOf(' ', end);
    if (space > MAX_CONTEXT_CHARS / 2) end = space;
    return s.substring(0, end).trim() + "…";
  }

  /** RFC 3986 percent-encoding of the UTF-8 bytes; only unreserved ASCII stays as it is. */
  static String percentEncode(String text) {
    byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
    StringBuilder out = new StringBuilder(bytes.length * 3);
    for (byte x : bytes) {
      int c = x & 0xFF;
      boolean unreserved =
          (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')
              || c == '-' || c == '.' || c == '_' || c == '~';
      if (unreserved) out.append((char) c);
      else out.append('%').append(String.format(Locale.ROOT, "%02X", c));
    }
    return out.toString();
  }

  /** A typed "evet" (or "tamam", "olur" …): the server will not take it as a confirmation. */
  static boolean isYesWord(String typed) {
    if (typed == null) return false;
    String s =
        typed.toLowerCase(Locale.forLanguageTag("tr-TR")).replaceAll("[^a-zçğıöşü ]", " ").replaceAll(" +", " ").trim();
    switch (s) {
      case "evet":
      case "evet gönder":
      case "evet onaylıyorum":
      case "tamam":
      case "olur":
      case "onayla":
      case "onaylıyorum":
      case "gönder":
        return true;
      default:
        return false;
    }
  }

  static String tooShortText() {
    return "Kayıt çok kısa. Konuş düğmesine basıp en az yarım saniye konuş.";
  }

  static String tooLongText() {
    return "Kayıt çok uzun. En çok 15 saniye konuş.";
  }

  // ---- Replies -------------------------------------------------------------------------------

  static Answer parseAnswer(HttpsClient.Reply reply) throws AgentException {
    int code = reply.code;
    Map<String, Object> json = object(reply.body);
    String err = json == null ? null : ManageApi.str(json, "error");
    if (code == 200) {
      if (json == null || !(json.get("speech") instanceof String) && !json.containsKey("actions"))
        throw new AgentException(
            Failure.BAD_REPLY, code, null,
            "Sunucudan anlaşılmayan cevap geldi. Sunucu sürümü bu uygulamayla uyumlu olmayabilir.");
      return new Answer(
          ManageApi.str(json, "transcript"),
          clip(ManageApi.str(json, "speech")),
          actionsOf(ManageApi.list(json, "actions")),
          ManageApi.str(json, "turn"),
          ManageApi.str(json, "source"),
          ManageApi.str(json, "intent"));
    }
    if (code == 429)
      throw new AgentException(
          Failure.BUSY, code, err, ManageApi.tooOften(ManageApi.retryAfter(json, reply.retryAfter)));
    throw errorFor(code, err);
  }

  /** The exception for a non-200 status and the server's {@code error} code. */
  static AgentException errorFor(int code, String err) {
    if (code == 401 || code == 403)
      return new AgentException(
          Failure.TOKEN, code, err,
          "Belirteç geçersiz: sunucu bu telefonun belirtecini kabul etmedi. Asistan ve hesaplar"
              + " ekranından sunucuya yeniden bağlan.");
    if (code == 404)
      return new AgentException(
          Failure.MISSING, code, err,
          "Bu sunucu asistan sorularını bilmiyor. Sunucuyu güncelle.");
    if (code == 413 || "audio_long".equals(err))
      return new AgentException(Failure.TOO_LONG, code, err, tooLongText());
    if ("audio_short".equals(err)) return new AgentException(Failure.TOO_SHORT, code, err, tooShortText());
    if (code == 503 && "stt_unavailable".equals(err))
      return new AgentException(
          Failure.NO_SPEECH_RECOGNITION, code, err,
          "Sunucuda konuşma tanıma kurulu değil. Soruyu yazarak sorabilirsin.");
    if (code == 503 && "busy".equals(err))
      return new AgentException(
          Failure.BUSY, code, err,
          "Asistan şu an başka bir soruyu cevaplıyor. Birkaç saniye sonra yeniden dene.");
    if (code == 400 && "agent_text".equals(err))
      return new AgentException(
          Failure.INPUT, code, err,
          "Sunucu yazılan soruyu kabul etmedi: en çok 300 harf olmalı. Kısaltıp yeniden gönder.");
    if (code == 400 || code == 411 || code == 415)
      return new AgentException(
          Failure.PROTOCOL, code, err,
          "Uygulama ile sunucu anlaşamadı (kod " + code + (err == null ? "" : ", " + safeCode(err))
              + "). Uygulamayı ya da sunucuyu güncelle.");
    if (code >= 300 && code < 400)
      return new AgentException(
          Failure.SERVER, code, err, "Sunucu başka bir adrese yönlendirdi. Sunucu adresini kontrol et.");
    if (code >= 500)
      return new AgentException(
          Failure.SERVER, code, err, "Sunucu hata verdi (kod " + code + "). Biraz sonra yeniden dene.");
    return new AgentException(
        Failure.SERVER, code, err, "Sunucudan beklenmeyen cevap geldi (kod " + code + ").");
  }

  /** Only short ASCII codes are repeated to the user. */
  private static String safeCode(String err) {
    return err.matches("[a-z_]{1,32}") ? err : "?";
  }

  /** Valid §5 actions only, at most {@link #MAX_ACTIONS}; anything else is skipped. */
  static List<Action> actionsOf(List<Object> raw) {
    List<Action> out = new ArrayList<>();
    if (raw == null) return out;
    for (Object o : raw) {
      if (out.size() >= MAX_ACTIONS) break;
      if (!(o instanceof Map)) continue;
      Map<?, ?> m = (Map<?, ?>) o;
      Object n = m.get("name"), v = m.get("value");
      if (!(n instanceof String) || !((String) n).matches("[a-z]{1,12}")) continue;
      String value = v instanceof String ? (String) v : "";
      if (v instanceof Double) {
        double d = (Double) v;
        value = d == Math.rint(d) ? String.valueOf((long) d) : "";
      }
      if (!value.matches("[a-z0-9+-]{0,16}")) continue;
      out.add(new Action((String) n, value));
    }
    return out;
  }

  private static String clip(String s) {
    if (s == null) return "";
    String t = s.trim();
    return t.length() <= 4000 ? t : t.substring(0, 4000) + "…";
  }

  @SuppressWarnings("unchecked")
  private static Map<String, Object> object(byte[] body) {
    if (body == null || body.length == 0) return null;
    try {
      Object v = MiniJson.parse(new String(body, StandardCharsets.UTF_8));
      return v instanceof Map ? (Map<String, Object>) v : null;
    } catch (MiniJson.ParseException | RuntimeException e) {
      return null;
    }
  }
}
