package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.ArrayList;
import java.util.List;
import org.junit.Test;

/** No wristband action in an assistant answer is ignored silently on the phone (§5). */
public class AgentReplyPlanTest {
  private static AgentApi.Answer answer(String intent, String... actions) {
    List<AgentApi.Action> list = new ArrayList<>();
    for (String a : actions) {
      String[] p = a.split("=", 2);
      list.add(new AgentApi.Action(p[0], p.length > 1 ? p[1] : ""));
    }
    return new AgentApi.Answer("", "", list, "", "fast", intent);
  }

  private static List<AgentReplyPlan.Step> plan(String intent, String... actions) {
    return AgentReplyPlan.plan(answer(intent, actions));
  }

  @Test
  public void readAndLookOfferThePhoneCamera() {
    List<AgentReplyPlan.Step> p = plan("read", "read");
    assertEquals(1, p.size());
    assertEquals(AgentReplyPlan.Kind.CAMERA, p.get(0).kind);
    assertEquals(InstantReadActivity.MODE_TEXT, p.get(0).cameraMode);
    assertEquals("full", p.get(0).question);
    assertEquals("Telefonun kamerasıyla oku", p.get(0).button);
    assertTrue(p.get(0).say.contains("görüntü telefondan çıkmaz"));

    assertEquals(InstantReadActivity.MODE_COLOR, plan("color", "look").get(0).cameraMode);
    assertEquals(InstantReadActivity.MODE_MONEY, plan("money", "look").get(0).cameraMode);
    assertEquals(InstantReadActivity.MODE_QR, plan("qr", "look").get(0).cameraMode);
    assertEquals(InstantReadActivity.MODE_LIGHT, plan("", "light").get(0).cameraMode);
    assertEquals(InstantReadActivity.MODE_LIGHT_SEEK, plan("", "seek").get(0).cameraMode);
    AgentReplyPlan.Step expiry = plan("ask_expiry", "look").get(0);
    assertEquals(InstantReadActivity.MODE_TEXT, expiry.cameraMode);
    assertEquals("expiry", expiry.question);
    assertEquals("dosage", plan("ask_dosage", "look").get(0).question);
    assertEquals("full", plan("ask_nonsense", "look").get(0).question);
    assertEquals(AgentReplyPlan.DESCRIBE_NOTE, plan("describe", "look").get(0).say);
    // One camera offer even when an answer chains two camera steps.
    assertEquals(1, plan("ask_expiry", "look", "read").size());
  }

  @Test
  public void wristbandOnlyStepsAreSaid() {
    for (String name : new String[] {"live", "glass", "clock", "status", "dir"}) {
      List<AgentReplyPlan.Step> p = plan("", name + (name.equals("live") ? "=look" : ""));
      assertEquals(name, 1, p.size());
      assertEquals(AgentReplyPlan.Kind.NOTE, p.get(0).kind);
      assertTrue(name, p.get(0).say.contains("bileklik"));
      assertNull(p.get(0).button);
    }
  }

  @Test
  public void settingsAreOneSentence() {
    List<AgentReplyPlan.Step> p = plan("quiet", "quiet=1", "volume=up", "speed=fast", "sounds=3f");
    assertEquals(1, p.size());
    assertEquals(AgentReplyPlan.WRISTBAND_SETTING, p.get(0).say);
    for (String s : AgentReplyPlan.SETTINGS) assertEquals(s, 1, plan("", s + "=1").size());
  }

  @Test
  public void phoneSideActions() {
    assertEquals(AgentReplyPlan.Kind.STOP, plan("", "stop").get(0).kind);
    assertEquals("", plan("", "stop").get(0).say);
    assertEquals(AgentReplyPlan.Kind.REPEAT, plan("", "volume=up", "repeat").get(1).kind);
    AgentReplyPlan.Step f = plan("forget", "forget").get(0);
    assertEquals(AgentReplyPlan.Kind.FORGET, f.kind);
    assertFalse(f.say.isEmpty());
  }

  @Test
  public void sosAndSetupAreOffered() {
    AgentReplyPlan.Step sos = plan("", "sos").get(0);
    assertEquals(AgentReplyPlan.Kind.SOS, sos.kind);
    assertNotNull(sos.button);
    assertTrue(sos.say.contains("112"));
    AgentReplyPlan.Step setup = plan("", "setup").get(0);
    assertEquals(AgentReplyPlan.Kind.SETUP, setup.kind);
    assertNotNull(setup.button);
  }

  @Test
  public void remindersSayThePhoneWillNotRing() {
    AgentReplyPlan.Step t = plan("remind_set", "remind=90").get(0);
    assertEquals(AgentReplyPlan.Kind.TIMER, t.kind);
    assertEquals(90, t.minutes);
    assertTrue(t.say.contains("bu telefon çalmaz"));
    assertEquals("Telefonda 1 saat 30 dakikalık zamanlayıcı kur", t.button);
    assertEquals("Telefonda 2 saatlik zamanlayıcı kur", plan("", "remind=120").get(0).button);
    assertEquals("Telefonda 45 dakikalık zamanlayıcı kur", plan("", "remind=45").get(0).button);
    AgentReplyPlan.Step cancel = plan("remind_cancel", "remind=0").get(0);
    assertEquals(AgentReplyPlan.Kind.NOTE, cancel.kind);
    assertTrue(cancel.say.contains("bileklikten"));
    assertEquals(AgentReplyPlan.Kind.NOTE, plan("", "remind=9999").get(0).kind);
    assertEquals(AgentReplyPlan.Kind.NOTE, plan("", "remind=abc").get(0).kind);
  }

  @Test
  public void unknownActionsAreSkippedAsOnTheWristband() {
    assertTrue(plan("", "teleport", "future=1").isEmpty());
    assertTrue(plan("tool").isEmpty());
  }

  @Test
  public void everyContractActionIsHandled() {
    // §5's table: each name yields a step (stop/repeat silently, the rest with words or an offer).
    String[] all = {
      "stop", "quiet=1", "volume=up", "profile=senior", "rate=150", "obstacle=0", "fall=auto",
      "cloud=0", "alerts=1", "sounds=3f", "read", "look", "light", "seek", "repeat", "clock",
      "status", "sos", "setup", "glass", "dir=3", "remind=10", "live=panel", "speed=fast", "forget"
    };
    for (String a : all) assertEquals(a, 1, plan("", a).size());
  }
}
