package org.rehber.bileklik;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * A dose, price or date is said as the whole printed number or not at all. "Augmentin 500/125 mg"
 * was read as "125 mg" and "1/2 tablet" as "2 tablet": the patterns started or stopped inside a
 * number, and two frames agree on the same mistake. Java twin of {@code services/ocr/scene.py
 * number_is_piece}; shared examples: {@code smart_text_golden.tsv}.
 */
final class WholeNumber {
  private static final String LETTER = "[" + OcrNumberRepair.LETTERS + "]";

  private static final Pattern GROUP_BEFORE =
      Pattern.compile("(\\d[\\d.,]*)(?:[ \\t]*[.,/\\-–][ \\t]*|[ \\t]+)\\z");
  /** The digit of a name: "D3 1000 IU", "Omega-3 1000 mg". */
  private static final Pattern NAME_BEFORE =
      Pattern.compile("(?:(?<!\\d)(?<!\\d[ \\t])" + LETTER + "-?|" + LETTER + "{2}-?)\\z");
  /** "2x0,5 mg": the number after the multiplier is whole. */
  private static final Pattern TIMES_BEFORE = Pattern.compile("\\d[ \\t]*[xX×*][ \\t]*\\z");
  /** The letters: "12O,50" is not 12. */
  private static final Pattern GROUP_AFTER =
      Pattern.compile("(?:[ \\t]+|[ \\t]*[.,/\\-–xX×*][ \\t]*)\\d|" + LETTER + "{1,2}[.,]?\\d");

  private WholeNumber() {}

  /** "05 mg", "1.2.3 mg": digits or marks are missing. */
  static boolean isDose(String number) {
    return LabelPatterns.NUMBER_FORM.matcher(number).matches();
  }

  /** "12345.678 TL" is none. */
  static boolean isAmount(String number) {
    return LabelPatterns.AMOUNT_FORM.matcher(number).matches();
  }

  /** True when the number starting here may go on to the left: "12 5 mg", "500/125 mg", ".5 mg", "v1.500 mg". */
  static boolean pieceOnTheLeft(String text, int start) {
    String head = text.substring(Math.max(0, start - 24), start);
    if (head.isEmpty() || TIMES_BEFORE.matcher(head).find()) return false;
    char last = head.charAt(head.length() - 1);
    if (last == '.' || last == ',' || Character.isLetterOrDigit(last) || Character.isLowSurrogate(last)
        || Character.getType(last) == Character.OTHER_NUMBER) return true; // "½100 mcg"
    Matcher group = GROUP_BEFORE.matcher(head);
    return group.find() && !NAME_BEFORE.matcher(head.substring(0, group.start())).find();
  }

  /** True when the number ending here may go on to the right, or is the start of a range: "1 250", "2-3 kez". */
  static boolean pieceOnTheRight(String text, int end) {
    return GROUP_AFTER.matcher(text).region(end, text.length()).lookingAt();
  }
}
