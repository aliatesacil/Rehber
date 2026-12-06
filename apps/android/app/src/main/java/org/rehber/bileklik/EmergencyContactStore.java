package org.rehber.bileklik;

import android.content.Context;
import android.content.SharedPreferences;
import java.util.List;

/** Thin SharedPreferences wrapper; validation and formatting live in {@link EmergencyPlan}. */
final class EmergencyContactStore {
  private static final String PREFS = "rehber_prefs";
  private static final String KEY = "emergency_contacts";
  private static final String GATE_KEY = "emergency_gate";
  private final SharedPreferences prefs;

  EmergencyContactStore(Context context) {
    prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
  }

  List<String> load() {
    return EmergencyPlan.parseStored(prefs.getString(KEY, ""));
  }

  /** Persists only successful changes and returns the change for spoken feedback. */
  EmergencyPlan.Change add(String raw) {
    EmergencyPlan.Change c = EmergencyPlan.add(load(), raw);
    if (c.ok) save(c.contacts);
    return c;
  }

  EmergencyPlan.Change remove(String e164) {
    EmergencyPlan.Change c = EmergencyPlan.remove(load(), e164);
    if (c.ok) save(c.contacts);
    return c;
  }

  /**
   * The duplicate/rate gate survives activity recreation and process death; entries from an
   * earlier boot are dropped ({@code bootId}: Settings.Global.BOOT_COUNT, -1 when unknown).
   */
  EmergencyPlan.Gate loadGate(long bootId, long nowElapsedMs) {
    return EmergencyPlan.Gate.restore(prefs.getString(GATE_KEY, ""), bootId, nowElapsedMs);
  }

  /** apply(): visible at once to a recreated activity (same process), flushed on stop. */
  void saveGate(EmergencyPlan.Gate gate, long bootId) {
    prefs.edit().putString(GATE_KEY, gate.serialize(bootId)).apply();
  }

  private void save(List<String> contacts) {
    prefs.edit().putString(KEY, EmergencyPlan.serialize(contacts)).apply();
  }
}
