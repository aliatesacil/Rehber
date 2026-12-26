package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.Manifest;
import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.ParcelFileDescriptor;
import android.os.PowerManager;
import android.os.SystemClock;
import android.speech.SpeechRecognizer;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.TextView;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import java.io.InputStream;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.util.function.BooleanSupplier;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;

/**
 * "Konuş" on the main screen with a recogniser that is slow, breaks off, changes its mind, or is
 * interrupted ({@link FakeRecognizer}): a call for help is never lost, and "dur" that goes on stops
 * nothing. Every countdown is cancelled before its time; a new emulator has no emergency contacts.
 */
@RunWith(AndroidJUnit4.class)
public class SpeechTurnTest {
  private static final String SETTING = "voice_recognition_service";
  private final Instrumentation in = InstrumentationRegistry.getInstrumentation();
  private final UiAutomation ui = in.getUiAutomation();
  private final Context c = in.getTargetContext();
  private MainActivity a;
  /** The screen that listens: {@link #a}, or the camera. */
  private Activity front;
  private String recogniserBefore;

  @Before
  public void open() throws Exception {
    recogniserBefore = shell("settings get secure " + SETTING);
    String test = in.getContext().getPackageName();
    shell("settings put secure " + SETTING + " " + test + "/" + FakeRecognizer.class.getName());
    ui.grantRuntimePermission(c.getPackageName(), Manifest.permission.RECORD_AUDIO);
    ui.grantRuntimePermission(test, Manifest.permission.RECORD_AUDIO);
    front = a = (MainActivity) in.startActivitySync(new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    in.waitForIdleSync();
    SystemClock.sleep(500);
  }

  @After
  public void close() throws Exception {
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
    lightUp();
    prefs().edit().remove("user_profile").commit();
    if (front != a) in.runOnMainSync(front::finish);
    in.runOnMainSync(a::finish);
    in.waitForIdleSync();
    if (recogniserBefore.isEmpty() || recogniserBefore.equals("null")) shell("settings delete secure " + SETTING);
    else shell("settings put secure " + SETTING + " " + recogniserBefore);
  }

  private String shell(String command) throws Exception {
    try (InputStream out = new ParcelFileDescriptor.AutoCloseInputStream(ui.executeShellCommand(command))) {
      return new String(out.readAllBytes(), StandardCharsets.UTF_8).trim();
    }
  }

  // ---- the user and the recogniser --------------------------------------------------------------

  private void talk() {
    call(front == a ? "startVoiceCommandNow" : "startVoiceCommand");
    SystemClock.sleep(600); // the service is bound
    assertTrue("the phone listens", listening());
  }

  private void recogniser(String what, String text) {
    c.sendBroadcast(
        new Intent(FakeRecognizer.SAY)
            .setPackage(in.getContext().getPackageName())
            .addFlags(Intent.FLAG_RECEIVER_FOREGROUND)
            .putExtra("what", what)
            .putExtra("text", text)
            .putExtra("code", SpeechRecognizer.ERROR_CLIENT));
    SystemClock.sleep(300);
    in.waitForIdleSync();
  }

  private void partial(String text) {
    recogniser("partial", text);
  }

  private void result(String text) {
    recogniser("result", text);
  }

  /** A child and a senior are asked before a message goes out, others are not. */
  private void profile(UserProfile p) {
    prefs().edit().putString("user_profile", p.name()).commit();
    set(a, "profile", p);
  }

  private SharedPreferences prefs() {
    return c.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE);
  }

  private void goDark() throws Exception {
    shell("input keyevent KEYCODE_SLEEP");
    SystemClock.sleep(1_500);
    assertFalse("the screen is dark", c.getSystemService(PowerManager.class).isInteractive());
  }

  private void lightUp() throws Exception {
    shell("input keyevent KEYCODE_WAKEUP");
    shell("wm dismiss-keyguard");
    SystemClock.sleep(1_500);
  }

  /** The way a user opens the camera: its result comes back to the main screen. */
  private void openCameraFromTheMainScreen() {
    ui.grantRuntimePermission(c.getPackageName(), Manifest.permission.CAMERA);
    Instrumentation.ActivityMonitor camera = in.addMonitor(InstantReadActivity.class.getName(), null, false);
    in.runOnMainSync(() -> a.dispatchVoiceCommand(VoiceCommandParser.Command.INSTANT_READ, "yazıyı oku"));
    Activity opened = in.waitForMonitorWithTimeout(camera, 5_000);
    in.removeMonitor(camera);
    assertNotNull(opened);
    front = opened;
    in.waitForIdleSync();
    SystemClock.sleep(1_500);
  }

  /** The camera closed by itself; the main screen is in front again. */
  private void backOnTheMainScreen() {
    SystemClock.sleep(1_500);
    assertTrue(front.isFinishing() || front.isDestroyed());
    front = a;
    assertTrue(on(() -> (Boolean) get("visible")));
  }

  // ---- what the app did -------------------------------------------------------------------------

  private boolean asked() {
    return on(() -> get("sosQuestion") != null && ((android.app.AlertDialog) get("sosQuestion")).isShowing());
  }

  private String spoken() {
    String[] out = {""};
    in.runOnMainSync(() -> {
      try {
        out[0] = (String) field(a, "lastSpeech").get(a);
      } catch (IllegalAccessException e) {
        throw new AssertionError(e);
      }
    });
    return out[0];
  }

  private boolean calling() {
    return on(() -> EmergencyCenter.get(c).isActive());
  }

  private boolean listening() {
    return on(() -> ((VoiceTurn) get("voice")).open());
  }

  private String message() {
    String[] out = {""};
    in.runOnMainSync(() -> out[0] = ((TextView) get("status")).getText().toString());
    return out[0];
  }

  private boolean on(BooleanSupplier asked) {
    boolean[] out = {false};
    in.runOnMainSync(() -> out[0] = asked.getAsBoolean());
    return out[0];
  }

  private Object get(String field) {
    return of(front, field);
  }

  private static Object of(Object o, String field) {
    try {
      return field(o, field).get(o);
    } catch (IllegalAccessException e) {
      throw new AssertionError(e);
    }
  }

  private void set(Object of, String field, Object value) {
    in.runOnMainSync(() -> {
      try {
        field(of, field).set(of, value);
      } catch (IllegalAccessException e) {
        throw new AssertionError(e);
      }
    });
  }

  private static Field field(Object of, String name) {
    try {
      Field f = of.getClass().getDeclaredField(name);
      f.setAccessible(true);
      return f;
    } catch (NoSuchFieldException e) {
      throw new AssertionError(e);
    }
  }

  private void call(String method) {
    in.runOnMainSync(() -> {
      try {
        Method m = front.getClass().getDeclaredMethod(method);
        m.setAccessible(true);
        m.invoke(front);
      } catch (ReflectiveOperationException e) {
        throw new AssertionError(e);
      }
    });
  }

  private void wristbandStopped() {
    in.runOnMainSync(() -> a.event(new byte[] {1, Protocol.EVT_STOPPED, 7, 0, 0, 0, 0, 0}));
  }

  // -----------------------------------------------------------------------------------------------

  @Test
  public void theWholeSentenceDecides() {
    talk();
    recogniser("ready", null);
    partial("saat kaç");
    assertFalse(calling());
    partial("saat kaç göğsüm çok ağrıyor yardım edin");
    result("saat kaç göğsüm çok ağrıyor yardım edin");
    assertTrue(calling() || get("sosQuestion") != null);
  }

  /** The prototype answers the phone's own STOP with STOPPED; only a press on the wrist is the user's. */
  @Test
  public void theWristbandsEchoDoesNotEndTheSentence() {
    talk();
    partial("dur");
    StopEcho echo = (StopEcho) of(get("ble"), "stopEcho");
    echo.written(Protocol.command(Protocol.STOP_ALL, 40), SystemClock.elapsedRealtime());
    wristbandStopped();
    assertTrue("still listening after the echo", listening());
    partial("dur düştüm yardım edin");
    result("dur düştüm yardım edin");
    assertTrue(calling());
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
    talk();
    echo.received(new byte[] {1, Protocol.EVT_ACK, 40, 0, 0, 0, 0, 0});
    wristbandStopped(); // well within 2 s of the phone's own stop
    assertFalse("the button on the wrist ends it", listening());
  }

  @Test
  public void aSlowRecogniserIsWaitedFor() {
    talk();
    recogniser("ready", null);
    recogniser("begin", null);
    recogniser("end", null);
    SystemClock.sleep(4_000);
    result("düştüm yardım edin");
    assertTrue("4 s after the end of the speech", calling());
  }

  /** The first word had begun the countdown, the whole sentence comes late and is no clear call: asked, not sent. */
  @Test
  public void aLateSentenceTurnsTheCountdownIntoAQuestion() {
    talk();
    recogniser("begin", null);
    partial("düştüm");
    long until = SystemClock.elapsedRealtime() + 9_000;
    while (!calling() && SystemClock.elapsedRealtime() < until) SystemClock.sleep(50);
    assertTrue("nothing more came: the call is made", calling());
    result("düştüm sandım ama iyiyim");
    assertFalse("no message goes out", calling());
    assertTrue(asked());
  }

  /** In the dark nobody can answer a question: what was heard first goes on, whatever comes late. Only "iptal" ends it. */
  @Test
  public void aLateSentenceDoesNotEndTheCallInTheDark() throws Exception {
    profile(UserProfile.SENIOR); // 8 s
    for (String[] said : new String[][] {{"yardım edin", "yardım eden yok mu"}, {"düştüm", "düştüm sandım ama iyiyim"}}) {
      talk();
      partial(said[0]);
      goDark();
      assertTrue(said[0], calling());
      result(said[1]);
      assertTrue(said[1], calling());
      assertFalse(asked());
      in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
      lightUp();
    }
    talk();
    partial("yardım edin");
    goDark();
    result("yardım edin iptal");
    assertFalse(calling());
  }

  /** The first words began the countdown: only a clear "iyiyim" makes a question of it, no doubt and no danger. */
  @Test
  public void aLateDoubtLeavesTheCountdownRunning() {
    countdownByFirstWord();
    result("düştüm mü bilmiyorum başım dönüyor");
    assertTrue(calling());
    assertFalse(asked());
  }

  /** The wrist has asked for help as well: that request is not taken back with the sentence. */
  @Test
  public void aSecondCallFromTheWristIsNotTakenBack() {
    countdownByFirstWord();
    wristband(Protocol.EVT_SOS_TRIGGERED, 0);
    result("düştüm sandım ama iyiyim");
    assertTrue(calling());
  }

  private void countdownByFirstWord() {
    talk();
    recogniser("begin", null);
    partial("düştüm");
    long until = SystemClock.elapsedRealtime() + 9_000;
    while (!calling() && SystemClock.elapsedRealtime() < until) SystemClock.sleep(50);
    assertTrue(calling());
  }

  @Test
  public void aCallThatComesTooLateStillCounts() {
    talk();
    recogniser("ready", null);
    recogniser("begin", null);
    recogniser("end", null);
    SystemClock.sleep(9_500);
    assertFalse("the user is not kept waiting", listening());
    result("düştüm yardım edin");
    assertTrue("9.5 s after the end of the speech", calling());
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
    talk();
    recogniser("begin", null);
    recogniser("end", null);
    SystemClock.sleep(9_500);
    String before = message();
    result("saat kaç");
    assertEquals("any other command is not carried out late", before, message());
  }

  @Test
  public void theScreenGoingDarkDoesNotSwallowTheCall() throws Exception {
    talk();
    partial("düştüm yardım edin");
    shell("input keyevent KEYCODE_HOME");
    SystemClock.sleep(1_000);
    assertTrue(calling());
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
  }

  /** Nobody answers a question on a dark screen: the countdown starts, and it can be cancelled. */
  @Test
  public void aSeniorIsNotAskedInTheDark() throws Exception {
    profile(UserProfile.SENIOR);
    talk();
    partial("düştüm yardım edin");
    goDark();
    assertTrue(spoken(), calling());
    assertTrue(on(() -> EmergencyCenter.get(c).secondsLeft() > 0));
    assertTrue(spoken(), spoken().contains("Vazgeçmek için"));
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
    lightUp();
    // On the screen the question stays.
    talk();
    result("düştüm yardım edin");
    assertFalse(calling());
    assertTrue(spoken(), spoken().contains("başlatılsın mı"));
  }

  @Test
  public void aSeniorIsNotAskedBehindADarkCamera() throws Exception {
    profile(UserProfile.SENIOR);
    openCameraFromTheMainScreen();
    talk();
    partial("düştüm yardım edin");
    goDark();
    assertTrue(spoken(), calling());
    assertTrue(on(() -> EmergencyCenter.get(c).secondsLeft() > 0));
  }

  /** In doubt nothing starts by itself; the question is heard again and again, and it is still there later. */
  @Test
  public void aDoubtIsAskedAloudInTheDark() throws Exception {
    for (boolean camera : new boolean[] {false, true}) {
      if (camera) openCameraFromTheMainScreen();
      talk();
      partial("göğsüm çok ağrıyor");
      goDark();
      front = a;
      String question = "Acil yardım mı istiyorsun? Cevap vermek için ekranı aç.";
      assertEquals("camera " + camera, question, spoken());
      set(a, "lastSpeech", "");
      SystemClock.sleep(SosQuestion.AGAIN_MS);
      assertEquals("said again", question, spoken());
      assertFalse(calling());
      lightUp();
      assertTrue(asked());
      assertEquals("Acil yardım mı istiyorsun?", spoken());
      talk();
      result("hayır");
      assertFalse(asked());
      assertFalse(calling());
    }
  }

  /** What the camera heard is not looked at a second time by the main screen. */
  @Test
  public void theCameraHandsOverWhatItHeard() {
    for (UserProfile p : new UserProfile[] {UserProfile.STANDARD, UserProfile.SENIOR}) {
      profile(p);
      openCameraFromTheMainScreen();
      talk();
      partial("yazıyı oku düştüm");
      result("yazıyı oku");
      backOnTheMainScreen();
      assertFalse(p + ": in doubt, so nothing starts", calling());
      assertTrue(p + ": " + spoken(), asked());
      // After a no the sentence itself counts.
      Instrumentation.ActivityMonitor again = in.addMonitor(InstantReadActivity.class.getName(), null, false);
      talk();
      result("hayır");
      Activity opened = in.waitForMonitorWithTimeout(again, 5_000);
      in.removeMonitor(again);
      assertNotNull(p + ": reads now; " + spoken(), opened);
      front = opened;
      SystemClock.sleep(1_500);
      in.runOnMainSync(front::finish);
      backOnTheMainScreen();
    }
    // A clear call: a senior is asked on the screen behind the camera, others get their countdown.
    for (UserProfile p : new UserProfile[] {UserProfile.STANDARD, UserProfile.SENIOR}) {
      profile(p);
      openCameraFromTheMainScreen();
      talk();
      result("düştüm yardım edin");
      SystemClock.sleep(1_000);
      assertEquals(p + ": " + spoken(), p == UserProfile.STANDARD, calling());
      if (p == UserProfile.SENIOR) assertTrue(spoken(), spoken().contains("başlatılsın mı"));
      in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
      front = a;
    }
  }

  @Test
  public void afterANoTheLastSentenceIsCarriedOut() {
    talk();
    partial("düştüm");
    result("saat kaç");
    assertTrue(asked());
    talk();
    result("hayır");
    assertFalse(asked());
    assertTrue(spoken(), spoken().startsWith("Tamam, yardım istemedim. Saat "));
  }

  /** A television talks on after "iptal": the message neither waits for ever nor goes out unasked. */
  @Test
  public void aTelevisionDoesNotHoldTheMessage() {
    in.runOnMainSync(() -> a.dispatchVoiceCommand(VoiceCommandParser.Command.SOS_CAREGIVER, "yardım edin"));
    assertTrue(calling());
    talk();
    StringBuilder heard = new StringBuilder("iptal");
    long began = SystemClock.elapsedRealtime();
    while (calling() && SystemClock.elapsedRealtime() - began < 15_000) {
      partial(heard.toString());
      heard.append(" haber");
    }
    long ms = SystemClock.elapsedRealtime() - began;
    assertTrue("decided after " + ms, ms < VoiceTurn.STOP_MS + 1_500);
    assertEquals("Acil mesaj iptal edildi.", message());
  }

  // ---- the app does not obey its own voice --------------------------------------------------------

  /** Every urgent sentence the app can say: the texts of its pure classes for every state they know. */
  private java.util.Set<String> urgentSentences() {
    java.util.Set<String> all = new java.util.LinkedHashSet<>();
    for (int event = 0; event <= Protocol.EVT_SETUP_RESULT; event++)
      for (int result = 0; result <= 30; result++) all.add(Protocol.describeExtendedEvent(event, result));
    for (EmergencyPlan.Reason reason : EmergencyPlan.Reason.values())
      for (EmergencyPlan.Channel channel : EmergencyPlan.Channel.values())
        for (HeadlessPolicy.CancelHint hint : HeadlessPolicy.CancelHint.values())
          for (int seconds : new int[] {0, 5, 20}) all.add(HeadlessPolicy.countdownSpeech(seconds, channel, 2, reason, hint));
    for (EmergencyPlan.Decision d : EmergencyPlan.Decision.values()) all.add(EmergencyPlan.Gate.speech(d));
    for (int people : new int[] {0, 2})
      for (boolean permission : new boolean[] {true, false})
        for (boolean telephony : new boolean[] {true, false}) all.add(EmergencyPlan.fallbackSpeech(people, permission, telephony));
    for (String said : new String[] {"yardım", "düştüm mü", "ölmek istiyorum", "göğsüm çok ağrıyor"}) {
      SosQuestion q = new SosQuestion(said);
      all.add(q.text());
      all.add(q.textInTheDark());
      q.hear("ne");
      all.add(q.text());
    }
    for (SoundKind k : SoundKind.values()) all.add(k.message);
    for (SoundAlertDetector.Alert a : SoundAlertDetector.Alert.values()) all.add(a.turkishMessage);
    java.util.Collections.addAll(
        all, EmergencyPlan.backgroundRateLimitedSpeech(), HeadlessPolicy.SCREEN_BACK_HINT, HeadlessPolicy.ALERT_BACK_HINT,
        HeadlessPolicy.LINK_LOST_SPEECH, HeadlessPolicy.SILENT_BAND_SPEECH, "Acil mesaj iptal edildi.",
        "SMS izni verilmedi; paylaşım ekranı açılıyor.", "SMS izni gerekiyor. İzin verirsen mesaj hemen gönderilir.",
        "112 tuşlandı. Aramak için arama tuşuna bas.", "Paylaşacak uygulama bulunamadı. 112'yi aramak için 112'yi ara de.");
    all.remove(null);
    all.remove("");
    return all;
  }

  /** The recogniser hears whatever is spoken while it listens, so nobody may be listening by then. */
  @Test
  public void noUrgentSentenceIsHeardAsACommand() {
    StringBuilder obeyed = new StringBuilder();
    int[] said = {0};
    for (String text : urgentSentences())
      in.runOnMainSync(() -> {
        try {
          Method start = MainActivity.class.getDeclaredMethod("startVoiceCommandNow"), say = MainActivity.class.getDeclaredMethod("sayUrgent", String.class);
          start.setAccessible(true);
          say.setAccessible(true);
          start.invoke(a);
          VoiceTurn voice = (VoiceTurn) of(a, "voice");
          assertTrue(voice.open());
          say.invoke(a, text);
          assertEquals(text, of(a, "lastSpeech"));
          said[0]++;
          voice.partial(text, SystemClock.elapsedRealtime());
          VoiceTurn.Act act = voice.open() ? voice.result(text) : voice.late(text);
          if (act != null) obeyed.append(act.command).append(": ").append(text).append('\n');
          voice.close();
        } catch (ReflectiveOperationException e) {
          throw new AssertionError(e);
        }
      });
    assertTrue("" + said[0], said[0] > 60);
    assertEquals("", obeyed.toString());
  }

  /** What a recogniser may make of it: n for m, a swallowed "mı", the last word or all but the first words missing. */
  private static java.util.Set<String> misheard(String text) {
    java.util.Set<String> all = new java.util.LinkedHashSet<>();
    String[] words = text.toLowerCase(new java.util.Locale("tr", "TR")).replaceAll("[^\\p{L}\\p{N}' ]+", " ").trim().split("\\s+");
    for (int length = 1; length <= words.length; length++) {
      if (length > 5 && length < words.length - 1) continue;
      String[] w = java.util.Arrays.copyOf(words, length);
      for (int one = -1; one <= length; one++) { // none, each and all of them
        StringBuilder said = new StringBuilder(), without = new StringBuilder();
        for (int i = 0; i < length; i++) {
          String s = w[i];
          if (i == one || one == length) s = s.endsWith("n") ? s.substring(0, s.length() - 1) + "m" : s.endsWith("m") ? s.substring(0, s.length() - 1) + "n" : s;
          said.append(s).append(' ');
          if (!s.matches("m[ıiuü]")) without.append(s).append(' ');
        }
        all.add(said.toString().trim());
        all.add(without.toString().trim());
      }
    }
    all.remove("");
    return all;
  }

  /** The late result of a listening that {@code spoken} ended. */
  private static VoiceCommandParser.Command late(String spoken, String heard) {
    Ears.opened();
    VoiceTurn v = new VoiceTurn(() -> false);
    v.start(SystemClock.elapsedRealtime(), false);
    v.cut();
    Ears.speaking(spoken);
    VoiceTurn.Act act = v.late(heard);
    return act == null ? null : act.command;
  }

  /** The app's own words, written a little differently, may lead to the question, never to a call by themselves. */
  @Test
  public void whatSoundsLikeTheAppStartsNothingUnasked() {
    StringBuilder obeyed = new StringBuilder(), missed = new StringBuilder();
    int[] said = {0};
    String[] calls = {"düştüm yardım edin", "imdat", "nefes alamıyorum yardım edin", "yardım edin", "düştüm kalkamıyorum", "kurtarın beni",
        "acil yardım çağırın", "imdat yardım edin düştüm", "düştüm bacağımı kırdım", "yardım edin bayılıyorum"};
    java.util.Set<String> seen = new java.util.HashSet<>();
    for (String text : urgentSentences()) {
      if (!seen.add(text.replaceAll("\\d+", "1"))) continue; // the same with another number of seconds
      java.util.Set<String> echoes = misheard(text);
      in.runOnMainSync(() -> {
        for (String heard : echoes) {
          said[0]++;
          VoiceCommandParser.Command did = late(text, heard);
          if (did != null && did != VoiceCommandParser.Command.CONFIRM_SOS) obeyed.append(did).append(": ").append(heard).append('\n');
        }
        for (String call : calls)
          if (late(text, call) != VoiceCommandParser.Command.SOS_CAREGIVER) missed.append(call).append(" while: ").append(text).append('\n');
      });
      // With what the recording still caught of the phone behind it: a call is one, a refusal none.
      for (String call : calls)
        in.runOnMainSync(() -> {
          for (String heard : echoes)
            if (late(text, call + " " + heard) != VoiceCommandParser.Command.SOS_CAREGIVER) missed.append(call).append(" + ").append(heard).append('\n');
        });
      for (String no : new String[] {"imdat demedim", "yardım istemiyorum", "yardım edin demedim iyiyim", "acil yardım istemiyorum iyiyim", "iyiyim"})
        in.runOnMainSync(() -> {
          for (String heard : echoes)
            if (late(text, no + " " + heard) == VoiceCommandParser.Command.SOS_CAREGIVER) obeyed.append(no).append(" + ").append(heard).append('\n');
        });
    }
    in.runOnMainSync(Ears::opened);
    assertTrue("" + said[0], said[0] > 1_000);
    assertEquals("", missed.append(obeyed).toString());
  }

  /** In a suspected fall the question costs nothing: the wristband counts by itself, and its call takes the question's place. */
  @Test
  public void theQuestionDoesNotHoldUpTheWristbandsFall() {
    talk();
    wristband(Protocol.EVT_FALL_SUSPECTED, 30);
    result("düştüm");
    assertFalse("the app heard its own \"Düştün mü?\"", calling());
    assertTrue(asked());
    wristband(Protocol.EVT_FALL_CONFIRMED, 0);
    assertTrue(calling());
    assertFalse(asked());
    assertEquals(EmergencyPlan.Reason.FALL_CONFIRMED, EmergencyCenter.get(c).reason());
    assertTrue(on(() -> EmergencyCenter.get(c).secondsLeft() > 0));
  }

  private void wristband(int event, int result) {
    in.runOnMainSync(() -> {
      byte[] p = {1, (byte) event, (byte) SystemClock.elapsedRealtime(), 0, 0, 0, (byte) result, 0};
      EmergencyCenter.get(c).safetyEvent(p, Long.MAX_VALUE);
      a.event(p);
    });
  }

  /** "Durdur'a bas" is not the user's "dur": it would end the wristband's fall alarm. */
  @Test
  public void theFallQuestionIsNotObeyed() {
    set(a, "recording", true); // STOP would end it, as it would end the alarm
    talk();
    partial("saat");
    wristband(Protocol.EVT_FALL_SUSPECTED, 30);
    assertTrue(spoken(), spoken().contains("Durdur'a bas"));
    partial("saat " + spoken());
    result("saat " + spoken());
    assertTrue("the app obeyed itself", on(() -> (Boolean) get("recording")));
    // "İyiysen" is said to a user whose own call was just being heard: that one counts.
    talk();
    partial("düştüm yardım edin");
    wristband(Protocol.EVT_FALL_SUSPECTED, 30);
    assertTrue(calling());
  }

  @Test
  public void theCountdownDoesNotCancelItself() {
    talk();
    partial("saat");
    wristband(Protocol.EVT_FALL_CONFIRMED, 0);
    assertTrue(calling());
    assertTrue(spoken(), spoken().contains("iptal de"));
    partial(spoken());
    result(spoken());
    assertTrue("the app cancelled its own call", calling());
    // "Dur" that was said before it began does not end it either.
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
    talk();
    partial("dur");
    wristband(Protocol.EVT_SOS_TRIGGERED, 0);
    assertTrue("a word from before the alarm", calling());
  }

  /** Urgent words interrupt a sentence of which no word was known yet: the recogniser still owes it. */
  @Test
  public void aCallInterruptedByUrgentWordsIsNotLost() throws Exception {
    talk();
    recogniser("begin", null);
    wristband(Protocol.EVT_FALL_SUSPECTED, 30);
    assertFalse(listening());
    result("düştüm yardım edin");
    assertTrue("said before the phone spoke", calling());
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
    // With the beginning of the phone's own words behind it; those alone are nothing.
    talk();
    wristband(Protocol.EVT_FALL_SUSPECTED, 30);
    result("göğsüm çok ağrıyor düştün mü iyiysen");
    assertTrue(asked());
    in.runOnMainSync(() -> ((android.app.AlertDialog) get("sosQuestion")).dismiss());
    set(a, "recording", true);
    for (String said : new String[] {"dur", "saat kaç", "düştün mü iyiysen durdur'a bas", "iptal düştün mü"}) {
      talk();
      wristband(Protocol.EVT_FALL_SUSPECTED, 30);
      String before = message();
      result(said);
      assertEquals(said, before, message());
      assertFalse(said, calling() || asked());
      assertTrue(said, on(() -> (Boolean) get("recording")));
    }
    openCameraFromTheMainScreen();
    talk();
    recogniser("begin", null);
    wristband(Protocol.EVT_FALL_SUSPECTED, 30);
    result("düştüm yardım edin");
    SystemClock.sleep(1_500);
    assertTrue("the camera hands it over", calling());
  }

  /** Quiet mode silences what is not urgent; that the sentence was lost belongs to the urgent words. */
  @Test
  public void whatWasLostIsSaidInQuietModeToo() {
    set(a, "quietMode", true);
    talk();
    wristband(Protocol.EVT_FALL_SUSPECTED, 30);
    assertTrue(message(), message().startsWith("Düştün mü?") && message().contains("Dinlemeyi kestim"));
    assertFalse("not repeated with \"tekrar et\"", spoken().contains("Dinlemeyi kestim"));
  }

  @Test
  public void theQuestionDoesNotAnswerItself() {
    talk();
    in.runOnMainSync(() -> a.dispatchVoiceCommand(VoiceCommandParser.Command.CONFIRM_SOS, "yardım"));
    assertTrue(asked());
    partial(spoken());
    result(spoken());
    assertFalse("its own question is no yes", calling());
    assertTrue(asked());
    // A countdown that begins meanwhile has answered it: "hayır" is for the countdown.
    wristband(Protocol.EVT_SOS_TRIGGERED, 0);
    assertTrue(calling());
    assertFalse("no question beside the countdown", asked());
    talk();
    result("hayır");
    assertFalse(calling());
  }

  /** The main screen speaks behind the camera; there the countdown is on no screen, only in a notification. */
  @Test
  public void theCameraDoesNotObeyTheCountdownEither() throws Exception {
    if (android.os.Build.VERSION.SDK_INT >= 33) ui.grantRuntimePermission(c.getPackageName(), "android.permission.POST_NOTIFICATIONS");
    openCameraFromTheMainScreen();
    talk();
    partial("yazıyı");
    wristband(Protocol.EVT_FALL_CONFIRMED, 0);
    assertTrue(calling());
    assertFalse(spoken(), spoken().contains("iptal de"));
    assertTrue(spoken(), spoken().contains("bildirimdeki İptal'e dokun"));
    assertTrue("the notification is there", hasCountdownNotification());
    partial("yazıyı iptal");
    result("yazıyı iptal");
    assertTrue("the camera cancelled the call", calling());
    assertFalse(front.isFinishing());
    // The user can still say it.
    talk();
    result("iptal");
    assertFalse(calling());
  }

  private boolean hasCountdownNotification() {
    for (android.service.notification.StatusBarNotification n : c.getSystemService(android.app.NotificationManager.class).getActiveNotifications())
      if (n.getId() == EmergencyCenter.COUNTDOWN_NOTIFICATION_ID) return true;
    return false;
  }

  private PhoneAssistantActivity openAssistant() {
    PhoneAssistantActivity p =
        (PhoneAssistantActivity) in.startActivitySync(new Intent(c, PhoneAssistantActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    front = p;
    in.waitForIdleSync();
    SystemClock.sleep(800);
    return p;
  }

  /** The assistant records for the server: the countdown is not sent to it as the user's words. */
  @Test
  public void theAssistantDoesNotRecordTheCountdown() {
    PhoneAssistantActivity p = openAssistant();
    VoiceRecorder recorder = (VoiceRecorder) of(p, "recorder");
    assertTrue("the emulator has a microphone", on(recorder::start));
    wristband(Protocol.EVT_FALL_CONFIRMED, 0);
    assertTrue(calling());
    assertFalse("still recording while the phone speaks", recorder.isRunning());
  }

  /** The server that answers {@code action}, once {@code wait} is over. */
  private void server(PhoneAssistantActivity p, String transcript, String action, java.util.concurrent.CountDownLatch wait) {
    HttpsClient.Transport t = (url, headers, body, ms) -> {
      try {
        wait.await(10, java.util.concurrent.TimeUnit.SECONDS);
      } catch (InterruptedException e) {
        throw new java.io.IOException(e);
      }
      return new HttpsClient.Reply(200, ("{\"speech\":\"\",\"transcript\":\"" + transcript + "\",\"actions\":[" + action + "]}").getBytes(StandardCharsets.UTF_8));
    };
    set(p, "api", new AgentApi("https://rehber.example.org", "0123456789abcdef0123456789abcdef0123456789abcdef", null, t));
  }

  private void askTheAssistant(PhoneAssistantActivity p, String said) {
    in.runOnMainSync(() -> {
      try {
        Method ask = PhoneAssistantActivity.class.getDeclaredMethod("ask", String.class);
        ask.setAccessible(true);
        assertEquals(true, ask.invoke(p, said));
      } catch (ReflectiveOperationException e) {
        throw new AssertionError(e);
      }
    });
  }

  /** "İptal" to the assistant ends the countdown too, but only the one that was running when it was said. */
  @Test
  public void theAssistantCallsOffTheCountdown() {
    PhoneAssistantActivity p = openAssistant();
    java.util.concurrent.CountDownLatch now = new java.util.concurrent.CountDownLatch(0);
    for (String[] said : new String[][] {{"iptal", "{\"name\":\"stop\"}"}, {"hayır iyiyim", ""}}) {
      server(p, "", said[1], now);
      wristband(Protocol.EVT_FALL_CONFIRMED, 0);
      assertTrue(calling());
      askTheAssistant(p, said[0]);
      SystemClock.sleep(1_000);
      assertFalse(said[0], calling());
      assertEquals("Acil mesaj iptal edildi.", spoken());
    }
    java.util.concurrent.CountDownLatch later = new java.util.concurrent.CountDownLatch(1);
    server(p, "", "{\"name\":\"stop\"}", later);
    askTheAssistant(p, "dur");
    wristband(Protocol.EVT_FALL_CONFIRMED, 0);
    later.countDown();
    SystemClock.sleep(1_000);
    assertTrue("said before the alarm", calling());
    in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
    // Spoken: recorded during the countdown, and before it.
    VoiceRecorder recorder = (VoiceRecorder) of(p, "recorder");
    for (boolean before : new boolean[] {false, true})
      for (String[] said : new String[][] {{"iptal", "{\"name\":\"stop\"}"}, {"hayır iyiyim", ""}}) {
        server(p, said[0], said[1], now);
        if (!before) wristband(Protocol.EVT_FALL_CONFIRMED, 0);
        call("startListening");
        assertTrue(recorder.isRunning());
        if (before) wristband(Protocol.EVT_FALL_CONFIRMED, 0);
        assertTrue(calling());
        in.runOnMainSync(() -> {
          recorder.stop();
          try {
            Method ask = PhoneAssistantActivity.class.getDeclaredMethod("ask", byte[].class);
            ask.setAccessible(true);
            ask.invoke(p, (Object) new byte[32_000]);
          } catch (ReflectiveOperationException e) {
            throw new AssertionError(e);
          }
        });
        SystemClock.sleep(1_000);
        assertEquals(said[0] + " before: " + before, before, calling());
        in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
      }
  }

  /** What the camera heard for the assistant is not looked at a second time. */
  @Test
  public void theAssistantTakesWhatTheCameraDecided() throws Exception {
    PhoneAssistantActivity p = openAssistant();
    Method back = PhoneAssistantActivity.class.getDeclaredMethod("onActivityResult", int.class, int.class, Intent.class);
    back.setAccessible(true);
    Field request = PhoneAssistantActivity.class.getDeclaredField("CAMERA_READ");
    request.setAccessible(true);
    int read = request.getInt(null);
    Intent heard =
        new Intent()
            .putExtra(InstantReadActivity.EXTRA_RESULT_KIND, InstantReadActivity.MODE_VOICE)
            .putExtra(InstantReadActivity.EXTRA_RESULT_TEXT, "yazıyı oku düştüm")
            .putExtra(InstantReadActivity.EXTRA_RESULT_COMMAND, "CONFIRM_SOS")
            .putExtra(InstantReadActivity.EXTRA_RESULT_THEN, "yazıyı oku");
    in.runOnMainSync(() -> {
      try {
        Method offer = PhoneAssistantActivity.class.getDeclaredMethod("offer", AgentReplyPlan.Step.class);
        offer.setAccessible(true);
        offer.invoke(p, new AgentReplyPlan.Step(AgentReplyPlan.Kind.CAMERA, "", "Kamerayla oku", InstantReadActivity.MODE_TEXT, "full", 0));
        back.invoke(p, read, Activity.RESULT_OK, heard);
      } catch (ReflectiveOperationException e) {
        throw new AssertionError(e);
      }
    });
    SystemClock.sleep(1_500);
    assertFalse("in doubt, so nothing starts", calling());
    String[] status = {""};
    in.runOnMainSync(() -> status[0] = ((TextView) of(p, "status")).getText().toString());
    assertEquals(EmergencyWords.question("yazıyı oku düştüm"), status[0]);
    android.view.ViewGroup offers = (android.view.ViewGroup) of(p, "offers");
    assertTrue("the call, 112, and what was asked for: " + offers.getChildCount(), offers.getChildCount() >= 3);
  }

  private void openCamera() {
    ui.grantRuntimePermission(c.getPackageName(), Manifest.permission.CAMERA);
    front = in.startActivitySync(new Intent(c, InstantReadActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    in.waitForIdleSync();
    SystemClock.sleep(1_500);
  }

  @Test
  public void theCameraScreenGoingDarkDoesNotSwallowTheCallEither() throws Exception {
    openCamera();
    talk();
    partial("düştüm yardım edin");
    shell("input keyevent KEYCODE_HOME");
    SystemClock.sleep(1_000);
    assertTrue(calling());
  }

  @Test
  public void theFlashDoesWhatIsSaidAndSaysSo() {
    openCamera();
    set(front, "flashSupported", true); // the emulator's camera has none, but takes the order
    for (String[] s : new String[][] {
        {"flaşı kapat", "Flaş zaten kapalı."}, {"flaşı söndür", "Flaş zaten kapalı."}, {"flaşı kapatma", "Flaş kapalı."},
        {"flaş açık mı", "Flaş kapalı."}, {"flaşı aç", "Flaş açıldı."}, {"flaşı aç", "Flaş zaten açık."},
        {"flaşı kapatma", "Flaş açık."}, {"flaş kapalı mı", "Flaş açık."}, {"flaşı söndür", "Flaş kapatıldı."},
        {"flaş", "Flaş açıldı."}, {"flaş", "Flaş kapatıldı."}, {"flaş patladı", "Flaş kapalı."}, {"flaşa gerek yok", "Flaş zaten kapalı."},
        {"flaşı açmanı istemiyorum", "Flaş kapalı."}, {"flaşı aç", "Flaş açıldı."}, {"flaşı durdur", "Flaş kapatıldı."}}) {
      talk();
      partial(s[0]);
      result(s[0]);
      SystemClock.sleep(300);
      String[] hint = {""};
      in.runOnMainSync(() -> hint[0] = ((TextView) get("hintView")).getText().toString());
      assertEquals(s[0], s[1], hint[0]);
      assertFalse(s[0] + " keeps the camera open", front.isFinishing());
    }
  }

  /** The recogniser shows nothing before the end, and the end comes after the screen went dark. */
  @Test
  public void aResultBehindADarkScreenStillCalls() throws Exception {
    talk();
    recogniser("begin", null);
    recogniser("end", null);
    shell("input keyevent KEYCODE_HOME");
    SystemClock.sleep(1_000);
    result("düştüm yardım edin");
    assertTrue(calling());
  }

  @Test
  public void aStopWordThatGoesOnStopsNothing() {
    set(a, "recording", true);
    talk();
    partial("dur");
    assertTrue("only the voice falls silent", on(() -> (Boolean) get("recording")));
    partial("durak nerede");
    result("durak nerede");
    assertTrue(on(() -> (Boolean) get("recording")));
    talk();
    partial("dur");
    result("dur");
    assertFalse("the sentence was \"dur\"", on(() -> (Boolean) get("recording")));
    assertEquals("Durduruldu.", message());
  }

  @Test
  public void aBrokenRecogniserIsNotWaitedFor() {
    talk();
    recogniser("error", null); // may belong to the turn before
    assertTrue(listening());
    SystemClock.sleep(4_000);
    assertFalse("it never began to listen", listening());
    talk();
    recogniser("ready", null);
    recogniser("error", null);
    assertFalse("this turn's own error", listening());
  }

  @Test
  public void theMessageWaitsForTheEndOfIptal() {
    in.runOnMainSync(() -> a.dispatchVoiceCommand(VoiceCommandParser.Command.SOS_CAREGIVER, "yardım edin"));
    assertTrue(calling());
    int seconds = EmergencyPlan.countdownSeconds(UserProfile.STANDARD, EmergencyPlan.Reason.MANUAL_SOS);
    talk();
    SystemClock.sleep(Math.max(0, seconds * 1000L - 2_400));
    partial("iptal");
    SystemClock.sleep(2_000);
    assertTrue("past its time and not sent", calling());
    partial("iptal etme");
    result("iptal etme");
    assertTrue("\"iptal etme\" cancels nothing", calling());
    talk();
    partial("iptal");
    result("iptal");
    assertFalse(calling());
    assertEquals("Acil mesaj iptal edildi.", message());
  }

  @Test
  public void aCallIsHeardWhereANumberWasAskedFor() {
    set(a, "captureContactByVoice", true);
    talk();
    partial("düştüm yardım edin");
    result("düştüm yardım edin");
    assertTrue(message(), calling());
  }

  /** What the app has to say meanwhile is not spoken into the microphone and not lost. */
  @Test
  public void theAppWaitsWithItsOwnWords() {
    talk();
    String before = message();
    in.runOnMainSync(() -> {
      try {
        Method say = MainActivity.class.getDeclaredMethod("say", String.class);
        say.setAccessible(true);
        for (String s : new String[] {"Yirmi metre sonra sola dön.", "Yirmi metre sonra sola dön.", "Bileklik pili yüzde on."}) say.invoke(a, s);
      } catch (ReflectiveOperationException e) {
        throw new AssertionError(e);
      }
    });
    assertNotEquals("Yirmi metre sonra sola dön.", message());
    partial("sessiz mod açık mı");
    result("sessiz mod açık mı");
    assertEquals("Yirmi metre sonra sola dön. Bileklik pili yüzde on. Sessiz mod kapalı.", message());
    assertNotNull(before);
  }

  // ---- the wristband's call and the phone's answer ----------------------------------------------

  /** A packet as Bluetooth delivers it. There is no wristband here: "ready" is set by hand and nothing leaves. */
  private void fromTheWrist(BleLink ble, int event, int number) {
    byte[] p = {1, (byte) event, (byte) number, 0, 0, 0, 0, 0};
    p[7] = Protocol.crc(p, 7);
    in.runOnMainSync(() -> {
      try {
        Method m = BleLink.class.getDeclaredMethod("receive", android.bluetooth.BluetoothGatt.class, byte[].class);
        m.setAccessible(true);
        m.invoke(ble, null, p);
      } catch (ReflectiveOperationException e) {
        throw new AssertionError(e);
      }
    });
  }

  /** The commands that wait to be written; {@code take}: they have gone. */
  private String toWrite(BleLink ble, boolean take) {
    StringBuilder out = new StringBuilder();
    in.runOnMainSync(() -> {
      @SuppressWarnings("unchecked")
      java.util.ArrayDeque<byte[]> queue = (java.util.ArrayDeque<byte[]>) of(ble, "queue");
      for (byte[] command : queue) out.append(out.length() == 0 ? "" : " ").append(command[1]);
      if (take) queue.clear();
    });
    return out.toString();
  }

  private static void until(long time) {
    SystemClock.sleep(Math.max(0, time - SystemClock.elapsedRealtime()));
  }

  /**
   * The wristband says "telefona gönderildi" when the phone writes something at least 300 ms after the call
   * and within 6.5 s (firmware/poc/PocRuntime.h). It gets that without the pulse of the screen.
   */
  private void thePhoneAnswersTheWrist() {
    BleLink ble = (BleLink) of(a, "ble");
    profile(UserProfile.SENIOR); // the longest countdown
    in.runOnMainSync(() -> ((android.os.Handler) of(a, "handler")).removeCallbacks((Runnable) of(a, "pulse")));
    set(ble, "ready", true);
    try {
      for (int event : new int[] {Protocol.EVT_SOS_TRIGGERED, Protocol.EVT_FALL_CONFIRMED}) {
        toWrite(ble, true);
        long t = SystemClock.elapsedRealtime();
        int number = (int) (t / 100); // not one that an earlier test has used within the last seconds
        fromTheWrist(ble, event, number);
        until(t + 200);
        String early = toWrite(ble, false);
        if (SystemClock.elapsedRealtime() - t < 450) assertEquals("too early to count", "", early);
        assertTrue(calling());
        until(t + 900);
        assertEquals("answered", "" + Protocol.HEARTBEAT, toWrite(ble, true));
        int left = EmergencyCenter.get(c).secondsLeft();
        // Its receipt ends nothing; the same call again, and a new one, are answered and begin no second countdown.
        fromTheWrist(ble, Protocol.EVT_ACK, number + 1);
        fromTheWrist(ble, event, number);
        fromTheWrist(ble, event, number + 2);
        until(t + 1_750);
        assertEquals("answered again", "" + Protocol.HEARTBEAT, toWrite(ble, true));
        until(t + 2_400);
        assertEquals("the second answer to the first", "" + Protocol.HEARTBEAT, toWrite(ble, true));
        until(t + 3_400);
        assertEquals("the second answer to the others", "" + Protocol.HEARTBEAT, toWrite(ble, true));
        assertTrue("the answer ended the call", calling());
        assertTrue("a second countdown", EmergencyCenter.get(c).secondsLeft() < left);
        in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
        assertFalse(calling());
      }
    } finally {
      set(ble, "ready", false);
      toWrite(ble, true);
    }
  }

  @Test
  public void theWristIsAnsweredWithTheScreenInFront() {
    thePhoneAnswersTheWrist();
  }

  /** "Arka planda çalış" is off: no pulse, and yet the wristband must not say that nobody has the call. */
  @Test
  public void theWristIsAnsweredBehindAnotherApp() throws Exception {
    shell("input keyevent KEYCODE_HOME");
    SystemClock.sleep(1_500);
    assertFalse(on(() -> (Boolean) get("visible")));
    assertFalse(on(() -> (Boolean) get("background")));
    thePhoneAnswersTheWrist();
  }

  @Test
  public void theWristIsAnsweredInTheDark() throws Exception {
    goDark();
    thePhoneAnswersTheWrist();
  }

  /** The pulse of the screen in front counts as an answer too, so it has to go on. */
  @Test
  public void theScreenInFrontWritesEveryTwoSeconds() {
    BleLink ble = (BleLink) of(a, "ble");
    set(ble, "lastReceive", SystemClock.elapsedRealtime());
    set(ble, "ready", true);
    toWrite(ble, true);
    for (int i = 0; i < 2; i++) {
      SystemClock.sleep(2_300);
      assertEquals("" + Protocol.HEARTBEAT, toWrite(ble, true));
    }
    set(ble, "ready", false);
  }

  // ---- the end of the wristband's call ----------------------------------------------------------

  /** What the link would write as the result of the call now, "" for none; {@code take}: it is written. */
  private String resultToWrite(boolean take) {
    int[] opcode = new int[1];
    in.runOnMainSync(() -> {
      WristCall call = EmergencyCenter.get(c).wrist;
      opcode[0] = call.next(SystemClock.elapsedRealtime());
      if (take) call.written(opcode[0]);
    });
    return opcode[0] == 0 ? "" : "" + opcode[0];
  }

  /** Everything that the link writes now, apart from the heartbeats; the wristband takes it. */
  private String written(BleLink ble) {
    StringBuilder out = new StringBuilder();
    in.runOnMainSync(() -> {
      try {
        Method next = BleLink.class.getDeclaredMethod("nextCommand");
        next.setAccessible(true);
        for (byte[] p = (byte[]) next.invoke(ble); p != null; p = (byte[]) next.invoke(ble)) {
          EmergencyCenter.get(c).wrist.written(p[1]);
          if (p[1] != Protocol.HEARTBEAT) out.append(out.length() == 0 ? "" : " ").append(p[1]);
        }
      } catch (ReflectiveOperationException e) {
        throw new AssertionError(e);
      }
    });
    return out.toString();
  }

  private void press(Window w, String name) {
    SystemClock.sleep(800); // the guard against trembling fingers
    in.runOnMainSync(() -> {
      java.util.ArrayDeque<View> views = new java.util.ArrayDeque<>();
      views.add(w.getDecorView());
      while (!views.isEmpty()) {
        View v = views.poll();
        if (v.isClickable() && name.equals(ScreenStops.name(v))) {
          v.performClick();
          return;
        }
        if (v instanceof ViewGroup)
          for (int i = 0; i < ((ViewGroup) v).getChildCount(); i++) views.add(((ViewGroup) v).getChildAt(i));
      }
      throw new AssertionError(name);
    });
  }

  /** The wristband calls with a link that has no wristband at its end. */
  private BleLink aCallOfTheWrist(int event, int number) {
    BleLink ble = (BleLink) of(a, "ble");
    in.runOnMainSync(() -> ((android.os.Handler) of(a, "handler")).removeCallbacks((Runnable) of(a, "pulse")));
    set(ble, "ready", true);
    toWrite(ble, true);
    fromTheWrist(ble, event, number);
    in.waitForIdleSync();
    return ble;
  }

  private static int newNumber() {
    SystemClock.sleep(200);
    return (int) (SystemClock.elapsedRealtime() / 100);
  }

  /** It waits for the end of its call, so a cancel on the phone reaches it, whichever way it was cancelled. */
  @Test
  public void aCancelOnThePhoneReachesTheWrist() throws Exception {
    profile(UserProfile.SENIOR);
    Runnable[] ways = {
      () -> in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser()), // the notification, the alert screen, "iptal" to the camera
      () -> in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByRefusal("yardım istemiyorum")),
      () -> press(((android.app.Dialog) of(a, "sosDialog")).getWindow(), "İptal"),
      () -> press(a.getWindow(), "Durdur"),
    };
    BleLink ble = null;
    try {
      for (int event : new int[] {Protocol.EVT_SOS_TRIGGERED, Protocol.EVT_FALL_CONFIRMED})
        for (int i = 0; i < ways.length; i++) {
          ble = aCallOfTheWrist(event, newNumber());
          assertTrue(calling());
          ways[i].run();
          assertFalse(calling());
          assertEquals("way " + i, "" + Protocol.STOP_ALL, written(ble)); // once, and no result
        }
      // Its own STOP key too: its last word was that the phone has the call.
      int number = newNumber();
      ble = aCallOfTheWrist(Protocol.EVT_SOS_TRIGGERED, number);
      fromTheWrist(ble, Protocol.EVT_STOPPED, number + 1);
      in.waitForIdleSync();
      assertFalse(calling());
      assertEquals("" + Protocol.STOP_ALL, written(ble));
      // It has not made this call.
      profile(UserProfile.STANDARD); // the others have no countdown after their "yes"
      in.runOnMainSync(() -> EmergencyCenter.get(c).start(EmergencyPlan.Reason.MANUAL_SOS));
      assertTrue(calling());
      in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
      assertEquals("", written(ble));
    } finally {
      if (ble != null) set(ble, "ready", false);
    }
  }

  /**
   * The app is closed without "Arka planda çalış": nobody has decided to cancel, so STOP_ALL must not end the
   * wristband's own ways to call. It hears that this one has failed.
   */
  @Test
  public void aScreenThatGoesAwayIsNotACancel() {
    BleLink ble = aCallOfTheWrist(Protocol.EVT_SOS_TRIGGERED, newNumber());
    try {
      in.runOnMainSync(() -> EmergencyCenter.get(c).detachHost((EmergencyCenter.Host) of(a, "emergencyHost"), false));
      assertFalse(calling());
      assertEquals("" + Protocol.SOS_FAILED, written(ble));
    } finally {
      set(ble, "ready", false);
    }
  }

  /** "Durdur" and the volume key stop what the wristband does, but STOP_ALL would say that its call is cancelled. */
  @Test
  public void aStopThatCancelsNothingDoesNotSayThatItDid() {
    profile(UserProfile.SENIOR);
    BleLink ble = aCallOfTheWrist(Protocol.EVT_SOS_TRIGGERED, newNumber());
    try {
      in.runOnMainSync(() -> a.onKeyDown(android.view.KeyEvent.KEYCODE_VOLUME_DOWN, new android.view.KeyEvent(0, 25)));
      assertTrue(calling());
      assertEquals("" + Protocol.STOP, written(ble));
      in.runOnMainSync(() -> EmergencyCenter.get(c).cancelByUser());
      written(ble);
      in.runOnMainSync(() -> a.onKeyDown(android.view.KeyEvent.KEYCODE_VOLUME_DOWN, new android.view.KeyEvent(0, 25)));
      assertEquals("" + Protocol.STOP_ALL, written(ble));
    } finally {
      set(ble, "ready", false);
    }
  }

  /** Nobody to write to: the wristband must not go on saying that the phone has the call. */
  @Test
  public void theWristHearsThatNobodyGotTheMessage() throws Exception {
    for (int event : new int[] {Protocol.EVT_SOS_TRIGGERED, Protocol.EVT_FALL_CONFIRMED}) {
      int number = newNumber();
      BleLink ble = aCallOfTheWrist(event, number);
      try {
        assertTrue(calling());
        assertEquals("not yet certain", "", resultToWrite(false));
        in.runOnMainSync(() -> EmergencyCenter.get(c).sendNow());
        assertEquals("" + Protocol.SOS_FAILED, resultToWrite(true));
        assertEquals("one result", "", resultToWrite(true));
        fromTheWrist(ble, event, number);
        in.waitForIdleSync();
        assertFalse("a second call", calling());
        assertEquals("the same call again", "" + Protocol.SOS_FAILED, resultToWrite(true));
        assertEquals("", written(ble));
      } finally {
        set(ble, "ready", false);
        forgetTheMessages();
      }
    }
  }

  /** The system's own reports about the messages, one per part and person. */
  @Test
  public void theWristHearsWhenAMessageHasGone() throws Exception {
    EmergencyCenter center = EmergencyCenter.get(c);
    int event = Protocol.EVT_SOS_TRIGGERED;
    int number = newNumber();
    BleLink ble = aCallOfTheWrist(event, number);
    try {
      int batch = messagesUnderWay(center, 2, 2);
      fromTheWrist(ble, Protocol.EVT_FALL_CONFIRMED, number + 1); // a call of its own, with its own end
      in.waitForIdleSync();
      assertTrue(calling());
      in.runOnMainSync(center::cancelByUser);
      assertEquals("" + Protocol.STOP_ALL, written(ble));
      report(center, batch, 0, false);
      report(center, batch, 0, true);
      report(center, batch, 1, true);
      assertEquals("one person without, one with half a message", "", resultToWrite(false));
      fromTheWrist(ble, event, number);
      in.waitForIdleSync();
      assertEquals("under way is not sent", "", resultToWrite(false));
      report(center, batch, 1, true);
      assertEquals("" + Protocol.SOS_SENT, resultToWrite(true));
      assertEquals("", resultToWrite(true));
      fromTheWrist(ble, event, number); // the same packet, and a new press within the minute
      in.waitForIdleSync();
      assertEquals("" + Protocol.SOS_SENT, resultToWrite(true));
      fromTheWrist(ble, event, number + 1);
      in.waitForIdleSync();
      assertFalse("a second message", calling());
      assertEquals("" + Protocol.SOS_SENT, resultToWrite(true));
      fromTheWrist(ble, Protocol.EVT_STOPPED, number + 2);
      in.waitForIdleSync();
      assertEquals("its STOP key does not call back a message that has gone", "", written(ble));

      // No report within the time: nothing is made up. One that comes late is told.
      number = newNumber() + 2;
      aCallOfTheWrist(Protocol.EVT_FALL_CONFIRMED, number);
      batch = messagesUnderWay(center, 1, 1);
      in.runOnMainSync(() -> ((Runnable) of(center, "reportTimeout")).run());
      assertEquals("no report is no result", "", resultToWrite(false));
      report(center, batch, 0, true);
      assertEquals("" + Protocol.SOS_SENT, resultToWrite(true));
    } finally {
      set(ble, "ready", false);
      forgetTheMessages();
    }
  }

  /** The countdown is over and the messages are with the system, as after sendSms; nothing is really sent. */
  private int messagesUnderWay(EmergencyCenter center, int people, int parts) {
    EmergencyFlow flow = (EmergencyFlow) of(center, "flow");
    java.util.List<String> numbers = java.util.Arrays.asList("+905000000001", "+905000000002").subList(0, people);
    int batch = (Integer) of(center, "batch") + 1;
    in.runOnMainSync(() -> {
      long now = SystemClock.elapsedRealtime();
      flow.smsStarted(flow.claimDispatch(), now);
      center.wrist.handedOut(now);
    });
    set(center, "batch", batch);
    set(center, "delivery", new EmergencyPlan.Delivery(numbers, parts));
    return batch;
  }

  private void report(EmergencyCenter center, int batch, int person, boolean ok) {
    in.runOnMainSync(() -> center.partReported(batch, person, ok));
  }

  /** The next test may call within the minute. */
  private void forgetTheMessages() throws Exception {
    in.runOnMainSync(() -> {
      Object gate = ((EmergencyFlow) of(EmergencyCenter.get(c), "flow")).gate();
      ((java.util.ArrayDeque<?>) of(gate, "sends")).clear();
      new EmergencyContactStore(c).saveGate(new EmergencyPlan.Gate(), 0);
    });
    SystemClock.sleep(1_000);
    for (int i = 0; i < 3 && !on(() -> (Boolean) get("visible")); i++) {
      shell("input keyevent KEYCODE_BACK");
      SystemClock.sleep(1_000);
    }
  }
}
