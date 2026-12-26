package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/**
 * Whoever of this app listens to the user: the main screen, the camera, the assistant. A microphone hears the app as
 * well: "İyiysen Durdur'a bas" is not the user's "dur", "Acil yardım mı istiyorsun?" no yes. So routine speech waits
 * while somebody listens, and before urgent speech the listening ends ({@link #close}); what had been said by then
 * still counts if it is a call for help, also when the recogniser shows it only later ({@link #withoutOwnWords}). TalkBack needs the closed microphone too: without headphones it says nothing
 * while one is open (SpeechControllerImpl.shouldSilenceSpeechWhenMicrophoneActive in its published source).
 * Main thread only.
 */
final class Ears {
  interface Ear {
    boolean listens();

    /**
     * Closes the microphone. What is still to be done about the words until now (a call for help, or the answer while
     * one runs), for after the urgent words; null when they are lost.
     */
    Runnable close();
  }

  /** Said after the urgent words: the user was in the middle of a sentence. */
  static final String SAY_AGAIN = "Dinlemeyi kestim. Söyleyeceğini baştan söyle.";
  /** The recogniser runs in another process and lets go of the microphone a little later; chosen, not measured. */
  static final long CLOSING_MS = 1_000L;

  private static final List<Ear> EARS = new ArrayList<>();
  private static Runnable whenOver;
  private static long closedAt = Long.MIN_VALUE;
  private static boolean lost;
  /** What was spoken since the listening was ended: its beginning may still be in the recording. */
  private static final List<String> OWN = new ArrayList<>();
  /** Words in a row that make sure it is one of them. */
  private static final int ECHO = 3;

  /** Somebody begins to listen: what was spoken before is not in that recording. */
  static void opened() {
    OWN.clear();
    lost = false;
  }

  static void add(Ear e) {
    if (!EARS.contains(e)) EARS.add(e);
  }

  static void remove(Ear e) {
    EARS.remove(e);
  }

  static boolean listening() {
    for (Ear e : EARS) if (e.listens()) return true;
    return false;
  }

  /** Before urgent speech: nobody listens afterwards. Run the result once the words are on their way; may be null. */
  static Runnable close(long now) {
    Runnable todo = null;
    if (listening()) opened();
    for (Ear e : new ArrayList<>(EARS)) {
      if (!e.listens()) continue;
      closedAt = now;
      Runnable r = e.close();
      if (r == null) lost = true;
      else todo = r;
    }
    return todo;
  }

  /** The microphone may still be open for a moment: TalkBack would say nothing yet. */
  static boolean closing(long now) {
    return closedAt != Long.MIN_VALUE && now - closedAt < CLOSING_MS;
  }

  /** The urgent words as they are to be spoken now, with {@link #SAY_AGAIN} once when the user's were lost. */
  static String speaking(String s) {
    if (OWN.size() == 8) OWN.remove(0);
    OWN.add(String.join(" ", plain(s)));
    boolean was = lost;
    lost = false;
    return was ? s + " " + SAY_AGAIN : s;
  }

  /**
   * A recording that ended when the phone began to speak: the user's words, then perhaps the first of the phone's.
   * Cut where the last {@link #ECHO} words or, at the end, fewer are exactly how something spoken since then begins.
   * For words that are only like them see {@link #withoutWordsLikeOwn}.
   */
  static String withoutOwnWords(String heard) {
    if (heard == null) return null;
    String[] words = plain(heard);
    for (int i = 0; i < words.length; i++) {
      String from = String.join(" ", Arrays.copyOfRange(words, i, Math.min(words.length, i + ECHO)));
      for (String own : OWN)
        if ((own + " ").startsWith(from + " ")) return String.join(" ", Arrays.copyOf(heard.trim().split("\\s+"), i));
    }
    return heard;
  }

  /**
   * The same for what the recogniser may have made of the phone's words: "düştüm" of "Düştün mü?", "acil yardım
   * istiyorsun" of "Acil yardım mı istiyorsun?". A call for help that is gone without them may be the user's or not.
   */
  static String withoutWordsLikeOwn(String heard) {
    String[] words = heard.trim().split("\\s+");
    int best = 0, from = words.length;
    for (int i = 0; i < words.length; i++)
      for (String own : OWN) {
        int like = like(folded(Arrays.copyOfRange(words, i, words.length)), folded(own.split(" ")));
        if (like > best) {
          best = like;
          from = i;
        }
      }
    return from == words.length ? heard : String.join(" ", Arrays.copyOf(words, from));
  }

  /** {@code rest} of {@link #withoutWordsLikeOwn} and the words behind it that the phone did not say exactly so. */
  static String notSpoken(String heard, String rest) {
    String[] words = heard.trim().split("\\s+"), folded = folded(words);
    List<String> own = new ArrayList<>();
    for (String s : OWN) own.addAll(Arrays.asList(folded(s.split(" "))));
    StringBuilder out = new StringBuilder(rest);
    for (int i = rest.isEmpty() ? 0 : rest.split(" ").length; i < words.length; i++)
      if (!own.contains(folded[i])) out.append(' ').append(words[i]);
    return out.toString();
  }

  /**
   * Three of four words follow each other in {@code own} too, with two of its words left out in between at most. One or
   * two words are enough only where it begins, because the recording ends there. How many more are the same than not, or
   * 0: the user's words before it make it less.
   */
  private static int like(String[] heard, String[] own) {
    int best = 0;
    for (int from = 0; from < own.length; from++) {
      if (!sameWord(heard[0], own[from])) continue;
      int same = 1;
      for (int i = 1, last = from, reach = from + 3; i < heard.length; i++, reach++)
        for (int k = last + 1; k <= Math.min(reach, own.length - 1); k++)
          if (sameWord(heard[i], own[k])) {
            same++;
            last = k;
            reach = k + 2; // and one more for the next word
            break;
          }
      if (same * 4 >= heard.length * 3 && (same >= ECHO || from < ECHO)) best = Math.max(best, 2 * same - heard.length);
    }
    return best;
  }

  /** The same stem, or one letter apart in a longer word: "edin" is not "emin". */
  private static boolean sameWord(String a, String b) {
    if (a.equals(b)) return true;
    int stem = Math.min(4, Math.min(a.length(), b.length()) - 1);
    return stem > 2 && (a.startsWith(b.substring(0, stem)) || (stem == 4 && EmergencyWords.oneSlip(a, b)));
  }

  private static String[] folded(String[] words) {
    String[] out = new String[words.length];
    for (int i = 0; i < words.length; i++) out[i] = EmergencyWords.plainFold(words[i]).replace(" ", "");
    return out;
  }

  private static String[] plain(String s) {
    String[] words = s.trim().split("\\s+");
    for (int i = 0; i < words.length; i++)
      words[i] = words[i].toLowerCase(new Locale("tr", "TR")).replaceAll("[^\\p{L}\\p{N}]+", "");
    return words;
  }

  /** What waited while another screen listened is said now. */
  static void whenOver(Runnable r) {
    whenOver = r;
  }

  static void over() {
    if (whenOver != null && !listening()) whenOver.run();
  }

  private Ears() {}
}
