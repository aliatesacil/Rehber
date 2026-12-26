package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.List;
import org.junit.Test;
import org.rehber.bileklik.VoiceCommandParser.Command;

/** One press of "Konuş": the end of the sentence is heard, "dur" does not wait for it. */
public class VoiceTurnTest {
  /** A countdown runs or its question is open. */
  private boolean calling;
  private final VoiceTurn turn = new VoiceTurn(() -> calling);
  private long now = 1000;

  private void start(boolean calling) {
    this.calling = calling;
    turn.start(now, false);
  }

  /** While a phone number is being said. */
  private void number() {
    calling = false;
    turn.start(now, true);
  }

  /** The recogniser's partial results, word by word; true when a stop word silenced the phone. */
  private boolean words(String said) {
    boolean stopped = false;
    StringBuilder partial = new StringBuilder();
    for (String word : said.split("\\s+")) {
      partial.append(partial.length() > 0 ? " " : "").append(word);
      stopped |= turn.partial(partial.toString(), now += 200);
    }
    return stopped;
  }

  @Test
  public void theWholeSentenceDecides() {
    for (String said : List.of("Saat kaç? Göğsüm çok ağrıyor.", "Şunu oku. Ay düştüm!",
        "Işığı bul. Yok, düştüm.", "Bu ilacı oku. Yanlış ilaç içtim galiba.")) {
      start(false);
      assertFalse(said, words(said));
      assertTrue(said, turn.open());
      VoiceTurn.Act act = turn.result(said);
      assertEquals(said, said.contains("düştüm") ? Command.SOS_CAREGIVER : Command.CONFIRM_SOS, act.command);
      assertEquals(said, act.said);
      assertFalse(turn.open());
    }
    start(false);
    words("saat kaç");
    assertEquals(Command.TIME, turn.result("saat kaç").command);
  }

  @Test
  public void aStopWordActsAtOnceAndTheRestIsStillHeard() {
    start(false);
    assertTrue(turn.partial("dur", now));
    assertTrue("the recogniser goes on", turn.open());
    assertFalse("only once", turn.partial("dur düştüm", now += 200));
    assertEquals(Command.SOS_CAREGIVER, turn.result("dur düştüm").command);
    start(false);
    assertTrue(words("iptal"));
    assertEquals(Command.STOP, turn.result("iptal").command);
  }

  @Test
  public void duringACountdownAStopWordHoldsAndTheSentenceDecides() {
    start(true);
    assertTrue("silenced at once", turn.partial("iptal", now += 200));
    assertTrue("the message waits", turn.stopping());
    turn.partial("iptal etme", now += 200);
    assertNotEquals(Command.STOP, turn.result("iptal etme").command);
    assertFalse(turn.stopping());
    start(true);
    words("iptal");
    assertEquals(Command.STOP, turn.result("iptal").command);
    // The recogniser breaks off: "iptal" was meant, "iptal etme" never was.
    start(true);
    words("iptal");
    assertEquals(Command.STOP, turn.failed().command);
    start(true);
    words("iptal etme");
    assertNotEquals(Command.STOP, turn.failed().command);
    // The countdown that is held outlasts the longest wait for the decision.
    assertTrue(VoiceTurn.DECIDED_MS > VoiceTurn.WORDS_MS + VoiceTurn.ANSWER_MS);
  }

  /** Milliseconds until the turn is decided while a new word comes every {@code every} ms. */
  private long untilDecided(String first, int every) {
    long began = now += every;
    StringBuilder heard = new StringBuilder(first);
    turn.partial(first, now);
    for (int i = 0; now - began < 120_000L; i++) {
      long word = now + every;
      while (turn.waitMs(now) < word - now) {
        now += turn.waitMs(now);
        if (turn.next(now) == VoiceTurn.Next.GIVE_UP) return now - began;
      }
      now = word;
      turn.partial(heard.append(i % 2 == 0 ? " haber" : " hava").toString(), now);
    }
    return Long.MAX_VALUE;
  }

  /** The television talks on: the user is answered all the same, by the words heard so far. */
  @Test
  public void anEndlessSentenceIsDecided() {
    for (int every : new int[] {100, 500, 1_900}) {
      start(true);
      long ms = untilDecided("iptal", every);
      assertTrue(every + ": iptal after " + ms, ms <= VoiceTurn.WORDS_MS + VoiceTurn.ANSWER_MS);
      assertEquals(Command.STOP, turn.giveUp().command);
      start(false);
      ms = untilDecided("dur", every);
      assertTrue(every + ": dur after " + ms, ms <= VoiceTurn.WORDS_MS + VoiceTurn.ANSWER_MS);
      assertEquals(Command.STOP, turn.giveUp().command);
      start(false);
      ms = untilDecided("yere düştüm yardım edin", every);
      assertTrue(every + ": a call after " + ms, ms <= 12_000L);
      assertTrue(turn.giveUp().call);
      number();
      ms = untilDecided("sıfır beş yüz otuz iki", every);
      assertTrue(every + ": a number after " + ms, ms <= 22_000L);
      start(false);
      ms = untilDecided("saat kaç", every);
      assertTrue(every + ": a command after " + ms, ms <= 12_000L);
    }
    // Nor does a recogniser that reports the end of the speech again and again.
    start(false);
    turn.speechBegan();
    long began = now;
    while (turn.next(now) != VoiceTurn.Next.GIVE_UP && now - began < 120_000L) turn.endOfSpeech(now += 500);
    assertTrue("" + (now - began), now - began <= VoiceTurn.NOTHING_MS + VoiceTurn.NO_WORDS_MS);
  }

  /** The message waits for "iptal" once and is decided before it goes; without a wait left half a sentence cancels nothing. */
  @Test
  public void halfAnIptalDoesNotCancelWhenTheMessageCannotWaitAnyMore() {
    for (int before : new int[] {2_900, 200, 10}) { // how long before the message "iptal" is said, twice
      EmergencyPlan.Session s = new EmergencyPlan.Session(EmergencyPlan.Reason.MANUAL_SOS, now, 3);
      for (int time = 0; time < 2; time++) {
        while (s.hold(now, 0) > before) now += 10;
        start(true);
        turn.partial("iptal", now);
        hold(s);
        VoiceTurn.Next next = VoiceTurn.Next.LISTEN;
        while (!s.due(now) && (next = turn.next(now)) != VoiceTurn.Next.GIVE_UP) {
          if (turn.waitMs(now) == 0) continue;
          now += 10;
          if (now % 400 == 0 && turn.partial("iptal " + now, now)) fail("silenced twice");
          hold(s);
        }
        if (time == 0) {
          assertFalse(before + " ms: the message waited", s.due(now));
          assertEquals(Command.STOP, turn.giveUp().command);
        } else {
          assertTrue(before + " ms: the sentence is not over, so the message goes", s.due(now) && turn.open());
        }
      }
      // A sentence that ended in time is no half one.
      s = new EmergencyPlan.Session(EmergencyPlan.Reason.MANUAL_SOS, now, 3);
      start(true);
      turn.partial("iptal", now += 2_800);
      hold(s);
      assertEquals(Command.STOP, turn.result("iptal").command);
    }
  }

  /** What EmergencyCenter.holdFor does with every word. */
  private void hold(EmergencyPlan.Session s) {
    if (turn.stopping()) s.hold(now, VoiceTurn.DECIDED_MS);
  }

  /** The bus stop is no stop: the sentence that goes on ends nothing. */
  @Test
  public void aStopWordThatGrowsStopsNothing() {
    start(false);
    assertTrue(turn.partial("dur", now += 200));
    assertTrue(turn.stopping());
    turn.partial("durak nerede", now += 200);
    assertFalse(turn.stopping());
    assertNotEquals(Command.STOP, turn.result("durak nerede").command);
  }

  @Test
  public void stopAndACallAreBothHeard() {
    start(false);
    words("dur düştüm");
    VoiceTurn.Act act = turn.result("dur düştüm");
    assertTrue(act.call);
    assertTrue(act.stopToo());
    start(false);
    words("düştüm");
    assertFalse(turn.result("düştüm").stopToo());
    start(false);
    assertFalse("nothing to call for", turn.result("dur").stopToo());
  }

  @Test
  public void withoutAResultWhatWasHeardCounts() {
    start(false);
    words("saat kaç");
    assertEquals(Command.TIME, turn.failed().command);
    start(false);
    words("saat kaç göğsüm çok ağrıyor");
    assertEquals(Command.CONFIRM_SOS, turn.failed().command);
    start(false);
    words("acil yardım istiyorum");
    assertEquals("an empty result", Command.SOS_CAREGIVER, turn.result("").command);
    start(false);
    turn.partial("renk", now);
    turn.partial("denk", now += 200);
    assertEquals("the recogniser changed its mind and broke off", Command.DETECT_COLOR, turn.failed().command);
    start(false);
    assertNull("nothing was heard", turn.failed());
    start(true);
    words("evet");
    VoiceTurn.Act yes = turn.failed();
    assertEquals("the open question can still be answered", "evet", yes.said);
    assertEquals(Command.UNKNOWN, yes.command);
  }

  @Test
  public void anEmergencyThatTheResultLeavesOutIsAskedAbout() {
    start(false);
    words("göğsüm çok ağrıyor saat kaç");
    assertEquals(Command.CONFIRM_SOS, turn.result("saat kaç").command);
    // However long the sentence that took its place. Asked about, never started by itself.
    for (String[] s : new String[][] {
        {"düştüm", "bugün günlerden ne"}, {"düştüm", "saat"}, {"imdat", "imza at buraya lütfen"}, {"düştüm", "dur"}}) {
      start(false);
      turn.partial(s[0], now += 200);
      turn.partial(s[1], now += 200);
      VoiceTurn.Act act = turn.result(s[1]);
      assertEquals(s[1], Command.CONFIRM_SOS, act.command);
      assertEquals(s[0], act.said);
      assertTrue(act.call);
    }
    start(false);
    words("düştüm");
    turn.partial("bugün günlerden ne", now += 200);
    assertEquals("the recogniser broke off", Command.CONFIRM_SOS, turn.failed().command);
    // After a no the sentence itself counts.
    for (String[] s : new String[][] {
        {"yardım et", "yardım eder misin yazıyı oku", "INSTANT_READ"}, {"düştüm", "üstümü oku", "INSTANT_READ"},
        {"düştüm", "saat kaç", "TIME"}, {"düştüm", "bilmem ne dediysem", null}}) {
      start(false);
      turn.partial(s[0], now += 200);
      VoiceTurn.Act act = turn.result(s[1]);
      assertEquals(s[1], Command.CONFIRM_SOS, act.command);
      assertEquals(s[1], s[2], act.then == null ? null : act.then.command.name());
      if (act.then != null) assertEquals(s[1], act.then.said);
      // The camera hands it over as it is.
      VoiceTurn.Act same =
          VoiceTurn.Act.carried(act.command.name(), act.said, act.then == null ? null : act.then.said);
      assertEquals(Command.CONFIRM_SOS, same.command);
      assertTrue(same.call);
      assertEquals(s[1], act.then == null, same.then == null);
      if (act.then != null) assertEquals(act.then.command, same.then.command);
    }
    start(false);
    turn.partial("düştüm", now += 200);
    assertTrue("what ran ends as well", turn.result("dur").stopToo());
    number();
    turn.partial("düştüm", now += 200);
    assertEquals("the number is not lost", "0532 111 22 33", turn.result("0532 111 22 33").then.said);
    assertEquals(Command.TIME, VoiceTurn.Act.carried(null, "saat kaç", null).command);
    // A refusal is the last word, however long the sentence before it was.
    start(false);
    words("acil yardım istiyorum yok yok");
    assertEquals(Command.STOP, turn.result("acil yardım istemiyorum").command);
    // Words that were only growing are no second opinion.
    for (String[] s : new String[][] {{"yardım", "Yardım menüsü."}, {"acil yardım", "acil yardım sayfasını aç"}}) {
      start(false);
      turn.partial(s[0], now += 200);
      VoiceTurn.Act act = turn.result(s[1]);
      assertFalse(s[1], act.said.equals(s[0]));
    }
    start(false);
    turn.partial("yardım", now += 200);
    assertEquals(Command.HELP, turn.result("Yardım menüsü.").command);
  }

  @Test
  public void aHungRecogniserDoesNotKeepTheUserWaiting() {
    start(false);
    words("saat kaç");
    assertEquals(VoiceTurn.Next.LISTEN, turn.next(now));
    assertEquals(VoiceTurn.WORDS_MS, turn.waitMs(now));
    // The same words again are no new sign of life, new ones are.
    turn.partial("saat kaç", now + VoiceTurn.WORDS_MS - 1);
    assertEquals(VoiceTurn.Next.FINISH, turn.next(now + VoiceTurn.WORDS_MS));
    now += VoiceTurn.WORDS_MS;
    assertEquals("asked to finish once", VoiceTurn.Next.LISTEN, turn.next(now));
    assertEquals(VoiceTurn.Next.GIVE_UP, turn.next(now + VoiceTurn.ANSWER_MS));
    assertEquals(Command.TIME, turn.giveUp().command);

    start(false);
    words("saat kaç");
    turn.partial("saat kaç göğsüm", now += VoiceTurn.WORDS_MS - 1);
    assertEquals(VoiceTurn.Next.LISTEN, turn.next(now + 10));
    turn.endOfSpeech(now);
    assertEquals("nothing to finish", VoiceTurn.Next.GIVE_UP, turn.next(now + VoiceTurn.ANSWER_MS));

    // Nobody spoke: 12 seconds in all.
    start(false);
    turn.ready(now);
    assertEquals(VoiceTurn.Next.LISTEN, turn.next(now + VoiceTurn.NOTHING_MS - 1));
    assertEquals(VoiceTurn.Next.FINISH, turn.next(now += VoiceTurn.NOTHING_MS));
    assertEquals(VoiceTurn.Next.GIVE_UP, turn.next(now + VoiceTurn.ANSWER_MS));
  }

  /** A recogniser without partial results that needs its time: the words are not thrown away. */
  @Test
  public void aSlowRecogniserIsWaitedForAndHeardLate() {
    start(false);
    turn.speechBegan();
    turn.endOfSpeech(now += 1500);
    assertEquals(VoiceTurn.Next.LISTEN, turn.next(now + VoiceTurn.ANSWER_MS));
    assertEquals(Command.SOS_CAREGIVER, turn.result("düştüm yardım edin").command);

    for (String said : List.of("düştüm yardım edin", "göğsüm çok ağrıyor", "ambulans çağır")) {
      start(false);
      turn.endOfSpeech(now);
      assertEquals(VoiceTurn.Next.GIVE_UP, turn.next(now += VoiceTurn.NO_WORDS_MS));
      assertNull(turn.giveUp());
      assertFalse(turn.open());
      assertTrue(said, turn.mayComeLate());
      assertTrue(said, turn.late(said).call);
      assertNull("once", turn.late(said));
    }
    // "Saat kaç" was acted on; what followed it comes late.
    start(false);
    words("saat kaç");
    assertEquals(Command.TIME, turn.giveUp().command);
    assertEquals(Command.CONFIRM_SOS, turn.late("saat kaç göğsüm çok ağrıyor").command);
    // An answer to a question that nobody waits for any more is none; a stop always is one.
    start(false);
    turn.giveUp();
    assertNull(turn.late("saat kaç"));
    start(false);
    turn.giveUp();
    assertEquals(Command.STOP, turn.late("dur").command);
    // The same call is not made twice, but it can still be called off.
    start(false);
    words("düştüm");
    assertTrue(turn.giveUp().call);
    assertNull(turn.late("ay düştüm"));
    start(false);
    words("düştüm");
    turn.giveUp();
    calling = true;
    assertEquals(Command.STOP, turn.late("düştüm iptal").command);
    start(false);
    words("düştüm");
    turn.giveUp();
    calling = true;
    assertEquals(Command.STOP, turn.late("hayır düşmedim iyiyim").command);
    // The first word began the countdown, the whole sentence says that all is well: asked.
    for (String[] said : new String[][] {
        {"düştüm", "düştüm sandım ama iyiyim"}, {"düştüm", "düştüm ama iyiyim"}, {"düştüm", "Düştüm ama bir şeyim yok, merak etmeyin."},
        {"düştüm", "düştüm ama yardım istemiyorum"}}) {
      start(false);
      turn.partial(said[0], now += 200);
      assertEquals(Command.SOS_CAREGIVER, turn.giveUp().command);
      calling = true;
      VoiceTurn.Act late = turn.late(said[1]);
      assertNotNull(said[1] + " leaves the countdown running", late);
      assertEquals(said[1], Command.CONFIRM_SOS, late.command);
      assertTrue(said[1], late.call);
    }
    // Anything less clear leaves it running: a message too many is better than one that is missing.
    for (String[] said : new String[][] {
        {"yardım edin", "yardım eden yok mu"}, {"düştüm", "düştüm mü bilmiyorum başım dönüyor"}, {"düştüm", "düştüm galiba iyiyim"},
        {"düştüm", "düştüm iyi miyim bilmiyorum"}, {"düştüm", "düştüm iyiyim ama kolum ağrıyor"}, {"düştüm", "ben iyiyim ama annem düştü"},
        {"düştüm", "düştüm iyiyim diyemem"}, {"düştüm", "düştüm iyi değilim"}, {"düştüm", "üstümü oku"},
        {"acil yardım", "acil yardım menüsünü aç"}, {"imdat", "imdat freni yazısını oku"}}) {
      start(false);
      turn.partial(said[0], now += 200);
      assertEquals(Command.SOS_CAREGIVER, turn.giveUp().command);
      calling = true;
      assertNull(said[1], turn.late(said[1]));
    }
    // "Yardım" was asked about, 112 was dialled; the rest of the sentence is a clear call.
    for (String[] said : new String[][] {{"yardım", "yardım edin düştüm"}, {"ambulans çağır", "ambulans çağır düştüm kalkamıyorum"}}) {
      start(false);
      words(said[0]);
      assertNotEquals(Command.SOS_CAREGIVER, turn.giveUp().command);
      assertEquals(said[1], Command.SOS_CAREGIVER, turn.late(said[1]).command);
    }
    // Asked already, or still a call: nothing changes. A dial is no countdown.
    for (String[] said : new String[][] {
        {"göğsüm çok ağrıyor", "göğsüm çok ağrıyor bugün"}, {"düştüm", "düştüm kalkamıyorum"}, {"ambulans çağır", "ambulans çağır göğsüm çok ağrıyor"}}) {
      start(false);
      turn.partial(said[0], now += 200);
      turn.giveUp();
      assertNull(said[1], turn.late(said[1]));
    }
    // While someone is being called an answer counts, a command does not.
    start(true);
    turn.giveUp();
    assertEquals("evet", turn.late("evet").said);
    start(true);
    turn.giveUp();
    assertNull(turn.late("saat kaç"));
    // A new sentence or a cancelled one takes nothing from the one before.
    start(false);
    turn.giveUp();
    start(false);
    assertFalse(turn.mayComeLate());
    turn.giveUp();
    turn.close();
    assertNull(turn.late("düştüm"));
  }

  @Test
  public void pressingAgainDoesNotLengthenTheWait() {
    start(false);
    turn.finish(now);
    turn.finish(now + 1000);
    assertEquals(VoiceTurn.Next.GIVE_UP, turn.next(now + VoiceTurn.NO_WORDS_MS));
  }

  /** ERROR_CLIENT is the echo of the cancel() before this turn, or a recogniser that is broken. */
  @Test
  public void aClientErrorDoesNotMeanTwelveSecondsOfSilence() {
    start(false);
    assertFalse("may be old", turn.clientError(now));
    assertEquals(VoiceTurn.Next.LISTEN, turn.next(now + VoiceTurn.READY_MS - 1));
    assertEquals("it never listened", VoiceTurn.Next.GIVE_UP, turn.next(now + VoiceTurn.READY_MS));
    start(false);
    turn.clientError(now);
    turn.ready(now += 100);
    assertEquals("it was old", VoiceTurn.Next.LISTEN, turn.next(now + VoiceTurn.READY_MS));
    assertTrue("this one is not", turn.clientError(now));
    turn.partial("düştüm", now);
    assertTrue(turn.failed().call);
    assertFalse("no turn", turn.clientError(now));
  }

  @Test
  public void aCallWhileANumberIsBeingSaid() {
    for (String said : List.of("düştüm yardım edin", "göğsüm çok ağrıyor", "112'yi ara", "ambulans çağır")) {
      number();
      words(said);
      assertTrue(said, turn.result(said).call);
    }
    for (String said : List.of("0532 112 33 44", "sıfır beş yüz otuz iki", "iptal", "112")) {
      number();
      assertFalse(said, words(said));
      assertFalse(said, turn.stopping());
      assertFalse(said, turn.result(said).call);
    }
    number();
    turn.giveUp();
    assertNull("too late to be a number", turn.late("0532 112 33 44"));
  }

  @Test
  public void aClosedTurnHearsNothing() {
    assertFalse(turn.open());
    assertNull(turn.result("acil yardım"));
    start(false);
    words("saat kaç");
    turn.close();
    assertFalse(turn.partial("dur", now));
    assertNull(turn.result("saat kaç"));
    assertNull(turn.failed());
    assertEquals(VoiceTurn.Next.LISTEN, turn.next(now + 60_000));
    start(false);
    assertNull("nothing is left from the sentence before", turn.failed());
  }

  /** Both screens go through this class: neither acts on a partial result by itself. */
  @Test
  public void noScreenCutsASentenceShort() throws Exception {
    Path dir = Paths.get("src/main/java/org/rehber/bileklik");
    if (!Files.exists(dir)) dir = Paths.get("app").resolve(dir);
    try (java.util.stream.Stream<Path> files = Files.list(dir)) {
      for (Path f : (Iterable<Path>) files::iterator) {
        String name = f.getFileName().toString(), s = new String(Files.readAllBytes(f), StandardCharsets.UTF_8);
        if (name.equals("VoiceTurn.java") || name.equals("VoiceCommandParser.java")) continue;
        assertFalse(name, s.contains("parsePartial("));
        if (s.contains("onPartialResults")) assertTrue(name, s.contains("new VoiceTurn("));
      }
    }
  }
}
