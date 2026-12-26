package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;
import org.junit.Test;

public class MiniJsonWriteTest {
  @Test
  public void writesCompactJsonInInsertionOrder() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("op", "add");
    m.put("text", "Kızımın adı \"Elif\"\n\\ sekme\t");
    m.put("id", 7.0);
    m.put("port", 587);
    m.put("big", 12345678901L);
    m.put("ratio", 0.5);
    m.put("starttls", true);
    m.put("none", null);
    m.put("list", Arrays.asList("a", 1, false, MiniJson.NULL));
    m.put("empty", new LinkedHashMap<>());
    assertEquals(
        "{\"op\":\"add\",\"text\":\"Kızımın adı \\\"Elif\\\"\\n\\\\ sekme\\t\",\"id\":7,\"port\":587,"
            + "\"big\":12345678901,\"ratio\":0.5,\"starttls\":true,\"none\":null,"
            + "\"list\":[\"a\",1,false,null],\"empty\":{}}",
        MiniJson.write(m));
  }

  @Test
  public void roundTripsThroughTheParser() throws Exception {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("ş", "çğıöü İ   \u0001");
    m.put("n", -3.25);
    Object back = MiniJson.parse(MiniJson.write(m));
    assertEquals(m, back);
  }

  @Test
  public void refusesWhatJsonCannotCarry() {
    for (Object bad :
        new Object[] {Double.NaN, Double.POSITIVE_INFINITY, new Object(), singletonMap(3, "x")}) {
      try {
        MiniJson.write(bad);
        fail(String.valueOf(bad));
      } catch (IllegalArgumentException expected) {
        // ok
      }
    }
  }

  private static Map<Object, Object> singletonMap(Object k, Object v) {
    Map<Object, Object> m = new LinkedHashMap<>();
    m.put(k, v);
    return m;
  }
}
