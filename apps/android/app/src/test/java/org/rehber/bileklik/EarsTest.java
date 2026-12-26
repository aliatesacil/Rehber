package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import org.junit.After;
import org.junit.Test;

/** The app does not listen to itself: before urgent words every microphone of the app is closed. */
public class EarsTest {
  /** A screen with a turn of its own, as the main screen and the camera have one. */
  private final class Screen implements Ears.Ear {
    final VoiceTurn voice = new VoiceTurn(() -> calling);

    @Override
    public boolean listens() {
      return voice.open();
    }

    @Override
    public Runnable close() {
      VoiceTurn.Act cut = voice.cut();
      return cut != null && cut.call ? () -> did.add(cut.command.name()) : null;
    }
  }

  private boolean calling;
  private final List<String> did = new ArrayList<>();
  private final Screen main = new Screen(), camera = new Screen();

  @After
  public void close() {
    Ears.whenOver(null);
    Ears.remove(main);
    Ears.remove(camera);
    Ears.opened();
  }

  @Test
  public void nobodyListensWhileUrgentWordsAreSpoken() {
    Ears.add(main);
    Ears.add(main);
    Ears.add(camera);
    assertFalse(Ears.listening());
    assertNull("nothing to close", Ears.close(1_000));
    assertFalse(Ears.closing(1_000));
    for (Screen s : new Screen[] {main, camera}) {
      s.voice.start(2_000, false);
      s.voice.partial("saat", 2_100);
      assertTrue(Ears.listening());
      assertNull("no call for help", Ears.close(3_000));
      assertFalse(Ears.listening());
      assertTrue(Ears.closing(3_000 + Ears.CLOSING_MS - 1));
      assertFalse(Ears.closing(3_000 + Ears.CLOSING_MS));
      assertEquals("the user is told", FALL + " " + Ears.SAY_AGAIN, Ears.speaking(FALL));
      assertEquals("once", "Tamam.", Ears.speaking("Tamam."));
      // What the recogniser still has to say is what the phone itself said.
      assertNull(s.voice.result(FALL));
      assertNull(s.voice.late(FALL));
    }
    assertEquals(List.of(), did);
  }

  @Test
  public void aCallThatWasHeardIsNotLost() {
    Ears.add(main);
    main.voice.start(1_000, false);
    main.voice.partial("düştüm yardım edin", 1_500);
    Runnable heard = Ears.close(2_000);
    assertEquals("after the urgent words, not before", List.of(), did);
    heard.run();
    assertEquals(List.of("SOS_CAREGIVER"), did);
    assertEquals(FALL, Ears.speaking(FALL));
  }

  private static final String FALL = "Düştün mü? İyiysen Durdur'a bas.";

  /** The recogniser owed its words when the phone began to speak: only a call for help in them counts. */
  @Test
  public void aCallThatWasOwedIsNotLost() {
    Ears.add(main);
    String[][] owed = {
        {"düştüm yardım edin", "SOS_CAREGIVER"}, {"yardım edin düştüm", "SOS_CAREGIVER"}, {"düştüm yardım edin düştün mü", "SOS_CAREGIVER"},
        {"göğsüm çok ağrıyor düştün mü iyiysen durdura", "CONFIRM_SOS"}, {"ambulans çağır", "DIAL_EMERGENCY"},
        {"dur", null}, {"iptal", null}, {"saat kaç", null}, {"evet", null}, {"düştün mü iyiysen durdur'a bas", null},
        {"saat kaç düştün mü iyiysen durdur a bas", null}};
    for (String[] o : owed) {
      main.voice.start(1_000, false);
      assertNull(Ears.close(2_000));
      Ears.speaking(FALL);
      VoiceTurn.Act act = main.voice.late(o[0]);
      assertEquals(o[0], o[1], act == null ? null : act.command.name());
    }
    // The first words were a call already: they are not made a second time and not taken back.
    main.voice.start(1_000, false);
    main.voice.partial("düştüm", 1_500);
    assertNotNull(Ears.close(2_000));
    assertNull(main.voice.late("düştüm sandım ama iyiyim"));
    // A new sentence has nothing to do with what was spoken before it.
    Ears.speaking("Acil yardım mı istiyorsun?");
    assertEquals("", Ears.withoutOwnWords("acil yardım"));
    Ears.opened();
    assertEquals("acil yardım", Ears.withoutOwnWords("acil yardım"));
  }

  /** The recogniser may write the phone's words a little differently: too like them to begin a countdown unasked. */
  @Test
  public void whatSoundsLikeThePhoneIsAskedAbout() {
    Ears.add(main);
    String question = "Acil yardım mı istiyorsun?", battery = "Bileklik pil tasarrufunda: kamera kapalı, acil yardım ve düşme algısı açık.";
    String[][] heard = {
        {FALL, "düştüm", "CONFIRM_SOS"}, {FALL, "saat kaç düştüm", "CONFIRM_SOS"}, {FALL, "düştüm iyiysen", "CONFIRM_SOS"},
        {question, "acil yardım istiyorsun", "CONFIRM_SOS"}, {question, "acil yardım istiyorum", "CONFIRM_SOS"},
        {battery, "kamera kapalı acil yardım ve düşme algısı", "CONFIRM_SOS"},
        // Not like them, or the call is in the words before them.
        {FALL, "düştüm yardım edin", "SOS_CAREGIVER"}, {FALL, "imdat", "SOS_CAREGIVER"}, {FALL, "nefes alamıyorum yardım edin", "SOS_CAREGIVER"},
        {FALL, "nefes alamıyorum", "CONFIRM_SOS"}, // asked about everywhere, as on the wristband (emergency_golden.tsv)
       
        {FALL, "yardım edin düştüm", "SOS_CAREGIVER"}, {FALL, "imdat düştüm iyiysen", "SOS_CAREGIVER"},
        {"Emin olamadım. Acil yardım istiyor musun?", "yardım edin", "SOS_CAREGIVER"},
        {question, "acil yardım edin", "SOS_CAREGIVER"}, {question, "imdat acil yardım istiyorsun", "SOS_CAREGIVER"},
        {battery, "acil yardım", "SOS_CAREGIVER"},
        // The phone's "durdur" behind the call is no "dur" of the user's.
        {FALL, "imdat düştüm iyiysen durdur", "SOS_CAREGIVER"}, {FALL, "yardım edin düştüm iyiysen durdura bas", "SOS_CAREGIVER"},
        {FALL, "imdat iyiysem durdur", "SOS_CAREGIVER"},
        // Theirs is: a refusal beside the call, also where the phone said something like it.
        {FALL, "imdat demedim düştüm iyiysen durdur", null}, {FALL, "yardım istemiyorum düştüm iyiysen durdur", null},
        {FALL, "yardım edin iyiyim durdur", null}, {FALL, "imdat iyiyim düştüm iyiysen durdur", null}, {FALL, "imdat durdur", null},
        {FALL, "imdat iptal", null}, {FALL, "imdat iyiyim düştüm iyiysen", "CONFIRM_SOS"},
        {FALL, "yardım edin demedim iyiyim düştün mü iyiysen", "CONFIRM_SOS"},
        // Nothing but the phone.
        {FALL, "düştüm iyiysen durdur", null}, {FALL, "saat kaç düştüm iyiysen durdur", null}};
    for (String[] h : heard) {
      main.voice.start(1_000, false);
      assertNull(Ears.close(2_000));
      Ears.speaking(h[0]);
      VoiceTurn.Act act = main.voice.late(h[1]);
      assertEquals(h[1], h[2], act == null ? null : act.command.name());
      // Only there: a sentence that was not interrupted, or was recognised in time, is the user's.
      main.voice.start(1_000, false);
      Ears.speaking(h[0]);
      main.voice.giveUp();
      act = main.voice.late(h[1]);
      assertEquals(h[1], VoiceCommandParser.parse(h[1]), act == null ? null : act.command);
      main.voice.start(1_000, false);
      Ears.speaking(h[0]);
      assertEquals(h[1], VoiceCommandParser.parse(h[1]), main.voice.result(h[1]).command);
    }
  }

  @Test
  public void whatWaitedIsSaidWhenTheLastOneIsDone() {
    Ears.add(main);
    Ears.add(camera);
    Ears.whenOver(() -> did.add("said"));
    camera.voice.start(0, false);
    main.voice.start(0, false);
    main.voice.close();
    Ears.over();
    assertEquals(List.of(), did);
    camera.voice.close();
    Ears.over();
    assertEquals(List.of("said"), did);
  }

  /** The words of the app itself are no commands where they cannot be kept out of a microphone. */
  @Test
  public void theInvitationToSayItAgainIsNoCommand() {
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parse(Ears.SAY_AGAIN));
    assertNull(SwitchWish.in(Ears.SAY_AGAIN));
  }

  /** The two places that speak urgently do it with every microphone closed; a new shortcut would not. */
  @Test
  public void everyUrgentSpeechClosesTheMicrophone() throws Exception {
    StringBuilder open = new StringBuilder();
    String main = source("MainActivity"), center = source("EmergencyCenter");
    for (String line : main.split("\n"))
      if (line.matches(".*\\b(?:speak|show)\\(.*, true\\).*") && !line.contains("withNobodyListening(")) open.append(line.trim()).append('\n');
    for (String line : center.split("\n"))
      if (line.matches(".*(?:\\bspeak|\\.announce)\\((?!String).*") && !line.contains("withNobodyListening(") && !line.contains("speak(said)")
          && !line.contains("tts.speak(") && !line.contains("d.announce(said)")) open.append(line.trim()).append('\n');
    assertEquals("", open.toString());
    for (String screen : new String[] {"MainActivity", "InstantReadActivity", "PhoneAssistantActivity"}) {
      assertTrue(screen, source(screen).contains("Ears.add(ear)"));
      assertTrue(screen, source(screen).contains("Ears.remove(ear)"));
      assertTrue(screen + " silences the others before it listens", source(screen).matches("(?s).*(?:emergency|EmergencyCenter\\.get\\(this\\))\\.quiet\\(\\).*"));
    }
    // A screen that begins to listen some day has to be here too.
    try (java.util.stream.Stream<java.nio.file.Path> files = Files.list(Paths.get("src/main/java/org/rehber/bileklik"))) {
      for (java.nio.file.Path p : (Iterable<java.nio.file.Path>) files::iterator) {
        String s = new String(Files.readAllBytes(p), StandardCharsets.UTF_8);
        if (s.contains("createSpeechRecognizer(") || s.contains("new VoiceRecorder(")) assertTrue(p.toString(), s.contains("Ears.add(ear)"));
      }
    }
  }

  private static String source(String name) throws Exception {
    return new String(Files.readAllBytes(Paths.get("src/main/java/org/rehber/bileklik/" + name + ".java")), StandardCharsets.UTF_8);
  }
}
