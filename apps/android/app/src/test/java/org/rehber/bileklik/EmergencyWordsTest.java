package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.ArrayList;
import java.util.List;
import org.junit.Test;
import org.rehber.bileklik.VoiceCommandParser.Command;

/**
 * The phone hears a call for help as the wristband does: emergency_golden.tsv is written from
 * services/ocr/agent.py and its test table by tests/service/android_text_parity_test.py.
 */
public class EmergencyWordsTest {
  /**
   * What the phone does with a sentence, as both screens do it: the partial results word by word,
   * then the final one.
   */
  private static Command heard(String said) {
    return heard(said, false);
  }

  /** {@code calling}: a countdown runs or its question is open; then the sentence decides about a stop word. */
  private static Command heard(String said, boolean calling) {
    VoiceTurn turn = new VoiceTurn(() -> calling);
    turn.start(0, false);
    StringBuilder partial = new StringBuilder();
    for (String word : said.trim().split("\\s+")) {
      partial.append(partial.length() > 0 ? " " : "").append(word);
      turn.partial(partial.toString(), 0);
    }
    return turn.result(said).command;
  }

  @Test
  public void theWordsMeanWhatTheyMeanOnTheServer() throws Exception {
    List<String> wrong = new ArrayList<>();
    for (String[] row : TextParityTest.rows("emergency_golden.tsv")) {
      String kind = row[1].equals("-") ? "NONE" : row[1].toUpperCase(java.util.Locale.ROOT);
      String answer = row[2].equals("-") ? "UNCLEAR" : row[2].toUpperCase(java.util.Locale.ROOT);
      String got = EmergencyWords.of(row[0]) + " " + EmergencyWords.answer(row[0]) + " " + flags(row[0]);
      // The wristband has this command; for the phone "haber ver" as an answer is a yes.
      if (row[0].equals("çay kaynayınca haber ver")) answer = "YES";
      String want = kind + " " + answer + " " + row[4];
      if (!got.equals(want)) wrong.add(row[0] + ": " + got + ", server " + want);
    }
    assertEquals(String.join("\n", wrong), 0, wrong.size());
  }

  private static String flags(String said) {
    List<String> yes = new ArrayList<>();
    if (EmergencyWords.calledBack(said)) yes.add("called_back");
    if (EmergencyWords.onlyFiller(said)) yes.add("only_filler");
    if (EmergencyWords.vagueYes(said)) yes.add("vague_yes");
    if (EmergencyWords.inDistress(said)) yes.add("in_distress");
    return yes.isEmpty() ? "-" : String.join(",", yes);
  }

  @Test
  public void thePhoneDoesWhatTheWristbandDoes() throws Exception {
    // The wristband starts its search for broken glass; the phone has none and asks as for any "yardım et".
    List<String> glass =
        List.of("tabak düştü kırıldı yardım et", "bardağı kırdım yardım et", "bardak kırıldı yardım et");
    List<String> wrong = new ArrayList<>();
    for (String[] row : TextParityTest.rows("emergency_golden.tsv")) {
      String said = row[0], want = row[3];
      if (want.equals("-")) continue;
      if (said.equals("imda")) continue; // half a word: "did you mean" is a question of the server
      Command parsed = VoiceCommandParser.parse(said), heard = heard(said);
      if (glass.contains(said)) want = "sor";
      // The wristband cannot call 112 and asks; the phone has the number ready to dial.
      if (want.equals("sor") && EmergencyWords.asksFor112(said)) want = "tehlike";
      if (!fits(want, parsed)) wrong.add(said + ": " + parsed + ", wristband " + want);
      else if (!fits(want, heard))
        wrong.add(said + ": cut short by a partial result: " + heard + ", wristband " + want);
    }
    assertEquals(String.join("\n", wrong), 0, wrong.size());
  }

  /** The server's rule of 22 Dec 2026: danger with "yardım" in one breath is no question any more. */
  @Test
  public void dangerWithACryForHelpStartsTheCountdown() {
    for (String said :
        List.of(
            "nefes alamıyorum yardım",
            "yangın var yardım",
            "kayboldum yardım et",
            "şekerim düştü yardım et"))
      assertEquals(said, Command.SOS_CAREGIVER, heard(said));
    for (String said :
        List.of(
            "nefes alamıyorum",
            "zehirlendim ne yapayım yardım eder misin",
            "elimi kestim yardım çantası nerede",
            "yardım",
            "çocuk pil yuttu"))
      assertEquals(said, Command.CONFIRM_SOS, heard(said));
  }

  @Test
  public void aRefusalNeverStartsAnything() {
    for (String said :
        List.of(
            "acil yardım istemiyorum",
            "imdat demedim",
            "acil yardımı iptal et",
            "acil yardımı kapat",
            "hayır acil yardım istemiyorum",
            "yanlış alarm")) {
      assertEquals(said, Command.STOP, heard(said));
      assertEquals(said, EmergencyWords.Answer.NO, EmergencyWords.answer(said));
    }
    // Said while the countdown runs: "hayır" calls it back, these do not.
    for (String said : List.of("hayır", "iyiyim", "gerek yok", "vazgeçtim", "yanlışlıkla oldu"))
      assertEquals(said, EmergencyWords.Answer.NO, EmergencyWords.answer(said));
    for (String said : List.of("iptal etme", "vazgeçmedim", "hayır yardım edin", "iyi değilim", "tamam", "saat kaç")) {
      assertNotEquals(said, Command.STOP, VoiceCommandParser.parse(said));
      assertNotEquals(said, EmergencyWords.Answer.NO, EmergencyWords.answer(said));
    }
  }

  @Test
  public void a112RequestIsDialledAndTheMenuStaysTheMenu() {
    for (String said :
        List.of("polis çağır", "yüz on ikiyi ara", "ambulans çağır", "babam bayıldı ambulans çağır"))
      assertEquals(said, Command.DIAL_EMERGENCY, heard(said));
    assertEquals(Command.CONFIRM_SOS, heard("yardım et saat kaç"));
    assertEquals(Command.HELP, heard("ne yapabilirsin"));
    assertEquals(Command.HELP, heard("yardım menüsü"));
  }

  @Test
  public void theQuestionForSelfHarmStartsWithASentenceOfItsOwn() {
    assertEquals("Acil yardım mı istiyorsun?", EmergencyWords.question("nefes alamıyorum"));
    assertEquals("Tamam, yardım istemedim.", EmergencyWords.declined("nefes alamıyorum"));
    assertTrue(EmergencyWords.declined("ölmek istiyorum").contains("112"));
    String care = EmergencyWords.question("ölmek istiyorum");
    assertTrue(care, care.startsWith("Bunu bana söylediğin iyi oldu; yalnız değilsin."));
    assertTrue(care, care.contains("112"));
  }

  /** Both screens' handling of one sentence, with the countdown and the question they show. */
  private static final class Phone {
    private SosQuestion question;
    private boolean counting;

    String hear(String said) {
      Command command = heard(said, counting || question != null);
      if (question != null) {
        SosQuestion.Next next = question.hear(said);
        if (next == SosQuestion.Next.AGAIN) return "sor";
        if (next != SosQuestion.Next.COMMAND) question = null;
        if (next == SosQuestion.Next.START) {
          counting = true;
          return "başlat";
        }
        if (next == SosQuestion.Next.DECLINE) return "hiçbiri";
      }
      if (counting && (command == Command.STOP || EmergencyWords.calledBack(said))) {
        counting = false;
        return "dur";
      }
      switch (command) {
        case STOP:
          question = null;
          return "dur";
        case SOS_CAREGIVER:
          question = null;
          counting = true;
          return "başlat";
        case CONFIRM_SOS:
          if (!counting) question = new SosQuestion(said);
          return "sor";
        case DIAL_EMERGENCY:
          return "yönlendir";
        default:
          return "hiçbiri";
      }
    }
  }

  @Test
  public void aConversationGoesAsOnTheWristband() throws Exception {
    List<String> wrong = new ArrayList<>();
    int talks = 0;
    for (String[] row : TextParityTest.rows("emergency_talks.tsv")) {
      if (row[0].contains(">+")) continue; // the phone's question stays on the screen until it is answered
      if (row[0].equals("ambulans çağır>evet")) continue; // the phone has dialled 112; nothing was asked
      talks++;
      Phone phone = new Phone();
      String got = "";
      for (String step : row[0].split(">")) got = phone.hear(step.replaceAll("@.*", ""));
      List<String> want = List.of(row[1].split("/"));
      if (phone.counting && got.equals("hiçbiri")) got = "başlat"; // it runs on, whatever was said
      boolean stopped = got.equals("dur") && want.contains("hiçbiri") && !want.contains("başlat");
      if (!want.contains(got) && !stopped) wrong.add(row[0] + ": " + got + ", wristband " + row[1]);
    }
    assertTrue(talks > 160);
    assertEquals(String.join("\n", wrong), 0, wrong.size());
  }

  @Test
  public void theQuestionIsSaidAgainUntilItIsAnswered() {
    SosQuestion q = new SosQuestion("kalbim sıkışıyor");
    assertEquals("Acil yardım mı istiyorsun?", q.text());
    for (int i = 0; i < 3; i++) assertEquals(SosQuestion.Next.AGAIN, q.hear("ne"));
    assertEquals("Emin olamadım. Acil yardım istiyor musun? Evet ya da hayır de.", q.text());
    // What would hide the question waits; what is only said does not.
    for (String said : List.of("oku", "bu ne renk", "bileklik kurulumu", "acil kişilerim"))
      assertEquals(said, SosQuestion.Next.AGAIN, q.hear(said));
    assertEquals("Önce şunu söyle: Acil yardım istiyor musun? Evet ya da hayır de.", q.text());
    for (String said : List.of("saat kaç", "pil ne kadar", "ambulans çağır"))
      assertEquals(said, SosQuestion.Next.COMMAND, q.hear(said));
    assertEquals(SosQuestion.Next.START, q.hear("evet"));
    assertEquals(SosQuestion.Next.DECLINE, q.hear("hayır"));
    assertNull("the help menu", new SosQuestion("yardım").declined());
    assertEquals(
        "Acil yardım mı istiyorsun? Cevap vermek için ekranı aç.", new SosQuestion("göğsüm ağrıyor").textInTheDark());
  }

  @Test
  public void aVagueYesTellsNobodyOfASelfHarm() {
    for (String soft : List.of("tamam", "lütfen", "peki")) {
      SosQuestion q = new SosQuestion("ölmek istiyorum");
      assertEquals(soft, SosQuestion.Next.AGAIN, q.hear(soft));
      assertEquals("Yakınlarına haber vermemi istiyor musun? Evet ya da hayır de.", q.text());
      assertEquals(soft, SosQuestion.Next.START, q.hear(soft));
      assertEquals(soft, SosQuestion.Next.START, new SosQuestion("nefes alamıyorum").hear(soft));
    }
    assertEquals(SosQuestion.Next.START, new SosQuestion("ölmek istiyorum").hear("evet"));
  }

  @Test
  public void emptyOrOddTextIsNoEmergency() {
    for (String said : new String[] {null, "", "  ", "?!", "ğğğğ", "123"}) {
      assertFalse(EmergencyWords.inDistress(said));
      assertFalse(EmergencyWords.calledBack(said));
      assertEquals(Command.UNKNOWN, VoiceCommandParser.parse(said));
      assertEquals(EmergencyWords.Kind.NONE, EmergencyWords.of(said));
      assertEquals(EmergencyWords.Answer.UNCLEAR, EmergencyWords.answer(said));
    }
  }

  private static boolean fits(String want, Command got) {
    switch (want) {
      case "başlat":
        return got == Command.SOS_CAREGIVER;
      case "sor":
        return got == Command.CONFIRM_SOS;
      case "dur":
        return got == Command.STOP;
      case "tehlike":
        return got == Command.SOS_CAREGIVER || got == Command.CONFIRM_SOS || got == Command.DIAL_EMERGENCY;
      default: // "yönlendir" and "hiçbiri": neither the countdown nor the question
        return got != Command.SOS_CAREGIVER && got != Command.CONFIRM_SOS;
    }
  }
}
