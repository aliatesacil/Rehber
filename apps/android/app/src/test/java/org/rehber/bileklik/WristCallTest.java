package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

/** The end of the wristband's own call for help: one true result, or none. */
public class WristCallTest {
  private static final int SENT = Protocol.SOS_SENT, FAILED = Protocol.SOS_FAILED, CANCEL = Protocol.STOP_ALL;
  private final WristCall w = new WristCall();

  /** What the link writes and the wristband takes. */
  private int written(long now) {
    int opcode = w.next(now);
    w.written(opcode);
    return opcode;
  }

  @Test
  public void oneResultPerCallAndTheSameAgainForTheSamePacket() {
    w.repeated(0);
    assertEquals("no call, no result", 0, written(0));
    for (boolean sent : new boolean[] {true, false}) {
      w.called(0);
      w.called(0); // a fall joins its SOS
      w.repeated(1);
      assertEquals("the countdown runs", 0, written(1));
      w.handedOut(5_000);
      w.repeated(5_001);
      assertEquals("with the system is not sent", 0, written(5_001));
      w.settled(sent, 6_000);
      w.settled(sent, 6_100); // the next person's message
      assertEquals(sent ? SENT : FAILED, written(6_200));
      assertEquals(0, written(6_300));
      w.repeated(7_000);
      assertEquals(sent ? SENT : FAILED, written(7_000));
      assertEquals(0, written(7_001));
    }
  }

  @Test
  public void aCancelledCallEndsWithOneStopAndNoResult() {
    w.called(0);
    w.handedOut(0);
    w.settled(true, 0);
    assertEquals(SENT, written(0));
    w.called(10);
    w.cancelled();
    w.cancelled(); // "İptal" and "Durdur" together
    assertEquals(CANCEL, written(22));
    w.cancelled();
    w.repeated(24);
    assertEquals("not again, and not the result of the call before", 0, written(25));
    w.handedOut(30); // the next call is made on the phone
    w.settled(true, 40);
    w.cancelled();
    assertEquals(0, written(42));
  }

  /** A fall may have begun on the wristband while the link was gone: a STOP_ALL from before would end it. */
  @Test
  public void aLinkThatComesBackBringsNoStop() {
    w.called(1_000);
    w.cancelled();
    assertEquals("being written when the link breaks", CANCEL, w.next(6_000));
    w.linkBack(1_000 + WristCall.NEWS_MS);
    assertEquals("true as well, and it ends nothing", FAILED, written(1_000 + WristCall.NEWS_MS));
    w.linkBack(1_000 + WristCall.NEWS_MS);
    assertEquals("once", 0, written(1_000 + WristCall.NEWS_MS));
    long t = 1_000_000;
    w.called(t);
    w.cancelled();
    w.linkBack(t + WristCall.NEWS_MS + 1);
    assertEquals("5 minutes after the call, not after the cancel", 0, written(t + WristCall.NEWS_MS + 1));
    t = 2_000_000;
    w.called(t);
    w.cancelled();
    assertEquals("the link never broke", 0, written(t + WristCall.CANCEL_MS + 1));
    w.linkBack(t + 60_000);
    assertEquals(0, written(t + 60_000));
    t = 3_000_000;
    w.called(t);
    w.handedOut(t);
    w.settled(true, t);
    w.linkBack(t + 200_000);
    assertEquals("a result stays what it is", SENT, written(t + 200_000));
  }

  /** The SOS has a message under way or gone, and the fall after it is cancelled while the link is gone. */
  @Test
  public void nobodyHasItIsNotSaidWhileSomebodyMayHaveIt() {
    w.called(0);
    w.handedOut(0);
    w.called(1_000);
    w.cancelled();
    w.linkBack(3_000);
    assertEquals("the message of the SOS is under way", 0, written(3_000));
    w.settled(true, 4_000);
    assertEquals(SENT, written(4_000));
    w.called(10_000);
    w.handedOut(10_000);
    w.settled(true, 11_000);
    w.called(12_000);
    w.cancelled();
    w.linkBack(14_000);
    assertEquals("it went before the link broke", SENT, written(14_000));
    assertEquals(0, written(14_000));
  }

  @Test
  public void theEndOfACancelledCallIsNotThatOfTheNext() {
    for (boolean broken : new boolean[] {false, true}) {
      w.called(0);
      w.cancelled();
      if (broken) w.linkBack(2);
      w.newAlarm();
      assertEquals("it counts down again", 0, written(2));
      w.called(3);
      w.cancelled();
      if (broken) w.linkBack(2);
      w.called(5);
      assertEquals("it calls again", 0, written(6));
      w.cancelled();
      assertEquals(CANCEL, written(8));
    }
    w.called(10);
    w.handedOut(11);
    w.settled(false, 12);
    w.newAlarm();
    assertEquals("nobody got the message: still to be said", FAILED, written(13));
  }

  /** "Durdur" writes its own STOP_ALL while the one for the call waits behind another command. */
  @Test
  public void anotherStopIsTheSameStop() {
    w.called(0);
    w.cancelled();
    w.written(Protocol.LEFT);
    w.written(CANCEL);
    assertEquals(0, written(2));
  }

  @Test
  public void aMessageThatHasGoneIsNotCalledOff() {
    w.called(0);
    w.handedOut(0);
    w.cancelled(); // its STOP key after the message: there is no countdown
    assertEquals(0, written(1));
    w.called(2); // a fall while the message of the SOS is under way: each has its own end
    w.cancelled();
    assertEquals(CANCEL, written(3));
    assertEquals(0, written(3));
    w.settled(true, 4);
    assertEquals(SENT, written(4));
    w.called(5);
    w.handedOut(5);
    w.settled(true, 6);
    w.called(7);
    w.cancelled();
    assertEquals("known before the cancel", SENT, written(9));
    assertEquals(CANCEL, written(9));
    assertEquals(0, written(9));
  }

  @Test
  public void theWristbandHearsNothingAboutACallOfThePhoneUnlessItAsksToo() {
    w.cancelled();
    assertEquals(0, written(0));
    w.handedOut(0);
    assertFalse(w.waits(1));
    w.merged(true, 1); // its SOS comes while the message of the phone is under way
    assertTrue(w.waits(2));
    assertEquals(0, written(2));
    w.settled(true, 3);
    assertEquals(SENT, written(3));
    w.merged(false, 40_000); // and once more within the minute
    assertEquals(SENT, written(40_000));
    w.handedOut(100_000);
    w.settled(false, 100_000);
    assertEquals(0, written(100_000));
    w.merged(false, 100_001);
    assertEquals(FAILED, written(100_001));
  }

  /** After a restart of the app the minute is known, but not what became of the message. */
  @Test
  public void nothingIsMadeUp() {
    w.merged(false, 0);
    assertEquals(0, written(0));
    assertFalse(w.waits(0));
    w.called(0);
    w.handedOut(0);
    assertEquals("no report", 0, written(WristCall.WAIT_MS));
    assertFalse("STOP_ALL may be used again", w.waits(WristCall.WAIT_MS));
    w.settled(true, WristCall.NEWS_MS);
    assertEquals("a late report is a report", SENT, written(WristCall.NEWS_MS));
    w.called(0);
    w.handedOut(0);
    w.settled(true, WristCall.NEWS_MS + 1);
    assertEquals("too old to be news", 0, written(WristCall.NEWS_MS + 1));
  }

  @Test
  public void itWaitsFiveMinutesForTheLink() {
    w.called(0);
    w.handedOut(0);
    w.settled(true, 0);
    assertEquals("written, but the link broke", SENT, w.next(10));
    assertEquals(SENT, written(WristCall.NEWS_MS));
    assertEquals("once", 0, written(WristCall.NEWS_MS));
    w.repeated(0);
    assertEquals(0, written(WristCall.NEWS_MS + 1));
    assertEquals(0, written(0));
  }

  /** The write error of such a wristband ends the link; it must not happen at every connection. */
  @Test
  public void aWristbandThatRefusesItIsNotAskedForEver() {
    w.called(0);
    w.handedOut(0);
    w.settled(false, 0);
    for (int i = 0; i < WristCall.MAX_WRITES; i++) assertEquals(FAILED, w.next(i));
    assertEquals(0, w.next(10));
  }

  @Test
  public void aNewResultIsNotTakenForTheOneThatIsBeingWritten() {
    w.called(0);
    w.handedOut(0);
    w.settled(false, 0);
    assertEquals(FAILED, w.next(1));
    w.called(0);
    w.handedOut(2);
    w.settled(true, 2);
    w.written(FAILED); // the first
    assertEquals(SENT, written(3));
    assertEquals(0, written(4));
  }
}
