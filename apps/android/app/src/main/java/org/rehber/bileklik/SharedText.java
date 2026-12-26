package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Text that reaches REHBER from another app ("REHBER ile oku": the share sheet and the
 * text-selection menu) or from the phone's own OCR of a shared image / PDF. Everything here is pure
 * Java: cleaning untrusted text, the spoken form of links, which shared addresses may be opened,
 * and the excerpt that goes to the assistant with a question ({@link #contextFor}).
 *
 * <p>Privacy: images and PDF pages are read on the phone; only text that the user explicitly sends
 * with "Asistana sor" leaves it, and then only an excerpt of at most {@link
 * AgentApi#MAX_CONTEXT_CHARS} characters, as data beside the question.
 */
final class SharedText {
  /** Longest text shown and read aloud; the rest is cut at a word boundary. */
  static final int MAX_CHARS = 20_000;
  /** At most this many PDF pages are read on the phone. */
  static final int MAX_PDF_PAGES = 10;
  /** A shared text file is read up to this many bytes. */
  static final int MAX_TEXT_FILE_BYTES = 256 * 1024;

  static final class Cleaned {
    final String text;
    final boolean truncated;

    Cleaned(String text, boolean truncated) {
      this.text = text;
      this.truncated = truncated;
    }
  }

  /**
   * Line breaks kept (as {@code \n}, at most one empty line in a row), other control and zero-width
   * characters dropped, runs of spaces squashed, at most {@link #MAX_CHARS}.
   */
  static Cleaned clean(CharSequence raw) {
    if (raw == null) return new Cleaned("", false);
    String s = raw.toString().replace("\r\n", "\n").replace('\r', '\n');
    StringBuilder b = new StringBuilder(Math.min(s.length(), MAX_CHARS + 64));
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if (c == '\n') b.append('\n');
      else if (c == '\t' || c == '\u00A0' || c == '\u2028' || c == '\u2029') b.append(c == '\t' || c == '\u00A0' ? ' ' : '\n');
      else if (Character.isISOControl(c) || c == '\u200B' || c == '\u200C' || c == '\u200D' || c == '\uFEFF'
          || c == '\u202A' || c == '\u202B' || c == '\u202C' || c == '\u202D' || c == '\u202E')
        continue;
      else b.append(c);
    }
    String t = b.toString().replaceAll("[ ]+", " ").replaceAll(" *\n *", "\n").replaceAll("\n{3,}", "\n\n").trim();
    if (t.length() <= MAX_CHARS) return new Cleaned(t, false);
    int cut = t.lastIndexOf(' ', MAX_CHARS);
    int nl = t.lastIndexOf('\n', MAX_CHARS);
    cut = Math.max(cut, nl);
    if (cut < MAX_CHARS / 2) cut = MAX_CHARS;
    if (Character.isHighSurrogate(t.charAt(cut - 1))) cut--;
    return new Cleaned(t.substring(0, cut).trim(), true);
  }

  private static final Pattern URL =
      Pattern.compile("(?i)\\b(?:https?://|www\\.)([^\\s/?#<>\"']+)[^\\s<>\"']*");

  /** Links are said as "bağlantı: ornek.com" instead of letter by letter; the screen keeps them. */
  static String forSpeech(String text) {
    if (text == null) return "";
    Matcher m = URL.matcher(text);
    StringBuffer out = new StringBuffer();
    while (m.find()) {
      String host = m.group(1).toLowerCase(Locale.ROOT);
      if (host.startsWith("www.")) host = host.substring(4);
      int at = host.lastIndexOf('@');
      if (at >= 0) host = host.substring(at + 1); // never a user name in a link
      host = host.replaceAll("[.,;:!?)]+$", "");
      m.appendReplacement(out, Matcher.quoteReplacement("bağlantı: " + host));
    }
    m.appendTail(out);
    return out.toString();
  }

  /**
   * Only {@code content://} addresses from other apps are opened: never {@code file://} (it could
   * point into this app's private files) and never this app's own FileProvider. The host is
   * compared, and any user part is refused: {@code content://0@<own>.files/…} has the authority
   * {@code 0@<own>.files}, but the content resolver drops the {@code 0@} and serves this app's files.
   */
  static boolean allowedUri(String scheme, String authority, String host, String ownAuthority) {
    if (scheme == null || !"content".equalsIgnoreCase(scheme)) return false;
    if (authority == null || authority.isEmpty() || authority.indexOf('@') >= 0) return false;
    if (host == null || host.isEmpty()) return false;
    return ownAuthority == null
        || (!host.equalsIgnoreCase(ownAuthority) && !authority.equalsIgnoreCase(ownAuthority));
  }

  /** What kind of shared item this MIME type is: "text", "image", "pdf" or null. */
  static String kindOf(String mime) {
    if (mime == null) return null;
    String m = mime.toLowerCase(Locale.ROOT).trim();
    int semi = m.indexOf(';');
    if (semi >= 0) m = m.substring(0, semi).trim();
    if (m.equals("text/plain")) return "text";
    if (m.startsWith("image/")) return "image";
    if (m.equals("application/pdf")) return "pdf";
    return null;
  }

  /** "Sayfa 2 / 5" before each OCR'd PDF page. */
  static String pageMarker(int page, int total) {
    return "Sayfa " + page + " / " + total;
  }

  /** "3 sayfalık PDF" / "12 sayfalık PDF; ilk 10 sayfası okundu". */
  static String pdfLabel(int total) {
    if (total <= MAX_PDF_PAGES) return total + " sayfalık PDF";
    return total + " sayfalık PDF; ilk " + MAX_PDF_PAGES + " sayfası okundu";
  }

  // ---- The excerpt sent with a question ---------------------------------------------------------

  /**
   * The excerpt of {@code document} that goes with a typed question, in its own header
   * ({@code X-Agent-Context}, never inside the question): the parts closest to the question, at
   * most {@link AgentApi#MAX_CONTEXT_CHARS} characters; the beginning for a summary; "" when there
   * is no text.
   */
  static String contextFor(String question, String document) {
    return AgentApi.cleanContext(excerpt(document, question, AgentApi.MAX_CONTEXT_CHARS));
  }

  private static final String[] STOP_WORDS = {
    "bu", "şu", "o", "ne", "nedir", "neler", "mi", "mı", "mu", "mü", "kaç", "nasıl", "hangi", "için",
    "ile", "var", "yok", "ve", "veya", "ya", "da", "de", "bana", "söyle", "kısaca", "özetle", "özet",
    "metinde", "metin", "belgede", "belge", "yazıda", "burada", "bunun", "bunda", "nerede", "kim",
    "kimden", "kime", "olan", "en", "çok", "az", "acaba", "lütfen", "faturada", "mektupta", "oku"
  };

  private static final Pattern DATE =
      Pattern.compile("\\b\\d{1,2}\\s*[./-]\\s*\\d{1,2}\\s*[./-]\\s*\\d{2,4}\\b|\\b\\d{1,2}\\s+(ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern MONEY =
      Pattern.compile("\\d[\\d.]*,\\d{2}|\\d+\\s*(tl|₺|lira|try)\\b|₺\\s*\\d|toplam|tutar",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern PHONE = Pattern.compile("(?:\\+?\\d[\\d ()-]{8,}\\d)");

  /** Up to {@code max} characters of {@code document}, chosen by the words of {@code question}. */
  static String excerpt(String document, String question, int max) {
    if (document == null || max <= 0) return "";
    List<String> parts = segments(document);
    if (parts.isEmpty()) return "";
    Locale tr = Locale.forLanguageTag("tr-TR");
    String qn = question == null ? "" : question.toLowerCase(tr);
    List<String> stems = new ArrayList<>();
    for (String w : qn.split("[^\\p{L}\\p{N}]+")) {
      if (w.length() < 3 || isStopWord(w)) continue;
      String stem = w.length() > 5 ? w.substring(0, 5) : w;
      if (!stems.contains(stem)) stems.add(stem);
    }
    boolean wantsDate = qn.contains("tarih") || qn.contains("ne zaman") || qn.contains("son gün");
    boolean wantsMoney =
        qn.contains("tutar") || qn.contains("fiyat") || qn.contains("ne kadar") || qn.contains("lira")
            || qn.contains("ücret") || qn.contains("borç") || qn.contains("toplam");
    boolean wantsPhone = qn.contains("telefon") || qn.contains("numara");
    int[] score = new int[parts.size()];
    boolean any = false;
    for (int i = 0; i < parts.size(); i++) {
      String p = parts.get(i).toLowerCase(tr);
      for (String st : stems) if (p.contains(st)) score[i] += 2;
      if (wantsDate && DATE.matcher(p).find()) score[i] += 3;
      if (wantsMoney && MONEY.matcher(p).find()) score[i] += 3;
      if (wantsPhone && PHONE.matcher(p).find()) score[i] += 3;
      any |= score[i] > 0;
    }
    List<Integer> chosen = new ArrayList<>();
    String sep = " … ";
    if (!any) {
      // A summary or a general question: the beginning of the text.
      StringBuilder b = new StringBuilder();
      for (String p : parts) {
        String next = b.length() == 0 ? p : b + " " + p;
        if (cp(next) > max) {
          if (b.length() == 0) return clipWords(p, max);
          break;
        }
        b.setLength(0);
        b.append(next);
      }
      return b.toString();
    }
    List<Integer> order = new ArrayList<>();
    for (int i = 0; i < parts.size(); i++) if (score[i] > 0) order.add(i);
    Collections.sort(order, (a, c) -> score[c] != score[a] ? score[c] - score[a] : a - c);
    int used = 0;
    for (int i : order) {
      int len = cp(parts.get(i)) + (chosen.isEmpty() ? 0 : cp(sep));
      if (used + len <= max) {
        chosen.add(i);
        used += len;
      } else if (chosen.isEmpty()) {
        return window(parts.get(i), stems, max);
      }
    }
    Collections.sort(chosen);
    StringBuilder out = new StringBuilder();
    for (int i : chosen) out.append(out.length() == 0 ? "" : sep).append(parts.get(i));
    return out.toString();
  }

  /** Lines, and sentences of long lines, without empty ones. */
  static List<String> segments(String document) {
    List<String> out = new ArrayList<>();
    for (String line : document.split("\n")) {
      for (String s : line.split("(?<=[.!?;])\\s+")) {
        String t = s.replaceAll("\\s+", " ").trim();
        if (!t.isEmpty()) out.add(t);
      }
    }
    return out;
  }

  /** {@code max} characters of a long segment around its first matching word. */
  private static String window(String part, List<String> stems, int max) {
    String low = part.toLowerCase(Locale.forLanguageTag("tr-TR"));
    int hit = -1;
    for (String st : stems) {
      int at = low.indexOf(st);
      if (at >= 0 && (hit < 0 || at < hit)) hit = at;
    }
    if (hit < 0) return clipWords(part, max);
    int start = Math.max(0, hit - max / 3);
    while (start > 0 && !Character.isWhitespace(part.charAt(start - 1))) start--;
    String rest = part.substring(start);
    String lead = start > 0 ? "…" : "";
    return lead + clipWords(rest, max - cp(lead));
  }

  /** At most {@code max} characters, cut at a word, "…" when cut. */
  static String clipWords(String s, int max) {
    if (cp(s) <= max) return s;
    if (max <= 1) return "";
    int end = s.offsetByCodePoints(0, max - 1);
    int space = s.lastIndexOf(' ', end);
    if (space > max / 2) end = space;
    return s.substring(0, end).trim() + "…";
  }

  private static boolean isStopWord(String w) {
    for (String s : STOP_WORDS) if (s.equals(w)) return true;
    return false;
  }

  static int cp(String s) {
    return s.codePointCount(0, s.length());
  }

  private SharedText() {}
}
