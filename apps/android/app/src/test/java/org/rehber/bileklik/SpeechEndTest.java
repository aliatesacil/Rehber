package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Random;
import org.junit.Test;

/** When a spoken question is over: "Konuş" is tapped once, the end is heard. */
public class SpeechEndTest {
  private static final int CHUNK = 1024; // 64 ms at 16 kHz, what VoiceRecorder reads at a time
  private final Random random = new Random(7);
  private final SpeechEnd end = new SpeechEnd();
  private int ms;

  /** Feeds noise of this loudness; returns the state it ended in and stops there. */
  private SpeechEnd.State feed(int lengthMs, double rms) {
    short[] s = new short[CHUNK];
    for (int t = 0; t < lengthMs; t += 64) {
      for (int i = 0; i < CHUNK; i++) s[i] = (short) Math.max(-32000, Math.min(32000, random.nextGaussian() * rms));
      ms += 64;
      SpeechEnd.State now = end.add(s, CHUNK);
      if (now != SpeechEnd.State.LISTENING) return now;
    }
    return SpeechEnd.State.LISTENING;
  }

  @Test
  public void aQuestionEndsAfterAPauseNotInsideOne() {
    assertEquals(SpeechEnd.State.LISTENING, feed(500, 40));
    assertEquals(SpeechEnd.State.LISTENING, feed(900, 2500));
    assertEquals("looking for the next word", SpeechEnd.State.LISTENING, feed(1300, 40));
    assertEquals(SpeechEnd.State.LISTENING, feed(1200, 2500));
    int spoke = ms;
    assertEquals(SpeechEnd.State.DONE, feed(4000, 40));
    assertTrue("ended " + (ms - spoke) + " ms after the last word", ms - spoke >= 1500 && ms - spoke <= 2100);
  }

  @Test
  public void aNoisyRoomIsNotSpeechAndDoesNotHideTheEnd() {
    assertEquals(SpeechEnd.State.LISTENING, feed(700, 600));
    assertEquals(SpeechEnd.State.LISTENING, feed(1500, 4000));
    assertEquals(SpeechEnd.State.DONE, feed(4000, 600));
  }

  @Test
  public void speakingAtOnceIsHeardToo() {
    assertEquals(SpeechEnd.State.LISTENING, feed(1500, 2500));
    assertEquals(SpeechEnd.State.DONE, feed(4000, 40));
  }

  @Test
  public void aClickIsNoQuestion() {
    feed(500, 40);
    feed(64, 6000);
    int from = ms;
    assertEquals(SpeechEnd.State.NOTHING, feed(12_000, 40));
    assertTrue("a slow start gets its time", ms >= 7000 && ms - from <= 8000);
  }

  @Test
  public void oneLongSpeechIsNeverCut() {
    for (int i = 0; i < 20; i++) assertEquals(SpeechEnd.State.LISTENING, feed(640, i % 3 == 2 ? 900 : 3000));
  }
}
