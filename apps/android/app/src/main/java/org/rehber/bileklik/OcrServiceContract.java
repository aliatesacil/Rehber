package org.rehber.bileklik;

import java.io.UnsupportedEncodingException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Pure-Java wire contract, request builder, telemetry parser, and NDJSON/SSE stream event parser
 * aligned 1:1 with {@code services/ocr/app.py}.
 *
 * <p>Privacy note: phone camera frames never leave the device; OCR stays on the phone and nothing
 * in the app sends this class's image endpoints a frame. The app's only network use (since 16
 * December 2026) is the "Asistan ve hesaplar" screen talking to the user's own REHBER server for
 * management ({@link ManageApi}, {@code /v1/manage/*}, HTTPS only, the server address the user
 * stored; docs/architecture/TELEFONSUZ_AJAN.md §4.15), and those requests carry no image. This
 * class keeps the Android client, companion commissioning, and standalone cellular wristband
 * aligned on exact endpoint paths, query/header names, profile codes, intent strings, lighting
 * telemetry headers, and live {@link WaitCoach} stage transitions.
 */
public final class OcrServiceContract {
  // Endpoints (preserving legacy /v1/read, /v1/read/stream, /v1/light, /v1/color).
  public static final String ENDPOINT_PREFLIGHT = "/v1/preflight";
  public static final String ENDPOINT_ASK = "/v1/ask";
  public static final String ENDPOINT_ASK_STREAM = "/v1/ask/stream";
  public static final String ENDPOINT_READ = "/v1/read";
  public static final String ENDPOINT_READ_STREAM = "/v1/read/stream";
  public static final String ENDPOINT_LIGHT = "/v1/light";
  public static final String ENDPOINT_COLOR = "/v1/color";

  // Request query params & headers.
  public static final String PARAM_QUESTION = "question";
  public static final String PARAM_MODE = "mode";
  public static final String PARAM_PROFILE = "profile";
  public static final String PARAM_SPEECH_RATE = "speech_rate";
  public static final String PARAM_GUIDANCE_AUDIO = "guidance_audio";
  public static final String PARAM_AUDIO = "audio";

  public static final String HEADER_QUESTION = "X-Question";
  public static final String HEADER_READ_MODE = "X-Read-Mode";
  public static final String HEADER_PROFILE = "X-Profile";
  public static final String HEADER_SPEECH_RATE = "X-Speech-Rate";
  public static final String HEADER_GUIDANCE_AUDIO = "X-Guidance-Audio";
  public static final String HEADER_WANT_AUDIO = "X-Want-Audio";
  public static final String HEADER_REQUEST_ID = "X-Request-Id";
  public static final String HEADER_RESPONSE_FORMAT = "X-Response-Format";

  // Response telemetry headers.
  public static final String TELEM_LUMA = "X-Luma";
  public static final String TELEM_LOW_LIGHT_ENHANCED = "X-Low-Light-Enhanced";
  public static final String TELEM_TORCH_RECOMMENDED = "X-Torch-Recommended";
  public static final String TELEM_GLARE_DETECTED = "X-Glare-Detected";
  public static final String TELEM_ROOM_LIGHT_STATE = "X-Room-Light-State";
  public static final String TELEM_QUALITY_CODE = "X-Quality-Code";
  public static final String TELEM_PROFILE = "X-Profile";
  public static final String TELEM_DETECTED_INTENT = "X-Detected-Intent";
  public static final String TELEM_CACHE_HIT = "X-Cache-Hit";
  public static final String TELEM_TIMING_MS = "X-Timing-Ms";

  // Canonical stream stage names emitted by /v1/ask/stream.
  public static final String STAGE_QUALITY_OK = "quality_ok";
  public static final String STAGE_QUALITY_WARN = "quality_warn";
  public static final String STAGE_QUALITY_REJECT = "quality_reject";
  public static final String STAGE_ENHANCING_LOW_LIGHT = "enhancing_low_light";
  public static final String STAGE_OCR_STARTED = "ocr_started";
  public static final String STAGE_FIRST_ANSWER = "first_answer";
  public static final String STAGE_FULL_TEXT = "full_text";
  public static final String STAGE_AUDIO_READY = "audio_ready";
  public static final String STAGE_DONE = "done";

  public static final String MODE_FULL = "full";
  public static final String MODE_SMART = "smart";
  public static final String MODE_SUMMARY = "summary";
  public static final String MODE_QA = "qa";

  public static final class StreamEvent {
    public final String stage;
    public final WaitCoach.Stage waitStage;
    public final String intent;
    public final String answer;
    public final String firstSentence;
    public final String fullText;
    public final String hint;
    public final String qualityCode;
    public final String roomLightState;
    public final boolean expired;
    public final boolean expiringSoon;
    public final boolean torchRecommended;
    public final boolean glareDetected;
    public final boolean lowLightEnhanced;
    public final float luma;

    StreamEvent(
        String stage,
        WaitCoach.Stage waitStage,
        String intent,
        String answer,
        String firstSentence,
        String fullText,
        String hint,
        String qualityCode,
        String roomLightState,
        boolean expired,
        boolean expiringSoon,
        boolean torchRecommended,
        boolean glareDetected,
        boolean lowLightEnhanced,
        float luma) {
      this.stage = stage;
      this.waitStage = waitStage;
      this.intent = intent;
      this.answer = answer;
      this.firstSentence = firstSentence;
      this.fullText = fullText;
      this.hint = hint;
      this.qualityCode = qualityCode;
      this.roomLightState = roomLightState;
      this.expired = expired;
      this.expiringSoon = expiringSoon;
      this.torchRecommended = torchRecommended;
      this.glareDetected = glareDetected;
      this.lowLightEnhanced = lowLightEnhanced;
      this.luma = luma;
    }

    /** First immediately speakable text carried by this event, or empty string if none yet. */
    public String speakableText() {
      if (!firstSentence.isEmpty()) return firstSentence;
      if (!answer.isEmpty()) return answer;
      if (!fullText.isEmpty()) return fullText;
      if (STAGE_QUALITY_REJECT.equals(stage) || STAGE_QUALITY_WARN.equals(stage)) return hint;
      return "";
    }
  }

  public static final class Telemetry {
    public final float luma;
    public final boolean lowLightEnhanced;
    public final boolean torchRecommended;
    public final boolean glareDetected;
    public final String roomLightState;
    public final String qualityCode;
    public final UserProfile profile;
    public final SmartTextAnalyzer.QuestionIntent intent;
    public final boolean cacheHit;
    public final int timingMs;

    Telemetry(
        float luma,
        boolean lowLightEnhanced,
        boolean torchRecommended,
        boolean glareDetected,
        String roomLightState,
        String qualityCode,
        UserProfile profile,
        SmartTextAnalyzer.QuestionIntent intent,
        boolean cacheHit,
        int timingMs) {
      this.luma = luma;
      this.lowLightEnhanced = lowLightEnhanced;
      this.torchRecommended = torchRecommended;
      this.glareDetected = glareDetected;
      this.roomLightState = roomLightState;
      this.qualityCode = qualityCode;
      this.profile = profile;
      this.intent = intent;
      this.cacheHit = cacheHit;
      this.timingMs = timingMs;
    }
  }

  /** Builds a canonical path + UTF-8 query string for {@code /v1/ask} or {@code /v1/ask/stream}. */
  public static String buildAskPath(
      boolean stream, String question, String mode, UserProfile profile, boolean wantAudio) {
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    String m = (mode == null || mode.trim().isEmpty())
        ? (question != null && !question.trim().isEmpty() ? MODE_QA : MODE_SMART)
        : mode.trim().toLowerCase(Locale.ROOT);
    StringBuilder sb = new StringBuilder(stream ? ENDPOINT_ASK_STREAM : ENDPOINT_ASK);
    sb.append('?').append(PARAM_MODE).append('=').append(urlEncode(m));
    sb.append('&').append(PARAM_PROFILE).append('=').append(urlEncode(p.apiCode));
    sb.append('&').append(PARAM_SPEECH_RATE).append('=').append(p.speechRateWpm);
    if (question != null && !question.trim().isEmpty()) {
      sb.append('&').append(PARAM_QUESTION).append('=').append(urlEncode(question.trim()));
    }
    if (wantAudio) {
      sb.append('&').append(PARAM_AUDIO).append("=1");
    }
    return sb.toString();
  }

  /** Builds HTTP request headers including Keep-Alive and question/profile metadata. */
  public static Map<String, String> buildRequestHeaders(
      String requestId,
      String question,
      String mode,
      UserProfile profile,
      boolean stream,
      boolean sse,
      boolean wantAudio) {
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    LinkedHashMap<String, String> h = new LinkedHashMap<>();
    h.put("Content-Type", "image/jpeg");
    h.put("Connection", "keep-alive");
    h.put("Accept", stream ? (sse ? "text/event-stream" : "application/x-ndjson") : "application/json");
    if (requestId != null && !requestId.trim().isEmpty()) h.put(HEADER_REQUEST_ID, requestId.trim());
    h.put(HEADER_PROFILE, p.apiCode);
    h.put(HEADER_SPEECH_RATE, String.valueOf(p.speechRateWpm));
    if (mode != null && !mode.trim().isEmpty()) h.put(HEADER_READ_MODE, mode.trim().toLowerCase(Locale.ROOT));
    if (question != null && !question.trim().isEmpty()) h.put(HEADER_QUESTION, urlEncode(question.trim()));
    if (wantAudio) h.put(HEADER_WANT_AUDIO, "1");
    return Collections.unmodifiableMap(h);
  }

  /**
   * Parses one NDJSON line or SSE {@code data: ...} line from {@code /v1/ask/stream} without
   * external JSON dependencies (pure JVM, safe for Android unit tests and runtime).
   */
  public static StreamEvent parseStreamLine(String rawLine) {
    if (rawLine == null) return null;
    String line = rawLine.trim();
    if (line.isEmpty() || line.startsWith(":") || line.startsWith("event:")) return null;
    if (line.startsWith("data:")) line = line.substring(5).trim();
    if (!line.startsWith("{") || !line.endsWith("}")) return null;

    String stage = jsonString(line, "stage");
    WaitCoach.Stage waitStage = WaitCoach.Stage.fromServerStage(stage);
    String fullText = jsonString(line, "full_text");
    if (fullText.isEmpty()) fullText = jsonString(line, "text");
    return new StreamEvent(
        stage,
        waitStage,
        jsonString(line, "intent"),
        jsonString(line, "answer"),
        jsonString(line, "first_sentence"),
        fullText,
        jsonString(line, "hint"),
        jsonString(line, "quality_code"),
        jsonString(line, "room_light_state"),
        jsonBoolean(line, "expired"),
        jsonBoolean(line, "expiring_soon"),
        jsonBoolean(line, "torch_recommended"),
        jsonBoolean(line, "glare_detected"),
        jsonBoolean(line, "low_light_enhanced"),
        jsonFloat(line, "luma", -1f));
  }

  /**
   * Builds a unified {@link StreamEvent} from on-device Camera2 pre-flight {@link
   * LightSeeker.FrameQuality} so local vision and remote {@code /v1/ask/stream} drive the exact
   * same {@link WaitCoach} stage pipeline.
   */
  public static StreamEvent fromLocalQuality(LightSeeker.FrameQuality q) {
    if (q == null) return null;
    String stage;
    switch (q.code) {
      case COVERED:
        stage = STAGE_QUALITY_REJECT;
        break;
      case DARK:
        stage = STAGE_ENHANCING_LOW_LIGHT;
        break;
      case GLARE:
      case OVEREXPOSED:
      case BLURRY:
        stage = STAGE_QUALITY_WARN;
        break;
      case OK:
      default:
        stage = STAGE_QUALITY_OK;
        break;
    }
    return new StreamEvent(
        stage,
        WaitCoach.Stage.fromServerStage(stage),
        "",
        "",
        "",
        "",
        q.code.turkishHint,
        q.code.apiCode,
        q.lightLevel.apiState,
        false,
        false,
        q.torchRecommended,
        q.code == LightSeeker.QualityCode.GLARE,
        q.code == LightSeeker.QualityCode.DARK,
        q.meanLuma);
  }

  /**
   * Drives {@link WaitCoach} from a live {@link StreamEvent} and returns sentence chunks ready for
   * immediate first-sentence TTS via {@link SpeechChunker}.
   */
  public static List<String> applyToWaitCoach(
      StreamEvent event, WaitCoach coach, long nowMs, UserProfile profile) {
    if (event == null) return Collections.emptyList();
    if (STAGE_FIRST_ANSWER.equals(event.stage)
        || STAGE_FULL_TEXT.equals(event.stage)
        || STAGE_AUDIO_READY.equals(event.stage)) {
      if (coach != null) coach.onStage(WaitCoach.Stage.SPEAKING, nowMs, profile);
      String speakable = event.speakableText();
      return speakable.isEmpty()
          ? Collections.emptyList()
          : SpeechChunker.splitForLowLatency(speakable, 3000);
    }
    if (STAGE_DONE.equals(event.stage)) {
      if (coach != null) coach.finish(nowMs);
      return Collections.emptyList();
    }
    if (STAGE_QUALITY_REJECT.equals(event.stage)) {
      if (coach != null) coach.finish(nowMs);
      return event.hint.isEmpty()
          ? Collections.emptyList()
          : Collections.singletonList(event.hint);
    }
    String stageMsg = coach == null ? "" : coach.onStage(event.waitStage, nowMs, profile);
    if (STAGE_QUALITY_WARN.equals(event.stage) && !event.hint.isEmpty()) {
      return Collections.singletonList(event.hint);
    }
    return stageMsg.isEmpty() ? Collections.emptyList() : Collections.singletonList(stageMsg);
  }

  /** Parses standardized {@code X-*} lighting and latency telemetry response headers. */
  public static Telemetry parseTelemetryHeaders(Map<String, String> headers) {
    if (headers == null) {
      return new Telemetry(
          -1f, false, false, false, "", "", UserProfile.STANDARD, SmartTextAnalyzer.QuestionIntent.FULL, false, 0);
    }
    return new Telemetry(
        parseFloat(headerIgnoreCase(headers, TELEM_LUMA), -1f),
        parseBool(headerIgnoreCase(headers, TELEM_LOW_LIGHT_ENHANCED)),
        parseBool(headerIgnoreCase(headers, TELEM_TORCH_RECOMMENDED)),
        parseBool(headerIgnoreCase(headers, TELEM_GLARE_DETECTED)),
        nonNull(headerIgnoreCase(headers, TELEM_ROOM_LIGHT_STATE)),
        nonNull(headerIgnoreCase(headers, TELEM_QUALITY_CODE)),
        UserProfile.fromApiCode(headerIgnoreCase(headers, TELEM_PROFILE)),
        SmartTextAnalyzer.QuestionIntent.fromApiName(headerIgnoreCase(headers, TELEM_DETECTED_INTENT)),
        parseBool(headerIgnoreCase(headers, TELEM_CACHE_HIT)),
        parseTimingMs(headerIgnoreCase(headers, TELEM_TIMING_MS)));
  }

  /**
   * Parses {@code X-Timing-Ms} emitted by {@code services/ocr/app.py}, which formats timing as
   * {@code total=42.7,decode=2.1,ocr=38.0,tts=2.6,cache=0} (also accepts a bare numeric value).
   */
  static int parseTimingMs(String raw) {
    if (raw == null || raw.trim().isEmpty()) return 0;
    String s = raw.trim();
    for (String part : s.split(",")) {
      String kv = part.trim();
      if (kv.toLowerCase(Locale.ROOT).startsWith("total=")) {
        return Math.max(0, Math.round(parseFloat(kv.substring(6), 0f)));
      }
    }
    return Math.max(0, Math.round(parseFloat(s, 0f)));
  }

  private static String headerIgnoreCase(Map<String, String> headers, String key) {
    String direct = headers.get(key);
    if (direct != null) return direct;
    for (Map.Entry<String, String> e : headers.entrySet()) {
      if (e.getKey() != null && e.getKey().equalsIgnoreCase(key)) return e.getValue();
    }
    return null;
  }

  private static String nonNull(String s) {
    return s == null ? "" : s.trim();
  }

  private static boolean parseBool(String s) {
    if (s == null) return false;
    String v = s.trim().toLowerCase(Locale.ROOT);
    return "1".equals(v) || "true".equals(v) || "yes".equals(v);
  }

  private static float parseFloat(String s, float def) {
    if (s == null || s.trim().isEmpty()) return def;
    try {
      return Float.parseFloat(s.trim());
    } catch (NumberFormatException e) {
      return def;
    }
  }

  private static String urlEncode(String s) {
    try {
      return URLEncoder.encode(s, StandardCharsets.UTF_8.name()).replace("+", "%20");
    } catch (UnsupportedEncodingException e) {
      return s;
    }
  }

  // Minimal flat-JSON field readers (handles escaped quotes and unicode escapes for Turkish text).
  static String jsonString(String json, String key) {
    int valStart = findFieldValueStart(json, key);
    if (valStart < 0 || valStart >= json.length() || json.charAt(valStart) != '"') return "";
    StringBuilder sb = new StringBuilder();
    for (int i = valStart + 1; i < json.length(); i++) {
      char c = json.charAt(i);
      if (c == '\\' && i + 1 < json.length()) {
        char next = json.charAt(++i);
        switch (next) {
          case '"':
          case '\\':
          case '/':
            sb.append(next);
            break;
          case 'n':
            sb.append('\n');
            break;
          case 'r':
            sb.append('\r');
            break;
          case 't':
            sb.append('\t');
            break;
          case 'u':
            if (i + 4 < json.length()) {
              try {
                sb.append((char) Integer.parseInt(json.substring(i + 1, i + 5), 16));
                i += 4;
              } catch (NumberFormatException ignored) {
              }
            }
            break;
          default:
            sb.append(next);
            break;
        }
      } else if (c == '"') {
        break;
      } else {
        sb.append(c);
      }
    }
    return sb.toString();
  }

  static boolean jsonBoolean(String json, String key) {
    int valStart = findFieldValueStart(json, key);
    if (valStart < 0) return false;
    return json.regionMatches(true, valStart, "true", 0, 4);
  }

  static float jsonFloat(String json, String key, float def) {
    int valStart = findFieldValueStart(json, key);
    if (valStart < 0) return def;
    int end = valStart;
    while (end < json.length()) {
      char c = json.charAt(end);
      if ((c >= '0' && c <= '9') || c == '.' || c == '-' || c == '+') end++;
      else break;
    }
    return parseFloat(json.substring(valStart, end), def);
  }

  private static int findFieldValueStart(String json, String key) {
    String needle = "\"" + key + "\"";
    int idx = 0;
    boolean inString = false;
    int depth = 0;
    while (idx < json.length()) {
      char c = json.charAt(idx);
      if (inString) {
        if (c == '\\') {
          idx += 2;
          continue;
        }
        if (c == '"') inString = false;
        idx++;
        continue;
      }
      if (c == '{') {
        depth++;
        idx++;
        continue;
      }
      if (c == '}') {
        depth--;
        idx++;
        continue;
      }
      if (c == '"') {
        if (depth == 1 && json.startsWith(needle, idx)) {
          int afterKey = idx + needle.length();
          while (afterKey < json.length() && Character.isWhitespace(json.charAt(afterKey))) afterKey++;
          if (afterKey < json.length() && json.charAt(afterKey) == ':') {
            int val = afterKey + 1;
            while (val < json.length() && Character.isWhitespace(json.charAt(val))) val++;
            return val;
          }
        }
        inString = true;
      }
      idx++;
    }
    return -1;
  }

  private OcrServiceContract() {}
}
