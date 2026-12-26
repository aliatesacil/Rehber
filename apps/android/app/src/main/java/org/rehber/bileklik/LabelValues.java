package org.rehber.bileklik;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * The dose, the price and the expiry date printed on a label, as they may be spoken: the whole
 * printed meaning, or nothing. Java twin of {@code services/ocr/label_values.py} and of the expiry
 * rules in {@code app.py}; the reasons are written there. In short:
 *
 * <ul>
 *   <li>how a medicine is taken is said as the printed line, never put together from pieces: "4
 *       tablet" out of "Haftada 1 kez 4 tablet" was read as a dose;
 *   <li>when a part of it is doubtful only the strength is said, and that the rest is not sure;
 *   <li>of several amounts only the one that its label names as the final one is the price; another
 *       currency, a unit price, a discount or a count is none;
 *   <li>a date that may belong to another label is not the expiry date.
 * </ul>
 *
 * <p>The functions of label_values.py that are ported here: bodies 914c160d59bf
 * (android_text_parity_test.py fails when one of them changes).
 *
 * <p>The patterns come from the server's file ({@link LabelPatterns}); shared examples: {@code
 * smart_text_golden.tsv}, {@code label_golden.tsv}.
 */
final class LabelValues {
  /** Stands for a value that was seen but not confirmed. */
  static final String WITHHELD = "(emin değilim)";
  /** A later look at the masked text still knows that there was a usage. */
  static final String WITHHELD_USAGE = "Kullanım: " + WITHHELD;
  /** A line about the medicine that two readings did not read the same. */
  static final String WITHHELD_LINE = "Bir satır " + WITHHELD;

  private static final String MASKED = "\\(emin degilim\\)";

  /** What was found of one kind. */
  static final class Finding {
    /** What may be said, or null. */
    String value;
    /** Seen, but not (all of) it may be said. */
    boolean unsure;
    /** Where the kind's numbers stand, also those that are not said. */
    final List<int[]> spans = new ArrayList<>();
    /** Numbers that may be pieces of another one: never read aloud, not even in the whole text. */
    final List<int[]> doubts = new ArrayList<>();
    /** Dose only: value holds the strengths, how to take it was seen and not understood. */
    boolean usageUnsure;
    /** Dose only: the label says more about the medicine than value holds. */
    boolean restUnsure;
    /** Dose only: a strength was seen that could not be read; it is not in value. */
    boolean strengthUnread;
    /** Dose only: what value is made of. */
    String strengths = "";
    final List<Line> lines = new ArrayList<>();
  }

  /** A line of the label as it is said; {@code other}: no usage rule knows it. */
  static final class Line {
    private final int number;
    final String phrase;
    final boolean other;

    Line(int number, String phrase, boolean other) {
      this.number = number;
      this.phrase = phrase;
      this.other = other;
    }
  }

  /** The strengths and the printed usage of a medicine label. */
  private static final class Dose {
    final List<String> strengths = new ArrayList<>(), usage = new ArrayList<>();
    final List<int[]> strengthSpans = new ArrayList<>(), usageSpans = new ArrayList<>();
    final List<int[]> strengthDoubts = new ArrayList<>(), usageDoubts = new ArrayList<>();
    boolean strengthUnsure, usageUnsure;
    /** "BELOC 50 mg", "PANTPAS 40 mg" when there are several medicines. */
    List<String> named = new ArrayList<>();
    /** Usage and rest in print order. */
    final List<Line> lines = new ArrayList<>();
    /** The lines that no usage rule knows, as printed; restUnsure: there is more than can be said. */
    final List<String> rest = new ArrayList<>();
    final List<int[]> restSpans = new ArrayList<>();
    boolean restUnsure;
  }

  private LabelValues() {}

  // --- Text ---------------------------------------------------------------------------------------

  /** Lower case without accents, one character for one: positions are those of the text. */
  static String fold(String text) {
    char[] out = text.toCharArray();
    for (int i = 0; i < out.length; i++) {
      char c = out[i];
      out[i] = c == 'I' || c == 'İ' ? 'i' : Character.toLowerCase(c);
    }
    return SmartTextAnalyzer.fold(new String(out));
  }

  private static Matcher in(Pattern p, String s, int from, int to) {
    return p.matcher(s.substring(0, to)).region(from, to).useTransparentBounds(true);
  }

  /** What stands at {@code from}, seeing the text before it too; null when the pattern is not there. */
  private static Matcher at(Pattern p, String s, int from) {
    Matcher m = in(p, s, from, s.length());
    return m.lookingAt() ? m : null;
  }

  private static boolean has(Pattern p, String s) {
    return p.matcher(s).find();
  }

  private static boolean has(Pattern p, String s, int from, int to) {
    return in(p, s, from, to).find();
  }

  private static String squeeze(String s) {
    return s.trim().replaceAll("\\s+", " ");
  }

  /** As Python's s[from:to]: what lies outside the text is left out. */
  private static String slice(String s, int from, int to) {
    int end = Math.min(to, s.length());
    return from < end ? s.substring(from, end) : "";
  }

  private static String line(String s, int[] span) {
    return s.substring(span[0], span[1]);
  }

  private static final Pattern LINE = Pattern.compile("[^\\r\\n]+");

  private static List<int[]> lines(String text) {
    List<int[]> out = new ArrayList<>();
    for (Matcher m = LINE.matcher(text); m.find(); )
      if (!m.group().trim().isEmpty()) out.add(new int[] {m.start(), m.end()});
    return out;
  }

  /** The span with the digit groups next to it: masked when it is not clear which number it is. */
  static int[] withNeighbours(String text, int start, int end) {
    int from = Math.max(0, start - 40), left = start;
    for (Pattern p : new Pattern[] {LabelPatterns.PIECE_LEFT, LabelPatterns.PIECE_GLUED}) {
      Matcher m = in(p, text, from, start);
      if (m.find()) left = Math.min(left, m.start());
    }
    // In steps: a page full of numbers would overflow the regex engine's stack.
    int right = end;
    for (int before = -1; before != right; ) {
      before = right;
      Matcher m = in(LabelPatterns.PIECE_RIGHT, text, right, Math.min(text.length(), right + 200));
      if (m.lookingAt()) right = m.end();
    }
    return new int[] {left, right};
  }

  /** The text with {@link #WITHHELD} in place of each span. */
  static String mask(String text, List<int[]> spans) {
    List<int[]> sorted = new ArrayList<>(spans);
    sorted.sort((x, y) -> x[0] != y[0] ? Integer.compare(y[0], x[0]) : Integer.compare(y[1], x[1]));
    StringBuilder sb = new StringBuilder(text);
    int last = text.length();
    int[] before = null;
    for (int[] span : sorted) {
      if (span[1] > last || (before != null && Arrays.equals(before, span))) continue;
      sb.replace(span[0], span[1], WITHHELD);
      last = span[0];
      before = span;
    }
    return sb.toString();
  }

  // --- Dose ---------------------------------------------------------------------------------------

  private static final Pattern NUMBER = Pattern.compile(LabelPatterns.NUMBER_TEXT);
  private static final Pattern PART_END = Pattern.compile("[,;:()]|\\.\\s");
  private static final Pattern NUMBER_WITH_UNIT_OR_FORM =
      Pattern.compile(
          LabelPatterns.NUMBER_TEXT + "\\s*(?:" + LabelPatterns.UNIT_TEXT + "|" + LabelPatterns.FORM_TEXT + ")");
  private static final Pattern UNIT_NEXT = Pattern.compile("\\s*(?:" + LabelPatterns.UNIT_TEXT + ")");
  private static final Pattern PER_NUMBER = Pattern.compile("\\s*/\\s*\\d");
  private static final Pattern UNIT_PER_END = Pattern.compile(LabelPatterns.UNIT_TEXT + "\\s*/\\s*\\z");
  private static final Pattern NUMBER_WITH_UNIT =
      Pattern.compile(LabelPatterns.NUMBER_TEXT + "\\s*" + LabelPatterns.UNIT_TEXT);
  private static final Pattern PERIOD_WITH_FORM =
      Pattern.compile("(?<![\\p{L}\\p{N}_])(?:haftalik|gunluk|aylik)(?![\\p{L}\\p{N}_]).*" + LabelPatterns.FORM_TEXT);
  private static final Pattern COUNT_ALONE =
      Pattern.compile("(?<![a-z\\d])" + LabelPatterns.COUNT_TEXT + "(?![a-z\\d])");
  private static final Pattern HOW_MANY =
      Pattern.compile(LabelPatterns.SPREAD.pattern() + "|" + COUNT_ALONE.pattern());
  private static final Pattern SAYS_OR_DIGIT = Pattern.compile(LabelPatterns.SAYS.pattern() + "|\\d");
  private static final Pattern DIGIT = Pattern.compile("\\d"), DIGIT_OR_HALF = Pattern.compile("\\d|½");
  private static final Pattern TWO_LETTERS = Pattern.compile("[a-z]{2,}"), WORD = Pattern.compile("[a-z]{3,}");
  private static final Pattern READABLE_WORD = Pattern.compile("(?=[a-z]*[aeiou])[a-z]{4,}");
  private static final Pattern NET_AMOUNT = Pattern.compile(LabelPatterns.NUMBER_TEXT + "\\s*(?:gr?|gram|ml)");
  private static final Pattern MASKED_STRENGTH = Pattern.compile(MASKED + "\\s*" + LabelPatterns.UNIT_TEXT);
  private static final Pattern MORE_PARTS = Pattern.compile("\\s*/");
  private static final Pattern LETTER = Pattern.compile("[a-z]");
  private static final Pattern LETTER_OR_DIGIT = Pattern.compile("[a-z\\d]");

  /** The folded line with all that is known to say nothing about how a medicine is taken blanked out. */
  private static String unexplained(String line) {
    for (Pattern p : LabelPatterns.HARMLESS) {
      char[] left = null;
      for (Matcher m = p.matcher(line); m.find(); ) {
        if (left == null) left = line.toCharArray();
        Arrays.fill(left, m.start(), m.end(), ' ');
      }
      if (left != null) line = new String(left);
    }
    return line;
  }

  /** What a line without a usage rule is: part of the usage, or one to be said as printed. */
  private static final class Unknown {
    final boolean usage;
    final int start;

    Unknown(boolean usage, int start) {
      this.usage = usage;
      this.start = start;
    }
  }

  /**
   * Null when nothing in the line is unknown. {@code isName}: the first line, whose unknown words are
   * the product's name. {@code strong}: the label is a medicine's for certain.
   */
  private static Unknown otherLine(String line, boolean isName, boolean strong) {
    String left = unexplained(line);
    Matcher strength = LabelPatterns.STRENGTH.matcher(line);
    boolean hasStrength = strength.find(), says = has(LabelPatterns.SAYS, left);
    String head = hasStrength ? left.substring(0, strength.start()) : isName ? left : "";
    if (has(LETTER, head) && !has(LabelPatterns.SAYS, head)) // "BELOC ZOK 50 mg", "NOVOMİX 30"
      left = blanks(head.length()) + left.substring(head.length());
    boolean amount =
        hasStrength && in(LabelPatterns.BARE_INSULIN, line, strength.start(), line.length()).matches();
    boolean digit = (amount || has(LETTER, left)) && has(DIGIT, left);
    says |= amount && digit; // "250-300: 6 ünite"
    if (!(has(WORD, left) || digit || says) || (!strong && !says)) return null;
    int start =
        hasStrength && !head.trim().isEmpty() && left.substring(0, strength.end()).trim().isEmpty()
            ? strength.end() : 0;
    boolean counted =
        has(DIGIT_OR_HALF, line.substring(start)) || has(COUNT_ALONE, left)
            || has(LabelPatterns.OPEN_END, line) || line.trim().endsWith(":");
    return new Unknown(says && counted && !maybeThePack(line), start);
  }

  private static String blanks(int count) {
    char[] out = new char[count];
    Arrays.fill(out, ' ');
    return new String(out);
  }

  /** Ten or more tablets, without a word that says how often or at most. */
  private static boolean maybeThePack(String line) {
    return has(LabelPatterns.MANY, line)
        && !has(LabelPatterns.FREQUENCY, line) && !has(LabelPatterns.LIMIT, line);
  }

  /** Whether a line is worth a word when it is unclear: not a stray piece of the background. */
  private static boolean isTelling(String phrase) {
    String folded = unexplained(fold(phrase));
    if (has(LabelPatterns.SAYS, folded)) return true;
    Matcher word = READABLE_WORD.matcher(folded);
    return word.find() && word.find();
  }

  private static final Pattern A_SUBSTANCE = // ends with the end of a word where it needs one
      Pattern.compile("(?<![\\p{L}\\p{N}_])" + LabelPatterns.SUBSTANCE_TEXT);

  /** The lines in which something is left that no rule knows. {@code certain}: it is a medicine's label. */
  private static Map<Integer, Unknown> unknownLines(
      String folded, List<int[]> lines, Set<Integer> starts, boolean certain) {
    boolean medicine = certain || !starts.isEmpty() || has(LabelPatterns.LOW_PERCENT, folded);
    for (int i = 0; i < lines.size() && !medicine; i++) {
      int[] line = lines.get(i);
      for (Matcher m = in(LabelPatterns.STRENGTH, folded, line[0], line[1]); m.find() && !medicine; )
        medicine = isStrength(folded, m.start(), m.end(), line) && !NET_AMOUNT.matcher(m.group()).matches();
      for (Matcher m = in(LabelPatterns.PERCENT, folded, line[0], line[1]); !medicine && m.find(); )
        medicine = isPercentStrength(folded, m, line);
    }
    boolean form = medicine || has(LabelPatterns.MEDICINE_FORM, folded), named = false;
    Map<Integer, Unknown> out = new TreeMap<>();
    for (int i = 0; i < lines.size(); i++) {
      int[] span = lines.get(i);
      String line = line(folded, span);
      boolean isName =
          !named && (has(LabelPatterns.STRENGTH, folded, span[0], span[1])
              || has(LabelPatterns.PERCENT_NAME, folded, span[0], span[1])
              || has(A_SUBSTANCE, line)
              || has(TWO_LETTERS, unexplained(slice(line, 0, LabelPatterns.MAX_LINE))));
      named |= isName;
      if (starts.contains(i) || (!form && !has(LabelPatterns.INTAKE, line))) continue;
      Unknown one =
          line.length() > LabelPatterns.MAX_LINE ? new Unknown(false, 0) : otherLine(line, isName, medicine);
      if (one != null) out.put(i, one);
    }
    return out;
  }

  /** Not the pack's net weight or volume ("Net: 250 g", "30 g krem"), not an excipient. */
  private static boolean isStrength(String folded, int start, int end, int[] line) {
    String before = folded.substring(line[0], start), after = folded.substring(end, line[1]);
    String[] left = PART_END.split(before, -1);
    String mine = left[left.length - 1], behind = PART_END.split(after, -1)[0];
    Matcher other = LabelPatterns.EXCIPIENT.matcher(behind);
    if (other.find()
        && has(SAYS_OR_DIGIT, behind.substring(other.end()).replaceAll("\\A[\\p{L}\\p{N}_]*", "")))
      behind = ""; // "FLAGYL 500 mg Alkolle birlikte almayınız"
    if (has(LabelPatterns.EXCIPIENT_LINE, before)
        || has(LabelPatterns.EXCIPIENT, mine + " " + behind)
        || LabelPatterns.NOT_MORE_THAN.matcher(after).lookingAt()) return false;
    if (LabelPatterns.SALT_FIRST.matcher(mine).matches() && !before.trim().isEmpty()) return false;
    Matcher part = LabelPatterns.STRENGTH_PART.matcher(folded.substring(start, end));
    String first = null;
    while (part.find()) {
      String unit = part.group(2);
      if (first == null) first = unit;
      if (part.group(3) != null || !unit.matches("g|gr|gram|ml")) return true;
    }
    if (has(LabelPatterns.NET_WORD, line(folded, line))) return false;
    return !"ml".equals(first) && LabelPatterns.GRAM_FORM.matcher(after).lookingAt();
  }

  /** Where the words of a usage start in this line; empty for any other line. */
  private static List<Integer> usageStarts(String folded, int[] span, boolean hasStrength) {
    String line = line(folded, span);
    List<Integer> found = new ArrayList<>();
    if (has(LabelPatterns.MONEY_LINE, line)) return found;
    for (Pattern p : LabelPatterns.USAGE)
      for (Matcher m = p.matcher(line); m.find(); ) found.add(m.start());
    Matcher times = LabelPatterns.DAYTIME.matcher(line);
    if (times.find() && (hasStrength || has(LabelPatterns.FORM, line))) found.add(times.start());
    Matcher limit = LabelPatterns.LIMIT.matcher(line);
    boolean limited = limit.find();
    Matcher counted = LabelPatterns.COUNT_FORM.matcher(line);
    boolean pack = has(LabelPatterns.PACK_LINE, line) && !limited && !has(LabelPatterns.TAKE, line);
    if (!pack && counted.find()
        && (limited || has(LabelPatterns.TAKE, line)
            || has(LabelPatterns.WHO, line.substring(0, counted.start()))
            || (hasStrength && has(LabelPatterns.WHEN, line)))) found.add(counted.start());
    if (limited && has(NUMBER_WITH_UNIT_OR_FORM, line)) found.add(limit.start());
    if (hasStrength) {
      for (Pattern p : LabelPatterns.MORE_USAGE)
        for (Matcher m = p.matcher(line); m.find(); ) found.add(m.start());
      Matcher age = LabelPatterns.AGE.matcher(line);
      if (age.find() && has(LabelPatterns.NEGATION, line)) found.add(age.start()); // "12 yaşından küçüklere verilmez"
    }
    Matcher often = LabelPatterns.FREQUENCY.matcher(line);
    if (often.find()
        && (has(LabelPatterns.FORM, line) || often.end() >= line.replaceAll("[ .:]+\\z", "").length()))
      found.add(often.start()); // "Günde l tablet", "Haftada" with the number on the next line
    Collections.sort(found);
    return found;
  }

  /** What stands before the usage and is said elsewhere: a label ("S:") or the name and the strength. */
  private static int usagePrefix(String folded, int start, int first, int lineEnd) {
    String prefix = folded.substring(start, first);
    Matcher label = at(LabelPatterns.USAGE_LABEL, folded, start);
    if (label != null && label.end() <= first) return label.end();
    int end = -1;
    for (Matcher m = LabelPatterns.STRENGTH.matcher(prefix); m.find(); ) end = m.end();
    if (end < 0 || has(LabelPatterns.WHO, prefix) || has(LabelPatterns.LIMIT, prefix)) return start;
    if (LabelPatterns.BARE_INSULIN.matcher(prefix).lookingAt()) return start; // "20 IU akşam 14 IU"
    String left = unexplained(folded.substring(start, lineEnd)).substring(end, first - start);
    return has(TWO_LETTERS, left) ? start + end : first;
  }

  /** Numbers in a usage that may be pieces or a range: "1-2 tablet", "2 5 damla", "Günde 2,5 ölçek". */
  private static final Pattern CLOSES = Pattern.compile("[^()\\[\\]]{0,80}[)\\]]");
  private static final Pattern PER_BEFORE =
      Pattern.compile(
          "(?:\\)|(?<![\\p{L}\\p{N}_])" + LabelPatterns.FORM_TEXT
              + "|" + LabelPatterns.NUMBER_TEXT + "\\s*" + LabelPatterns.UNIT_TEXT + ")/\\z");

  /**
   * A mark is glued to the front of the number that may be a digit read wrong: "/5 mg" was "75 mg". Not a
   * bullet or a plus, a bracket that is closed, a dash or a colon after a word, a slash after "ölçek", ")"
   * or "250 mg". Letters and digits in front: {@link WholeNumber#pieceOnTheLeft}.
   */
  private static boolean strayMark(String text, String folded, int start, int end) {
    int from = text.lastIndexOf('\n', start - 1) + 1;
    if (start <= from) return false;
    int last = text.codePointBefore(start), before = start - Character.charCount(last);
    if (Character.isWhitespace(last) || Character.isSpaceChar(last) || isWordChar(last)
        || ".,+&*×•●▪·®™".indexOf(last) >= 0) return false;
    if (last == '(' || last == '[') return !CLOSES.matcher(slice(text, end, end + 81)).lookingAt();
    if ("-–—:=".indexOf(last) >= 0 && before > from) {
      int word = text.codePointBefore(before); // a digit of a decorated font is no word
      if ((Character.isBmpCodePoint(word) && isWordChar(word)) || ")]®™".indexOf(word) >= 0) return false;
    }
    return last != '/' || !has(PER_BEFORE, folded.substring(from, start));
  }

  /** As Python's isalnum(). */
  private static boolean isWordChar(int c) {
    return Character.isLetterOrDigit(c) || Character.getType(c) == Character.OTHER_NUMBER
        || Character.getType(c) == Character.LETTER_NUMBER;
  }

  /** A strength was seen and is neither said nor called doubtful: the listener must be told that it is missing. */
  static boolean strengthUnread(String text) {
    Dose dose = readDose(text);
    if (!dose.strengths.isEmpty() || dose.strengthUnsure) return false;
    String folded = fold(text);
    List<int[]> known = new ArrayList<>(dose.usageSpans);
    for (Matcher m = LabelPatterns.STRENGTH.matcher(folded); m.find(); ) known.add(new int[] {m.start(), m.end()});
    next:
    for (Matcher m = LabelPatterns.LIKE_A_UNIT.matcher(folded); m.find(); ) {
      for (int[] k : known) if (k[0] < m.end() && m.start() < k[1]) continue next;
      return true;
    }
    return false;
  }

  private static List<int[]> numberDoubts(String text, String folded, int start, int end) {
    List<int[]> whole = new ArrayList<>(), out = new ArrayList<>();
    for (Pattern p :
        new Pattern[] {
          LabelPatterns.SPREAD, LabelPatterns.SPREAD_DAYS, LabelPatterns.MULTIPLIER,
          LabelPatterns.AGE_RANGE, LabelPatterns.CLOCK
        })
      for (Matcher m = in(p, folded, start, end); m.find(); ) whole.add(new int[] {m.start(), m.end()});
    next:
    for (Matcher m = NUMBER.matcher(text.substring(0, end)); m.find(); ) {
      int a = m.start(), b = m.end();
      if (a < start) continue;
      for (int[] w : whole) if (w[0] <= a && b <= w[1]) continue next;
      String after = folded.substring(b, end);
      Matcher unit = UNIT_NEXT.matcher(after);
      boolean hasUnit = unit.lookingAt();
      boolean tail =
          (hasUnit && PER_NUMBER.matcher(after.substring(unit.end())).lookingAt())
              || has(UNIT_PER_END, folded.substring(start, a));
      if (WholeNumber.pieceOnTheRight(text, b)
          || (!tail && WholeNumber.pieceOnTheLeft(text, a))
          || (hasUnit && !tail && strayMark(text, folded, a, b))
          || !WholeNumber.isDose(m.group())
          || !(hasUnit || m.group().matches("\\d+"))) out.add(withNeighbours(text, a, b));
    }
    return out;
  }

  /** As Python's strip(marks). */
  private static String strip(String s, String marks) {
    int from = 0, to = s.length();
    while (from < to && marks.indexOf(s.charAt(from)) >= 0) from++;
    while (to > from && marks.indexOf(s.charAt(to - 1)) >= 0) to--;
    return s.substring(from, to);
  }

  private static String tidy(String s) {
    return squeeze(s).replaceAll("\\A[ \\t|~_*•·;:,.\\-–]+|[ \\t|~_*•·;:,.\\-–]+\\z", "");
  }

  private static boolean anyLine(Pattern p, String[] lines) {
    for (String line : lines) if (p.matcher(line).matches()) return true;
    return false;
  }

  /** Line i + 1 is a sentence of its own, not the other half of line i. */
  private static boolean apart(String line, String next) {
    if (".!?;".indexOf(line.charAt(line.length() - 1)) >= 0) return true;
    char first = next.charAt(0);
    String both = line + next;
    return (Character.isUpperCase(first) && !both.equals(both.toUpperCase(Locale.ROOT)))
        || Character.isDigit(first)
        || (Character.getType(first) == Character.OTHER_NUMBER // "½" is none, "²" is one, as in Python
            && Character.getNumericValue(first) >= 0 && Character.getNumericValue(first) <= 9);
  }

  /** One answer asks for the same text several times; no more than the last readings stay. */
  private static final Map<String, Dose> RECENT =
      new LinkedHashMap<String, Dose>(8, 0.75f, true) {
        @Override
        protected boolean removeEldestEntry(Map.Entry<String, Dose> eldest) {
          return size() > 4;
        }
      };

  /** The strengths and the printed usage, with what is doubtful about either; not to be changed. */
  private static Dose readDose(String text) {
    synchronized (RECENT) {
      return RECENT.computeIfAbsent(text, LabelValues::newDose);
    }
  }

  private static Dose newDose(String text) {
    Dose dose = new Dose();
    String folded = fold(text);
    List<int[]> lines = lines(text);
    int n = lines.size();
    boolean anyStrength = has(LabelPatterns.STRENGTH, folded);

    // 1. The lines that say how it is taken, with the lines they run on to; of the others, those with
    // something unknown.
    Map<Integer, List<Integer>> starts = new TreeMap<>();
    String[] raw = new String[n], flat = new String[n];
    boolean[] other = new boolean[n], closed = new boolean[n]; // never a part of a usage; nor these, mostly
    for (int i = 0; i < n; i++) {
      List<Integer> found = usageStarts(folded, lines.get(i), anyStrength);
      if (!found.isEmpty()) starts.put(i, found);
      raw[i] = line(text, lines.get(i)).trim();
      flat[i] = line(folded, lines.get(i)).trim();
      other[i] =
          LabelPatterns.OTHER_VALUE.matcher(flat[i]).lookingAt()
              || LabelPatterns.LONG_NUMBER.matcher(flat[i]).lookingAt()
              || !has(LETTER_OR_DIGIT, flat[i]);
      closed[i] =
          other[i]
              || LabelPatterns.BARE_PACK.matcher(flat[i]).matches()
              || LabelPatterns.STRENGTH.matcher(flat[i]).lookingAt();
    }
    Map<Integer, Unknown> unknown = unknownLines(folded, lines, starts.keySet(), false);
    for (Map.Entry<Integer, Unknown> one : unknown.entrySet())
      if (one.getValue().usage) starts.put(one.getKey(), Collections.singletonList(one.getValue().start));
    unknown.keySet().removeAll(starts.keySet());
    List<int[]> blocks = new ArrayList<>();
    boolean[] used = new boolean[n];
    for (int i : starts.keySet()) {
      if (used[i]) continue;
      int first = i, last = i, head = i - 1;
      if (head >= 0 && !used[head] && !starts.containsKey(head) && !closed[head]
          && !has(LabelPatterns.STRENGTH, flat[head])
          && !LabelPatterns.HEADER_LABEL.matcher(flat[head]).matches()
          && !(unknown.containsKey(head) && apart(raw[head], raw[i]))
          && (has(LabelPatterns.WHO, flat[head])
              || has(LabelPatterns.LIMIT, flat[head])
              || has(LabelPatterns.NEGATION, flat[head])
              || ((has(LabelPatterns.UNFINISHED, flat[head]) || has(LabelPatterns.MAY_GO_ON, flat[head]))
                  && has(LETTER, flat[head])
                  && LabelPatterns.GOES_ON.matcher(flat[head]).lookingAt()))) first = head;
      else if (unknown.containsKey(head) && !used[head] && !apart(raw[head], raw[i]))
        first = head; // "Yalnızca çarşamba" + "günleri 4 tablet"
      while (last + 1 < n) {
        int nxt = last + 1;
        if (LabelPatterns.BARE_INSULIN.matcher(flat[nxt]).lookingAt() && has(LabelPatterns.OPEN_END, flat[last])) {
          last = nxt;
          continue;
        }
        boolean stops = has(LabelPatterns.UNFINISHED, flat[last]), small = Character.isLowerCase(raw[nxt].charAt(0));
        boolean strange = unknown.containsKey(nxt), telling = strange && isTelling(raw[nxt]);
        boolean apart = apart(raw[last], raw[nxt]);
        boolean goesOn =
            stops
                || (small && (!strange || telling))
                || (telling && !apart)
                || LabelPatterns.GOES_ON.matcher(flat[nxt]).lookingAt()
                || (has(LabelPatterns.MAY_GO_ON, flat[last]) && LabelPatterns.NEXT_WORD.matcher(flat[nxt]).lookingAt())
                || (has(LabelPatterns.NEGATION, flat[nxt]) && flat[nxt].split("\\s+").length <= 4
                    && !(strange && apart));
        boolean own =
            starts.containsKey(nxt)
                && !(stops || small || LabelPatterns.NEGATION.matcher(flat[nxt]).lookingAt());
        if (!goesOn || own || other[nxt] || (closed[nxt] && !stops) || isNamedStrength(flat[nxt])) break;
        last = nxt;
      }
      blocks.add(new int[] {first, last});
      for (int k = first; k <= last; k++) used[k] = true;
    }

    // 2. What each of them says, without a label or the product's name and strength in front.
    for (int[] block : blocks) {
      List<String> pieces = new ArrayList<>();
      for (int i = block[0]; i <= block[1]; i++) {
        int lineStart = lines.get(i)[0], a = lineStart, b = lines.get(i)[1];
        List<Integer> mine = starts.get(i);
        if (mine != null && i == block[0]) a = usagePrefix(folded, a, a + mine.get(0), b);
        Matcher end = in(LabelPatterns.OTHER_VALUE, folded, a, b);
        boolean cut = end.find();
        if (!cut) cut = (end = in(LabelPatterns.DATE_LIKE, folded, a, b)).find();
        if (cut) {
          dose.usageUnsure |=
              mine == null || end.start() <= a + Math.max(0, mine.get(mine.size() - 1) - (a - lineStart));
          b = a + folded.substring(a, end.start()).replaceAll("\\s+\\z", "").length();
        }
        dose.usageDoubts.addAll(numberDoubts(text, folded, a, b));
        String part = text.substring(a, b);
        dose.usageUnsure |= has(LabelPatterns.LOST_COUNT, folded, a, b) || part.contains(WITHHELD);
        if (!tidy(part).isEmpty()) {
          pieces.add(block[0] == block[1] ? tidy(part) : squeeze(part));
          dose.usageSpans.add(new int[] {a, b});
        }
      }
      String phrase = tidy(String.join(" ", pieces)), said = fold(phrase);
      boolean amount =
          has(LabelPatterns.COUNT_FORM, said) || has(LabelPatterns.SPREAD, said)
              || has(PERIOD_WITH_FORM, said) || has(NUMBER_WITH_UNIT, said);
      int above = block[0] - 1, below = block[1] + 1;
      boolean waits = has(LabelPatterns.OPEN_END, said) || raw[block[1]].endsWith(":");
      for (int i : new int[] {above, below}) {
        if (i < 0 || i >= n || used[i] || (amount && !(waits && i == below))) continue;
        Matcher pack = LabelPatterns.BARE_PACK.matcher(flat[i]);
        // "Haftada 1 kez" and "4 tablet" on the next line: the amount, or the pack?
        if (pack.matches() && !pack.group(1).matches("0*[1-9]\\d+")) dose.usageUnsure = true;
      }
      dose.usageUnsure |=
          (waits && below < n && LabelPatterns.BARE_COUNT.matcher(flat[below]).matches())
              || has(LabelPatterns.COLUMNS, said)
              || has(LabelPatterns.CUT_OFF, said)
              || maybeThePack(said)
              || LabelPatterns.LOST_INTERVAL.matcher(said).lookingAt()
              || (above >= 0 && LabelPatterns.COUNT_ABOVE.matcher(flat[above]).matches()
                  && LabelPatterns.WANTS_COUNT.matcher(said).lookingAt())
              || (has(LabelPatterns.FREQUENCY, said) && !has(HOW_MANY, said));
      if (!phrase.isEmpty() && !dose.usage.contains(phrase)) {
        dose.usage.add(phrase);
        dose.lines.add(new Line(block[0], phrase, false));
      }
    }
    dose.usageUnsure |=
        !dose.usageDoubts.isEmpty()
            || String.join(", ", dose.usage).length() > LabelPatterns.MAX_USAGE_CHARS
            || dose.usage.size() > LabelPatterns.MAX_USAGE_LINES
            || has(LabelPatterns.WITHHELD_USAGE, folded);
    // "Sabah Öğle Akşam" and "1 0 1": a table that lost its columns
    dose.usageUnsure |= anyLine(LabelPatterns.ONLY_WHEN, flat) && anyLine(LabelPatterns.ONLY_COUNTS, flat);
    readRest(text, folded, lines, unknown, used, dose);

    // 3. The strengths, outside those lines.
    List<String> seen = new ArrayList<>();
    Set<String> names = new HashSet<>();
    for (int[] line : lines) readStrengths(text, folded, line, dose, seen, names);
    if (dose.strengths.size() > LabelPatterns.MAX_STRENGTHS) {
      dose.strengths.clear();
      dose.strengthUnsure = true;
    }
    dose.strengthUnsure |= has(LabelPatterns.GLUED_STRENGTH, folded);
    dose.restUnsure |= has(LabelPatterns.WITHHELD_LINE, folded);
    if (names.size() < 2 || dose.strengths.isEmpty()) dose.named.clear();
    dose.named = new ArrayList<>(new LinkedHashSet<>(dose.named));
    return dose;
  }

  /** The other lines, as printed. Too many, or a number that may be a piece: there is more on the label. */
  private static void readRest(
      String text, String folded, List<int[]> lines, Map<Integer, Unknown> unknown, boolean[] used, Dose dose) {
    for (Map.Entry<Integer, Unknown> one : unknown.entrySet()) {
      int i = one.getKey(), a = lines.get(i)[0] + one.getValue().start, b = lines.get(i)[1];
      String phrase = tidy(text.substring(a, b));
      if (used[i] || phrase.isEmpty() || dose.rest.contains(phrase) || dose.usage.contains(phrase)) continue;
      if (!numberDoubts(text, folded, a, b).isEmpty() || phrase.contains(WITHHELD)) {
        dose.restUnsure = true;
        continue;
      }
      dose.rest.add(phrase);
      dose.restSpans.add(new int[] {a, b});
      dose.lines.add(new Line(i, phrase, true));
    }
    List<String> all = new ArrayList<>(dose.usage);
    all.addAll(dose.rest);
    if (all.size() > LabelPatterns.MAX_USAGE_LINES
        || String.join(", ", all).length() > LabelPatterns.MAX_USAGE_CHARS) {
      dose.restUnsure = true;
      dose.rest.clear();
      dose.restSpans.clear();
      dose.lines.removeIf(line -> line.other);
    }
    dose.lines.sort((x, y) -> Integer.compare(x.number, y.number));
  }

  private static String percentOf(Matcher m) {
    return m.group(1) != null ? m.group(1) : m.group(2);
  }

  private static final Pattern NO_NAME =
      Pattern.compile("\\d\\s*ml(?![\\p{L}\\p{N}_])|(?<![\\p{L}\\p{N}_])ampul(?![\\p{L}\\p{N}_])");

  /** The percentage is a strength, not a discount, fat, cotton or a daily need. */
  private static boolean isPercentStrength(String folded, Matcher m, int[] span) {
    String line = line(folded, span);
    if (has(LabelPatterns.PERCENT_OTHER, line)) return false;
    if (has(LabelPatterns.PERCENT_FORM, line) || at(LabelPatterns.LOW_PERCENT, folded, m.start()) != null) return true;
    if (percentOf(m).matches("0*[1-9]\\d{2,}.*|0*9\\d(?!\\d).*")) return false; // how pure something is
    if (has(LabelPatterns.PERCENT_NAME, line) || has(LabelPatterns.PERCENT_LABEL, folded)) return true;
    if (has(LETTER, NO_NAME.matcher(line).replaceAll(" "))) return false;
    String above = folded.substring(0, span[0]).replaceAll("[\\r\\n ]+\\z", ""); // the name may be on the line above
    above = above.substring(above.lastIndexOf('\n') + 1);
    return has(LabelPatterns.PERCENT_NAME, above) && !has(LabelPatterns.PERCENT_OTHER, above);
  }

  private static void readStrengths(
      String text, String folded, int[] line, Dose dose, List<String> seen, Set<String> names) {
    TreeMap<Integer, Integer> found = new TreeMap<>(); // start -> end
    for (Matcher m = in(LabelPatterns.STRENGTH, folded, line[0], line[1]); m.find(); )
      found.put(m.start(), m.end());
    Map<Integer, String> percents = new HashMap<>();
    int leading = found.isEmpty() ? -1 : found.firstKey(); // the strength that a name may stand before
    for (Matcher m = in(LabelPatterns.PERCENT, folded, line[0], line[1]); m.find(); ) {
      if (!isPercentStrength(folded, m, line)) continue;
      Map.Entry<Integer, Integer> before = found.floorEntry(m.start());
      if (before != null && !percents.containsKey(before.getKey()) && m.start() < before.getValue()) continue;
      percents.put(m.start(), percentOf(m));
      found.put(m.start(), m.end());
      if (leading < 0) leading = m.start();
    }
    next:
    for (Map.Entry<Integer, Integer> one : found.entrySet()) {
      int start = one.getKey(), end = one.getValue();
      for (int[] u : dose.usageSpans) if (u[0] <= start && start < u[1]) continue next;
      String percent = percents.get(start);
      boolean mark = text.charAt(start) != '%' && strayMark(text, folded, start, end);
      if (percent != null) {
        if (mark || !WholeNumber.isDose(percent)) {
          dose.strengthUnsure = true;
          dose.strengthDoubts.add(new int[] {mark ? text.offsetByCodePoints(start, -1) : start, end});
          continue;
        }
      } else {
        if (!isStrength(folded, start, end, line)) continue;
        boolean wrong =
            mark
                || MORE_PARTS.matcher(folded.substring(end, line[1])).lookingAt()
                || PER_NUMBER.matcher(folded.substring(end)).lookingAt()
                || WholeNumber.pieceOnTheLeft(text, start);
        for (Matcher m = LabelPatterns.STRENGTH_PART.matcher(folded.substring(start, end)); m.find(); )
          wrong |= !WholeNumber.isDose(m.group(1));
        if (wrong) {
          dose.strengthUnsure = true;
          int from = Math.min(withNeighbours(text, start, end)[0], mark ? text.offsetByCodePoints(start, -1) : start);
          dose.strengthDoubts.add(new int[] {from, end});
          continue;
        }
      }
      String part = squeeze(text.substring(start, end));
      dose.strengthSpans.add(new int[] {start, end});
      if (!seen.contains(part.toLowerCase(Locale.ROOT))) {
        seen.add(part.toLowerCase(Locale.ROOT));
        dose.strengths.add(part);
      }
      if (start == leading) {
        String phrase = strip(squeeze(text.substring(line[0], end)), " -*•");
        dose.named.add(phrase);
        if (has(WORD, unexplained(line(folded, line)).substring(0, start - line[0]))) names.add(fold(phrase));
      } else if (!dose.named.isEmpty()) {
        dose.named.add(part);
      }
    }
    // Masked before: still seen, still not sure.
    dose.strengthUnsure |= has(MASKED_STRENGTH, line(folded, line));
  }

  /**
   * The strengths and then the printed usage and the lines beside it, joined with ", ". One doubtful
   * strength spoils them all; with a doubtful usage the strengths alone are the value. {@link
   * Finding#restUnsure}: there is more on the label.
   */
  static Finding findDosage(String text) {
    Dose dose = readDose(text);
    Finding f = new Finding();
    f.doubts.addAll(dose.strengthDoubts);
    f.doubts.addAll(dose.usageDoubts);
    f.spans.addAll(dose.strengthSpans);
    f.spans.addAll(dose.usageSpans);
    if (dose.strengthUnsure || (dose.usageUnsure && dose.strengths.isEmpty())) {
      f.unsure = true;
      return f;
    }
    f.strengths = String.join(", ", dose.named.isEmpty() ? dose.strengths : dose.named);
    f.usageUnsure = dose.usageUnsure;
    if (!dose.usageUnsure) {
      f.restUnsure = dose.restUnsure;
      f.lines.addAll(dose.lines);
    }
    f.strengthUnread = strengthUnread(text);
    f.value = joined(f.strengths, f.lines);
    return f;
  }

  /** The strengths and the lines as one value, or null when there is nothing. */
  static String joined(String strengths, List<Line> lines) {
    StringBuilder sb = new StringBuilder(strengths);
    for (Line line : lines) sb.append(sb.length() > 0 ? ", " : "").append(line.phrase);
    return sb.length() > 0 ? sb.toString() : null;
  }

  private static final Pattern MEDICINE_FORM =
      Pattern.compile(LabelPatterns.MEDICINE_FORM.pattern() + "(?!\\s+(?:bilgisayar|pc|kilif))");

  /** A strength, the form or the name of a medicine is printed: not a letter that says "her gün saat 9:00". */
  static boolean isMedicine(String text) {
    String folded = fold(text);
    if (has(LabelPatterns.NAME_ALONE, folded)) return true;
    Dose dose = readDose(text);
    if (!dose.strengths.isEmpty() || dose.strengthUnsure) return true;
    return (!dose.usage.isEmpty() || !dose.rest.isEmpty() || dose.usageUnsure || dose.restUnsure)
        && has(MEDICINE_FORM, folded);
  }

  /**
   * The lines that say how a medicine is taken, or that no rule knows and that are worth a word.
   * {@code certain}: it is a medicine's label, whatever is left of its strength in the text.
   */
  private static List<Telling> tellingLines(String text, boolean certain) {
    String folded = fold(text);
    List<int[]> lines = lines(text);
    boolean anyStrength = has(LabelPatterns.STRENGTH, folded);
    Set<Integer> starts = new HashSet<>();
    for (int i = 0; i < lines.size(); i++)
      if (!usageStarts(folded, lines.get(i), anyStrength).isEmpty()) starts.add(i);
    Map<Integer, Unknown> unknown =
        unknownLines(folded, lines, starts, certain || has(LabelPatterns.NAME_ALONE, folded));
    List<Telling> out = new ArrayList<>();
    for (int i = 0; i < lines.size(); i++) {
      Unknown one = unknown.get(i);
      boolean usage = starts.contains(i) || (one != null && one.usage);
      if (usage || (one != null && isTelling(slice(line(text, lines.get(i)), 0, LabelPatterns.MAX_LINE))))
        out.add(new Telling(lines.get(i), usage));
    }
    return out;
  }

  private static final class Telling {
    final int[] span;
    final boolean usage;

    Telling(int[] span, boolean usage) {
      this.span = span;
      this.usage = usage;
    }
  }

  private static String words(String text) {
    return " " + usageCanon(text) + " ";
  }

  private static final Pattern PRINTED_LETTER = Pattern.compile("[\\p{L}\\p{No}]");
  private static final Pattern PRINTED = Pattern.compile("[\\p{L}\\p{N}_]");

  /**
   * A medicine's label with {@link #WITHHELD_LINE} for every line about its use that the other reading
   * does not have word for word, or that only the other reading has. Other texts stay as they are.
   *
   * @param compared both readings gave the same dose and usage, so only {@code refused} lines are left out of it
   * @param refused lines beside the usage that were not read the same, as printed
   * @param raw the text before anything was withheld; without its strength it may look like no medicine's
   */
  static String withholdLines(
      String text, String other, boolean compared, List<String> refused, String raw) {
    if (!isMedicine(raw) && !isMedicine(other)) return text;
    String mine = words(OcrNumberRepair.normalize(text)), theirs = words(other);
    List<int[]> agreed = new ArrayList<>(), spans = new ArrayList<>();
    if (compared) { // with another usage the lines beside it were not compared
      Dose dose = readDose(text);
      agreed.addAll(dose.usageSpans);
      for (int i = 0; i < dose.rest.size(); i++)
        if (!refused.contains(dose.rest.get(i))) agreed.add(dose.restSpans.get(i));
    }
    List<String> notMine = new ArrayList<>();
    boolean lost = false;
    for (Telling one : tellingLines(other, true)) {
      String words = words(line(other, one.span));
      if (mine.contains(words)) continue;
      notMine.add(words);
      lost |= !one.usage || compared;
    }
    next:
    for (Telling one : tellingLines(text, true)) {
      for (int[] a : agreed) if (a[0] < one.span[1] && one.span[0] < a[1]) continue next;
      String line = line(text, one.span), canon = words(OcrNumberRepair.normalize(line));
      if (!has(PRINTED_LETTER, line.replace(WITHHELD_USAGE, "").replace(WITHHELD, ""))) continue;
      boolean differs = false;
      for (String piece : line.split(Pattern.quote(WITHHELD), -1))
        differs |= has(PRINTED, piece) && !theirs.contains(words(OcrNumberRepair.normalize(piece)));
      for (String phrase : refused) differs |= squeeze(line).contains(phrase);
      for (String words : notMine) differs |= words.contains(canon);
      if (differs) spans.add(one.span);
    }
    StringBuilder sb = new StringBuilder(text);
    for (int i = spans.size() - 1; i >= 0; i--) sb.replace(spans.get(i)[0], spans.get(i)[1], WITHHELD_LINE);
    String out = spans.isEmpty() && lost ? text.replaceAll("\\s+\\z", "") + "\n" + WITHHELD_LINE : sb.toString();
    String one = Pattern.quote(WITHHELD_LINE);
    return out.replaceAll(one + "(?:\\s*" + one + ")+", Matcher.quoteReplacement(WITHHELD_LINE));
  }

  /** A line's words that are not known to be harmless: a dose must not be called "not seen" over it. */
  static boolean unknownLine(String text) {
    boolean shop = has(LabelPatterns.SHOP, fold(text)), first = true;
    for (int[] span : lines(text)) {
      String line = fold(line(text, span));
      String left =
          unexplained(slice(line, 0, LabelPatterns.MAX_LINE)) + slice(line, LabelPatterns.MAX_LINE, line.length());
      boolean says = has(LabelPatterns.SAYS, left), isName = first && !says;
      first &= !has(LETTER, line);
      if (isName || (shop && (has(LabelPatterns.PRICE_LINE, line) || !says))) continue;
      if (has(READABLE_WORD, left)) return true;
    }
    return false;
  }

  /** The text without how the dose is taken; the strength stays. */
  static String withholdUsage(String text) {
    List<int[]> spans = readDose(text).usageSpans;
    if (spans.isEmpty()) return text;
    int first = Integer.MAX_VALUE;
    for (int[] span : spans) first = Math.min(first, span[0]);
    String masked = mask(text, spans);
    if (!fold(masked.substring(0, first)).matches("(?s).*kullan\\w*(?:\\s+\\w+)?\\s*:\\s*"))
      masked = masked.substring(0, first) + WITHHELD_USAGE + masked.substring(first + WITHHELD.length());
    String one = Pattern.quote(WITHHELD);
    return masked.replaceAll(one + "(?:\\s*" + one + ")+", Matcher.quoteReplacement(WITHHELD));
  }

  /** "BELOC 50 mg", not "Kilo başına 25 mg"; on folded text. */
  private static boolean isNamedStrength(String part) {
    for (Matcher m = LabelPatterns.STRENGTH.matcher(part); m.find(); ) {
      if (m.end() != part.length()) continue;
      String name = part.substring(0, m.start());
      return has(WORD, name) && !has(LabelPatterns.SAYS, name);
    }
    return false;
  }

  /**
   * "2.5 mg" = "2,5 mg", "100 IU/ml" = "100 Ü/ml", but "5 mg/5 ml" is not "5 mg". Of several medicines
   * ("BELOC 50 mg, PANTPAS 40 mg") the order counts too.
   */
  static String strengthCanon(String strengths) {
    List<String> out = new ArrayList<>();
    boolean named = false;
    for (String part : strengths.split(", ")) {
      String folded = fold(part);
      named |= isNamedStrength(folded);
      Matcher percent = LabelPatterns.PERCENT.matcher(folded);
      if (percent.matches()) {
        out.add("%" + canonNumber(percent.group(1) != null ? percent.group(1) : percent.group(2)));
        continue;
      }
      for (Matcher m = LabelPatterns.STRENGTH_PART.matcher(folded); m.find(); ) {
        String tail = m.group(3) == null ? "" : m.group(3);
        Matcher per = NUMBER.matcher(tail);
        out.add(
            canonNumber(m.group(1)) + canonUnit(m.group(2))
                + (tail.isEmpty() ? "" : "/" + (per.find() ? canonNumber(per.group()) : "")
                    + tail.replaceAll("[^a-z]", "")));
      }
    }
    if (!named) Collections.sort(out);
    return String.join("|", out);
  }

  private static String canonUnit(String unit) {
    String u = unit.replaceAll("[\\s.\\-]", "");
    if (u.matches("(?:antixa)?(?:iu|unite|u)")) return "iu";
    switch (u) {
      case "µg":
      case "μg":
      case "mikrogram":
        return "mcg";
      case "miligram":
        return "mg";
      case "gram":
      case "gr":
        return "g";
      default:
        return u;
    }
  }

  private static final Pattern GROUPED = Pattern.compile("([1-9]\\d{0,2}([.,])\\d{3}(?:\\2\\d{3})*)([.,]\\d+)?");

  /** '2,5' = '2.5'; '1.000' = 1000, but '0.125' = '0,125'; every form {@link WholeNumber#isDose} takes. */
  private static String canonNumber(String n) {
    Matcher m = GROUPED.matcher(n);
    boolean grouped = m.matches() && !n.matches("\\d+,\\d+"); // "1,250 mg" is 1.25
    String plain = grouped ? m.group(1).replaceAll("[.,]", "") + (m.group(3) == null ? "" : m.group(3)) : n;
    if (!plain.matches("\\d+(?:[.,]\\d+)?")) return n;
    return new BigDecimal(plain.replace(',', '.')).stripTrailingZeros().toPlainString();
  }

  private static final Pattern USAGE_TOKEN = Pattern.compile("\\d+(?:[.,]\\d+)*|[a-z]+|[+/%\\-](?=\\s*\\d)");
  private static final Map<String, String> SAME_WORDS = new HashMap<>();

  static {
    String[] pairs =
        ("bir 1 iki 2 uc 3 dort 4 bes 5 alti 6 yedi 7 sekiz 8 dokuz 9 on 10 kere kez defa kez").split(" ");
    for (int i = 0; i < pairs.length; i += 2) SAME_WORDS.put(pairs[i], pairs[i + 1]);
  }

  /** The words and numbers of a usage in their order: "Aç karnına" is not "Tok karnına", "iki defa" is "2 kez". */
  static String usageCanon(String usage) {
    String folded = fold(usage).replaceAll("(?<=\\d)\\s*[x×*]\\s*(?=\\d)", "x").replaceAll("[µμ]g", "mcg");
    StringBuilder sb = new StringBuilder();
    for (Matcher m = USAGE_TOKEN.matcher(folded); m.find(); )
      sb.append(sb.length() > 0 ? " " : "").append(SAME_WORDS.getOrDefault(m.group(), m.group()));
    return sb.toString();
  }

  // --- Price --------------------------------------------------------------------------------------

  private static final String[] MONEY_GROUPS = {"foreign", "lira", "masked", "kurus", "after"};
  private static final Pattern ALONE = Pattern.compile("[^\\p{L}\\p{N}_]*\\d+[.,]\\d{2}[^\\p{L}\\p{N}_]*");
  private static final Pattern CENTS = Pattern.compile("\\d[.,]\\d{2}(?![\\p{L}\\p{N}_])");
  private static final Pattern MARK_BEFORE = Pattern.compile("[ \\t][.,]\\z|,\\z");
  private static final Pattern LIRA = Pattern.compile(LabelPatterns.LIRA_TEXT);
  private static final Pattern WORD_END = Pattern.compile("\\s*[a-z]*\\z");

  private static final class Amount {
    /** With its unit, or null when it may not be said. */
    String value;
    /** 0-6, -1 for a list price, null when it is no price. */
    Integer rank;
    int start, end, line;
    boolean doubt, masked;
    /** A whole number without a currency. */
    boolean bare;
  }

  private static final class Hit {
    final int start, end, from, to;
    final String name;
    final String kurusAfter;

    Hit(int start, int end, int from, int to, String name, String kurusAfter) {
      this.start = start;
      this.end = end;
      this.from = from;
      this.to = to;
      this.name = name;
      this.kurusAfter = kurusAfter;
    }

    boolean meets(int a, int b) {
      return start < b && a < end;
    }
  }

  private static void add(List<Hit> hits, int start, int end, String name) {
    for (Hit h : hits) if (h.meets(start, end)) return;
    hits.add(new Hit(start, end, start, end, name, null));
  }

  private static List<Hit> moneyIn(String folded, List<int[]> lines, int number) {
    int[] span = lines.get(number);
    String line = line(folded, span), above = number > 0 ? line(folded, lines.get(number - 1)) : null;
    List<Hit> hits = new ArrayList<>();
    for (Matcher m = LabelPatterns.AMOUNT.matcher(line); m.find(); ) {
      for (String name : MONEY_GROUPS) {
        if (m.group(name) == null) continue;
        hits.add(new Hit(m.start(), m.end(), m.start(name), m.end(name), name, m.group("kurusafter")));
        break;
      }
    }
    if (has(LabelPatterns.PRICE_LABEL, line)
        || (above != null && ALONE.matcher(line).matches() && !has(CENTS, above)
            && has(LabelPatterns.PRICE_LABEL, above)))
      for (Matcher m = LabelPatterns.PLAIN_AMOUNT.matcher(line); m.find(); ) add(hits, m.start(), m.end(), "plain");
    for (Matcher label = LabelPatterns.PRICE_LABEL.matcher(line); label.find(); ) {
      // Masked before: the total is still seen, and the subtotal is not taken for it.
      Matcher m = at(LabelPatterns.MASKED_AFTER_LABEL, folded, span[0] + label.end());
      if (m != null && m.end() - span[0] - label.end() <= 60
          && (m.end("number") <= span[1] || !has(LETTER_OR_DIGIT, line.substring(label.end()))))
        add(hits, m.start("number") - span[0], m.end("number") - span[0], "masked");
      // "TOPLAM: 486": a whole number alone after its label
      m = at(LabelPatterns.AFTER_LABEL, folded, span[0] + label.end());
      if (m != null && m.end("number") - m.start("number") <= 6)
        add(hits, m.start("number") - span[0], m.end("number") - span[0], "plain");
    }
    hits.sort((x, y) -> Integer.compare(x.start, y.start));
    return hits;
  }

  /** Every amount of money with the rank its line gives it. */
  private static List<Amount> amounts(String text, String folded, List<int[]> lines) {
    List<Amount> out = new ArrayList<>();
    for (int number = 0; number < lines.size(); number++) {
      int a = lines.get(number)[0];
      String line = line(folded, lines.get(number));
      List<Hit> hits = moneyIn(folded, lines, number);
      boolean columns = areColumns(line, hits);
      for (int k = 0; k < hits.size(); k++) {
        Hit h = hits.get(k);
        Amount one = new Amount();
        // A number after its label may reach into the next line.
        String before = slice(line, k > 0 ? hits.get(k - 1).end : 0, h.start);
        String after = slice(line, h.end, k + 1 < hits.size() ? hits.get(k + 1).start : line.length());
        one.rank = columns ? null : rank(folded, lines, number, line, before, after, h, a);
        one.line = number;
        String raw = text.substring(a + h.from, a + h.to);
        int[] whole = {a + h.from, a + h.to};
        one.doubt =
            h.name.equals("foreign") || h.name.equals("masked") || raw.equals(WITHHELD)
                || h.kurusAfter != null || !WholeNumber.isAmount(raw);
        one.masked = one.doubt && !h.name.equals("foreign");
        if (!one.doubt)
          one.doubt = one.masked = isPiece(text, line, h, whole) || isSplit(folded, lines, number, line, raw);
        if (h.kurusAfter != null) {
          Matcher word = WORD_END.matcher(h.kurusAfter);
          int unit = word.find() ? h.kurusAfter.length() - word.start() : 0;
          whole[1] = a + h.end - unit;
        } else if (one.masked) {
          whole = withNeighbours(text, whole[0], whole[1]);
          while (whole[1] < text.length() && LabelPatterns.SUPER_TEXT.indexOf(text.charAt(whole[1])) >= 0) whole[1]++;
        }
        one.start = whole[0];
        one.end = whole[1];
        one.value = one.doubt ? null : raw + (h.name.equals("kurus") ? " kuruş" : " TL");
        one.bare = h.name.equals("plain") && raw.matches("\\d+");
        out.add(one);
      }
    }
    return out;
  }

  /** "MATRAH KDV G.TOPLAM 100,00 20,00 120,00": the names first, then their amounts. */
  private static boolean areColumns(String line, List<Hit> hits) {
    if (hits.size() < 2 || has(LabelPatterns.COLUMN_LABEL, slice(line, hits.get(0).end, line.length()))) return false;
    Matcher label = LabelPatterns.COLUMN_LABEL.matcher(slice(line, 0, hits.get(0).start));
    return label.find() && label.find();
  }

  private static Integer rank(
      String folded, List<int[]> lines, int number, String line, String before, String after, Hit h, int a) {
    String context = before;
    if (number > 0 && !has(LETTER, slice(line, 0, h.start) + after)) {
      String above = line(folded, lines.get(number - 1)); // the amount stands alone: its label is above
      if (!has(LabelPatterns.AMOUNT, above) && !has(LabelPatterns.PLAIN_AMOUNT, above)
          && has(LabelPatterns.PRICE_LABEL, above)) context = above + " " + before;
    }
    if (at(LabelPatterns.UNIT_AFTER, folded, a + h.end) != null
        || has(LabelPatterns.UNIT_BEFORE, before)
        || LabelPatterns.NOT_THE_PRICE_AFTER.matcher(after).lookingAt()
        || has(LabelPatterns.OLD, context)
        || has(LabelPatterns.NOT_THE_PRICE, before)) return null;
    int rank = 0;
    for (int i = 0; rank == 0 && i < LabelPatterns.FINAL_LABELS.length; i++)
      if (has(LabelPatterns.FINAL_LABELS[i], context)) rank = LabelPatterns.FINAL_RANKS[i];
    return (rank == 0 || rank == 2) && has(LabelPatterns.LIST, context) ? -1 : rank;
  }

  /** The number may go on to the left or to the right. */
  private static boolean isPiece(String text, String line, Hit h, int[] whole) {
    boolean left =
        h.name.equals("after") || h.name.equals("plain")
            ? has(MARK_BEFORE, text.substring(Math.max(0, whole[0] - 2), whole[0]))
            : WholeNumber.pieceOnTheLeft(text, whole[0])
                && !has(LabelPatterns.LABEL_DOT, slice(line, 0, h.from));
    return left || WholeNumber.pieceOnTheRight(text, whole[1])
        || (whole[1] < text.length() && LabelPatterns.SUPER_TEXT.indexOf(text.charAt(whole[1])) >= 0);
  }

  /** "45" and "90 TL" on two lines: 45,90? */
  private static boolean isSplit(String folded, List<int[]> lines, int number, String line, String raw) {
    if (!raw.matches("\\d+") || has(LETTER, LIRA.matcher(line).replaceAll(""))) return false;
    for (int i : new int[] {number - 1, number + 1})
      if (i >= 0 && i < lines.size()
          && line(folded, lines.get(i)).replaceAll("\\A[ ₺,.]+|[ ₺,.]+\\z", "").matches("\\d{1,4}")) return true;
    return false;
  }

  /** The value of an amount in lira, also of one in kuruş; null when the marks do not add up. */
  static BigDecimal priceCanon(String price) {
    BigDecimal amount = SmartTextAnalyzer.canonAmount(price);
    return amount != null && price.endsWith(" kuruş")
        ? amount.movePointLeft(2).setScale(2, java.math.RoundingMode.HALF_UP) : amount;
  }

  private static final Pattern LEADERS = Pattern.compile("[.·_]{3,}|…");

  /** "Lahmacun.........85 TL": the dots are no part of the amount. The length stays the same. */
  private static String withoutLeaders(String text) {
    char[] out = text.toCharArray();
    for (Matcher m = LEADERS.matcher(text); m.find(); ) {
      Arrays.fill(out, m.start(), m.end(), '~');
      out[m.start()] = out[m.end() - 1] = ' ';
    }
    return new String(out);
  }

  private static final Pattern PER_END = Pattern.compile("/\\s*\\z");
  private static final Pattern PER_END_OR_LINE_START =
      Pattern.compile("/\\s*\\z|(?:\\A|\\n)[^\\p{L}\\p{N}_]*\\z");

  /** A pack in grams or millilitres. */
  private static final class Size {
    final boolean liquid;
    final BigDecimal amount;

    Size(String number, String unit) {
      int shift = unit.matches("kg|kilo|lt?|litre") ? 3 : unit.equals("cl") ? 1 : 0;
      liquid = unit.matches("lt?|litre|ml|cl");
      amount = new BigDecimal(number.replace(',', '.')).movePointRight(shift);
    }

    Size(Size one, int times) {
      liquid = one.liquid;
      amount = one.amount.multiply(BigDecimal.valueOf(times));
    }

    String key() {
      return liquid + " " + amount.stripTrailingZeros().toPlainString();
    }
  }

  /** "1 KG 89,90 TL" and "500 G" on one label: which is the amount for? "1 KG = 46,60 TL" is a unit price. */
  private static boolean severalPacks(String folded) {
    Set<String> sizes = new HashSet<>();
    for (Matcher m = LabelPatterns.PACK.matcher(folded); m.find(); ) {
      boolean one = m.group("number").matches("1|100");
      if (!has(one ? PER_END_OR_LINE_START : PER_END, folded.substring(0, m.start())))
        sizes.add(new Size(m.group("number"), m.group("unit")).key());
    }
    return sizes.size() > 1;
  }

  private static final Pattern TIMES_BEFORE = Pattern.compile("(?<!\\d)(\\d{1,2})\\s*[x×]\\s*\\z");

  /** A line "1 KG 149,90 TL" that is not the price per kilo of the pack that costs {@code value}. */
  private static boolean anotherPack(String folded, String value) {
    Matcher per = LabelPatterns.PER_PACK.matcher(folded);
    if (!per.find()) return false;
    Size one = new Size(per.group("number"), per.group("unit"));
    Map<String, Size> packs = new HashMap<>();
    for (Matcher m = LabelPatterns.PACK.matcher(folded); m.find(); ) {
      Matcher times = TIMES_BEFORE.matcher(folded.substring(0, m.start())); // "SU 6x1,5 L"
      int count = times.find() ? Integer.parseInt(times.group(1)) : 1;
      Size pack = new Size(new Size(m.group("number"), m.group("unit")), count);
      packs.put(pack.key(), pack);
    }
    packs.remove(one.key());
    if (packs.size() != 1) return !packs.isEmpty();
    Size pack = packs.values().iterator().next();
    BigDecimal price = priceCanon(per.group("amount")), said = priceCanon(value);
    if (pack.liquid != one.liquid || price == null || said == null) return true;
    double want = price.doubleValue() * pack.amount.doubleValue() / one.amount.doubleValue();
    return Math.abs(want - said.doubleValue()) > Math.max(0.02, 0.005 * want);
  }

  /**
   * The final amount to pay: the one its label names as such, or the only amount there is. Several
   * amounts without a deciding label, and any other currency, are "seen, not sure".
   */
  static Finding findPrice(String printed) {
    Finding f = new Finding();
    String text = withoutLeaders(printed);
    String folded = fold(text);
    List<int[]> lines = lines(text);
    List<Amount> amounts = amounts(text, folded, lines);
    if (amounts.isEmpty()) return priceInWords(text, folded, lines, f);
    List<Amount> usable = new ArrayList<>();
    boolean any = false, labelledTotal = false;
    for (Amount x : amounts) {
      if (x.masked) f.doubts.add(new int[] {x.start, x.end});
      any |= x.value != null || x.doubt;
      if (x.rank == null) continue;
      usable.add(x);
      labelledTotal |= x.rank >= 4 && !x.bare;
    }
    List<Amount> chosen = usable.isEmpty() ? null : best(folded, lines, amounts, usable, labelledTotal);
    if (chosen == null) {
      f.unsure = any;
      if (any) for (Amount x : amounts) f.spans.add(new int[] {x.start, x.end});
      return f;
    }
    f.value = chosen.get(0).value;
    for (Amount x : chosen) f.spans.add(new int[] {x.start, x.end});
    return f;
  }

  /** The amounts that are the price, all of the same value; null when that is not sure. */
  private static List<Amount> best(
      String folded, List<int[]> lines, List<Amount> amounts, List<Amount> usable, boolean labelledTotal) {
    if (labelledTotal) usable.removeIf(x -> x.bare); // "TOPLAM 5" (items) and "TOPLAM TUTAR 120,50"
    int best = Integer.MIN_VALUE, lastLine = -1;
    for (Amount x : usable) best = Math.max(best, x.rank);
    List<Amount> chosen = new ArrayList<>();
    HashSet<BigDecimal> values = new HashSet<>();
    for (Amount x : usable) {
      if (x.rank != best) continue;
      if (x.doubt) return null;
      chosen.add(x);
      values.add(priceCanon(x.value));
      lastLine = Math.max(lastLine, x.line);
    }
    String value = chosen.get(0).value;
    if (values.size() != 1 || (best < 2 && (severalPacks(folded) || anotherPack(folded, value)))) return null;
    Matcher credit = LabelPatterns.CREDIT.matcher(folded); // "Taksitli 24.000 TL", "Peşin 21.500 TL"
    if (best < 4 && credit.find() && !priceCanon(value).equals(priceCanon(credit.group(1)))) return null;
    if (best < 4 && hasCondition(folded, lines, amounts, chosen, best)) return null;
    if (best == 2 && isSomeonesPrice(line(folded, lines.get(chosen.get(0).line)), usable)) return null;
    for (int n = 0; n < lines.size(); n++) {
      String line = line(folded, lines.get(n));
      // "TOPLAM 5 ADET" and "Kablo 30 TL": the total was not read
      if (best <= 0 && has(LabelPatterns.COUNT_ONLY, line)) return null;
      // "TOPLAM 100,00", "İNDİRİM 20,00": what is left to pay is not on it
      if (best == 4 && n > lastLine && has(LabelPatterns.DISCOUNT_LINE, line))
        for (Amount x : amounts) if (x.line == n) return null;
    }
    return chosen;
  }

  /** "KARTLA 79,90 TL": a price that not everyone pays. Beside "FİYAT 100,00 TL" both are named. */
  private static boolean hasCondition(
      String folded, List<int[]> lines, List<Amount> amounts, List<Amount> chosen, int best) {
    Set<Integer> priced = new HashSet<>(), mine = new HashSet<>();
    for (Amount x : amounts) priced.add(x.line);
    for (Amount x : chosen) mine.add(x.line);
    for (int n = 0; n < lines.size(); n++)
      if (has(LabelPatterns.CONDITION, line(folded, lines.get(n)))
          && (best < 2 || !priced.contains(n) || mine.contains(n))) return true;
    return false;
  }

  /** "Öğrenci fiyatı 40,00" beside "Tam fiyat 60,00": the word says whose price it is. */
  private static boolean isSomeonesPrice(String line, List<Amount> usable) {
    Set<BigDecimal> values = new HashSet<>();
    for (Amount x : usable) if (x.value != null) values.add(priceCanon(x.value));
    Matcher whose = LabelPatterns.WHOSE_PRICE.matcher(line);
    return values.size() > 1 && whose.find()
        && !LabelPatterns.ANYONES_PRICE.matcher(whose.group(1)).lookingAt();
  }

  /** No amount with a currency sign: a banknote's "200 TÜRK LİRASI", or a price table. */
  private static Finding priceInWords(String text, String folded, List<int[]> lines, Finding f) {
    Matcher note = LabelPatterns.BANKNOTE.matcher(folded);
    if (note.find() && !WholeNumber.pieceOnTheLeft(text, note.start(1))) {
      f.value = note.group(1) + " TL";
      f.spans.add(new int[] {note.start(1), note.end(1)});
      return f;
    }
    Matcher words = LabelPatterns.LIRA_WORDS.matcher(folded);
    if (words.find()) {
      f.unsure = true;
      f.doubts.add(withNeighbours(text, words.start(1), words.end(1)));
      return f;
    }
    if (has(LabelPatterns.PRICE_LABEL, folded))
      for (int[] span : lines) if (ALONE.matcher(line(folded, span)).matches()) f.spans.add(span);
    if (f.spans.isEmpty()) // "MUZ KG", "69,95"; "KİTAP 125 LİRA"
      for (Matcher m = LabelPatterns.LONE_AMOUNT.matcher(folded); m.find(); ) f.spans.add(new int[] {m.start(), m.end()});
    f.unsure = !f.spans.isEmpty(); // "FİYAT", "ADET", "45,90", "2": a table
    return f;
  }

  // --- Expiry date --------------------------------------------------------------------------------

  private static final Pattern SPACED_SKT = Pattern.compile("s\\.?\\s*k\\.?\\s*t");
  private static final Pattern SPACED_LETTERS = Pattern.compile("[\\p{L}\\p{N}_]\\.?\\s*[\\p{L}\\p{N}_]\\.?\\s");
  private static final Pattern NUMERIC_DATE = Pattern.compile("(\\d{1,2})([./\\-])(\\d{1,2})\\2(\\d{2}|\\d{4})");

  private interface Each {
    void label(Matcher m);
  }

  /** Every match of an expiry label pattern that is not a street ("Gül Sk. T: 12-2025"). */
  private static void eachLabel(Pattern p, String text, Each each) {
    for (Matcher m = p.matcher(text); m.find(); )
      if (!(SPACED_SKT.matcher(fold(m.group())).lookingAt() && isStreet(text, m.start(), m.group()))) each.label(m);
  }

  /** "Lale Sk. T. 12/2025": a word stands before letters that are apart. */
  static boolean isStreet(String text, int start, String label) {
    return SPACED_LETTERS.matcher(label).lookingAt()
        && has(LabelPatterns.STREET, text.substring(Math.max(0, start - 30), start));
  }

  /** EXP 05/03/2027 is March or May, 27-08-15 is 2015 or 2027: the label does not say. */
  private static boolean orderUnclear(String label, String value) {
    Matcher m = NUMERIC_DATE.matcher(value);
    if (!m.matches()) return false;
    int first = Integer.parseInt(m.group(1)), month = Integer.parseInt(m.group(3)), last = Integer.parseInt(m.group(4));
    boolean english = LabelPatterns.ENGLISH_LABEL.matcher(fold(label).trim()).lookingAt();
    if (last > 99) return english && !m.group(2).equals(".") && first <= 12 && month <= 12 && first != month;
    // Otherwise it cannot be year-month-day, or it is the same day either way.
    if (first < 20 || first > 40 || month < 1 || month > 12 || last < 1 || last > 31 || first == last) return false;
    return english || m.group(2).equals("-") || last < 20;
  }

  /** Another date further on in the line without a label of its own; null when there is none. */
  private static int[] secondDateOnLine(String text, int end, LocalDate date) {
    int stop = text.indexOf('\n', end);
    String rest = text.substring(end, stop < 0 ? text.length() : stop);
    for (Matcher m = LabelPatterns.ANY_DATE.matcher(rest); m.find(); ) {
      if (has(LabelPatterns.OWN_DATE_LABEL, fold(rest.substring(0, m.start())))) return null;
      LocalDate other = SmartTextAnalyzer.parseExpiryDate(squeeze(m.group(1)));
      if (other != null && !other.equals(date)) return new int[] {end + m.start(1), end + m.end(1)};
    }
    return null;
  }

  /** The date next to an expiry label. */
  static Finding findExpiry(String text) {
    Finding f = new Finding();
    LocalDate[] first = {null};
    boolean[] sure = {true}, clear = {true};
    List<int[]> open = new ArrayList<>();
    eachLabel(LabelPatterns.EXPIRY, text, m -> {
      String value = squeeze(m.group(1)).replaceAll("\\s*([./\\-])\\s*", "$1"); // "10.01 .2027"
      LocalDate date = SmartTextAnalyzer.parseExpiryDate(value);
      int end = m.end(1);
      Matcher before = LabelPatterns.DATE_BEFORE.matcher(text.substring(0, m.start()));
      boolean dateBefore = before.find();
      if (dateBefore) f.spans.add(new int[] {before.start(1), before.end(1)});
      boolean doubt =
          date == null
              || SmartTextAnalyzer.ambiguousShortYear(value)
              || dateBefore
              || at(LabelPatterns.DATE_GOES_ON, text, end) != null
              || has(LabelPatterns.PRODUCTION_BEFORE, text.substring(Math.max(0, m.start() - 60), m.start()))
              || at(LabelPatterns.PRODUCTION_AFTER, text, end) != null
              // Two boxes in view, or a label read against the wrong date: which one is it?
              || (first[0] != null && !first[0].equals(date));
      for (Matcher next; (next = at(LabelPatterns.NEXT_DATE, text, end)) != null; end = next.end(1)) {
        String other = squeeze(next.group(1));
        if ((date == null ? SmartTextAnalyzer.parseExpiryDate(other) == null
                : date.equals(SmartTextAnalyzer.parseExpiryDate(other)))
            || !(other.matches(".*\\d{4}.*")
                || other.replaceAll("\\d", "9").equals(value.replaceAll("\\d", "9")))) break;
        doubt = true;
      }
      if (doubt) {
        sure[0] = false;
        end = withNeighbours(text, end, end)[1];
      } else {
        int[] second = secondDateOnLine(text, end, date);
        // Every number was read; which date it is stays open.
        if (second != null) open.add(second);
        if (second != null || orderUnclear(m.group(), value)) clear[0] = false;
      }
      f.spans.add(new int[] {m.start(1), end});
      if (f.value == null) {
        f.value = value;
        first[0] = date;
      }
    });
    eachLabel(LabelPatterns.EXPIRY_THEN_PRODUCTION, text, m -> {
      Matcher next = at(LabelPatterns.NEXT_DATE, text, m.end(1));
      sure[0] = false;
      f.spans.add(new int[] {m.start(1), next == null ? m.end(1) : next.end(1)});
    });
    if (f.spans.isEmpty()) {
      sure[0] = false;
      eachLabel(LabelPatterns.EXPIRY_NO_DATE, text, m -> f.spans.add(new int[] {m.start(1), m.end(1)}));
    }
    if (f.spans.isEmpty()) {
      // "TETT (-18°C): 01.06.2027": a date near the label, but not clearly its own.
      eachLabel(LabelPatterns.EXPIRY_LABEL, text, m -> {
        Matcher date = in(LabelPatterns.ANY_DATE, text, m.end(), Math.min(text.length(), m.end() + 48));
        if (date.find() && !has(LabelPatterns.PRODUCTION_WORD, text, m.end(), date.start()))
          f.spans.add(new int[] {date.start(1), date.end(1)});
      });
      f.unsure = !f.spans.isEmpty();
      return f;
    }
    if (sure[0] && clear[0]) return f;
    f.value = null;
    f.unsure = true;
    if (!sure[0]) f.doubts.addAll(f.spans);
    f.spans.addAll(open);
    return f;
  }

  private static final Pattern PRINTED_WORD = Pattern.compile("[\\p{L}\\p{No}]{2}");

  /** A date stands on the label whose own words do not say that it is another one (made, opened, paid). */
  static boolean dateOfUnknownKind(String text) {
    for (Matcher m = LabelPatterns.ANY_DATE_FORM.matcher(text); m.find(); ) {
      int start = text.lastIndexOf('\n', m.start() - 1) + 1;
      if (!has(PRINTED_WORD, text.substring(start, m.start()))) // the label is the line above
        start = text.lastIndexOf('\n', start - 2) + 1;
      if (!has(LabelPatterns.KNOWN_DATE, fold(text.substring(start, m.start())))) return true;
    }
    return false;
  }

  private static final Pattern DIGITS = Pattern.compile("\\d+");
  private static final Pattern MONTH_WORD = Pattern.compile("[\\p{L}\\p{No}]{3}");

  /**
   * True when the print gives another expiry date than the code on the pack, or two of them (server:
   * app._printed_against): a second pack is in view, or one of them is misread.
   */
  static boolean printContradicts(String raw, LocalDate code) {
    String text = OcrNumberRepair.normalize(raw);
    HashSet<LocalDate> dates = new HashSet<>();
    boolean[] allSame = {true};
    eachLabel(LabelPatterns.EXPIRY, text, m -> {
      String printed = squeeze(m.group(1)).replaceAll("\\s*([./\\-])\\s*", "$1");
      LocalDate date = SmartTextAnalyzer.parseExpiryDate(printed);
      if (date == null) return;
      dates.add(date);
      allSame[0] &= sameDate(printed, date, code);
    });
    if (dates.size() > 1 && !allSame[0]) return true;
    String value = findExpiry(text).value;
    return value != null && !sameDate(value, SmartTextAnalyzer.parseExpiryDate(value), code);
  }

  /** "08.2027" on the box and 15.08.2027 in the code are the same date; "14.08.2027" is another. */
  private static boolean sameDate(String printed, LocalDate date, LocalDate code) {
    int parts = has(MONTH_WORD, printed) ? 1 : 0;
    for (Matcher m = DIGITS.matcher(printed); m.find(); ) parts++;
    return date.getYear() == code.getYear() && date.getMonth() == code.getMonth()
        && (parts < 3 || date.getDayOfMonth() == code.getDayOfMonth());
  }
}
