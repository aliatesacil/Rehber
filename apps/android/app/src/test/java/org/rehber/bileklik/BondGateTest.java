package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import org.junit.Test;

/** Writes to a wristband that takes them only over an encrypted link, and to one that does not care. */
public class BondGateTest {
  private static final int NONE = 10, BONDING = 11, BONDED = 12;

  private static final class Phone implements BondGate.Phone {
    int bond, asked;
    /** The wristband begins the pairing in the very moment the phone wants to. */
    boolean overtaken;
    boolean refuses;

    Phone(int bond) {
      this.bond = bond;
    }

    @Override
    public int bondState() {
      return bond;
    }

    /** Android 8 answers false when a pairing is already running (AdapterService.createBond). */
    @Override
    public boolean createBond() {
      asked++;
      if (refuses) return false;
      boolean mine = bond == NONE && !overtaken;
      if (bond == NONE) bond = BONDING;
      return mine;
    }
  }

  private int written;
  private final Runnable write = () -> written++;

  @Test
  public void pairingBeginsBeforeTheFirstWrite() {
    Phone p = new Phone(NONE);
    BondGate g = new BondGate(p);
    assertTrue(g.whenPaired(write));
    assertEquals(1, p.asked);
    assertEquals(0, written);
    p.bond = BONDED;
    g.bonded();
    assertEquals(1, written);
  }

  /** The wristband asks for the pairing itself as soon as it is connected (BLEServer.cpp, core 3.3.11). */
  @Test
  public void pairingTheWristbandBeganIsWaitedFor() {
    for (boolean overtaken : new boolean[] {false, true}) {
      written = 0;
      Phone p = new Phone(overtaken ? NONE : BONDING);
      p.overtaken = overtaken;
      BondGate g = new BondGate(p);
      assertTrue(g.whenPaired(write));
      assertEquals(0, written);
      p.bond = BONDED;
      g.bonded();
      assertEquals(1, written);
    }
  }

  @Test
  public void pairingThatCannotBeginIsSaid() {
    Phone p = new Phone(NONE);
    p.refuses = true;
    BondGate g = new BondGate(p);
    assertFalse(g.whenPaired(write));
    g.bonded();
    assertEquals(0, written);
  }

  /** The news of the pairing may come after the first write, or before the services are known. */
  @Test
  public void lateNewsOfThePairingWritesNothingAgain() {
    Phone p = new Phone(BONDED);
    BondGate g = new BondGate(p);
    g.bonded();
    assertTrue(g.whenPaired(write));
    assertEquals(1, written);
    g.sending(write);
    g.bonded();
    g.accepted();
    g.bonded();
    assertEquals(1, written);
    assertEquals(0, p.asked);
  }

  @Test
  public void refusedWriteGoesAgainOnceTheLinkIsEncrypted() {
    for (int status : new int[] {5, 15, 137})
      for (int bond : new int[] {NONE, BONDING, BONDED}) {
        String m = status + " " + bond;
        written = 0;
        Phone p = new Phone(bond);
        BondGate g = new BondGate(p);
        g.sending(write);
        assertTrue(m, g.refused(status));
        assertEquals(m, bond != BONDED, g.waiting());
        assertEquals(m, bond == NONE ? 1 : 0, p.asked);
        if (g.waiting()) {
          assertEquals(m, 0, written);
          p.bond = BONDED;
          g.bonded();
        }
        assertFalse(m, g.waiting());
        assertEquals(m, 1, written);
        // Refused again although paired: the key on one side is an old one, and the user hears what to do.
        g.sending(write);
        assertFalse(m, g.refused(status));
        assertEquals(m, 1, written);
        // The next write has its own second try.
        g.sending(write);
        g.accepted();
        g.sending(write);
        assertTrue(m, g.refused(status));
        assertEquals(m, 2, written);
      }
  }

  @Test
  public void otherErrorsAreNotRepeated() {
    for (int status : new int[] {3, 8, 13, 19, 133, 257}) {
      Phone p = new Phone(NONE);
      BondGate g = new BondGate(p);
      g.sending(write);
      assertFalse(g.refused(status));
      g.bonded();
      assertEquals(0, written);
      assertEquals(0, p.asked);
    }
  }

  @Test
  public void nothingIsWrittenAfterTheConnectionEnded() {
    Phone p = new Phone(NONE);
    BondGate g = new BondGate(p);
    g.whenPaired(write);
    g.reset();
    g.bonded();
    g.sending(write);
    assertTrue(g.refused(5));
    g.reset();
    g.bonded();
    assertEquals(0, written);
    assertFalse("nothing in flight", g.refused(5));
  }

  /** All three kinds of writes (events on, command, setup frame) pass the gate. */
  @Test
  public void everyWritePassesTheGate() throws Exception {
    String link =
        new String(Files.readAllBytes(Paths.get("src/main/java/org/rehber/bileklik/BleLink.java")), StandardCharsets.UTF_8);
    assertEquals(1, link.split("\\.writeCharacteristic\\(", -1).length - 1);
    assertEquals(1, link.split("\\.writeDescriptor\\(", -1).length - 1);
    assertEquals(2, link.split("bond\\.sending\\(", -1).length - 1);
    assertEquals(2, link.split("repeated\\(status\\)\\) return;", -1).length - 1);
    assertEquals(2, link.split("bond\\.accepted\\(\\)", -1).length - 1);
    assertEquals(0, link.split("BOND_BONDED\\) configure\\(\\)", -1).length - 1);
  }
}
