package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.List;
import org.junit.Test;

public class SpeechChunkerTest {
  @Test
  public void normalizesLinesWithNaturalPauses() {
    String out = SpeechChunker.normalizeForSpeech("Parol 500 mg\nGünde iki kez\n\nSKT: 08.2027");
    assertEquals("Parol 500 mg. Günde iki kez. SKT: 08.2027.", out);
  }

  @Test
  public void splitsFirstShortSentenceForFastestAudioStart() {
    StringBuilder longDoc = new StringBuilder("Acil başlık hemen okunmalı.\n");
    for (int i = 0; i < 12; i++) {
      longDoc.append("Bu uzun açıklama cümlesi devam ediyor ve arka planda sıraya alınır. ");
    }
    List<String> chunks = SpeechChunker.splitForLowLatency(longDoc.toString(), 3000);
    assertTrue("Expected >= 2 chunks", chunks.size() >= 2);
    assertEquals("Acil başlık hemen okunmalı.", chunks.get(0));
    assertTrue(chunks.get(0).length() <= 140);
    for (String c : chunks) {
      assertFalse(c.isEmpty());
      assertTrue(c.length() <= 420);
    }
  }

  @Test
  public void handlesEmptyAndLongUnpunctuatedTextSafely() {
    assertTrue(SpeechChunker.splitForLowLatency("   \n ", 100).isEmpty());
    StringBuilder words = new StringBuilder();
    for (int i = 0; i < 60; i++) words.append("kelime ");
    List<String> chunks = SpeechChunker.splitForLowLatency(words.toString(), 100);
    assertTrue(chunks.size() >= 3);
    for (String c : chunks) assertTrue(c.length() <= 100);
  }
}
