package org.rehber.bileklik;

import java.util.Arrays;

/**
 * Hears where a spoken question ends, so "Konuş" is one tap everywhere in the app. Loudness only,
 * against the quietest moment of the last seconds: no model, nothing kept. Where the room is too
 * loud to tell, it stays LISTENING and the tap or the 15 s limit ends the recording as before.
 */
final class SpeechEnd {
  enum State { LISTENING, DONE, NOTHING }

  /** People who search for a word pause over a second; the bracelet waits as long. */
  private static final int PAUSE_MS = 1800;
  /** Less than this is a click or a cough. */
  private static final int SPEECH_MS = 200;
  private static final int NOTHING_MS = 7000;
  /** Below this nothing is speech, however quiet the room. */
  private static final double QUIETEST_SPEECH = 180;
  private static final double OVER_ROOM = 2.5;
  private static final double UNDER_VOICE = 0.3;

  /** Loudness of the last pieces; the room is the quietest of them. */
  private final double[] recent = new double[48];
  private int pieces;
  private double spoken, quiet, total;

  State add(short[] samples, int count) {
    if (count <= 0) return State.LISTENING;
    double sum = 0;
    for (int i = 0; i < count; i++) sum += (double) samples[i] * samples[i];
    double loud = Math.sqrt(sum / count), ms = 1000.0 * count / Pcm.SAMPLE_RATE;
    if (pieces == 0) Arrays.fill(recent, loud);
    recent[pieces++ % recent.length] = loud;
    double room = Double.MAX_VALUE, voice = 0;
    for (double r : recent) {
      room = Math.min(room, r);
      voice = Math.max(voice, r);
    }
    total += ms;
    // Someone who speaks at once leaves no quiet moment to compare with: loud is speech then.
    double floor = Math.max(QUIETEST_SPEECH, Math.min(room * OVER_ROOM, 1500));
    // Uneven noise (a car, a tap): once someone spoke, what is far below their voice is not them.
    if (spoken >= SPEECH_MS) floor = Math.max(floor, voice * UNDER_VOICE);
    if (loud > floor) {
      spoken += ms;
      quiet = 0;
    } else {
      quiet += ms;
      if (spoken < SPEECH_MS && quiet > 600) spoken = 0;
    }
    if (spoken >= SPEECH_MS) return quiet >= PAUSE_MS ? State.DONE : State.LISTENING;
    return total >= NOTHING_MS && quiet >= PAUSE_MS ? State.NOTHING : State.LISTENING;
  }
}
