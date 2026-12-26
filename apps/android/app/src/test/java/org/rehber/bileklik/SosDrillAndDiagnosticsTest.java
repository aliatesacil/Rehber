package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.junit.Test;

public class SosDrillAndDiagnosticsTest {
  private static SosDrill.Inputs ready() {
    SosDrill.Inputs in = new SosDrill.Inputs();
    in.profile = UserProfile.STANDARD;
    in.reason = EmergencyPlan.Reason.MANUAL_SOS;
    in.contacts = Arrays.asList("+905321234567", "+905441112233");
    in.smsPermission = true;
    in.canSendSms = true;
    in.fix = new EmergencyPlan.Fix(39.92, 32.85, 8f, 20_000L);
    in.batteryPercent = 64;
    in.hour = 14;
    in.minute = 5;
    in.braceletConnected = true;
    in.backgroundMode = true;
    return in;
  }

  @Test
  public void drillTellsWhatWouldBeSentToWhomAndSendsNothing() {
    SosDrill.Inputs in = ready();
    SosDrill.Plan plan = SosDrill.plan(in);
    String speech = plan.speech();
    assertEquals(EmergencyPlan.Channel.SMS, plan.channel);
    assertTrue(speech, speech.startsWith("Acil yardım tatbikatı. Bu bir denemedir: SMS gönderilmez"));
    assertTrue(speech, speech.contains("Mesaj SMS ile şu kişilere giderdi: birinci, "
        + EmergencyPlan.spoken("+905321234567") + "; ikinci, " + EmergencyPlan.spoken("+905441112233")));
    assertTrue(speech, speech.contains("5 saniye geri sayılır"));
    assertTrue(speech, speech.contains("doğruluk yaklaşık 8 metre"));
    // The message is exactly what a real emergency would send now.
    assertEquals(EmergencyPlan.compose(EmergencyPlan.Reason.MANUAL_SOS, in.fix, 64, 14, 5), plan.message);
    assertTrue(speech, speech.contains(plan.message.replace('\n', ' ')));
    assertTrue(plan.problems.isEmpty());
    assertEquals("Tatbikat bitti. Hiçbir mesaj gönderilmedi.", plan.steps.get(plan.steps.size() - 1));
  }

  @Test
  public void drillListsEveryProblemThatWouldBreakARealEmergency() {
    SosDrill.Inputs in = ready();
    in.reason = EmergencyPlan.Reason.FALL_CONFIRMED;
    in.contacts = Collections.emptyList();
    in.fix = null;
    in.braceletConnected = false;
    in.backgroundMode = false;
    in.notificationsAllowed = false;
    SosDrill.Plan plan = SosDrill.plan(in);
    assertEquals(EmergencyPlan.Channel.SHARE_SHEET, plan.channel);
    String all = String.join(" ", plan.problems);
    assertEquals(all, 5, plan.problems.size());
    assertTrue(all, all.contains("Kayıtlı acil kişi yok"));
    assertTrue(all, all.contains("Konum alınamıyor"));
    assertTrue(all, all.contains("Bileklik bağlı değil"));
    assertTrue(all, all.contains("Arka planda çalış kapalı"));
    assertTrue(all, all.contains("Bildirim izni yok"));
    assertTrue(plan.speech(), plan.speech().contains("paylaşım ekranı açılırdı"));
    assertTrue(plan.speech(), plan.speech().contains("düşmeyi algılar"));
    assertTrue(plan.message, plan.message.contains("Konum alınamadı"));
  }

  @Test
  public void drillFollowsTheProfileRules() {
    SosDrill.Inputs in = ready();
    in.profile = UserProfile.SENIOR;
    SosDrill.Plan manual = SosDrill.plan(in);
    assertEquals(EmergencyPlan.requiresConfirmation(UserProfile.SENIOR, EmergencyPlan.Reason.MANUAL_SOS),
        manual.speech().contains("onay sorulur"));
    in.reason = EmergencyPlan.Reason.FALL_CONFIRMED;
    int seconds = EmergencyPlan.countdownSeconds(UserProfile.SENIOR, EmergencyPlan.Reason.FALL_CONFIRMED);
    assertTrue(SosDrill.plan(in).speech().contains(seconds + " saniye geri sayılır"));
    in.smsPermission = false;
    SosDrill.Plan noPerm = SosDrill.plan(in);
    assertEquals(EmergencyPlan.Channel.SHARE_SHEET, noPerm.channel);
    assertTrue(String.join(" ", noPerm.problems).contains("SMS izni yok"));
    in.canSendSms = false;
    assertTrue(String.join(" ", SosDrill.plan(in).problems).contains("SMS gönderemiyor"));
    in.fix = new EmergencyPlan.Fix(39.92, 32.85, 30f, EmergencyPlan.STALE_FIX_MS + 1);
    assertTrue(String.join(" ", SosDrill.plan(in).problems).contains("konum eski"));
  }

  // ---- Diagnostics ----

  @Test
  public void diagnosticsReadoutCoversLinkBatteryFirmwareAndEvents() {
    Diagnostics.EventLog log = new Diagnostics.EventLog(3);
    log.add(0, Protocol.EVT_STATUS, 0); // telemetry is not an event worth listing
    log.add(1_000, Protocol.EVT_ACK, 0);
    log.add(10_000, Protocol.EVT_FALL_SUSPECTED, 25);
    log.add(70_000, Protocol.EVT_FALL_CANCELLED, 0);
    log.add(80_000, Protocol.EVT_LOW_BATTERY, 0);
    log.add(125_000, Protocol.EVT_CAMERA_RESULT, Protocol.CAM_DARK);
    assertEquals(3, log.size());
    List<String> ev = log.describe(130_000);
    assertEquals(Arrays.asList("kamera sonucu, az önce", "düşük pil, 50 saniye önce", "düşme iptali, 1 dakika önce"), ev);

    Diagnostics.Snapshot s = new Diagnostics.Snapshot();
    s.linkReady = true;
    s.rssiDbm = -67;
    s.msSinceLastPacket = 1500;
    s.seenTelemetry = true;
    s.batteryMv = 3820;
    s.armed = true;
    s.supportsSetup = true;
    s.backgroundMode = true;
    s.serviceRunning = true;
    s.lastEvents = ev;
    String speech = Diagnostics.speech(s);
    assertTrue(speech, speech.startsWith("Bileklik bağlı. Sinyal orta, eksi 67 dBm."));
    assertTrue(speech, speech.contains("Son haber az önce."));
    assertTrue(speech, speech.contains("Bileklik pili yüzde "));
    assertTrue(speech, speech.contains("3,82 volt"));
    assertTrue(speech, speech.contains("Mod: titreşim hazır."));
    assertTrue(speech, speech.contains("Yazılım sürümü: bileklik bildirmiyor."));
    assertTrue(speech, speech.contains("Telefonla kurulum: destekleniyor."));
    assertTrue(speech, speech.contains("Arka planda çalış: açık ve çalışıyor."));
    assertTrue(speech, speech.contains("Son olaylar: kamera sonucu, az önce;"));
    s.firmwareVersion = "poc-2026.12";
    assertTrue(Diagnostics.speech(s).contains("Yazılım sürümü: poc-2026.12."));
  }

  @Test
  public void diagnosticsWithoutABand() {
    Diagnostics.Snapshot s = new Diagnostics.Snapshot();
    String speech = Diagnostics.speech(s);
    assertEquals("Bileklik bağlı değil. Arka planda çalış: kapalı. Son olay yok.", speech);
    assertEquals("ölçülemedi", Diagnostics.rssiWords(Diagnostics.UNKNOWN_RSSI));
    assertTrue(Diagnostics.rssiWords(-50).startsWith("güçlü"));
    assertTrue(Diagnostics.rssiWords(-80).startsWith("zayıf"));
    assertTrue(Diagnostics.rssiWords(-95).startsWith("çok zayıf"));
    assertEquals("2 saat önce", Diagnostics.ago(2 * 3_600_000L + 5));
  }
}
