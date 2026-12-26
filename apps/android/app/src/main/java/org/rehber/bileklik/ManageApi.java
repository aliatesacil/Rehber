package org.rehber.bileklik;

import java.io.IOException;
import java.net.URI;
import java.net.URISyntaxException;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;

/**
 * Client of the server's management endpoints, {@code /v1/manage/*}
 * (docs/architecture/TELEFONSUZ_AJAN.md §4.15): status, long-term memory (§4.13), standing
 * instructions (§4.11), connectors (§4.14) and "forget the conversation". Pure Java over an
 * injectable {@link HttpsClient.Transport} ({@link HttpsClient.HttpsTransport} on the phone, a fake
 * in tests).
 *
 * <p>Wire rules (as the server implements them): POST, HTTPS only, {@code Authorization: Bearer
 * <token>}, {@code X-Request-Id} of 32 lowercase hex digits, {@code Content-Type: application/json},
 * body of at most 8192 bytes ({@code {}} when empty), timeouts of at most 10 s, no redirects.
 * Protocol errors come as HTTP statuses (401, 400 with {@code error} and maybe {@code field}, 404
 * {@code endpoint} when management is off, 411, 413, 415, 429 with {@code retry_after}, 500);
 * a valid request that fails logically is HTTP 200 {@code {ok:false, error, speech}}. Every
 * failure here is an {@link ApiException} whose message is speakable Turkish (the server's {@code
 * speech} when it sent one) and never contains the token or a password. No request has an image
 * field: camera data is never sent.
 */
final class ManageApi {
  static final String STATUS = "/v1/manage/status", MEMORY = "/v1/manage/memory",
      INSTRUCTIONS = "/v1/manage/instructions", CONNECTORS = "/v1/manage/connectors",
      FORGET = "/v1/manage/forget";
  static final String CONTENT_TYPE = "application/json";
  static final int CONNECT_TIMEOUT_MS = HttpsClient.CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS = 10_000;
  /**
   * Connector changes and tests make the server log in to the user's mail/calendar/weather
   * service (several round trips): the phone waits longer for those so a slow but successful save
   * is not reported as "unreachable".
   */
  static final int CONNECTOR_WRITE_TIMEOUT_MS = 45_000;
  static final int MAX_BODY_BYTES = 8192, MAX_REPLY_BYTES = HttpsClient.MAX_REPLY_BYTES;
  static final int MAX_MEMORY_CHARS = 200, MAX_INSTRUCTION_CHARS = 160, MAX_PLACE_CHARS = 80,
      MAX_USER_CHARS = 254, MAX_PASSWORD_CHARS = 256, MAX_CALDAV_URL = 300;
  /** Used when a 429 carries no usable wait time. */
  static final int DEFAULT_RETRY_AFTER_S = 60, MAX_RETRY_AFTER_S = 600;
  /** Connector services in the status reply, in display order. */
  static final List<String> SERVICES =
      Collections.unmodifiableList(Arrays.asList("mail", "calendar", "contacts", "weather"));
  static final List<String> REVOKE_NAMES =
      Collections.unmodifiableList(Arrays.asList("google", "imap", "caldav", "weather"));
  /** The only consent address the phone opens: Google's OAuth 2.0 page (query allowed). */
  static final String GOOGLE_AUTH_HOST = "accounts.google.com", GOOGLE_AUTH_PATH = "/o/oauth2/v2/auth";

  // ---- Transport ------------------------------------------------------------------------------
  // HttpsClient.Transport / Reply / Request: shared with AgentApi (the app's only network code).

  enum Failure {
    /** No answer: offline, DNS, timeout, refused. */
    NETWORK,
    /** TLS: the server's certificate is not trusted. */
    CERTIFICATE,
    /** 401 / 403: the token is not accepted. */
    TOKEN,
    /** 404: management is off ({@code REHBER_MANAGE=0}) or the server is older than §4.15. */
    DISABLED,
    /** 429: too many changes or wrong tokens; {@link ApiException#retryAfter} says how long to wait. */
    RATE_LIMITED,
    /** HTTP 200 {@code ok:false} or a 4xx about the content: the server said no, with a reason. */
    REFUSED,
    /** 400 {@code request_id|bad_json|incomplete|bad_op}, 411, 415: app and server disagree. */
    PROTOCOL,
    /** 5xx, redirects and other statuses. */
    SERVER,
    /** A reply that is not the expected JSON. */
    BAD_REPLY,
    /** Checked on the phone before sending (or 413): nothing (more) was sent. */
    INPUT
  }

  /** A failed call. {@link #getMessage()} is the sentence to show and say. */
  static final class ApiException extends Exception {
    final Failure failure;
    /** HTTP status, 0 when none arrived. */
    final int http;
    /** The server's short error code ({@code not_configured}, {@code blocked} …), or null. */
    final String code;
    /** 400 {@code bad_field}: which request field ({@code host}, {@code text} …), or null. */
    final String field;
    /** 429: seconds to wait before the next change; 0 otherwise. */
    final int retryAfter;
    /**
     * not_configured: how to fix it ({@code hint}), the reason code and the redirect address;
     * bad_field: the reason ({@code private}, {@code imap_port} …).
     */
    final String hint, reason, redirectUri;

    ApiException(Failure failure, int http, String code, String message) {
      this(failure, http, code, message, null, 0, null);
    }

    ApiException(
        Failure failure, int http, String code, String message, String field, int retryAfter,
        Map<String, Object> json) {
      super(message);
      this.failure = failure;
      this.http = http;
      this.code = code;
      this.field = field;
      this.retryAfter = retryAfter;
      this.hint = json == null ? null : nonEmpty(str(json, "hint"));
      this.reason = json == null ? null : nonEmpty(str(json, "reason"));
      this.redirectUri = json == null ? null : nonEmpty(str(json, "redirect_uri"));
    }
  }

  // ---- Results -------------------------------------------------------------------------------

  static final class Connector {
    final String name, backend, account;
    final boolean configured;
    /** False: saved on the server, but the server's REHBER_CONNECTORS does not list it. */
    final Boolean enabled;

    Connector(String name, boolean configured, String backend, String account, Boolean enabled) {
      this.name = name;
      this.configured = configured;
      this.backend = backend == null ? "" : backend;
      this.account = account == null ? "" : account;
      this.enabled = enabled;
    }

    /** "E-posta: bağlı, Google" / "…, IMAP, a***@ornek.com" — accounts arrive masked. */
    String describe() {
      StringBuilder s = new StringBuilder(serviceLabel(name)).append(": ");
      if (!configured) return s.append("bağlı değil").toString();
      s.append("bağlı");
      String b = backendLabel(backend);
      if (!b.isEmpty()) s.append(", ").append(b);
      if (!account.isEmpty()) s.append(", ").append(account);
      if (Boolean.FALSE.equals(enabled)) s.append(". ").append(notEnabledText(name));
      return s.toString();
    }

    boolean isGoogle() {
      return configured && backendLabel(backend).equals("Google");
    }
  }

  /** {@code enabled:false}: the account is stored but the server owner has not switched it on. */
  static String notEnabledText(String service) {
    return "Kayıtlı ama sunucuda kapalı: sunucunun sahibi REHBER_CONNECTORS ayarına “"
        + (service == null ? "" : service)
        + "” eklemeli.";
  }

  /** Connector states and whether Google can be connected from the phone on this server. */
  static final class Connectors {
    final Map<String, Connector> byService;
    /** {@code google_start} of {@code connectors status}; null when not sent. */
    final Boolean googleStart;

    Connectors(Map<String, Connector> byService, Boolean googleStart) {
      this.byService = byService;
      this.googleStart = googleStart;
    }
  }

  static final class Status {
    String version = "", model = "";
    Boolean modelOk, desk, autoMemory, live;
    Object stt, scene;
    final List<String> enabledConnectors = new ArrayList<>();
    final Map<String, Connector> connectors = new LinkedHashMap<>();
    int memoryItems = -1, instructionCount = -1;

    /** Lines for the status card. */
    List<String> lines() {
      List<String> out = new ArrayList<>();
      out.add("Yönetim sürümü: " + (version.isEmpty() ? "bilinmiyor" : version));
      String m = model.isEmpty() ? "bilinmiyor" : model;
      if (modelOk != null) m += modelOk ? " (hazır)" : " (çalışmıyor)";
      out.add("Yerel model: " + m);
      out.add("Konuşma tanıma: " + describe(stt));
      out.add("Sahne ve canlı bakış modeli: " + describe(scene));
      List<String> enabled = new ArrayList<>();
      for (String c : enabledConnectors) enabled.add(serviceLabel(c).toLowerCase(TR));
      out.add("Sunucuda açık bağlayıcılar: " + (enabled.isEmpty() ? "yok" : String.join(", ", enabled)));
      out.add("Canlı bakış: " + describe(live));
      out.add("Bilgisayar denetimi: " + describe(desk));
      out.add("Kendiliğinden hafıza: " + describe(autoMemory));
      if (memoryItems >= 0) out.add("Hafızada " + memoryItems + " madde");
      if (instructionCount >= 0) out.add("Kayıtlı talimat: " + instructionCount);
      return out;
    }

    /** Short spoken summary. */
    String speech() {
      StringBuilder s = new StringBuilder("Sunucu yanıt verdi.");
      if (modelOk != null) s.append(modelOk ? " Yerel model hazır." : " Yerel model çalışmıyor.");
      if (memoryItems >= 0) s.append(" Hafızada ").append(memoryItems).append(" madde.");
      if (instructionCount >= 0) s.append(" ").append(instructionCount).append(" talimat kayıtlı.");
      return s.toString();
    }
  }

  static final class MemoryItem {
    /** As the server sent it (a number); sent back unchanged to delete. */
    final Object id;
    final String text, created;

    MemoryItem(Object id, String text, String created) {
      this.id = id;
      this.text = text;
      this.created = created;
    }
  }

  static final class Instruction {
    /** 0-based position, what {@code delete} sends back. */
    final int index;
    final String text;

    Instruction(int index, String text) {
      this.index = index;
      this.text = text;
    }
  }

  /** A list reply and the server's sentence about the change ({@code speech}), if any. */
  static final class Listing<T> {
    final List<T> items;
    final String speech;

    Listing(List<T> items, String speech) {
      this.items = items;
      this.speech = speech;
    }
  }

  /** Answer of a connector change ({@code imap}, {@code caldav}, {@code weather}, {@code revoke}). */
  static final class Done {
    /** The server's {@code speech}, or null. */
    final String message;
    /** {@code service} (or {@code name} for revoke), {@code account}; may be null. */
    final String service, account;
    /** False: saved, but REHBER_CONNECTORS on the server does not list it. */
    final Boolean enabled;

    Done(String message, String service, String account, Boolean enabled) {
      this.message = message;
      this.service = service;
      this.account = account;
      this.enabled = enabled;
    }

    /** The sentence to say: the server's, else {@code fallback}; plus the "not enabled" notice. */
    String sentence(String fallback) {
      String s = message != null ? message : fallback;
      if (Boolean.FALSE.equals(enabled) && !s.contains("REHBER_CONNECTORS"))
        s += " " + notEnabledText(service);
      return s;
    }
  }

  // ---- Client --------------------------------------------------------------------------------

  private static final Locale TR = Locale.forLanguageTag("tr-TR");
  private final String baseUrl, token;
  private final HttpsClient.Transport transport;
  private final Random ids;

  /** {@code baseUrl} and {@code token} are checked as {@link ServerVault} checks them. */
  ManageApi(String baseUrl, String token, HttpsClient.Transport transport, Random ids) {
    this.baseUrl = ServerVault.checkBaseUrl(baseUrl);
    byte[] t = ServerVault.checkToken(token);
    Arrays.fill(t, (byte) 0);
    this.token = token.trim();
    this.transport = transport;
    this.ids = ids;
  }

  ManageApi(String baseUrl, String token, HttpsClient.Transport transport) {
    this(baseUrl, token, transport, new SecureRandom());
  }

  String baseUrl() {
    return baseUrl;
  }

  /** 32 lowercase hex digits, what the server's {@code X-Request-Id} check accepts. */
  static String newRequestId(Random random) {
    return HttpsClient.newRequestId(random);
  }

  HttpsClient.Request request(String path, Map<String, Object> body) throws ApiException {
    byte[] bytes = MiniJson.write(body).getBytes(StandardCharsets.UTF_8);
    if (bytes.length > MAX_BODY_BYTES) {
      Arrays.fill(bytes, (byte) 0);
      throw new ApiException(
          Failure.INPUT, 0, null, "Gönderilecek bilgi çok uzun. Kısaltıp yeniden dene.");
    }
    Map<String, String> h = new LinkedHashMap<>();
    h.put("Authorization", "Bearer " + token);
    h.put(OcrServiceContract.HEADER_REQUEST_ID, newRequestId(ids));
    h.put("Content-Type", CONTENT_TYPE);
    h.put("Accept", CONTENT_TYPE);
    return new HttpsClient.Request(baseUrl + path, h, bytes);
  }

  Map<String, Object> post(String path, Map<String, Object> body) throws ApiException {
    return post(path, body, READ_TIMEOUT_MS);
  }

  /** Sends and returns the reply object; the body (it may hold a password) is zeroed after. */
  Map<String, Object> post(String path, Map<String, Object> body, int readTimeoutMs)
      throws ApiException {
    HttpsClient.Request r = request(path, body);
    HttpsClient.Reply reply;
    try {
      reply = transport.post(r.url, r.headers, r.body, readTimeoutMs);
    } catch (HttpsClient.ReplyTooLarge e) {
      throw new ApiException(Failure.BAD_REPLY, 0, null, "Sunucunun cevabı çok büyük geldi.");
    } catch (IOException | RuntimeException e) {
      if (isCertificateFailure(e))
        throw new ApiException(
            Failure.CERTIFICATE, 0, null,
            "Sunucunun sertifikası doğrulanamadı. Adresin doğru olduğunu ve sunucunun geçerli bir"
                + " sertifika kullandığını kontrol et.");
      throw new ApiException(
          Failure.NETWORK, 0, null,
          "Sunucuya ulaşılamadı. Telefonun internete bağlı olduğunu ve sunucunun açık olduğunu"
              + " kontrol et.");
    } finally {
      Arrays.fill(r.body, (byte) 0);
    }
    return parseReply(reply);
  }

  /** See {@link HttpsClient#isCertificateFailure}. */
  static boolean isCertificateFailure(Throwable e) {
    return HttpsClient.isCertificateFailure(e);
  }

  // ---- Operations ----------------------------------------------------------------------------

  Status status() throws ApiException {
    return parseStatus(post(STATUS, new LinkedHashMap<>()));
  }

  Listing<MemoryItem> memoryList() throws ApiException {
    return parseMemory(post(MEMORY, op("list")));
  }

  Listing<MemoryItem> memoryAdd(String text) throws ApiException {
    Map<String, Object> b = op("add");
    b.put("text", input(() -> memoryText(text), "text"));
    return parseMemory(post(MEMORY, b));
  }

  Listing<MemoryItem> memoryDelete(Object id) throws ApiException {
    Map<String, Object> b = op("delete");
    b.put("id", id);
    return parseMemory(post(MEMORY, b));
  }

  Listing<MemoryItem> memoryClear() throws ApiException {
    return parseMemory(post(MEMORY, op("clear")));
  }

  Listing<Instruction> instructionsList() throws ApiException {
    return parseInstructions(post(INSTRUCTIONS, op("list")));
  }

  Listing<Instruction> instructionAdd(String text) throws ApiException {
    Map<String, Object> b = op("add");
    b.put("text", input(() -> instructionText(text), "text"));
    return parseInstructions(post(INSTRUCTIONS, b));
  }

  /** {@code index} is 0-based. */
  Listing<Instruction> instructionDelete(int index) throws ApiException {
    Map<String, Object> b = op("delete");
    b.put("index", index);
    return parseInstructions(post(INSTRUCTIONS, b));
  }

  Listing<Instruction> instructionsClear() throws ApiException {
    return parseInstructions(post(INSTRUCTIONS, op("clear")));
  }

  Connectors connectorStatus() throws ApiException {
    Map<String, Object> reply = post(CONNECTORS, op("status"));
    return new Connectors(connectorsOf(reply), bool(reply.get("google_start")));
  }

  /**
   * IMAP (and SMTP for sending). Null ports and an empty {@code smtpHost} are left out;
   * {@code starttls} is sent only when not null.
   */
  Done connectImap(
      String host, String user, String password, Integer port, String smtpHost, Integer smtpPort,
      Boolean starttls) throws ApiException {
    Map<String, Object> b = op("imap");
    b.put("host", input(() -> hostName(host, "IMAP sunucusu"), "host"));
    b.put("user", input(() -> userName(user), "user"));
    b.put("password", input(() -> password(password), "password"));
    if (port != null) b.put("port", input(() -> port(port), "port"));
    if (smtpHost != null && !smtpHost.trim().isEmpty())
      b.put("smtp_host", input(() -> hostName(smtpHost, "SMTP sunucusu"), "smtp_host"));
    if (smtpPort != null) b.put("smtp_port", input(() -> port(smtpPort), "smtp_port"));
    if (starttls != null) b.put("starttls", starttls);
    return parseDone(post(CONNECTORS, b, CONNECTOR_WRITE_TIMEOUT_MS));
  }

  Done connectCaldav(String url, String user, String password) throws ApiException {
    Map<String, Object> b = op("caldav");
    b.put("url", input(() -> caldavUrl(url), "url"));
    b.put("user", input(() -> userName(user), "user"));
    b.put("password", input(() -> password(password), "password"));
    return parseDone(post(CONNECTORS, b, CONNECTOR_WRITE_TIMEOUT_MS));
  }

  Done setWeather(String place) throws ApiException {
    Map<String, Object> b = op("weather");
    b.put("place", input(() -> place(place), "place"));
    return parseDone(post(CONNECTORS, b, CONNECTOR_WRITE_TIMEOUT_MS));
  }

  Done revoke(String name) throws ApiException {
    if (!REVOKE_NAMES.contains(name))
      throw new ApiException(Failure.INPUT, 0, null, "Bilinmeyen bağlantı.");
    Map<String, Object> b = op("revoke");
    b.put("name", name);
    return parseDone(post(CONNECTORS, b, CONNECTOR_WRITE_TIMEOUT_MS));
  }

  /** A harmless read on the server; returns the sentence to say ({@code speech}). */
  String test(String tool) throws ApiException {
    if (!SERVICES.contains(tool))
      throw new ApiException(Failure.INPUT, 0, null, "Bilinmeyen bağlayıcı.");
    Map<String, Object> b = op("test");
    b.put("tool", tool);
    String say = sentence(post(CONNECTORS, b, CONNECTOR_WRITE_TIMEOUT_MS));
    return say != null ? say : serviceLabel(tool) + " denemesi başarılı.";
  }

  /** The Google consent address to open in the browser (checked: Google's OAuth page only). */
  String googleStart() throws ApiException {
    Map<String, Object> reply = post(CONNECTORS, op("google_start"));
    return checkAuthUrl(str(reply, "auth_url"));
  }

  /** Clears the conversation context on the server; returns its {@code speech} or null. */
  String forgetConversation() throws ApiException {
    Map<String, Object> b = new LinkedHashMap<>();
    b.put("what", "conversation");
    return sentence(post(FORGET, b));
  }

  private static Map<String, Object> op(String op) {
    Map<String, Object> b = new LinkedHashMap<>();
    b.put("op", op);
    return b;
  }

  private interface Check<T> {
    T get();
  }

  private static <T> T input(Check<T> check, String field) throws ApiException {
    try {
      return check.get();
    } catch (IllegalArgumentException e) {
      throw new ApiException(Failure.INPUT, 0, null, e.getMessage(), field, 0, null);
    }
  }

  // ---- Input rules (the screen runs them first to focus the field) ----------------------------

  static String memoryText(String raw) {
    String s = squash(raw);
    if (s.isEmpty()) throw new IllegalArgumentException("Hatırlanacak bilgiyi yaz.");
    if (s.length() > MAX_MEMORY_CHARS)
      throw new IllegalArgumentException(
          "Bir hafıza maddesi en çok " + MAX_MEMORY_CHARS + " harf olabilir; şu an " + s.length() + ".");
    return s;
  }

  static String instructionText(String raw) {
    String s = squash(raw);
    if (s.isEmpty()) throw new IllegalArgumentException("Talimatı yaz.");
    if (s.length() > MAX_INSTRUCTION_CHARS)
      throw new IllegalArgumentException(
          "Bir talimat en çok " + MAX_INSTRUCTION_CHARS + " harf olabilir; şu an " + s.length() + ".");
    return s;
  }

  static String place(String raw) {
    String s = squash(raw);
    if (s.isEmpty()) throw new IllegalArgumentException("Şehrin ya da ilçenin adını yaz.");
    if (s.length() > MAX_PLACE_CHARS)
      throw new IllegalArgumentException("Yer adı en çok " + MAX_PLACE_CHARS + " harf olabilir.");
    return s;
  }

  /** Host name: letters, digits, dots, hyphens (the port has its own field). */
  static String hostName(String raw, String what) {
    String s = raw == null ? "" : raw.trim();
    if (s.isEmpty()) throw new IllegalArgumentException(what + " adını yaz, örneğin imap.gmail.com.");
    if (s.length() > 253 || !s.matches("[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?"))
      throw new IllegalArgumentException(
          what + " adı geçersiz. Yalnız harf, rakam, nokta ve tire olmalı; örneğin imap.gmail.com.");
    return s;
  }

  static String userName(String raw) {
    String s = raw == null ? "" : raw.trim();
    if (s.isEmpty()) throw new IllegalArgumentException("Kullanıcı adını ya da e-posta adresini yaz.");
    if (s.length() > MAX_USER_CHARS || hasControl(s))
      throw new IllegalArgumentException("Kullanıcı adı geçersiz.");
    return s;
  }

  /** Sent exactly as typed (app passwords may contain spaces); never echoed in a message. */
  static String password(String raw) {
    if (raw == null || raw.isEmpty())
      throw new IllegalArgumentException("Uygulama şifresini yaz.");
    if (raw.length() > MAX_PASSWORD_CHARS || hasControl(raw))
      throw new IllegalArgumentException("Şifre geçersiz: çok uzun ya da satır sonu içeriyor.");
    return raw;
  }

  static int port(Integer p) {
    if (p == null || p < 1 || p > 65535)
      throw new IllegalArgumentException("Port 1 ile 65535 arasında bir sayı olmalı.");
    return p;
  }

  /** The server logs in to the calendar with the user's password, so only over https. */
  static String caldavUrl(String raw) {
    String s = raw == null ? "" : raw.trim();
    if (s.isEmpty()) throw new IllegalArgumentException("Takvim adresini (CalDAV) yaz.");
    if (!s.regionMatches(true, 0, "https://", 0, 8))
      throw new IllegalArgumentException("Takvim adresi https:// ile başlamalı.");
    if (s.length() > MAX_CALDAV_URL || !s.matches("[\\x21-\\x7E]+"))
      throw new IllegalArgumentException("Takvim adresi geçersiz: boşluk ya da Türkçe harf olmamalı.");
    try {
      URI u = new URI(s);
      if (u.getHost() == null || u.getRawUserInfo() != null) throw new URISyntaxException(s, "host");
    } catch (URISyntaxException e) {
      throw new IllegalArgumentException("Takvim adresi geçersiz. Örnek: https://takvim.ornek.org/dav");
    }
    return s;
  }

  /**
   * The consent address from {@code google_start}: exactly {@code
   * https://accounts.google.com/o/oauth2/v2/auth} with a query, no port, no user name. Anything
   * else is not opened.
   */
  static String checkAuthUrl(String url) throws ApiException {
    String bad = "Sunucunun verdiği Google onay adresi beklenen biçimde değil; açılmadı.";
    if (url == null || url.isEmpty()) throw new ApiException(Failure.BAD_REPLY, 200, null, bad);
    try {
      URI u = new URI(url);
      boolean ok =
          "https".equals(u.getScheme())
              && GOOGLE_AUTH_HOST.equals(u.getHost())
              && u.getPort() == -1
              && u.getRawUserInfo() == null
              && GOOGLE_AUTH_PATH.equals(u.getRawPath())
              && u.getRawFragment() == null;
      if (!ok) throw new ApiException(Failure.BAD_REPLY, 200, null, bad);
      return url;
    } catch (URISyntaxException e) {
      throw new ApiException(Failure.BAD_REPLY, 200, null, bad);
    }
  }

  private static String squash(String raw) {
    if (raw == null) return "";
    StringBuilder b = new StringBuilder(raw.length());
    for (int i = 0; i < raw.length(); i++) {
      char c = raw.charAt(i);
      b.append(Character.isISOControl(c) || Character.isWhitespace(c) ? ' ' : c);
    }
    return b.toString().replaceAll(" +", " ").trim();
  }

  private static boolean hasControl(String s) {
    for (int i = 0; i < s.length(); i++) if (Character.isISOControl(s.charAt(i))) return true;
    return false;
  }

  // ---- Replies -------------------------------------------------------------------------------

  /** Turkish sentence for the server's short error codes, used when it sent no {@code speech}. */
  static String errorText(String code) {
    if (code == null) return null;
    switch (code) {
      // memory (§4.13) and instructions (§4.11)
      case "empty":
        return "Boş metin kaydedilmez.";
      case "long":
        return "Metin çok uzun; kısaltıp yeniden dene.";
      case "secret":
        return "Kart, IBAN, kimlik numarası ve parola hafızaya alınmaz. Bu bilgi kaydedilmedi.";
      case "blocked":
        return "Bu metin bir güvenlik kuralını değiştirmeye çalışıyor; kaydedilmedi.";
      case "full":
        return "Liste dolu. Önce bir maddeyi sil.";
      case "same":
        return "Bu zaten kayıtlı.";
      case "not_found":
        return "Aranan bulunamadı; liste değişmiş olabilir. Listeyi yenile.";
      // connectors (§4.14)
      case "auth":
        return "Hesap bilgisi kabul edilmedi: kullanıcı adı ya da uygulama şifresi yanlış.";
      case "network":
        return "Sunucu hesabın bağlı olduğu hizmete ulaşamadı. Adresi kontrol edip yeniden dene.";
      case "rate_limited":
        return "Çok sık denendi. Biraz bekleyip yeniden dene.";
      case "bad_request":
        return "Sunucu bu bilgiyi kabul etmedi. Alanları kontrol et.";
      case "not_configured":
        return "Bu bağlantı sunucuda hazır değil. Google hesabı sunucunun bilgisayarından bağlanabilir.";
      case "storage":
        return "Sunucu bilgiyi kaydedemedi. Sunucunun bağlayıcı klasörünü kontrol et.";
      case "failed":
        return "İşlem başarısız oldu. Biraz sonra yeniden dene.";
      // protocol
      case "request_id":
      case "bad_json":
      case "bad_op":
      case "incomplete":
      case "json_required":
        return "Uygulama ile sunucu anlaşamadı (" + code + "). Uygulamayı ya da sunucuyu güncelle.";
      case "too_large":
        return "Gönderilen bilgi çok uzun. Kısaltıp yeniden dene.";
      case "server":
        return "Sunucu hata verdi. Biraz sonra yeniden dene.";
      default:
        return null;
    }
  }

  /** not_configured {@code reason} when the server sent neither {@code speech} nor {@code hint}. */
  static String reasonText(String reason) {
    if (reason == null) return null;
    switch (reason) {
      case "public_url":
        return "Sunucunun herkese açık HTTPS adresi (REHBER_PUBLIC_URL) ayarlı değil.";
      case "folder":
        return "Sunucunun bağlayıcı klasörü hazır değil.";
      case "web_client":
        return "Sunucuda Google için Web application türünde OAuth istemcisi (client_secret_web.json) yok.";
      default:
        return null;
    }
  }

  /**
   * Why a connector address was refused ({@code bad_field} {@code reason}, HTTP 200), when the
   * server sent no {@code speech}. The server owner can allow private hosts and other ports with
   * REHBER_MANAGE_ALLOW_PRIVATE; the phone does not pre-judge them.
   */
  static String fieldReasonText(String reason) {
    if (reason == null) return null;
    switch (reason) {
      case "private":
        return "Ev ağındaki ya da özel bir adres buradan bağlanamaz. Hizmetin internetteki adresini yaz.";
      case "forbidden":
        return "Bu adrese bağlanmaya izin verilmiyor.";
      case "unresolved":
        return "Bu adres bulunamadı. Yazımını kontrol et.";
      case "imap_port":
        return "IMAP portu 993 olmalı.";
      case "smtp_port":
        return "SMTP portu 465 olmalı; 587 ise STARTTLS seçili olmalı.";
      case "https_port":
        return "Takvim adresi https ve 443 portu olmalı.";
      default:
        return null;
    }
  }

  /** Turkish name of a request field in a {@code bad_field} error. */
  static String fieldLabel(String field) {
    switch (field == null ? "" : field) {
      case "host":
        return "IMAP sunucusu";
      case "port":
        return "IMAP portu";
      case "user":
        return "kullanıcı adı";
      case "password":
        return "şifre";
      case "smtp_host":
        return "SMTP sunucusu";
      case "smtp_port":
        return "SMTP portu";
      case "starttls":
        return "STARTTLS seçimi";
      case "url":
        return "takvim adresi";
      case "place":
        return "yer adı";
      case "text":
        return "metin";
      case "id":
      case "index":
        return "madde numarası";
      case "name":
      case "tool":
        return "bağlantı adı";
      default:
        return field == null ? "bir alan" : field;
    }
  }

  /** The server's {@code speech} first, then a known code, the {@code hint}, a generic line. */
  static String errorMessage(Map<String, Object> json) {
    String told = sentence(json);
    if (told != null) return told;
    String code = str(json, "error");
    if ("bad_field".equals(code)) {
      String why = fieldReasonText(str(json, "reason"));
      return "Sunucu şu alanı kabul etmedi: " + fieldLabel(str(json, "field")) + "."
          + (why != null ? " " + why : " Kontrol edip yeniden dene.");
    }
    if ("not_configured".equals(code)) {
      String why = nonEmpty(str(json, "hint"));
      if (why == null) why = reasonText(str(json, "reason"));
      if (why != null) return clip(why);
    }
    String known = errorText(code);
    if (known != null) return known;
    if (code != null && code.trim().contains(" ")) return clip(code.trim());
    return "Sunucu bu isteği yapamadı" + (code == null ? "." : " (" + clip(code) + ").");
  }

  /** The server's sentence for the user ({@code speech}), if any. */
  static String sentence(Map<String, Object> json) {
    String v = nonEmpty(str(json, "speech"));
    return v == null ? null : clip(v.trim());
  }

  private static String clip(String s) {
    return s.length() <= 400 ? s : s.substring(0, 400) + "…";
  }

  /** The sentence for a 429, from the limit on changes as well as the one on wrong tokens. */
  static String tooOften(int waitS) {
    return "Çok sık denendi. " + waitS + " saniye sonra yeniden dene.";
  }

  /** Seconds from the body's {@code retry_after}, else the header, else the default; capped. */
  static int retryAfter(Map<String, Object> json, String header) {
    double s = -1;
    Object v = json == null ? null : json.get("retry_after");
    if (v instanceof Double) s = (Double) v;
    else if (v instanceof String) s = parseSeconds((String) v);
    if (s <= 0 && header != null) s = parseSeconds(header);
    if (s <= 0) return DEFAULT_RETRY_AFTER_S;
    return (int) Math.min(MAX_RETRY_AFTER_S, Math.ceil(s));
  }

  private static double parseSeconds(String s) {
    try {
      return Double.parseDouble(s.trim());
    } catch (NumberFormatException e) {
      return -1;
    }
  }

  static Map<String, Object> parseReply(HttpsClient.Reply reply) throws ApiException {
    int code = reply.code;
    Map<String, Object> json = object(reply.body);
    String err = json == null ? null : str(json, "error");
    String field = json == null ? null : nonEmpty(str(json, "field"));
    if (code == 401)
      throw new ApiException(
          Failure.TOKEN, code, err,
          "Belirteç geçersiz: sunucu bu telefonun belirtecini kabul etmedi. Sunucudaki cihaz"
              + " belirteciyle yeniden bağlan.");
    if (code == 403) {
      boolean disabled = err != null && (err.contains("disabled") || err.contains("manage"));
      if (disabled) throw new ApiException(Failure.DISABLED, code, err, disabledText());
      throw new ApiException(
          Failure.TOKEN, code, err,
          "Belirteç geçersiz ya da bu işleme izni yok. Sunucudaki cihaz belirteciyle yeniden bağlan.");
    }
    if (code == 404) throw new ApiException(Failure.DISABLED, code, err, disabledText());
    if (code == 413)
      throw new ApiException(Failure.INPUT, code, err, "Gönderilen bilgi çok uzun. Kısaltıp yeniden dene.");
    if (code == 429) {
      int wait = retryAfter(json, reply.retryAfter);
      String told = json == null ? null : sentence(json);
      throw new ApiException(
          Failure.RATE_LIMITED, code, err,
          told != null ? told : tooOften(wait),
          null, wait, json);
    }
    if (code == 411 || code == 415)
      throw new ApiException(
          Failure.PROTOCOL, code, err,
          "Uygulama ile sunucu anlaşamadı (kod " + code + "). Uygulamayı ya da sunucuyu güncelle.");
    if (code >= 300 && code < 400)
      throw new ApiException(
          Failure.SERVER, code, err, "Sunucu başka bir adrese yönlendirdi. Sunucu adresini kontrol et.");
    if (code >= 500)
      throw new ApiException(
          Failure.SERVER, code, err, "Sunucu hata verdi (kod " + code + "). Biraz sonra yeniden dene.");
    if (code >= 400) {
      if (json == null)
        throw new ApiException(Failure.REFUSED, code, null, "Sunucu isteği kabul etmedi (kod " + code + ").");
      Failure f =
          "bad_field".equals(err)
              ? Failure.INPUT
              : "request_id".equals(err) || "bad_json".equals(err) || "bad_op".equals(err)
                      || "incomplete".equals(err) || "json_required".equals(err)
                  ? Failure.PROTOCOL
                  : Failure.REFUSED;
      throw new ApiException(f, code, err, errorMessage(json), field, 0, json);
    }
    if (code < 200 || code >= 300)
      throw new ApiException(Failure.SERVER, code, err, "Sunucudan beklenmeyen cevap geldi (kod " + code + ").");
    if (json == null)
      throw new ApiException(
          Failure.BAD_REPLY, code, null,
          "Sunucudan anlaşılmayan cevap geldi. Sunucu sürümü bu uygulamayla uyumlu olmayabilir.");
    if (Boolean.FALSE.equals(json.get("ok")) || (err != null && !json.containsKey("ok")))
      throw new ApiException(Failure.REFUSED, code, err, errorMessage(json), field, 0, json);
    return json;
  }

  private static String disabledText() {
    return "Telefondan yönetim bu sunucuda kapalı ya da sunucu bu özelliği henüz bilmiyor. Sunucuyu"
        + " güncelle; yönetim açık olmalı (REHBER_MANAGE).";
  }

  static Status parseStatus(Map<String, Object> json) {
    Status s = new Status();
    Map<String, Object> server = map(json, "server");
    if (server != null) {
      s.version = orEmpty(text(server.get("version")));
      s.model = orEmpty(text(server.get("model")));
      s.modelOk = bool(server.get("model_ok"));
      s.stt = server.get("stt");
      s.scene = server.get("scene");
    }
    Map<String, Object> features = map(json, "features");
    if (features != null) {
      List<Object> list = list(features, "connectors");
      if (list != null) for (Object o : list) if (o instanceof String) s.enabledConnectors.add((String) o);
      s.desk = bool(features.get("desk"));
      s.autoMemory = bool(features.get("auto_memory"));
      s.live = bool(features.get("live"));
    }
    s.connectors.putAll(connectorsOf(json));
    s.memoryItems = count(map(json, "memory"), "items");
    s.instructionCount = count(map(json, "instructions"), "count");
    return s;
  }

  static Done parseDone(Map<String, Object> json) {
    String service = nonEmpty(str(json, "service"));
    if (service == null) service = nonEmpty(str(json, "name"));
    return new Done(sentence(json), service, nonEmpty(str(json, "account")), bool(json.get("enabled")));
  }

  /** {@code connectors:{mail:{configured, backend, account, enabled}, …}}. */
  private static Map<String, Connector> connectorsOf(Map<String, Object> json) {
    Map<String, Object> src = map(json, "connectors");
    Map<String, Connector> out = new LinkedHashMap<>();
    if (src == null) return out;
    List<String> order = new ArrayList<>(SERVICES);
    for (String k : src.keySet()) if (!order.contains(k)) order.add(k);
    for (String name : order) {
      Object v = src.get(name);
      if (!(v instanceof Map)) continue;
      @SuppressWarnings("unchecked")
      Map<String, Object> m = (Map<String, Object>) v;
      Boolean configured = bool(m.get("configured"));
      if (configured == null) continue;
      out.put(
          name,
          new Connector(name, configured, text(m.get("backend")), text(m.get("account")), bool(m.get("enabled"))));
    }
    return out;
  }

  static Listing<MemoryItem> parseMemory(Map<String, Object> json) throws ApiException {
    List<Object> items = list(json, "items");
    if (items == null) throw missing();
    List<MemoryItem> out = new ArrayList<>();
    for (Object o : items) {
      if (!(o instanceof Map)) continue;
      Map<?, ?> m = (Map<?, ?>) o;
      String text = text(m.get("text"));
      Object id = m.get("id");
      if (text == null || id == null || id == MiniJson.NULL) continue;
      out.add(new MemoryItem(id, text, createdLabel(m.get("created"))));
    }
    return new Listing<>(out, sentence(json));
  }

  static Listing<Instruction> parseInstructions(Map<String, Object> json) throws ApiException {
    List<Object> items = list(json, "items");
    if (items == null) throw missing();
    List<Instruction> out = new ArrayList<>();
    for (int i = 0; i < items.size(); i++) {
      Object o = items.get(i);
      if (o instanceof String) out.add(new Instruction(i, (String) o));
    }
    return new Listing<>(out, sentence(json));
  }

  private static ApiException missing() {
    return new ApiException(
        Failure.BAD_REPLY, 200, null,
        "Sunucunun cevabında liste yok. Sunucu sürümü bu uygulamayla uyumlu olmayabilir.");
  }

  /** "16.12.2026" from Unix seconds (or an ISO date text); "" when unknown. */
  static String createdLabel(Object created) {
    LocalDate d = null;
    if (created instanceof Double) {
      double v = (Double) created;
      if (v > 1e11) v /= 1000.0; // milliseconds
      if (v > 0 && v < 1e11)
        d = Instant.ofEpochSecond((long) v).atZone(ZoneId.systemDefault()).toLocalDate();
    } else if (created instanceof String) {
      String s = ((String) created).trim();
      if (s.length() >= 10) {
        try {
          d = LocalDate.parse(s.substring(0, 10));
        } catch (DateTimeParseException e) {
          d = null;
        }
      }
    }
    return d == null
        ? ""
        : String.format(Locale.ROOT, "%02d.%02d.%04d", d.getDayOfMonth(), d.getMonthValue(), d.getYear());
  }

  static String serviceLabel(String name) {
    switch (name == null ? "" : name) {
      case "mail":
        return "E-posta";
      case "calendar":
        return "Takvim";
      case "contacts":
        return "Kişiler";
      case "weather":
        return "Hava durumu";
      default:
        return name == null ? "" : name;
    }
  }

  static String backendLabel(String backend) {
    String b = backend == null ? "" : backend.toLowerCase(Locale.ROOT);
    if (b.isEmpty()) return "";
    if (b.contains("google") || b.startsWith("gmail") || b.startsWith("gcal") || b.startsWith("gcontacts"))
      return "Google";
    if (b.contains("imap")) return "IMAP";
    if (b.contains("caldav")) return "CalDAV";
    if (b.contains("open-meteo") || b.contains("openmeteo")) return "Open-Meteo";
    return backend;
  }

  /** Turkish for the server's state words ({@code ok}, {@code disabled}, {@code error} …). */
  static String stateWord(String raw) {
    String s = raw == null ? "" : raw.trim();
    switch (s.toLowerCase(Locale.ROOT)) {
      case "ok":
      case "ready":
      case "running":
        return "çalışıyor";
      case "disabled":
      case "off":
        return "kapalı";
      case "error":
      case "failed":
        return "hata";
      case "missing":
      case "unavailable":
        return "yok";
      case "loading":
        return "yükleniyor";
      default:
        return s;
    }
  }

  static String describe(Object v) {
    if (v instanceof Boolean) return (Boolean) v ? "açık" : "kapalı";
    if (v instanceof String && !((String) v).trim().isEmpty()) return stateWord((String) v);
    if (v instanceof Map) {
      Map<?, ?> m = (Map<?, ?>) v;
      Object ok = m.containsKey("ok") ? m.get("ok") : m.get("enabled");
      String model = text(m.get("model"));
      String state = ok instanceof Boolean ? ((Boolean) ok ? "açık" : "kapalı") : null;
      if (model != null && state != null) return state + " (" + model + ")";
      if (state != null) return state;
      if (model != null) return model;
    }
    return "bilinmiyor";
  }

  // ---- Small JSON helpers ----------------------------------------------------------------------

  @SuppressWarnings("unchecked")
  private static Map<String, Object> object(byte[] body) {
    if (body == null || body.length == 0) return null;
    try {
      Object v = MiniJson.parse(new String(body, StandardCharsets.UTF_8));
      return v instanceof Map ? (Map<String, Object>) v : null;
    } catch (MiniJson.ParseException e) {
      return null;
    }
  }

  @SuppressWarnings("unchecked")
  static Map<String, Object> map(Map<?, ?> m, String key) {
    Object v = m == null ? null : m.get(key);
    return v instanceof Map ? (Map<String, Object>) v : null;
  }

  @SuppressWarnings("unchecked")
  static List<Object> list(Map<?, ?> m, String key) {
    Object v = m == null ? null : m.get(key);
    return v instanceof List ? (List<Object>) v : null;
  }

  static String str(Map<?, ?> m, String key) {
    return m == null ? null : text(m.get(key));
  }

  private static String text(Object v) {
    if (v instanceof String) return (String) v;
    if (v instanceof Double) {
      double d = (Double) v;
      return d == Math.rint(d) ? String.valueOf((long) d) : String.valueOf(d);
    }
    return null;
  }

  private static String nonEmpty(String s) {
    return s == null || s.trim().isEmpty() ? null : s;
  }

  private static String orEmpty(String s) {
    return s == null ? "" : s;
  }

  private static Boolean bool(Object v) {
    return v instanceof Boolean ? (Boolean) v : null;
  }

  /** A number, or the size of a list, under {@code key}; -1 when absent. */
  private static int count(Map<String, Object> m, String key) {
    if (m == null) return -1;
    Object v = m.get(key);
    if (v instanceof Double) return Math.max(0, ((Double) v).intValue());
    if (v instanceof List) return ((List<?>) v).size();
    return -1;
  }
}
