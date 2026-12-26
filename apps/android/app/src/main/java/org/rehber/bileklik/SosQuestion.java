package org.rehber.bileklik;

import java.util.Collections;
import java.util.EnumSet;
import java.util.Set;
import org.rehber.bileklik.VoiceCommandParser.Command;

/**
 * The open question "Acil yardım mı istiyorsun?" and what a sentence does to it, by the wristband's
 * rules (services/ocr/agent.py _answer_sos and _keep_sos_question). MainActivity shows it as a
 * dialog, so it has no time limit here: as long as it can be answered it is on the screen. While the
 * screen is dark it is said again for {@link #OPEN_MS}. Without an answer nothing is sent, as there.
 */
final class SosQuestion {
  enum Next {
    START,
    DECLINE,
    /** {@link #text()} is said again. */
    AGAIN,
    /** A command of its own; the question stays open beside it. */
    COMMAND
  }

  // Another screen, dialog or question would hide this one, and an "evet" after it would be lost.
  private static final Set<Command> HIDES_IT =
      Collections.unmodifiableSet(
          EnumSet.of(
              Command.INSTANT_READ, Command.DETECT_COLOR, Command.CHECK_LIGHT, Command.FIND_LIGHT,
              Command.ASK_EXPIRY, Command.ASK_PRICE, Command.ASK_DOSAGE, Command.ASK_ALLERGEN,
              Command.IDENTIFY_MONEY, Command.COUNT_MONEY, Command.READ_QR, Command.SETUP_BRACELET,
              Command.ASSISTANT_SETTINGS, Command.ASK_ASSISTANT, Command.EMERGENCY_CONTACTS,
              Command.ADD_EMERGENCY_CONTACT, Command.EMERGENCY_DRILL, Command.EMERGENCY_PAGE,
              Command.LOCATION, Command.SHARE_LOCATION));

  /** As long as the question stays open on the wristband (services/ocr/dialogue.py). */
  static final long OPEN_MS = 45_000L;
  /** Between two times it is said in the dark; chosen, not measured. */
  static final long AGAIN_MS = 15_000L;

  private final String said;
  private final boolean care;
  private String text;
  private boolean askedAgain, askedPlainly;

  /** {@code said}: the sentence that is asked about. */
  SosQuestion(String said) {
    this.said = said;
    care = EmergencyWords.of(said) == EmergencyWords.Kind.SELF_HARM;
    text = EmergencyWords.question(said);
  }

  String text() {
    return text;
  }

  /** Nobody can press a button they do not see, and a dark phone does not listen. */
  String textInTheDark() {
    return text + " Cevap vermek için ekranı aç.";
  }

  Next hear(String answer) {
    Command command = VoiceCommandParser.parse(answer);
    EmergencyWords.Answer meant = EmergencyWords.answer(answer);
    if (meant == EmergencyWords.Answer.NO) return Next.DECLINE;
    if (command == Command.STOP) return Next.COMMAND;
    // "Acil yardım menüsünü aç" has the words of a call in a name: no yes.
    if (meant == EmergencyWords.Answer.YES && VoiceCommandParser.namedAfterACall(answer) == null) {
      // "Tamam" after the self-harm sentence may be no consent, and a message cannot be taken back:
      // asked once more in plain words. A second "tamam" is a yes.
      return care && !askedPlainly && EmergencyWords.vagueYes(answer) ? again("") : Next.START;
    }
    if (meant == EmergencyWords.Answer.SELF_HARM) return Next.COMMAND; // asked with its own sentence
    if (EmergencyWords.onlyFiller(answer)
        || (!askedAgain && (command == Command.UNKNOWN || meant == EmergencyWords.Answer.MIXED)))
      return again("Emin olamadım. ");
    return HIDES_IT.contains(command) ? again("Önce şunu söyle: ") : Next.COMMAND;
  }

  private Next again(String lead) {
    askedAgain = true;
    askedPlainly = care;
    text =
        lead
            + (care ? "Yakınlarına haber vermemi istiyor musun?" : "Acil yardım istiyor musun?")
            + " Evet ya da hayır de.";
    return Next.AGAIN;
  }

  /** After a no: what is said, or null for the help menu ("yardım" alone was asked about). */
  String declined() {
    return EmergencyWords.mayBeACall(said) && EmergencyWords.of(said) == EmergencyWords.Kind.NONE
        ? null
        : EmergencyWords.declined(said);
  }
}
