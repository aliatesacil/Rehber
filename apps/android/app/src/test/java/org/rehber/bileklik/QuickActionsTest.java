package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Random;
import org.junit.Before;
import org.junit.Test;

/** Shortcut / tile tickets: other apps cannot drive the exported MainActivity. */
public class QuickActionsTest {
  @Before
  public void reset() {
    QuickActions.resetForTest(new Random(3));
  }

  @Test
  public void ticketIsSingleUseAndBoundToItsAction() {
    String t = QuickActions.issue(QuickActions.SOS, 1000);
    assertTrue(t.matches("[0-9a-f]{32}"));
    assertFalse(QuickActions.redeem(QuickActions.READ, t, 1001));
    assertTrue(QuickActions.redeem(QuickActions.SOS, t, 1002));
    assertFalse("single use", QuickActions.redeem(QuickActions.SOS, t, 1003));
  }

  @Test
  public void forgedOrStaleTicketsFail() {
    assertFalse(QuickActions.redeem(QuickActions.SOS, null, 0));
    assertFalse(QuickActions.redeem(QuickActions.SOS, "0123456789abcdef0123456789abcdef", 0));
    String t = QuickActions.issue(QuickActions.READ, 0);
    assertFalse(QuickActions.redeem(QuickActions.READ, t, QuickActions.TICKET_TTL_MS + 1));
    String u = QuickActions.issue(QuickActions.READ, 5000);
    assertFalse("clock went backwards (reboot)", QuickActions.redeem(QuickActions.READ, u, 10));
  }

  @Test
  public void onlyAFewTicketsAreKept() {
    String first = QuickActions.issue(QuickActions.COLOR, 0);
    for (int i = 0; i < QuickActions.MAX_TICKETS; i++) QuickActions.issue(QuickActions.MONEY, 1);
    assertFalse(QuickActions.redeem(QuickActions.COLOR, first, 2));
  }

  @Test
  public void intentActionsRoundTrip() {
    for (String a :
        new String[] {
          QuickActions.READ, QuickActions.COLOR, QuickActions.MONEY, QuickActions.SOS, QuickActions.ASSISTANT,
          QuickActions.BRIEFING
        }) {
      assertEquals(a, QuickActions.fromIntentAction(QuickActions.intentAction(a)));
      assertFalse(QuickActions.announcement(a).isEmpty());
    }
    assertEquals("org.rehber.bileklik.action.QUICK_READ", QuickActions.intentAction(QuickActions.READ));
    assertNull(QuickActions.fromIntentAction("org.rehber.bileklik.action.QUICK_FORMAT"));
    assertNull(QuickActions.fromIntentAction("android.intent.action.MAIN"));
    assertNull(QuickActions.fromIntentAction(null));
    try {
      QuickActions.issue("format", 0);
      fail();
    } catch (IllegalArgumentException expected) {
    }
  }

  @Test
  public void briefingAsksTheServersDailyTool() {
    assertEquals("günün özeti", QuickActions.BRIEFING_QUESTION);
    assertEquals(QuickActions.BRIEFING_QUESTION, AgentApi.cleanText(QuickActions.BRIEFING_QUESTION));
    assertEquals("org.rehber.bileklik.action.QUICK_BRIEFING", QuickActions.intentAction(QuickActions.BRIEFING));
  }
}
