package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * Going through a read text at one's own pace: the next or previous sentence, or the current one
 * letter by letter (names, passwords, codes). A sighted reader glances back; this is that glance.
 * Pure Java, unit-tested.
 */
final class ReadingCursor {
  static final String NOTHING = "Henüz okunmuş yazı yok. Önce Yazı oku ile bir şey oku.";
  /** Spelling more than this in one go is no longer listened to. */
  private static final int SPELL_MAX = 60;
  private static final Locale TR = Locale.forLanguageTag("tr-TR");
  private static final Set<String> ABBREVIATIONS =
      new HashSet<>(
          Arrays.asList(
              "dr", "prof", "doç", "av", "sok", "sk", "cad", "cd", "mah", "mh", "apt", "no", "tel",
              "vb", "vs", "örn", "bkz", "alm", "ltd", "şti", "a.ş", "t.c", "yrd", "öğr", "gör", "uzm",
              "tic", "san", "blv", "bul", "kat", "sn", "saat"));

  private final List<String> sentences = new ArrayList<>();
  private int at = -1;

  ReadingCursor(String text) {
    StringBuilder line = new StringBuilder();
    for (String raw : (text == null ? "" : text).split("\\R")) {
      String s = raw.trim().replaceAll("\\s+", " ");
      // A line that goes on in lower case is the same sentence, broken by the width of the paper.
      boolean goesOn = line.length() > 0 && !s.isEmpty() && Character.isLowerCase(s.charAt(0)) && !ends(line);
      if (goesOn) line.append(' ').append(s);
      else {
        split(line.toString());
        line.setLength(0);
        line.append(s);
      }
    }
    split(line.toString());
  }

  private static boolean ends(CharSequence s) {
    char c = s.charAt(s.length() - 1);
    return c == '.' || c == '!' || c == '?' || c == ':';
  }

  private void split(String line) {
    int start = 0;
    for (int i = 0; i < line.length() - 1; i++) {
      char c = line.charAt(i);
      if (c != '.' && c != '!' && c != '?' && c != '…') continue;
      if (line.charAt(i + 1) != ' ' || (c == '.' && !endsHere(line, start, i))) continue;
      sentences.add(line.substring(start, i + 1).trim());
      start = i + 2;
    }
    String rest = start < line.length() ? line.substring(start).trim() : "";
    if (!rest.isEmpty()) sentences.add(rest);
  }

  /** A full stop at {@code dot} ends a sentence unless it belongs to "Dr.", "No. 5" or "3. kat". */
  private static boolean endsHere(String line, int start, int dot) {
    int w = line.lastIndexOf(' ', dot);
    String word = line.substring(Math.max(start, w + 1), dot).toLowerCase(TR);
    if (ABBREVIATIONS.contains(word)) return false;
    char next = line.charAt(dot + 2 <= line.length() - 1 ? dot + 2 : dot + 1);
    return !(word.matches("\\d{1,3}") && Character.isLowerCase(next));
  }

  int size() {
    return sentences.size();
  }

  String current() {
    return sentences.isEmpty() ? NOTHING : sentences.get(Math.max(0, at));
  }

  String next() {
    if (sentences.isEmpty()) return NOTHING;
    if (at + 1 >= sentences.size()) return "Yazı bitti. Son cümle: " + current();
    return sentences.get(++at);
  }

  String previous() {
    if (sentences.isEmpty()) return NOTHING;
    if (at <= 0) {
      at = 0;
      return "Baştasın. " + current();
    }
    return sentences.get(--at);
  }

  String position() {
    if (sentences.isEmpty()) return NOTHING;
    return (Math.max(0, at) + 1) + ". cümle, toplam " + sentences.size() + ".";
  }

  /** The current sentence letter by letter, with Turkish letter names. */
  String spell() {
    if (sentences.isEmpty()) return NOTHING;
    String s = current();
    StringBuilder b = new StringBuilder();
    for (int i = 0; i < s.length() && i < SPELL_MAX; i++) {
      if (b.length() > 0) b.append(", ");
      b.append(letter(s.charAt(i)));
    }
    if (s.length() > SPELL_MAX) b.append(", devamı var");
    return b.toString();
  }

  private static String letter(char c) {
    String low = String.valueOf(c).toLowerCase(TR);
    int i = "abcçdefgğhıijklmnoöprsştuüvyzqwx".indexOf(low);
    if (i >= 0)
      return new String[] {
        "a", "be", "ce", "çe", "de", "e", "fe", "ge", "yumuşak ge", "he", "ı", "i", "je", "ke",
        "le", "me", "ne", "o", "ö", "pe", "re", "se", "şe", "te", "u", "ü", "ve", "ye", "ze", "kü",
        "çift ve", "iks"
      }[i];
    switch (c) {
      case ' ': return "boşluk";
      case '.': return "nokta";
      case ',': return "virgül";
      case ':': return "iki nokta";
      case ';': return "noktalı virgül";
      case '-': case '–': return "tire";
      case '_': return "alt çizgi";
      case '/': return "eğik çizgi";
      case '@': return "et işareti";
      case '#': return "kare işareti";
      case '*': return "yıldız";
      case '+': return "artı";
      case '=': return "eşittir";
      case '?': return "soru işareti";
      case '!': return "ünlem";
      case '\'': case '’': return "kesme işareti";
      case '"': case '“': case '”': return "tırnak";
      case '(': return "parantez aç";
      case ')': return "parantez kapat";
      case '&': return "ve işareti";
      case '%': return "yüzde";
      case '₺': return "lira işareti";
      default: return low;
    }
  }
}
