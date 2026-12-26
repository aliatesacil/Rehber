package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.bluetooth.BluetoothDevice;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;
import org.junit.Before;
import org.junit.Test;

/**
 * Fall/SOS handling without the main screen: one owner of the countdown, events handled once,
 * which side keeps the link alive, when presence may start the service. Pure parts only.
 */
public class HeadlessEmergencyTest {
  private static final EmergencyPlan.Reason MANUAL = EmergencyPlan.Reason.MANUAL_SOS;
  private static final EmergencyPlan.Reason BAND = EmergencyPlan.Reason.BRACELET_SOS;
  private static final EmergencyPlan.Reason FALL = EmergencyPlan.Reason.FALL_CONFIRMED;
  private static final String BAND_MAC = "AA:BB:CC:DD:EE:FF";

  @Before
  public void reset() {
    BandPresence.resetForTest();
  }

  // ---- EmergencyFlow: one countdown, sent once ----

  @Test
  public void secondTriggerNeverStartsASecondCountdown() {
    EmergencyFlow f = new EmergencyFlow(new EmergencyPlan.Gate());
    long t = 1_000_000L;
    assertEquals(EmergencyFlow.Start.BEGIN, f.start(BAND, UserProfile.STANDARD, t, true));
    assertTrue(f.begin(BAND, 5, t));
    // The same band SOS seen again (e.g. by the screen and the service): nothing new.
    assertEquals(EmergencyFlow.Start.ALREADY_RUNNING, f.start(BAND, UserProfile.STANDARD, t + 100, true));
    assertEquals(EmergencyFlow.Start.ALREADY_RUNNING, f.start(MANUAL, UserProfile.STANDARD, t + 200, true));
    // A fall is new information: it takes over the running countdown, never later.
    assertEquals(EmergencyFlow.Start.UPGRADED, f.start(FALL, UserProfile.STANDARD, t + 300, true));
    assertEquals(FALL, f.reason());
    assertEquals(5, f.secondsLeft(t + 300)); // 4.7 s left, rounded up; not extended to 8 s
    // A late "Gönder" from a confirmation dialog cannot replace it.
    assertFalse(f.begin(MANUAL, 5, t + 400));
    assertEquals(FALL, f.reason());
  }

  @Test
  public void theMessageIsClaimedForSendingExactlyOnce() {
    EmergencyFlow f = new EmergencyFlow(new EmergencyPlan.Gate());
    long t = 50_000L;
    f.begin(FALL, 8, t);
    assertEquals(EmergencyFlow.Tick.WAIT, f.tick(t + 1_000));
    f.sendNow(t + 2_000); // "Şimdi gönder" on the alert screen …
    assertEquals(EmergencyFlow.Tick.DUE, f.tick(t + 2_000));
    assertEquals(FALL, f.claimDispatch());
    assertNull("… and in the dialog, or the deadline: no second SMS", f.claimDispatch());
    assertEquals(EmergencyFlow.Tick.IDLE, f.tick(t + 9_000));
    assertFalse(f.cancel());
  }

  @Test
  public void cancelFromAnyPathStopsTheOneCountdown() {
    EmergencyFlow f = new EmergencyFlow(new EmergencyPlan.Gate());
    f.begin(BAND, 5, 0);
    assertTrue(f.cancel()); // notification action, alert screen, dialog, band STOP …
    assertFalse(f.cancel()); // … the second path finds nothing to cancel
    assertNull(f.claimDispatch());
    assertEquals(EmergencyFlow.Tick.IDLE, f.tick(10_000));
    assertTrue("after a cancel a new trigger starts again", f.begin(FALL, 8, 20_000));
  }

  @Test
  public void gateMergesRepeatsWhileSmsIsInFlightAndForgetsFailures() {
    EmergencyFlow f = new EmergencyFlow(new EmergencyPlan.Gate());
    long t = 3_600_000L;
    f.begin(BAND, 5, t);
    assertEquals(BAND, f.claimDispatch());
    f.smsStarted(BAND, t + 5_000);
    assertEquals(EmergencyFlow.Start.DUPLICATE, f.start(BAND, UserProfile.STANDARD, t + 6_000, true));
    assertEquals("a fall after an SOS still goes out", EmergencyFlow.Start.BEGIN, f.start(FALL, UserProfile.STANDARD, t + 6_000, true));
    f.smsSettled(false); // nothing went out
    assertEquals(EmergencyFlow.Start.BEGIN, f.start(BAND, UserProfile.STANDARD, t + 7_000, true));
    f.smsSettled(true); // no batch in flight: harmless
    assertEquals(0, f.gate().count(t + 7_000));
    f.shareOpened(BAND, t + 8_000);
    assertEquals(EmergencyFlow.Start.DUPLICATE, f.start(BAND, UserProfile.STANDARD, t + 9_000, true));
  }

  @Test
  public void confirmationOnlyWhereSomeoneCanAnswer() {
    EmergencyFlow f = new EmergencyFlow(new EmergencyPlan.Gate());
    assertEquals(EmergencyFlow.Start.CONFIRM, f.start(MANUAL, UserProfile.SENIOR, 0, true));
    assertEquals(EmergencyFlow.Start.BEGIN, f.start(MANUAL, UserProfile.SENIOR, 0, false));
    assertEquals(EmergencyFlow.Start.BEGIN, f.start(FALL, UserProfile.SENIOR, 0, true));
    assertEquals(EmergencyFlow.Start.BEGIN, f.start(BAND, UserProfile.CHILD, 0, true));
  }

  @Test
  public void rateLimitIsReported() {
    EmergencyPlan.Gate g = new EmergencyPlan.Gate();
    for (int i = 0; i < EmergencyPlan.MAX_SENDS_PER_HOUR; i++) g.recordSent(FALL, i * 120_000L);
    EmergencyFlow f = new EmergencyFlow(g);
    assertEquals(EmergencyFlow.Start.RATE_LIMITED, f.start(FALL, UserProfile.STANDARD, 700_000L, true));
    assertNotNull(new EmergencyFlow(null).gate());
  }

  // ---- Wristband events ----

  @Test
  public void safetyEventsAreTheOnesThatStartOrStopTheFlow() {
    assertTrue(EmergencyFlow.startsEmergency(Protocol.EVT_FALL_CONFIRMED));
    assertTrue(EmergencyFlow.startsEmergency(Protocol.EVT_SOS_TRIGGERED));
    assertFalse(EmergencyFlow.startsEmergency(Protocol.EVT_FALL_SUSPECTED));
    assertTrue(EmergencyFlow.isSafetyEvent(Protocol.EVT_FALL_CANCELLED));
    assertTrue(EmergencyFlow.isSafetyEvent(Protocol.EVT_STOPPED));
    assertFalse(EmergencyFlow.isSafetyEvent(Protocol.EVT_STATUS));
    assertFalse(EmergencyFlow.isSafetyEvent(Protocol.EVT_READ));
    assertEquals(FALL, EmergencyFlow.reasonFor(Protocol.EVT_FALL_CONFIRMED));
    assertEquals(BAND, EmergencyFlow.reasonFor(Protocol.EVT_SOS_TRIGGERED));
    assertNull(EmergencyFlow.reasonFor(Protocol.EVT_STOPPED));
  }

  @Test
  public void aPacketDeliveredTwiceIsHandledOnce() {
    EmergencyFlow.EventFilter f = new EmergencyFlow.EventFilter();
    assertTrue(f.accept(Protocol.EVT_FALL_CONFIRMED, 41, 1_000));
    assertFalse(f.accept(Protocol.EVT_FALL_CONFIRMED, 41, 1_500)); // same packet again
    assertTrue("a new fall has a new number", f.accept(Protocol.EVT_FALL_CONFIRMED, 42, 2_000));
    assertTrue("another event with the same number", f.accept(Protocol.EVT_STOPPED, 42, 2_100));
    assertTrue(
        "long after, the number has wrapped around",
        f.accept(Protocol.EVT_FALL_CONFIRMED, 42, 2_000 + EmergencyFlow.EventFilter.REPEAT_WINDOW_MS));
    assertTrue(f.accept(Protocol.EVT_SOS_TRIGGERED, 255, 0));
    assertFalse(f.accept(Protocol.EVT_SOS_TRIGGERED, -1, 10)); // byte value 255 again
  }

  // ---- "Telefona gönderildi": the wristband concludes it from what the phone writes after the call ----

  private static String read(String file) throws Exception {
    return new String(java.nio.file.Files.readAllBytes(java.nio.file.Paths.get(file)), java.nio.charset.StandardCharsets.UTF_8);
  }

  private static long number(String text, String pattern) {
    java.util.regex.Matcher m = java.util.regex.Pattern.compile(pattern).matcher(text);
    assertTrue(pattern, m.find());
    return Long.parseLong(m.group(1));
  }

  @Test
  public void theAnswersToACallComeWhenTheWristbandCountsThem() throws Exception {
    long gap = 300, wait = 6_500;
    java.io.File wrist = new java.io.File("../../../firmware/poc/PocRuntime.h");
    if (wrist.exists()) { // the app's folder may be built alone
      String s = read(wrist.getPath());
      gap = number(s, "kPhoneSosGapMs = (\\d+)");
      wait = number(s, "kPhoneSosWaitMs = (\\d+)");
      assertTrue("the heartbeat changes nothing there", s.contains("case BleCommand::Heartbeat: break;"));
    }
    assertTrue(BleLink.CALL_ANSWERS_MS.length >= 2);
    for (long ms : BleLink.CALL_ANSWERS_MS) {
      assertTrue(ms + " ms", ms > gap && ms < wait - 1_000);
      assertTrue("awake until then", ms < EmergencyCenter.CALL_ANSWERED_MS);
    }
    String link = read("src/main/java/org/rehber/bileklik/BleLink.java");
    assertTrue(link.contains("h.removeCallbacks(callAnswer);"));
  }

  /** The pulse of the screen (or of the service) is such an answer too: it must not go or become rare. */
  @Test
  public void thePulseIsAProofForTheWristbandToo() throws Exception {
    String main = read("src/main/java/org/rehber/bileklik/MainActivity.java");
    String pulse = main.substring(main.indexOf("private final Runnable pulse ="), main.indexOf("private void onBandPresence("));
    assertTrue(pulse.contains("ble.send(Protocol.HEARTBEAT);"));
    assertEquals(2_000, number(pulse, "handler\\.postDelayed\\(this, (\\d+)\\);"));
    String service = read("src/main/java/org/rehber/bileklik/RehberLinkService.java");
    assertTrue(service.contains("link.send(Protocol.HEARTBEAT);"));
    assertEquals(2_000, number(service, "PULSE_MS = (\\d+)L;"));
    assertEquals(HeadlessPolicy.Beat.HEARTBEAT, HeadlessPolicy.beat(true, 2_000));
  }

  /** Neither the heartbeat nor its receipt is a stop, on the wrist or here. */
  @Test
  public void theAnswerCancelsNothing() {
    byte[] answer = Protocol.command(Protocol.HEARTBEAT, 9);
    assertFalse(Protocol.isUrgentCommand(answer[1]));
    StopEcho echo = new StopEcho();
    echo.written(answer, 1_000);
    assertEquals("a STOP on the wrist after it is still the wearer's", Long.MAX_VALUE, echo.msOpen(1_100));
    assertFalse(EmergencyFlow.isSafetyEvent(Protocol.EVT_ACK));
    assertFalse(EmergencyPlan.braceletEventCancels(Protocol.EVT_ACK, Long.MAX_VALUE));
    EmergencyFlow f = new EmergencyFlow(null);
    assertEquals(EmergencyFlow.Start.BEGIN, f.start(BAND, UserProfile.STANDARD, 0, false));
    assertTrue(f.begin(BAND, 5, 0));
    assertEquals("the call again", EmergencyFlow.Start.ALREADY_RUNNING, f.start(BAND, UserProfile.STANDARD, 1_000, false));
    assertFalse("no second countdown", f.begin(BAND, 5, 1_000));
    assertEquals(4, f.secondsLeft(1_000));
  }

  private static final class Recorder implements BleLink.Listener {
    final List<String> got = new ArrayList<>();

    @Override
    public void status(String s) {}

    @Override
    public void event(byte[] p) {
      got.add("event:" + p[1]);
    }

    @Override
    public void ready(boolean r) {}

    @Override
    public void found(BluetoothDevice d) {}
  }

  @Test
  public void hubHandsEachSafetyPacketOnceToTheSinkWhateverListens() {
    LinkHub hub =
        new LinkHub(
            new LinkHub.Backend() {
              @Override
              public BleLink open(BleLink.Listener events) {
                return null;
              }

              @Override
              public void close(BleLink link) {}
            });
    List<String> sink = new ArrayList<>();
    hub.setSafetySink(
        (p, sinceStop) -> {
          sink.add(p[1] + "@" + (sinceStop == Long.MAX_VALUE ? "never" : sinceStop));
          p[1] = 99; // the sink's copy: listeners must still see the real id
        });
    Recorder screen = new Recorder(), service = new Recorder();
    hub.attach(screen);
    hub.attach(service);
    hub.event(new byte[] {1, (byte) Protocol.EVT_FALL_CONFIRMED, 7, 0, 0, 0, 0, 0});
    hub.event(new byte[] {1, (byte) Protocol.EVT_STATUS, 8, 0, 0, 0, 0, 0});
    hub.event(new byte[] {1, (byte) Protocol.EVT_STOPPED, 9, 0, 0, 0, 0, 0});
    assertEquals(java.util.Arrays.asList("10@never", "4@never"), sink);
    assertEquals(java.util.Arrays.asList("event:10", "event:0", "event:4"), screen.got);
    assertEquals(screen.got, service.got);
    hub.setSafetySink(null);
    hub.event(new byte[] {1, (byte) Protocol.EVT_SOS_TRIGGERED, 10, 0, 0, 0, 0, 0});
    assertEquals(2, sink.size());
  }

  // ---- HeadlessPolicy: who keeps the link, what survives the screen ----

  @Test
  public void exactlyOneSideKeepsTheLinkAlive() {
    assertEquals(HeadlessPolicy.Driver.SCREEN, HeadlessPolicy.linkDriver(true, true));
    assertEquals(HeadlessPolicy.Driver.SCREEN, HeadlessPolicy.linkDriver(true, false));
    assertEquals(HeadlessPolicy.Driver.SERVICE, HeadlessPolicy.linkDriver(false, true));
    assertEquals(HeadlessPolicy.Driver.NONE, HeadlessPolicy.linkDriver(false, false));
  }

  @Test
  public void onlyBackgroundModeOutlivesTheScreen() {
    assertTrue(HeadlessPolicy.keepServiceWithoutScreen(true));
    assertFalse(HeadlessPolicy.keepServiceWithoutScreen(false));
    assertTrue("rotation/theme change", HeadlessPolicy.keepCountdownWithoutScreen(true, false));
    assertTrue("the service carries the countdown", HeadlessPolicy.keepCountdownWithoutScreen(false, true));
    assertFalse("no service: cancelled as before", HeadlessPolicy.keepCountdownWithoutScreen(false, false));
    assertTrue(HeadlessPolicy.countdownNotification(false));
    assertFalse(HeadlessPolicy.countdownNotification(true));
  }

  @Test
  public void emergencyKeepsTheProcessAwakeAndOutlivesDurdur() {
    // Countdown + SMS result window + margin; never negative.
    assertEquals(8_000L + 30_000L + 30_000L, HeadlessPolicy.alertWakeMs(8, 30_000L));
    assertEquals(30_000L, HeadlessPolicy.alertWakeMs(-3, -1L));
    assertTrue(HeadlessPolicy.stopServiceNow(false));
    assertFalse("the countdown must not die with the service", HeadlessPolicy.stopServiceNow(true));
  }

  @Test
  public void presenceStartsTheServiceOnlyWhenItCanReallyReconnect() {
    String other = "11:22:33:44:55:66";
    assertTrue(HeadlessPolicy.startOnPresence(31, true, true, true, BAND_MAC, BAND_MAC, "aa:bb:cc:dd:ee:ff", false));
    assertTrue(HeadlessPolicy.startOnPresence(35, true, true, true, BAND_MAC, "aa:bb:cc:dd:ee:ff", BAND_MAC, false));
    assertFalse("already running", HeadlessPolicy.startOnPresence(34, true, true, true, BAND_MAC, BAND_MAC, BAND_MAC, true));
    assertFalse("went away", HeadlessPolicy.startOnPresence(34, true, true, false, BAND_MAC, BAND_MAC, BAND_MAC, false));
    assertFalse("background mode off", HeadlessPolicy.startOnPresence(34, false, true, true, BAND_MAC, BAND_MAC, BAND_MAC, false));
    assertFalse("no Bluetooth permission", HeadlessPolicy.startOnPresence(34, true, false, true, BAND_MAC, BAND_MAC, BAND_MAC, false));
    assertFalse("no presence before 12", HeadlessPolicy.startOnPresence(30, true, true, true, BAND_MAC, BAND_MAC, BAND_MAC, false));
    assertFalse("not associated", HeadlessPolicy.startOnPresence(34, true, true, true, null, BAND_MAC, BAND_MAC, false));
    assertFalse("the link uses another band", HeadlessPolicy.startOnPresence(34, true, true, true, BAND_MAC, other, BAND_MAC, false));
    assertFalse("report for another band", HeadlessPolicy.startOnPresence(34, true, true, true, BAND_MAC, BAND_MAC, other, false));
    assertFalse("no band yet", HeadlessPolicy.startOnPresence(34, true, true, true, BAND_MAC, "", BAND_MAC, false));
  }

  @Test
  public void theRunningServiceConnectsOnAppearOnlyWhenItDrivesTheLink() {
    HeadlessPolicy.Driver svc = HeadlessPolicy.Driver.SERVICE;
    assertTrue(HeadlessPolicy.serviceConnectOnAppear(svc, true, true, BAND_MAC, BAND_MAC, BAND_MAC, 34, false, false));
    assertFalse("the screen connects itself", HeadlessPolicy.serviceConnectOnAppear(HeadlessPolicy.Driver.SCREEN, true, true, BAND_MAC, BAND_MAC, BAND_MAC, 34, false, false));
    assertFalse(HeadlessPolicy.serviceConnectOnAppear(svc, false, true, BAND_MAC, BAND_MAC, BAND_MAC, 34, false, false));
    assertFalse(HeadlessPolicy.serviceConnectOnAppear(svc, true, false, BAND_MAC, BAND_MAC, BAND_MAC, 34, false, false));
    assertFalse("linked", HeadlessPolicy.serviceConnectOnAppear(svc, true, true, BAND_MAC, BAND_MAC, BAND_MAC, 34, true, false));
    assertFalse("connecting", HeadlessPolicy.serviceConnectOnAppear(svc, true, true, BAND_MAC, BAND_MAC, BAND_MAC, 34, false, true));
    assertFalse(HeadlessPolicy.serviceConnectOnAppear(svc, true, true, BAND_MAC, BAND_MAC, "11:22:33:44:55:66", 34, false, false));
  }

  @Test
  public void servicePulseReconnectsLikeTheBackgroundScreen() {
    BandPresence.State near = BandPresence.State.NEAR, away = BandPresence.State.AWAY, u = BandPresence.State.UNKNOWN;
    assertFalse("no permission: no headless attempts", HeadlessPolicy.serviceReconnect(false, false, false, BAND_MAC, true, near, 600_000));
    assertTrue(HeadlessPolicy.serviceReconnect(true, false, false, BAND_MAC, true, near, BandPresence.NEAR_RETRY_MS));
    assertFalse(HeadlessPolicy.serviceReconnect(true, false, false, BAND_MAC, true, away, BandPresence.AWAY_RETRY_MS - 1));
    assertTrue(HeadlessPolicy.serviceReconnect(true, false, false, BAND_MAC, true, away, BandPresence.AWAY_RETRY_MS));
    assertFalse(HeadlessPolicy.serviceReconnect(true, false, false, BAND_MAC, false, u, BackgroundPolicy.RECONNECT_EVERY_MS - 1));
    assertTrue("no association: the 30 s rule", HeadlessPolicy.serviceReconnect(true, false, false, BAND_MAC, false, u, BackgroundPolicy.RECONNECT_EVERY_MS));
    assertFalse(HeadlessPolicy.serviceReconnect(true, true, false, BAND_MAC, true, near, 600_000));
    assertFalse(HeadlessPolicy.serviceReconnect(true, false, true, BAND_MAC, true, near, 600_000));
    assertFalse("no known band", HeadlessPolicy.serviceReconnect(true, false, false, "", true, near, 600_000));
    assertFalse(HeadlessPolicy.serviceReconnect(true, false, false, null, true, near, 600_000));
  }

  @Test
  public void heartbeatAndSilenceFollowTheScreenRule() {
    assertEquals(HeadlessPolicy.Beat.NONE, HeadlessPolicy.beat(false, 60_000));
    assertEquals(HeadlessPolicy.Beat.HEARTBEAT, HeadlessPolicy.beat(true, 2_000));
    assertEquals(HeadlessPolicy.Beat.HEARTBEAT, HeadlessPolicy.beat(true, HeadlessPolicy.SILENCE_MS));
    assertEquals(HeadlessPolicy.Beat.DROP, HeadlessPolicy.beat(true, HeadlessPolicy.SILENCE_MS + 1));
    HeadlessPolicy.Driver svc = HeadlessPolicy.Driver.SERVICE;
    String lost = "Bileklik bağlantısı kesildi. Yönlendirme durdu.";
    assertEquals(HeadlessPolicy.LINK_LOST_SPEECH, HeadlessPolicy.linkLostSpeech(svc, lost, true));
    assertFalse("no navigation talk off screen", HeadlessPolicy.LINK_LOST_SPEECH.contains("Yönlendirme"));
    assertNull("a failed reconnect attempt is not spoken", HeadlessPolicy.linkLostSpeech(svc, lost, false));
    assertNull("the screen speaks its own", HeadlessPolicy.linkLostSpeech(HeadlessPolicy.Driver.SCREEN, lost, true));
    assertNull(HeadlessPolicy.linkLostSpeech(svc, "Bağlanıyor.", true));
    assertNull(HeadlessPolicy.linkLostSpeech(svc, null, true));
    assertTrue(HeadlessPolicy.SILENT_BAND_SPEECH.contains("düşme"));
  }

  // ---- What the person hears and sees ----

  @Test
  public void backNeverCancelsAndClosesTheAlertOnlyOnPurpose() {
    // No countdown: back closes the alert screen as usual.
    assertTrue(HeadlessPolicy.backClosesAlert(false, -1L));
    assertTrue(HeadlessPolicy.backClosesAlert(false, 100L));
    // Countdown: the first press (or one long after) stays and says how to stop it.
    assertFalse(HeadlessPolicy.backClosesAlert(true, -1L));
    assertFalse(HeadlessPolicy.backClosesAlert(true, HeadlessPolicy.BACK_AGAIN_MS));
    assertFalse(HeadlessPolicy.backClosesAlert(true, 60_000L));
    // A second press soon after closes the screen (the countdown goes on in the notification).
    assertTrue(HeadlessPolicy.backClosesAlert(true, 0L));
    assertTrue(HeadlessPolicy.backClosesAlert(true, HeadlessPolicy.BACK_AGAIN_MS - 1));
    assertTrue(HeadlessPolicy.ALERT_BACK_HINT.contains("İptal'e dokun"));
    assertTrue(HeadlessPolicy.ALERT_BACK_HINT.contains("bildirimde sürer"));
    assertTrue(HeadlessPolicy.SCREEN_BACK_HINT.startsWith("Geri sayım sürüyor; geri tuşu durdurmaz."));
    assertTrue(HeadlessPolicy.SCREEN_BACK_HINT.endsWith(EmergencyPlan.ON_SCREEN_CANCEL_HINT));
  }

  @Test
  public void countdownSpeechNamesWhereToCancel() {
    EmergencyPlan.Channel sms = EmergencyPlan.Channel.SMS;
    String screen = HeadlessPolicy.countdownSpeech(8, sms, 2, FALL, HeadlessPolicy.CancelHint.SCREEN_AND_VOICE);
    assertEquals(EmergencyPlan.countdownSpeech(8, sms, 2, FALL), screen);
    assertTrue(screen.endsWith("ya da iptal de."));
    String off = HeadlessPolicy.countdownSpeech(8, sms, 2, FALL, HeadlessPolicy.CancelHint.NOTIFICATION);
    assertTrue(off.startsWith("Düşme algılandı. 8 saniye içinde 2 acil kişiye SMS gönderilecek."));
    assertTrue(off.contains("bildirimdeki İptal"));
    assertTrue(off.contains("durdurma düğmesine"));
    assertFalse("no voice command off screen", off.contains("iptal de"));
    String alert = HeadlessPolicy.countdownSpeech(5, sms, 1, BAND, HeadlessPolicy.CancelHint.ALERT_SCREEN);
    assertTrue(alert.endsWith(HeadlessPolicy.ALERT_SCREEN_CANCEL_HINT));
    assertFalse(alert.contains("bildirim"));
    // No countdown left: nothing to cancel, the text is unchanged.
    assertEquals(
        EmergencyPlan.countdownSpeech(0, sms, 1, FALL),
        HeadlessPolicy.countdownSpeech(0, sms, 1, FALL, HeadlessPolicy.CancelHint.NOTIFICATION));
    assertEquals("Düşme algılandı", HeadlessPolicy.alertTitle(FALL));
    assertEquals("Acil yardım", HeadlessPolicy.alertTitle(MANUAL));
    assertNotEquals(HeadlessPolicy.alertTitle(BAND), HeadlessPolicy.alertTitle(MANUAL));
  }

  @Test
  public void serviceNotificationClaimsAlertsOnlyWhileLinked() {
    BackgroundPolicy.State linked = new BackgroundPolicy.State(true, false, false, false, true);
    BackgroundPolicy.State down = new BackgroundPolicy.State(false, false, false, false, true);
    assertEquals("Bileklik bağlı • düşme ve acil uyarısı açık", HeadlessPolicy.serviceText(linked, false));
    assertEquals("Bileklik bağlı", HeadlessPolicy.serviceText(linked, true));
    assertEquals("Bileklik bağlı değil", HeadlessPolicy.serviceText(down, false));
  }

  @Test
  public void companionSpeechSaysWhatNowHappensWhenTheAppIsClosed() {
    String s = CompanionPairing.associatedSpeech("aa:bb:cc:dd:ee:ff", 34);
    assertFalse(s.contains("Uygulama kapatılınca bu yapılmaz"));
    assertTrue(s.contains("Arka planda çalış açıksa"));
    assertTrue(s.contains("uygulama kapatılsa da"));
    assertTrue(s.contains("Durdur"));
  }

  // ---- Wiring the tests can see ----

  private static String manifest() throws Exception {
    File f = new File("src/main/AndroidManifest.xml");
    if (!f.exists()) f = new File("app/src/main/AndroidManifest.xml");
    return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8).replaceAll("(?s)<!--.*?-->", "");
  }

  @Test
  public void manifestLetsTheServiceOutliveTheScreenAndKeepsTheAlertInternal() throws Exception {
    String m = manifest();
    assertTrue(m.matches("(?s).*<service android:name=\"\\.RehberLinkService\"[^>]*android:stopWithTask=\"false\".*"));
    assertTrue(m.matches("(?s).*<activity android:name=\"\\.EmergencyAlertActivity\" android:exported=\"false\"[^>]*android:showWhenLocked=\"true\"[^>]*android:turnScreenOn=\"true\".*"));
    assertTrue(m.matches("(?s).*<receiver android:name=\"\\.EmergencyActionReceiver\" android:exported=\"false\".*"));
    assertTrue(m.contains("<uses-permission android:name=\"android.permission.USE_FULL_SCREEN_INTENT\"/>"));
    assertTrue(m.contains("android.permission.REQUEST_COMPANION_START_FOREGROUND_SERVICES_FROM_BACKGROUND"));
    assertFalse("never places a call itself", m.contains("android.permission.CALL_PHONE"));
  }

  /** Asked for twice, for example by voice and with the wristband's keys: the sentence takes only itself back. */
  @Test
  public void aSecondRequestIsNotTakenBackWithTheFirst() {
    for (EmergencyPlan.Reason second : EmergencyPlan.Reason.values()) {
      EmergencyFlow f = new EmergencyFlow(null);
      assertEquals(0, f.request());
      assertFalse(f.askedOnce());
      f.begin(EmergencyPlan.Reason.MANUAL_SOS, 5, 0);
      assertTrue(f.askedOnce());
      int before = f.request();
      f.start(second, UserProfile.STANDARD, 100, true);
      assertFalse(second.name(), f.askedOnce());
      assertNotEquals("an iptal from before it", before, f.request());
      f.cancel();
      assertEquals(0, f.request());
    }
    EmergencyFlow wrist = new EmergencyFlow(null);
    wrist.begin(EmergencyPlan.Reason.BRACELET_SOS, 5, 0);
    assertFalse(wrist.askedOnce());
  }
}
