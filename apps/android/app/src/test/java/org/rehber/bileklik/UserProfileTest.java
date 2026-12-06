package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class UserProfileTest {
  @Test
  public void profilesDifferWhereAgeAndExperienceMatter() {
    assertTrue(UserProfile.SENIOR.hapticScalePermille > UserProfile.STANDARD.hapticScalePermille);
    assertTrue(UserProfile.CHILD.hapticScalePermille < UserProfile.STANDARD.hapticScalePermille);
    assertTrue(UserProfile.CHILD.maxVolumePercent < UserProfile.SENIOR.maxVolumePercent);
    assertTrue(UserProfile.SENIOR.speechRateIndex < UserProfile.EXPERT.speechRateIndex);
    assertTrue(UserProfile.SENIOR.fallDetectionDefault());
    assertFalse(UserProfile.CHILD.fallDetectionDefault());
    assertFalse(UserProfile.EXPERT.guidedPrompts);

    // All-ages UX safety invariants
    assertTrue(UserProfile.SENIOR.highContrastLargeUi);
    assertTrue(UserProfile.SENIOR.tremorGuardMs >= 600L);
    assertTrue(UserProfile.SENIOR.confirmDestructiveOrSos);
    assertTrue(UserProfile.CHILD.confirmDestructiveOrSos);
    assertTrue(UserProfile.CHILD.childSafeMode);
    assertTrue(UserProfile.CHILD.guardianSosDefault);
    assertTrue(UserProfile.SENIOR.guardianSosDefault);
    assertEquals(0.70f, UserProfile.CHILD.ttsVolumeFraction(), 0.01f);

    // Presbycusis-friendly earcon bounds for Senior (500-2000 Hz)
    assertTrue(UserProfile.SENIOR.earconMinHz >= 500);
    assertTrue(UserProfile.SENIOR.earconMaxHz <= 2000);
    assertEquals(500, UserProfile.SENIOR.clampEarconHz(220));
    assertEquals(1800, UserProfile.SENIOR.clampEarconHz(3200));
  }

  @Test
  public void waitTimingFollowsTheProfile() {
    assertTrue(UserProfile.SENIOR.waitTiming().fillerMs < UserProfile.STANDARD.waitTiming().fillerMs);
    assertTrue(UserProfile.CHILD.waitTiming().timeoutMs > UserProfile.STANDARD.waitTiming().timeoutMs);
    assertFalse(UserProfile.EXPERT.waitTiming().spokenFiller);
    assertTrue(UserProfile.STANDARD.waitTiming().spokenFiller);
  }

  @Test
  public void cyclesThroughAllProfilesAndAlignsWithApiAndBleContracts() {
    UserProfile p = UserProfile.STANDARD;
    java.util.Set<UserProfile> seen = new java.util.HashSet<>();
    for (int i = 0; i < UserProfile.values().length; i++) {
      seen.add(p);
      p = p.next();
    }
    assertEquals(UserProfile.values().length, seen.size());
    assertEquals(UserProfile.STANDARD, p);
    assertEquals(UserProfile.SENIOR, UserProfile.fromName("SENIOR"));
    assertEquals(UserProfile.STANDARD, UserProfile.fromName("bozuk"));
    assertEquals(UserProfile.STANDARD, UserProfile.fromName(null));

    // services/ocr API code alignment
    assertEquals("cocuk", UserProfile.CHILD.apiCode);
    assertEquals("yetiskin", UserProfile.STANDARD.apiCode);
    assertEquals("yasli", UserProfile.SENIOR.apiCode);
    assertEquals("uzman", UserProfile.EXPERT.apiCode);
    assertEquals(UserProfile.CHILD, UserProfile.fromApiCode("cocuk"));
    assertEquals(UserProfile.SENIOR, UserProfile.fromApiCode("yasli"));
    assertEquals(UserProfile.SENIOR, UserProfile.fromApiCode("kidemli"));
    assertEquals(UserProfile.EXPERT, UserProfile.fromApiCode("uzman"));
    assertEquals(UserProfile.STANDARD, UserProfile.fromApiCode("yetiskin"));

    // Firmware WPM & BLE profile opcode alignment
    assertEquals(150, UserProfile.CHILD.speechRateWpm);
    assertEquals(165, UserProfile.STANDARD.speechRateWpm);
    assertEquals(140, UserProfile.SENIOR.speechRateWpm);
    assertEquals(220, UserProfile.EXPERT.speechRateWpm);
    assertEquals(Protocol.PROFILE_CHILD, UserProfile.CHILD.bleProfileOpcode);
    assertEquals(Protocol.PROFILE_STANDARD, UserProfile.STANDARD.bleProfileOpcode);
    assertEquals(Protocol.PROFILE_SENIOR, UserProfile.SENIOR.bleProfileOpcode);
    assertEquals(Protocol.PROFILE_EXPERT, UserProfile.EXPERT.bleProfileOpcode);

    for (UserProfile each : UserProfile.values()) {
      assertTrue(each.speechRateIndex >= 0 && each.speechRateIndex <= 3);
      assertFalse(each.spokenDescription.isEmpty());
    }
  }
}
