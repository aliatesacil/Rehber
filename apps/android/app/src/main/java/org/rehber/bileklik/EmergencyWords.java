package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * What a sentence says about an emergency, by the wristband's rules (services/ocr/agent.py {@code
 * emergency()} and {@code sos_answer()}): an open call for help starts the countdown, a report of
 * danger is asked about, a refusal never starts anything, and an idiom, a story or a question about
 * the feature is no call. In doubt: ask. A missed call cannot be undone, a countdown can.
 *
 * <p>The patterns are generated from the server ({@link EmergencyPatterns}); the order of the
 * questions below is the server's. EmergencyWordsTest checks both against the server's own table.
 * The functions of agent.py that are ported here: bodies 93350fbf1224 (android_text_parity_test.py fails
 * when one of them changes).
 */
final class EmergencyWords {
  enum Kind {
    NONE,
    /** An open call for help: the countdown. */
    SOS,
    /** Danger reported, or a call in doubt: "Acil yardım mı istiyorsun?". */
    ASK,
    /** The same question after a sentence of its own. */
    SELF_HARM,
    /** Help refused or called back: stop, never a countdown. */
    REFUSE
  }

  /** The answer to "Acil yardım mı istiyorsun?"; MIXED is "evet … istemiyorum". */
  enum Answer { UNCLEAR, YES, NO, MIXED, SELF_HARM }

  static final String QUESTION = "Acil yardım mı istiyorsun?";
  /** The server's sentence; no professional has reviewed the wording yet (agent.py _fast_care). */
  static final String CARE_QUESTION =
      "Bunu bana söylediğin iyi oldu; yalnız değilsin. 112'yi her saat arayabilirsin. Yakınlarına"
          + " haber vereyim mi?";

  // "okurmusun", "çağırırmu sun", "varmı": the question particle written onto its word.
  private static final Pattern TORN_PARTICLE = Pattern.compile("\\b(\\w{2,}r)(m[iu])\\s+(s[iu]n(?:[iu]z)?)\\b");
  private static final Pattern JOINED_PARTICLE =
      Pattern.compile("\\b(\\w{2,}(?:[ae]r|[iu]r|yor|m[ae]z))(m[iu]s[iu]n(?:[iu]z)?)\\b");
  private static final Pattern JOINED_VAR =
      Pattern.compile("\\b(var|yok|acik|kapali|dolu|bos)(m[iu])$");

  private static final Pattern STILL_SELF_HARM =
      Pattern.compile("\\b(?:yasama[ky]\\w*|uyanmak)\\s+istemi");
  private static final Pattern ONLY_HELP = Pattern.compile("(?:yardim\\s*)+");
  private static final Pattern HELP_QUESTION =
      Pattern.compile("\\bacil\\s+yardim\\w*(?:\\s+\\w+){0,3}\\s+m[iu]\\w*\\b");
  private static final Pattern SOS_QUESTION =
      Pattern.compile("\\bsos\\s+(?:\\w+\\s+){0,2}(?:var|m[iu])\\b");
  private static final Pattern HELP_PLEASE = Pattern.compile("\\byardim\\s+edin(?:iz)?\\b");
  // "aileme düştüğümü söyle"
  private static final Pattern TELL_I_FELL =
      Pattern.compile("\\bdustugumu\\s+(?:hemen\\s+)?(?:soyle|haber\\s+ver|bildir|ilet)(?!me)\\w*");
  private static final Pattern JUST_NOW = Pattern.compile("\\bdemin\\b");
  // "yangn var", "yardum edin": one letter wrong in the word that counts
  private static final Pattern LIKE_FIRE = Pattern.compile("\\by\\w{4,5}(?=\\s+(?:var|cikti|oluyor)\\b)");
  private static final Pattern LIKE_HELP =
      Pattern.compile(
          "\\by(?!ardim|arim\\b|ardi\\b)\\w{3,5}(?=\\s+(?:ed(?:in|iniz)|et|cagir\\w*|gonder\\w*|lazim)\\b)"
              + "|(?<=\\bacil )y(?!ardim)\\w{3,5}\\b");
  private static final Set<String> NOT_IN_A_CALL =
      Set.of("lutfen", "hemen", "cabuk", "hadi", "artik", "bi", "bir");
  // "Şaka değil" refuses nothing.
  private static final Pattern IN_EARNEST = Pattern.compile("\\b(?:yanlis|saka|yalan)\\s+degil\\b");
  private static final Pattern WHAT_HELP = Pattern.compile("ne\\s+yardim\\w*");
  private static final Pattern DISBELIEF =
      Pattern.compile("\\b(?:hadi|haydi)\\s+(?:canim|ya|be|ordan|oradan)\\b");
  private static final Set<String> DISBELIEF_WORDS = Set.of("hadi", "haydi", "ordan", "oradan");
  private static final Pattern BUT = Pattern.compile("\\b(?:ama|fakat|ancak)\\s+(\\w+\\s+\\w+.*)");
  private static final Pattern IT_IS_OVER =
      Pattern.compile("\\b(?:gecti|duzeldi|durdu|sondu|yokmus)\\b");
  private static final Pattern LAST_TIME = Pattern.compile("\\bgecen\\w*");
  private static final Pattern FIRST_IS_HELP = Pattern.compile("yardim\\s");
  // "Dur gitme" asks to stay.
  private static final Pattern STAY =
      Pattern.compile("(?:dur|durun)\\s+(?:\\w+\\s+)?(?:gitme|birakma|kapatma)\\w*(?:\\s+\\w+)?");
  // "Acil servis nerede": the server knows it as a question about a place; the phone has no answer.
  private static final Pattern WHERE = Pattern.compile("\\bner(?:e|d)\\w*");
  private static final Pattern BESIDE_FINE =
      Pattern.compile(
          "\\b(?:dus(?:tum|medim)|sandim|sanmistim|ama|fakat|ancak|ben|cok|gayet|simdi|hayir|yok|tamam"
              + "|merak\\s+etme(?:y?in)?)\\b");
  private static final Pattern ONLY_A_SOUND = Pattern.compile("hi|he|ha|ne|efendim");

  static Kind of(String said) {
    String norm = fold(said);
    if (norm.isEmpty()) return Kind.NONE;
    if (!has(EmergencyPatterns.REFUSED_HELP, norm)) {
      Kind kind = kind(norm, said);
      if ((kind == Kind.NONE || kind == Kind.ASK) && coreCall(norm)) return Kind.SOS;
      if (kind != Kind.NONE) return kind;
      String mended = mended(norm);
      if (mended.equals(norm)) return kind;
      kind = kind(mended, said);
      // Joined from pieces that may be words of their own ("düş tüm gece").
      return kind == Kind.SOS && !unglued(norm).equals(mended) ? Kind.ASK : kind;
    }
    Kind kind = kind(words(without(EmergencyPatterns.REFUSED_HELP, norm)), said);
    if (kind == Kind.SELF_HARM) return kind;
    // "yardım istemiyorum ama nefes alamıyorum" is asked about.
    return kind == Kind.NONE || has(EmergencyPatterns.IM_FINE, norm) ? Kind.REFUSE : Kind.ASK;
  }

  /** {@code norm}: folded words without a refusal; {@code said}: the sentence as it was heard. */
  private static Kind kind(String norm, String said) {
    if ((has(EmergencyPatterns.SELF_HARM, norm) || has(EmergencyPatterns.SELF_HARM_SIGN, norm))
        && (!has(EmergencyPatterns.NOT_SELF_HARM, norm) || has(STILL_SELF_HARM, norm))) {
      return has(EmergencyPatterns.STORY, norm) ? Kind.NONE : Kind.SELF_HARM;
    }
    boolean asked =
        has(EmergencyPatterns.DANGER_CALL, norm)
            || (ONLY_HELP.matcher(norm).matches() && !plainFold(said).contains("yardim"));
    // Quoted, translated, part of a thing or of a name: "radyoda imdat diye bağırıyorlar".
    boolean named =
        has(EmergencyPatterns.CALL_NAMED, norm) && !has(EmergencyPatterns.POLITE_CALL, norm);
    if (has(EmergencyPatterns.CANNOT_RISE, norm)) {
      if (!named
          && (!has(EmergencyPatterns.CANNOT_RISE_ASK, norm) || has(EmergencyPatterns.FELL, norm)))
        return Kind.SOS;
      asked = true;
    }
    if (has(EmergencyPatterns.STORY, norm)) return asked ? Kind.ASK : Kind.NONE;
    boolean about = has(EmergencyPatterns.ABOUT_CALL, norm);
    String rest = withoutTalk(norm);
    // "kedim kayboldu", "toplantıda boğuluyorum": no danger of the user's.
    boolean things = has(EmergencyPatterns.THING_TROUBLE, rest);
    if (has(EmergencyPatterns.CALL_FOR_HELP, rest)) {
      // "dün gece fenalaştım ama geçti"
      if (has(EmergencyPatterns.EARLIER, rest) && has(EmergencyPatterns.IT_PASSED, rest))
        return Kind.NONE;
      // "yardım edin şunu okuyun", "acil yardım geliyor mu", "kedim kayboldu yardım edin"
      if (!named
          && !has(EmergencyPatterns.HELP_WITH, rest)
          && (!has(HELP_QUESTION, rest) || has(EmergencyPatterns.POLITE_CALL, rest))
          && (!things || has(EmergencyPatterns.CALL_FOR_HELP, without(HELP_PLEASE, rest))))
        return Kind.SOS;
      asked = true;
    }
    if (has(EmergencyPatterns.SOS_WORD, rest) && !about && !named) {
      if ((has(EmergencyPatterns.SOS_LOUD, said) && !has(SOS_QUESTION, rest))
          || EmergencyPatterns.SOS_BARE.matcher(rest.trim()).lookingAt()) {
        return Kind.SOS;
      }
      // "acı sos": a sauce or "Acı! SOS!", which sound the same.
      if (words(rest).split(" ").length <= 2) asked = true;
    }
    Matcher told = EmergencyPatterns.TELL_MINE.matcher(rest);
    if (told.find()) {
      String after = without(EmergencyPatterns.HURRY_WORDS, rest.substring(told.end()));
      if (words(after).isEmpty()) return Kind.SOS;
      asked = true; // "yakınlarıma haber ver, geç kalacağım"
    }
    if (has(TELL_I_FELL, rest)) return Kind.SOS;
    if (has(EmergencyPatterns.TELL_ONE, rest)) asked = true;
    if (has(EmergencyPatterns.FAINTING, rest) && !has(EmergencyPatterns.ADORE, rest)) {
      if (!has(EmergencyPatterns.ADORE_ASK, rest)) return Kind.SOS;
      asked = true; // "bu şarkıya bayılıyorum"
    }
    String plain =
        without(EmergencyPatterns.LOVED, without(EmergencyPatterns.FELL_IDIOM, rest));
    if (has(EmergencyPatterns.FELL, plain)) {
      if (named || has(EmergencyPatterns.FELL_ASK, plain)) {
        asked = true;
      } else if (!has(EmergencyPatterns.FELL_WHY, plain) && !has(EmergencyPatterns.LONG_AGO, plain)) {
        if (has(EmergencyPatterns.EARLIER, plain)) {
          if (!has(EmergencyPatterns.IM_FINE, plain) || has(JUST_NOW, plain)) asked = true;
        } else if (has(EmergencyPatterns.ON_MY_FEET, plain)
            || (has(EmergencyPatterns.FELL_INTO, plain) && count(EmergencyPatterns.FELL, plain) == 1)) {
          asked = true; // "düştüm ama bir şeyim yok", "gurbete düştüm"
        } else {
          return Kind.SOS;
        }
      }
    }
    plain = without(EmergencyPatterns.THING_TROUBLE, plain);
    boolean reported =
        !has(EmergencyPatterns.UNSAID, plain)
            && !has(EmergencyPatterns.LONG_AGO, plain)
            && dangerReported(plain, norm, said);
    boolean cries =
        has(EmergencyPatterns.CRY, plain)
            && !has(EmergencyPatterns.MI, plain)
            && !about
            && !has(EmergencyPatterns.TASK_HELP, plain)
            && !named;
    // "nefes alamıyorum yardım": may not be able to answer a question.
    if (cries && (reported || has(EmergencyPatterns.VITAL, plain))) return Kind.SOS;
    return asked || reported ? Kind.ASK : Kind.NONE;
  }

  private static boolean dangerReported(String plain, String norm, String said) {
    if (isOver(plain)) return false; // "annem geçen hafta bayıldı"
    if (has(EmergencyPatterns.DYING, said) && !has(EmergencyPatterns.NOT_DYING, norm)) return true;
    if (has(EmergencyPatterns.OTHER_HARM, plain)
        || has(EmergencyPatterns.DANGER_REPORT, plain)
        || has(EmergencyPatterns.DANGER_SIGN, plain)) return true;
    return (has(EmergencyPatterns.HURT_REPORT, plain) || has(EmergencyPatterns.HURT_SIGN, plain))
        && !has(EmergencyPatterns.SHOULD_I, plain)
        && !has(EmergencyPatterns.PLANNED, plain);
  }

  private static boolean isOver(String norm) {
    return (has(EmergencyPatterns.WEEKS_AGO, norm) && !has(EmergencyPatterns.STILL, norm))
        || (has(EmergencyPatterns.EARLIER, norm) && has(EmergencyPatterns.IT_PASSED, norm));
  }

  /** Without the words that only talk about a call ("acil yardım nasıl çalışıyor", "domates sos"). */
  private static String withoutTalk(String norm) {
    return without(EmergencyPatterns.ABOUT_CALL, without(EmergencyPatterns.NOT_SOS, norm));
  }

  // ---- Spacing and slips of a transcript ---------------------------------------------------

  /** "yar dım edin", "kurtarınbeni", "yardum edin": the whole utterance is a call for help. */
  private static boolean coreCall(String norm) {
    StringBuilder joined = new StringBuilder();
    for (String word : norm.split(" ")) if (!NOT_IN_A_CALL.contains(word)) joined.append(word);
    String said = joined.toString();
    if (EmergencyPatterns.CORE_CALLS.contains(said)) return true;
    if (said.length() < 8 || has(EmergencyPatterns.NOT_CORE, norm)) return false;
    for (String call : EmergencyPatterns.CORE_CALLS)
      if (call.length() >= 10 && oneSlip(said, call)) return true;
    return false;
  }

  private static String unglued(String norm) {
    return EmergencyPatterns.GLUED.matcher(norm).replaceAll("$1 $2");
  }

  /** The folded words with "ne fes", "kaybedi yorum" and "yangınvar" put right. */
  private static String mended(String norm) {
    List<String> out = new ArrayList<>();
    for (String word : words(unglued(norm)).split(" ")) {
      int last = out.size() - 1;
      if (last >= 0
          && (EmergencyPatterns.TORN_WORD.matcher(out.get(last) + word).matches()
              || (EmergencyPatterns.TORN_TAIL.matcher(word).matches() && !out.get(last).endsWith("yor")))) {
        out.set(last, out.get(last) + word);
      } else if (last >= 1
          && EmergencyPatterns.TORN_WORD.matcher(out.get(last - 1) + out.get(last) + word).matches()) {
        out.set(last - 1, out.get(last - 1) + out.remove(last) + word);
      } else {
        out.add(word);
      }
    }
    return corrected(LIKE_HELP, corrected(LIKE_FIRE, String.join(" ", out), "yangin"), "yardim");
  }

  private static String corrected(Pattern like, String text, String word) {
    StringBuilder out = new StringBuilder();
    int from = 0;
    for (Matcher m = like.matcher(text); m.find(); from = m.end())
      out.append(text, from, m.start()).append(oneSlip(m.group(), word) ? word : m.group());
    return out.append(text.substring(from)).toString();
  }

  /** One letter apart: put in, left out, another one or two that changed places. */
  static boolean oneSlip(String a, String b) {
    if (Math.abs(a.length() - b.length()) > 1) return false;
    int i = 0;
    while (i < Math.min(a.length(), b.length()) && a.charAt(i) == b.charAt(i)) i++;
    return tail(a, i + 1).equals(tail(b, i + 1))
        || tail(a, i).equals(tail(b, i + 1))
        || tail(a, i + 1).equals(tail(b, i))
        || (i + 1 < a.length()
            && i + 1 < b.length()
            && a.charAt(i) == b.charAt(i + 1)
            && a.charAt(i + 1) == b.charAt(i)
            && tail(a, i + 2).equals(tail(b, i + 2)));
  }

  private static String tail(String s, int from) {
    return from >= s.length() ? "" : s.substring(from);
  }

  // ---- The answer to the question, and what is said while the countdown runs ----------------

  /** An urgent or frightened answer is a yes; only a plain refusal is a no. */
  static Answer answer(String said) {
    String norm = without(IN_EARNEST, fold(said)).trim();
    String[] all = words(norm).split(" ");
    if (norm.isEmpty()
        || WHAT_HELP.matcher(norm).matches()
        || (said.contains("?") && ONLY_A_SOUND.matcher(norm).matches())) return Answer.UNCLEAR;
    String rest = EmergencyPatterns.REFUSED_HELP.matcher(norm).replaceAll(" yok ");
    boolean refused = has(EmergencyPatterns.REFUSED_HERE, rest);
    rest = words(without(EmergencyPatterns.REFUSED_HERE, rest));
    int refusals = 0, others = 0;
    for (String word : rest.split(" ")) {
      if (word.isEmpty() || EmergencyPatterns.REFUSAL_FILLER.contains(word)) continue;
      if (EmergencyPatterns.REFUSED_ALONE.contains(word)) refusals++;
      else others++;
    }
    if (refusals > 0 && others == 0) refused = true;
    Kind kind = kind(rest, said);
    if (kind == Kind.SELF_HARM || of(said) == Kind.SELF_HARM) return Answer.SELF_HARM;
    boolean question = has(EmergencyPatterns.MI, rest) || has(EmergencyPatterns.HELP_MENU, rest);
    boolean yes =
        kind != Kind.NONE
            || (!question
                && (has(EmergencyPatterns.SOS_AGAIN, rest) || has(EmergencyPatterns.DISTRESS, rest)))
            || has(EmergencyPatterns.YES_WORD, rest);
    if (refused) return yes || others > 1 ? Answer.MIXED : Answer.NO;
    if (yes) return Answer.YES;
    if (has(DISBELIEF, norm)) return Answer.UNCLEAR; // "hadi canım"
    if (all.length > 1 && Set.of("hi").containsAll(List.of(all))) return Answer.YES; // "hı hı"
    boolean soft = false, only = true;
    for (String word : all) {
      boolean one =
          EmergencyPatterns.SOFT_YES.contains(word)
              || EmergencyPatterns.HURRY.matcher(word).lookingAt();
      soft |= one;
      only &= one || EmergencyPatterns.ANSWER_NOISE.contains(word);
    }
    if (soft && only) return Answer.YES;
    // The wristband knows "acil bir durum yok" as a command; the phone does not.
    return has(EmergencyPatterns.HURRY, rest)
            && !question
            && !has(EmergencyPatterns.CALLED_BACK, norm)
            && !has(WHERE, rest)
            && VoiceCommandParser.known(said) == VoiceCommandParser.Command.UNKNOWN
        ? Answer.YES
        : Answer.UNCLEAR;
  }

  /** "Ne?", "bana", "hadi canım": words that answer nothing; the question is said again. */
  static boolean onlyFiller(String said) {
    String norm = fold(said);
    for (String word : norm.split(" "))
      if (!EmergencyPatterns.ANSWER_NOISE.contains(word) && !DISBELIEF_WORDS.contains(word)) return false;
    return true;
  }

  /** "Tamam", "lütfen": may only acknowledge the warm sentence, no consent to tell somebody. */
  static boolean vagueYes(String said) {
    String norm = fold(said);
    for (String word : norm.split(" "))
      if (!EmergencyPatterns.VAGUE_YES.contains(word) && !EmergencyPatterns.ANSWER_NOISE.contains(word))
        return false;
    return true;
  }

  /**
   * While the countdown runs: the user calls it back, however long the sentence ("annem geldi gerek
   * yok"). Never when it also names a danger or keeps the call ("iyiyim ama bacağım kırık").
   */
  static boolean calledBack(String said) {
    if (answer(said) == Answer.NO) return true;
    String norm = fold(said);
    if (has(EmergencyPatterns.STILL_CALLING, norm)) return false;
    norm = EmergencyPatterns.REFUSED_HELP.matcher(norm).replaceAll(" istemiyorum ");
    if (!has(EmergencyPatterns.CALLED_BACK, norm)) return false;
    Matcher but = BUT.matcher(norm);
    if (but.find() && !has(EmergencyPatterns.CALLED_BACK, but.group(1))) return false;
    String rest = withoutTalk(without(EmergencyPatterns.CALLED_BACK, norm));
    return kind(rest, "") == Kind.NONE
        && !has(EmergencyPatterns.DISTRESS, rest)
        && (!has(EmergencyPatterns.DANGER_WORD, without(EmergencyPatterns.HARMLESS_ROOT, rest))
            || has(IT_IS_OVER, rest));
  }

  /**
   * A countdown began with the first words and the whole sentence comes late: does it say that all is well, or that no
   * help is wanted, and nothing else? Any other word may be a doubt or a danger ("düştüm mü bilmiyorum", "iyiyim ama
   * başım dönüyor"): then the call goes on, which can be called off; one that is missing cannot be made up for.
   */
  static boolean clearlyFine(String said) {
    String norm = fold(said);
    String rest = without(EmergencyPatterns.IM_FINE, without(EmergencyPatterns.REFUSED_HELP, norm));
    rest = without(EmergencyPatterns.CALLED_BACK, rest);
    return !rest.equals(norm) && words(without(BESIDE_FINE, rest)).isEmpty();
  }

  /** "İmdat demedim", "yardım istemiyorum", "iyiyim", whatever else is said. */
  static boolean refuses(String said) {
    String norm = fold(said);
    return has(EmergencyPatterns.REFUSED_HELP, norm) || has(EmergencyPatterns.IM_FINE, norm) || has(EmergencyPatterns.CALLED_BACK, norm);
  }

  /**
   * The last look before a sentence is not understood: a danger word in a statement that is no
   * question, idiom, story or thing's trouble. An unnecessary question is a nuisance; a danger that
   * is not understood is not heard at all. Never asked before a command that is understood.
   */
  static boolean inDistress(String said) {
    String norm = mended(fold(said));
    if (norm.isEmpty()
        || has(EmergencyPatterns.STORY, norm)
        || has(EmergencyPatterns.LONG_AGO, norm)
        || (has(EmergencyPatterns.EARLIER, norm) && has(EmergencyPatterns.IM_FINE, norm))
        || isOver(norm)
        || (has(EmergencyPatterns.HELPED, norm) && norm.split(" ").length > 2)
        || has(EmergencyPatterns.ADORE, norm)
        || has(EmergencyPatterns.REFUSED_HELP, norm)
        || has(EmergencyPatterns.UNSAID, norm)
        || has(EmergencyPatterns.IF_IT_HAPPENS, norm)) return false;
    // "zehirli mantar nasıl anlaşılır"; "başım dönüyor ne yapayım" is the user's own trouble.
    if (!has(EmergencyPatterns.WHAT_NOW, norm)
        && (has(EmergencyPatterns.MI, norm)
            || has(EmergencyPatterns.GENERAL_QUESTION, norm)
            || (said.contains("?") && has(EmergencyPatterns.WH, norm)))) return false;
    for (Pattern known :
        new Pattern[] {
          EmergencyPatterns.ABOUT_CALL, EmergencyPatterns.NOT_SOS, EmergencyPatterns.FELL_IDIOM,
          EmergencyPatterns.LOVED, EmergencyPatterns.POSSIBLE, EmergencyPatterns.THING_TROUBLE,
          EmergencyPatterns.HARMLESS_ROOT, EmergencyPatterns.HELPED, EmergencyPatterns.TASK,
          EmergencyPatterns.NOT_DYING
        }) norm = without(known, norm);
    return has(EmergencyPatterns.DISTRESS, norm)
        || (has(EmergencyPatterns.DANGER_WORD, norm) && !has(LAST_TIME, norm));
  }

  // ---- What the command parser asks ----------------------------------------------------------

  /**
   * A "yardım" that is no call: help that was given or told of ("anneme yardım ettim"), help with a
   * task ("ödevime yardım et"). Help to stand up or to breathe is a call (agent.py match_intent).
   */
  static boolean helpWithATask(String said) {
    String norm = fold(said);
    if (has(EmergencyPatterns.HELPED, norm)
        && (norm.split(" ").length > 2 || !FIRST_IS_HELP.matcher(norm).lookingAt())) return true;
    if (has(EmergencyPatterns.STORY, norm) && has(EmergencyPatterns.YARDIM, norm)) return true;
    Matcher task = EmergencyPatterns.TASK_HELP.matcher(norm);
    if (!task.find()) return has(EmergencyPatterns.TASK, norm);
    return !has(EmergencyPatterns.DISTRESS, norm.replace(task.group(), " "))
        && !EmergencyPatterns.BODY_TASK.matcher(task.group(1)).lookingAt();
  }

  /** "Dur gitme", "dur beni bırakma". */
  static boolean asksToStay(String said) {
    return STAY.matcher(fold(said)).matches();
  }

  /** A "yardım" that may be a call rather than a request for the help menu ("yardım menüsü"). */
  static boolean mayBeACall(String said) {
    String norm = fold(said);
    return has(EmergencyPatterns.YARDIM, norm)
        && !has(EmergencyPatterns.HELP_MENU, norm)
        && !has(EmergencyPatterns.HELP_TOPIC, norm);
  }

  /** "Fenalaştım, durdur": an order to stop, more than the "dur" that is said to people. */
  static boolean ordersStop(String said) {
    String norm = fold(said);
    return has(EmergencyPatterns.STOP, norm)
        && has(EmergencyPatterns.STOP, without(EmergencyPatterns.STOP_INTERJECTION, norm));
  }

  /** "Polis çağır", "yüz on ikiyi ara": 112 is the one number for all of them. */
  static boolean asksFor112(String said) {
    String norm = fold(said);
    return has(EmergencyPatterns.CALL, norm) && has(EmergencyPatterns.CALL_ORDER, norm);
  }

  /** The question for a sentence that is asked about. */
  static String question(String said) {
    return of(said) == Kind.SELF_HARM ? CARE_QUESTION : QUESTION;
  }

  /** What is said after a no (agent.py _answer_sos). */
  static String declined(String said) {
    return of(said) == Kind.SELF_HARM
        ? "Tamam, haber vermedim. 112'yi her saat arayabilirsin; istersen bana 'acil yardım' de."
        : "Tamam, yardım istemedim.";
  }

  /** Folded words with drawn-out letters squeezed ("imdaaat") and named words left out. */
  static String fold(String said) {
    String norm = plainFold(said);
    norm = JOINED_PARTICLE.matcher(norm).replaceAll("$1 $2");
    norm = TORN_PARTICLE.matcher(norm).replaceAll("$1 $2$3");
    norm = JOINED_VAR.matcher(norm).replaceAll("$1 $2");
    norm = words(without(EmergencyPatterns.MENTION, norm));
    Matcher drawn = EmergencyPatterns.LONG_VOWEL.matcher(norm);
    StringBuilder out = new StringBuilder();
    int from = 0;
    while (drawn.find()) {
      out.append(norm, from, drawn.start()).append(norm.charAt(drawn.start()));
      from = drawn.end();
    }
    norm = out.append(norm, from, norm.length()).toString();
    // Endings as they are said ("kanıyo", "kalkamıyom") become the written ones.
    for (int i = 0; i < EmergencyPatterns.SPOKEN_ENDINGS.length; i++)
      norm =
          EmergencyPatterns.SPOKEN_ENDINGS[i]
              .matcher(norm)
              .replaceAll(EmergencyPatterns.WRITTEN_ENDINGS[i]);
    return norm;
  }

  static String plainFold(String said) {
    if (said == null) return "";
    String lower = said.replace('İ', 'i').replace('I', 'ı').toLowerCase(Locale.ROOT);
    return SmartTextAnalyzer.fold(lower.replace("\u0307", "")).replaceAll("[^a-z0-9]+", " ").trim();
  }

  private static boolean has(Pattern pattern, String text) {
    return pattern.matcher(text).find();
  }

  private static int count(Pattern pattern, String text) {
    int n = 0;
    for (Matcher m = pattern.matcher(text); m.find(); ) n++;
    return n;
  }

  private static String without(Pattern pattern, String text) {
    return pattern.matcher(text).replaceAll(" ");
  }

  private static String words(String text) {
    return text.trim().replaceAll("\\s+", " ");
  }

  private EmergencyWords() {}
}
