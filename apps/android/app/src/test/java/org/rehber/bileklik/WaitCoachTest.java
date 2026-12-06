package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.ArrayList;
import java.util.List;
import org.junit.Test;

public class WaitCoachTest {
  /** Polls every 100 ms like the UI does and records (time, cue) for every non-NONE cue. */
  private static List<long[]> run(WaitCoach coach, long untilMs) {
    List<long[]> out = new ArrayList<>();
    assertEquals(WaitCoach.Cue.ACK, coach.start(0));
    for (long t = 100; t <= untilMs; t += 100) {
      WaitCoach.Cue cue = coach.poll(t);
      if (cue != WaitCoach.Cue.NONE) out.add(new long[] {t, cue.ordinal()});
      if (cue == WaitCoach.Cue.TIMEOUT) break;
    }
    return out;
  }

  private static long firstAt(List<long[]> log, WaitCoach.Cue cue) {
    for (long[] e : log) if (e[1] == cue.ordinal()) return e[0];
    return -1;
  }

  private static int count(List<long[]> log, WaitCoach.Cue cue) {
    int n = 0;
    for (long[] e : log) if (e[1] == cue.ordinal()) n++;
    return n;
  }

  @Test
  public void fastAnswerStaysSilentAfterTheAcknowledgement() {
    WaitCoach coach = new WaitCoach();
    assertEquals(WaitCoach.Cue.ACK, coach.start(5000));
    for (long t = 5050; t < 5900; t += 50) assertEquals(WaitCoach.Cue.NONE, coach.poll(t));
    assertEquals(900, coach.finish(5900));
    assertFalse(coach.isActive());
    assertEquals(WaitCoach.Cue.NONE, coach.poll(9000));
  }

  @Test
  public void stagesArriveInOrderAndSpokenCuesAreSaidOnce() {
    List<long[]> log = run(new WaitCoach(WaitCoach.Timing.standard()), 30000);
    assertEquals(1000, firstAt(log, WaitCoach.Cue.TICK));
    assertEquals(2500, firstAt(log, WaitCoach.Cue.FILLER));
    assertEquals(6000, firstAt(log, WaitCoach.Cue.STILL_WORKING));
    assertEquals(10000, firstAt(log, WaitCoach.Cue.SLOW_HINT));
    assertEquals(20000, firstAt(log, WaitCoach.Cue.TIMEOUT));
    assertEquals(1, count(log, WaitCoach.Cue.FILLER));
    assertEquals(1, count(log, WaitCoach.Cue.STILL_WORKING));
    assertEquals(1, count(log, WaitCoach.Cue.SLOW_HINT));
    assertEquals(1, count(log, WaitCoach.Cue.TIMEOUT));
    assertTrue(count(log, WaitCoach.Cue.TICK) >= 6);
  }

  @Test
  public void ticksNeverLandOnTopOfSpeech() {
    List<long[]> log = run(new WaitCoach(WaitCoach.Timing.standard()), 19000);
    long lastSpeech = Long.MIN_VALUE / 2;
    for (long[] e : log) {
      WaitCoach.Cue cue = WaitCoach.Cue.values()[(int) e[1]];
      if (WaitCoach.isSpoken(cue)) lastSpeech = e[0];
      else if (cue == WaitCoach.Cue.TICK)
        assertTrue(
            "tick " + e[0] + " too close to speech", e[0] - lastSpeech >= WaitCoach.SPEECH_HOLD_MS);
    }
  }

  @Test
  public void expertProfileHearsOnlyTicksUntilSomethingIsWrong() {
    List<long[]> log = run(new WaitCoach(WaitCoach.Timing.concise()), 6900);
    assertEquals(0, count(log, WaitCoach.Cue.FILLER));
    assertEquals(0, count(log, WaitCoach.Cue.STILL_WORKING));
    assertTrue(count(log, WaitCoach.Cue.TICK) >= 3);
  }

  @Test
  public void guidedProfileSpeaksSoonerAndWaitsLonger() {
    List<long[]> log = run(new WaitCoach(WaitCoach.Timing.guided()), 30000);
    assertEquals(1800, firstAt(log, WaitCoach.Cue.FILLER));
    assertEquals(25000, firstAt(log, WaitCoach.Cue.TIMEOUT));
  }

  @Test
  public void lateCallerGetsOnlyTheCurrentStage() {
    WaitCoach coach = new WaitCoach();
    coach.start(0);
    // UI thread was blocked for 11 s: say the way out, not three stale phrases in a row.
    assertEquals(WaitCoach.Cue.SLOW_HINT, coach.poll(11000));
    for (long t = 11100; t < 14000; t += 100) {
      WaitCoach.Cue cue = coach.poll(t);
      assertTrue(cue == WaitCoach.Cue.NONE || cue == WaitCoach.Cue.TICK);
    }
  }

  @Test
  public void liveCameraSearchNeverTimesOutByItself() {
    List<long[]> log = run(new WaitCoach(WaitCoach.Timing.liveCamera()), 120000);
    assertEquals(-1, firstAt(log, WaitCoach.Cue.TIMEOUT));
    assertEquals(3500, firstAt(log, WaitCoach.Cue.FILLER));
    assertEquals(15000, firstAt(log, WaitCoach.Cue.SLOW_HINT));
  }

  @Test
  public void restartBeginsACleanWait() {
    WaitCoach coach = new WaitCoach();
    coach.start(0);
    assertEquals(WaitCoach.Cue.FILLER, coach.poll(2600));
    coach.finish(2700);
    assertEquals(WaitCoach.Cue.ACK, coach.start(50000));
    assertEquals(WaitCoach.Cue.NONE, coach.poll(50500));
    assertEquals(WaitCoach.Cue.TICK, coach.poll(51000));
    assertEquals(WaitCoach.Cue.FILLER, coach.poll(52500));
  }

  @Test
  public void everySpokenCueHasShortTurkishWordingAndSlowHintOffersAWayOut() {
    for (UserProfile profile : UserProfile.values()) {
      for (WaitCoach.Task task : WaitCoach.Task.values()) {
        for (WaitCoach.Cue cue : WaitCoach.Cue.values()) {
          String phrase = WaitCoach.phrase(cue, task, profile);
          assertEquals(profile + "/" + cue + "/" + task, WaitCoach.isSpoken(cue), !phrase.isEmpty());
          if (cue == WaitCoach.Cue.FILLER && profile == UserProfile.STANDARD) {
            assertTrue(phrase.length() <= 24);
          }
        }
        String slow = WaitCoach.phrase(WaitCoach.Cue.SLOW_HINT, task, profile);
        assertTrue(slow, slow.contains("Durdur") || slow.contains("geri tuşuna"));
      }
    }
  }

  @Test
  public void realStageTransitionsDeduplicateHoldTicksAndMapServerStages() {
    assertEquals(WaitCoach.Stage.CAPTURING, WaitCoach.Stage.fromServerStage("quality_ok"));
    assertEquals(
        WaitCoach.Stage.BOOSTING_LOW_LIGHT, WaitCoach.Stage.fromServerStage("enhancing_low_light"));
    assertEquals(WaitCoach.Stage.HOLDING_STEADY, WaitCoach.Stage.fromServerStage("quality_warn"));
    assertEquals(WaitCoach.Stage.ANALYZING, WaitCoach.Stage.fromServerStage("ocr_started"));
    assertEquals(WaitCoach.Stage.SPEAKING, WaitCoach.Stage.fromServerStage("first_answer"));
    assertEquals(WaitCoach.Stage.SPEAKING, WaitCoach.Stage.fromServerStage("audio_ready"));

    WaitCoach coach = new WaitCoach(WaitCoach.Timing.standard());
    coach.start(1000);
    String boost = coach.onStage(WaitCoach.Stage.BOOSTING_LOW_LIGHT, 1200, UserProfile.SENIOR);
    assertTrue(boost, boost.contains("ışığı açıyorum"));
    assertEquals(WaitCoach.Stage.BOOSTING_LOW_LIGHT, coach.currentStage());
    // Duplicate stage does not spam speech.
    assertEquals("", coach.onStage(WaitCoach.Stage.BOOSTING_LOW_LIGHT, 1300, UserProfile.SENIOR));
    // Ticks must be held back for SPEECH_HOLD_MS after a spoken stage transition.
    assertEquals(WaitCoach.Cue.NONE, coach.poll(2500));
    // SPEAKING finishes the wait immediately.
    assertEquals("", coach.onStage(WaitCoach.Stage.SPEAKING, 2800, UserProfile.SENIOR));
    assertFalse(coach.isActive());

    // Expert stays silent on ANALYZING.
    coach.start(5000);
    assertEquals("", coach.onStage(WaitCoach.Stage.ANALYZING, 5300, UserProfile.EXPERT));
  }

  @Test(expected = IllegalArgumentException.class)
  public void rejectsStagesOutOfOrder() {
    new WaitCoach.Timing(1000, 1500, 5000, 4000, 10000, 20000, true);
  }
}
