package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

/** Which STOPPED is the button on the wrist and which only answers the phone's own stop. */
public class StopEchoTest {
  private final StopEcho echo = new StopEcho();
  private long now = 50_000;

  private void phone(int opcode, int seq) {
    echo.written(Protocol.command(opcode, seq), now);
  }

  private void ack(int seq) {
    echo.received(new byte[] {1, Protocol.EVT_ACK, (byte) seq, 0, 0, 0, 0, 0});
  }

  private boolean isTheButton(int event) {
    echo.received(new byte[] {1, (byte) event, 9, 0, 0, 0, 0, 0});
    return EmergencyPlan.braceletEventCancels(event, echo.msOpen(now));
  }

  @Test
  public void theButtonCountsRightAfterThePhonesOwnStop() {
    assertTrue("the phone stopped nothing", isTheButton(Protocol.EVT_STOPPED));
    for (int opcode : new int[] {Protocol.STOP, Protocol.STOP_ALL}) {
      // Every firmware acknowledges a stop after it has answered with STOPPED, if it does.
      phone(opcode, 250);
      now += 40;
      assertFalse("the answer of the firmware", isTheButton(Protocol.EVT_STOPPED));
      ack(249); // of a command before it
      assertFalse(isTheButton(Protocol.EVT_STOPPED));
      ack(250);
      now += 100;
      assertTrue("0.1 s later on the wrist", isTheButton(Protocol.EVT_STOPPED));
    }
    // The ACK got lost.
    phone(Protocol.STOP_ALL, 3);
    now += 1_900;
    assertFalse(isTheButton(Protocol.EVT_STOPPED));
    now += 200;
    assertTrue(isTheButton(Protocol.EVT_STOPPED));
  }

  @Test
  public void otherCommandsAreNoStop() {
    phone(Protocol.HEARTBEAT, 1);
    phone(Protocol.LEFT, 2);
    assertTrue(isTheButton(Protocol.EVT_STOPPED));
    phone(Protocol.STOP_ALL, 3);
    assertTrue("always the wearer", isTheButton(Protocol.EVT_FALL_CANCELLED));
  }
}
