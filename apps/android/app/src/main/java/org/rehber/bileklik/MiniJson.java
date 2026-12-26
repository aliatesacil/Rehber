package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Minimal strict JSON reader/writer for route files. Pure Java so the same code runs in JVM unit
 * tests (android.jar's org.json is only a stub there) and on the phone.
 *
 * <p>Values: {@code Map<String,Object>} (insertion order), {@code List<Object>}, {@code String},
 * {@code Double}, {@code Boolean} and {@link #NULL}. Nesting is limited to {@link #MAX_DEPTH}.
 */
public final class MiniJson {
  public static final Object NULL = new Object() {
    @Override
    public String toString() {
      return "null";
    }
  };
  static final int MAX_DEPTH = 32;

  public static final class ParseException extends Exception {
    ParseException(String message, int at) {
      super(message + " (konum " + at + ")");
    }
  }

  private final String s;
  private int i;

  private MiniJson(String s) {
    this.s = s;
  }

  public static Object parse(String text) throws ParseException {
    if (text == null) throw new ParseException("Boş JSON", 0);
    MiniJson p = new MiniJson(text);
    // A UTF-8 byte order mark is harmless; some editors add it.
    if (!p.s.isEmpty() && p.s.charAt(0) == 0xFEFF) p.i = 1;
    Object v = p.value(0);
    p.ws();
    if (p.i != p.s.length()) throw new ParseException("JSON sonrasında fazladan veri", p.i);
    return v;
  }

  private void ws() {
    while (i < s.length()) {
      char c = s.charAt(i);
      if (c == ' ' || c == '\t' || c == '\n' || c == '\r') i++;
      else break;
    }
  }

  private Object value(int depth) throws ParseException {
    if (depth > MAX_DEPTH) throw new ParseException("JSON çok derin", i);
    ws();
    if (i >= s.length()) throw new ParseException("JSON eksik bitti", i);
    char c = s.charAt(i);
    switch (c) {
      case '{':
        return object(depth);
      case '[':
        return array(depth);
      case '"':
        return string();
      case 't':
        literal("true");
        return Boolean.TRUE;
      case 'f':
        literal("false");
        return Boolean.FALSE;
      case 'n':
        literal("null");
        return NULL;
      default:
        if (c == '-' || (c >= '0' && c <= '9')) return number();
        throw new ParseException("Beklenmeyen karakter '" + c + "'", i);
    }
  }

  private void literal(String word) throws ParseException {
    if (!s.startsWith(word, i)) throw new ParseException("Geçersiz değer", i);
    i += word.length();
  }

  private Map<String, Object> object(int depth) throws ParseException {
    Map<String, Object> m = new LinkedHashMap<>();
    i++; // {
    ws();
    if (i < s.length() && s.charAt(i) == '}') {
      i++;
      return m;
    }
    while (true) {
      ws();
      if (i >= s.length() || s.charAt(i) != '"') throw new ParseException("Alan adı bekleniyordu", i);
      String key = string();
      ws();
      if (i >= s.length() || s.charAt(i) != ':') throw new ParseException("':' bekleniyordu", i);
      i++;
      m.put(key, value(depth + 1));
      ws();
      if (i >= s.length()) throw new ParseException("Nesne kapanmadı", i);
      char c = s.charAt(i++);
      if (c == '}') return m;
      if (c != ',') throw new ParseException("',' veya '}' bekleniyordu", i - 1);
    }
  }

  private List<Object> array(int depth) throws ParseException {
    List<Object> a = new ArrayList<>();
    i++; // [
    ws();
    if (i < s.length() && s.charAt(i) == ']') {
      i++;
      return a;
    }
    while (true) {
      a.add(value(depth + 1));
      ws();
      if (i >= s.length()) throw new ParseException("Dizi kapanmadı", i);
      char c = s.charAt(i++);
      if (c == ']') return a;
      if (c != ',') throw new ParseException("',' veya ']' bekleniyordu", i - 1);
    }
  }

  private String string() throws ParseException {
    i++; // "
    StringBuilder sb = new StringBuilder();
    while (i < s.length()) {
      char c = s.charAt(i++);
      if (c == '"') return sb.toString();
      if (c < 0x20) throw new ParseException("Metinde kontrol karakteri", i - 1);
      if (c != '\\') {
        sb.append(c);
        continue;
      }
      if (i >= s.length()) break;
      char e = s.charAt(i++);
      switch (e) {
        case '"':
        case '\\':
        case '/':
          sb.append(e);
          break;
        case 'b':
          sb.append('\b');
          break;
        case 'f':
          sb.append('\f');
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
          if (i + 4 > s.length()) throw new ParseException("Eksik \\u kaçışı", i);
          try {
            sb.append((char) Integer.parseInt(s.substring(i, i + 4), 16));
          } catch (NumberFormatException ex) {
            throw new ParseException("Geçersiz \\u kaçışı", i);
          }
          i += 4;
          break;
        default:
          throw new ParseException("Geçersiz kaçış", i - 1);
      }
    }
    throw new ParseException("Metin kapanmadı", i);
  }

  private Double number() throws ParseException {
    int start = i;
    if (s.charAt(i) == '-') i++;
    int digits = i;
    while (i < s.length() && s.charAt(i) >= '0' && s.charAt(i) <= '9') i++;
    if (i == digits) throw new ParseException("Sayı bekleniyordu", start);
    if (s.charAt(digits) == '0' && i - digits > 1) throw new ParseException("Başında sıfır", start);
    if (i < s.length() && s.charAt(i) == '.') {
      i++;
      int frac = i;
      while (i < s.length() && s.charAt(i) >= '0' && s.charAt(i) <= '9') i++;
      if (i == frac) throw new ParseException("Ondalık kısım eksik", start);
    }
    if (i < s.length() && (s.charAt(i) == 'e' || s.charAt(i) == 'E')) {
      i++;
      if (i < s.length() && (s.charAt(i) == '+' || s.charAt(i) == '-')) i++;
      int exp = i;
      while (i < s.length() && s.charAt(i) >= '0' && s.charAt(i) <= '9') i++;
      if (i == exp) throw new ParseException("Üs eksik", start);
    }
    return Double.valueOf(s.substring(start, i));
  }

  // ---- writing --------------------------------------------------------------------------------

  /**
   * Compact JSON text of a value built from {@code Map} (keys as strings, insertion order kept),
   * {@code List}, {@code String}, {@code Boolean}, integral numbers ({@code Integer}, {@code Long},
   * whole {@code Double}s), other finite numbers, {@code null} and {@link #NULL}. Anything else, or a
   * non-finite number, is an {@link IllegalArgumentException}.
   */
  public static String write(Object value) {
    StringBuilder out = new StringBuilder(64);
    write(out, value, 0);
    return out.toString();
  }

  private static void write(StringBuilder out, Object v, int depth) {
    if (depth > MAX_DEPTH) throw new IllegalArgumentException("JSON çok derin");
    if (v == null || v == NULL) {
      out.append("null");
    } else if (v instanceof String) {
      out.append(quote((String) v));
    } else if (v instanceof Boolean) {
      out.append(((Boolean) v) ? "true" : "false");
    } else if (v instanceof Integer || v instanceof Long || v instanceof Short || v instanceof Byte) {
      out.append(((Number) v).longValue());
    } else if (v instanceof Number) {
      double d = ((Number) v).doubleValue();
      if (Double.isNaN(d) || Double.isInfinite(d))
        throw new IllegalArgumentException("JSON sayısı sonlu olmalı");
      if (d == Math.rint(d) && Math.abs(d) < 1e15) out.append((long) d);
      else out.append(Double.toString(d));
    } else if (v instanceof Map) {
      out.append('{');
      boolean first = true;
      for (Map.Entry<?, ?> e : ((Map<?, ?>) v).entrySet()) {
        if (!(e.getKey() instanceof String))
          throw new IllegalArgumentException("JSON alan adı metin olmalı");
        if (!first) out.append(',');
        first = false;
        out.append(quote((String) e.getKey())).append(':');
        write(out, e.getValue(), depth + 1);
      }
      out.append('}');
    } else if (v instanceof List) {
      out.append('[');
      boolean first = true;
      for (Object item : (List<?>) v) {
        if (!first) out.append(',');
        first = false;
        write(out, item, depth + 1);
      }
      out.append(']');
    } else {
      throw new IllegalArgumentException("JSON'a yazılamayan değer: " + v.getClass().getSimpleName());
    }
  }

  /** JSON string literal with quotes. */
  public static String quote(String value) {
    StringBuilder out = new StringBuilder(value.length() + 8).append('"');
    for (int k = 0; k < value.length(); k++) {
      char c = value.charAt(k);
      switch (c) {
        case '"':
          out.append("\\\"");
          break;
        case '\\':
          out.append("\\\\");
          break;
        case '\n':
          out.append("\\n");
          break;
        case '\r':
          out.append("\\r");
          break;
        case '\t':
          out.append("\\t");
          break;
        default:
          if (c < 0x20 || c == ' ' || c == ' ')
            out.append(String.format(Locale.US, "\\u%04x", (int) c));
          else out.append(c);
      }
    }
    return out.append('"').toString();
  }
}
