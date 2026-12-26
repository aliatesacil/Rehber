package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import org.junit.Test;

/** Realistic recordings must become RBR2 routes the wristband accepts, close to the walked line. */
public class RouteSimplifierTest {
  private static final double M_PER_DEG = 111194.926644559;

  /** Walks legs of (heading degrees clockwise from north, metres), dropping a point every step. */
  static List<Navigation.Point> walk(
      double lat0, double lon0, double[][] legs, double minStep, double maxStep, double noiseM, long seed) {
    Random r = new Random(seed);
    List<double[]> xy = new ArrayList<>();
    double x = 0, y = 0;
    xy.add(new double[] {0, 0});
    for (double[] leg : legs) {
      double h = Math.toRadians(leg[0]), left = leg[1];
      while (left > 1e-6) {
        double step = Math.min(left, minStep + r.nextDouble() * (maxStep - minStep));
        if (left - step < minStep && left > step) step = left; // no tiny tail
        x += Math.sin(h) * step;
        y += Math.cos(h) * step;
        left -= step;
        xy.add(new double[] {x, y});
      }
    }
    double kx = M_PER_DEG * Math.cos(Math.toRadians(lat0));
    List<Navigation.Point> out = new ArrayList<>();
    for (int i = 0; i < xy.size(); i++) {
      double nx = xy.get(i)[0] + (i == 0 ? 0 : r.nextGaussian() * noiseM);
      double ny = xy.get(i)[1] + (i == 0 ? 0 : r.nextGaussian() * noiseM);
      int cue = i == 0 ? Protocol.STRAIGHT : i == xy.size() - 1 ? Protocol.ARRIVED : Protocol.STRAIGHT;
      out.add(new Navigation.Point(lat0 + ny / M_PER_DEG, lon0 + nx / kx, "Nokta " + (i + 1), cue));
    }
    return out;
  }

  private static void assertWristbandReady(List<Navigation.Point> original, RouteSimplifier.Result r) {
    assertTrue("points " + r.points.size(), r.points.size() >= 2 && r.points.size() <= 100);
    byte[] bin = RouteBinary.encode(r.points); // the decoder's own checks
    assertEquals(12 + 9 * r.points.size(), bin.length); // 8-byte header, 9 per point, CRC32
    new Navigation(r.points);
    assertEquals(Protocol.STRAIGHT, r.points.get(0).cue);
    assertEquals(Protocol.ARRIVED, r.points.get(r.points.size() - 1).cue);
    // Same start and end as walked.
    assertEquals(original.get(0).lat, r.points.get(0).lat, 1e-9);
    assertEquals(original.get(original.size() - 1).lon, r.points.get(r.points.size() - 1).lon, 1e-9);
    double dev = RouteSimplifier.deviationM(original, r.points);
    assertTrue("deviation " + dev, dev <= RouteSimplifier.MAX_DEVIATION_M);
    assertEquals(dev, r.maxDeviationM, 0.5);
  }

  private static int count(List<Navigation.Point> pts, int cue) {
    int n = 0;
    for (Navigation.Point p : pts) if (p.cue == cue) n++;
    return n;
  }

  @Test
  public void cityWalkWithCornersFitsAndKeepsTheTurns() {
    // Ankara-like grid: N 600, E 450, N 300, W 350, N 500 m; recorder spacing 25–45 m, GPS noise.
    double[][] legs = {{0, 600}, {90, 450}, {0, 300}, {270, 350}, {0, 500}};
    List<Navigation.Point> walked = walk(39.92, 32.85, legs, 25, 45, 1.5, 7);
    assertTrue(walked.size() > 60);
    RouteSimplifier.Result r = RouteSimplifier.forWristband(walked);
    assertTrue(r.changed);
    assertWristbandReady(walked, r);
    // Corners: N->E right, E->N left, N->W left, W->N right.
    assertEquals(2, count(r.points, Protocol.RIGHT));
    assertEquals(2, count(r.points, Protocol.LEFT));
    assertFalse(r.speech().isEmpty());
  }

  @Test
  public void fullFiveHundredPointRecordingBecomesAtMostOneHundred() {
    // 499 steps of 28–32 m: about 15 km, the most a 500-point recording can hold at this spacing.
    double[][] legs = new double[10][];
    for (int i = 0; i < legs.length; i++) legs[i] = new double[] {i % 2 == 0 ? 10 : 55, 1490};
    List<Navigation.Point> walked = walk(41.01, 28.97, legs, 28, 32, 1.0, 11);
    assertTrue("size " + walked.size(), walked.size() >= 480 && walked.size() <= 520);
    List<Navigation.Point> capped = walked.subList(0, Math.min(500, walked.size()));
    List<Navigation.Point> recording = new ArrayList<>(capped);
    Navigation.Point last = recording.get(recording.size() - 1);
    recording.set(recording.size() - 1, new Navigation.Point(last.lat, last.lon, "Varış", Protocol.ARRIVED));
    RouteSimplifier.Result r = RouteSimplifier.forWristband(recording);
    assertWristbandReady(recording, r);
    // Headings 10°, 55°, 10°, …: nine 45° corners, right first.
    assertEquals(5, count(r.points, Protocol.RIGHT));
    assertEquals(4, count(r.points, Protocol.LEFT));
  }

  @Test
  public void windingParkPathStaysClose() {
    // A path that bends every 150 m by ±30°.
    double[][] legs = new double[24][];
    for (int i = 0; i < legs.length; i++) legs[i] = new double[] {(i % 2 == 0 ? 15 : -15) + 45, 150};
    List<Navigation.Point> walked = walk(38.42, 27.14, legs, 25, 35, 1.0, 3);
    RouteSimplifier.Result r = RouteSimplifier.forWristband(walked);
    assertWristbandReady(walked, r);
  }

  @Test
  public void denseRawGpsTrackIsAlsoAccepted() {
    // One fix per second at walking speed: 2 m apart, 1800 fixes, two corners.
    double[][] legs = {{0, 1200}, {90, 1200}, {180, 1200}};
    List<Navigation.Point> track = walk(40.0, 29.0, legs, 2, 2, 0.8, 5);
    assertTrue(track.size() > 1500);
    RouteSimplifier.Result r = RouteSimplifier.forWristband(track);
    assertWristbandReady(track, r);
    assertEquals(2, count(r.points, Protocol.RIGHT));
    assertEquals(0, count(r.points, Protocol.LEFT));
  }

  @Test
  public void alreadyValidRouteIsReturnedUnchanged() {
    double[][] legs = {{0, 400}, {90, 400}};
    List<Navigation.Point> walked = walk(39.9, 32.8, legs, 50, 50, 0, 1);
    // Make the cues match the geometry so RouteBinary accepts it as is.
    List<Navigation.Point> route = new ArrayList<>();
    for (int i = 0; i < walked.size(); i++) {
      Navigation.Point p = walked.get(i);
      int cue = i == 0 ? Protocol.STRAIGHT : i == walked.size() - 1 ? Protocol.ARRIVED : i == 8 ? Protocol.RIGHT : Protocol.STRAIGHT;
      route.add(new Navigation.Point(p.lat, p.lon, p.instruction, cue));
    }
    RouteBinary.encode(route);
    RouteSimplifier.Result r = RouteSimplifier.forWristband(route);
    assertFalse(r.changed);
    assertEquals("", r.speech());
    assertEquals(route.size(), r.points.size());
    assertEquals("Nokta 2", r.points.get(1).instruction); // notes kept when nothing changes
  }

  @Test
  public void realUTurnIsRefusedWithAClearReason() {
    // 300 m north, cross 10 m, 300 m back south: the wristband cannot express this.
    double[][] legs = {{0, 300}, {90, 10}, {180, 300}};
    List<Navigation.Point> walked = walk(39.9, 32.8, legs, 30, 30, 0, 2);
    try {
      RouteSimplifier.forWristband(walked);
      fail("U-turn accepted");
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage(), e.getMessage().contains("U dönüşü"));
    }
  }

  @Test
  public void tooLongRouteIsRefused() {
    double[][] legs = {{0, 20000}};
    List<Navigation.Point> walked = walk(39.9, 32.8, legs, 40, 40, 0, 2);
    try {
      RouteSimplifier.forWristband(walked);
      fail("20 km accepted");
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage(), e.getMessage().contains("çok uzun"));
    }
  }

  @Test
  public void gpsSpikeIsDroppedNotTurnedIntoAUTurn() {
    double[][] legs = {{0, 900}};
    List<Navigation.Point> walked = new ArrayList<>(walk(39.9, 32.8, legs, 30, 30, 0, 4));
    // One fix jumps 9 m sideways: a 2 × 72° zig-zag that is only noise.
    Navigation.Point p = walked.get(10);
    double kx = M_PER_DEG * Math.cos(Math.toRadians(39.9));
    walked.set(10, new Navigation.Point(p.lat, p.lon + 9 / kx, p.instruction, p.cue));
    RouteSimplifier.Result r = RouteSimplifier.forWristband(walked);
    assertWristbandReady(walked, r);
    assertEquals(0, count(r.points, Protocol.RIGHT) + count(r.points, Protocol.LEFT));
  }

  @Test
  public void randomCityWalksAlwaysFitWithExactlyTheRealTurns() {
    Random r = new Random(2026);
    for (int walkNo = 0; walkNo < 40; walkNo++) {
      int legsCount = 2 + r.nextInt(7);
      double[][] legs = new double[legsCount][];
      double heading = r.nextInt(360);
      int rights = 0, lefts = 0;
      for (int i = 0; i < legsCount; i++) {
        if (i > 0) {
          double turn = (r.nextBoolean() ? 1 : -1) * (r.nextBoolean() ? 90 : 50);
          if (turn > 0) rights++;
          else lefts++;
          heading = (heading + turn + 360) % 360;
        }
        legs[i] = new double[] {heading, 150 + r.nextInt(500)};
      }
      List<Navigation.Point> walked = walk(36 + r.nextDouble() * 6, 26 + r.nextDouble() * 18, legs, 25, 50, 2.0, walkNo);
      RouteSimplifier.Result res = RouteSimplifier.forWristband(walked);
      assertWristbandReady(walked, res);
      assertEquals("walk " + walkNo + " rights", rights, count(res.points, Protocol.RIGHT));
      assertEquals("walk " + walkNo + " lefts", lefts, count(res.points, Protocol.LEFT));
    }
  }

  @Test
  public void startAndEndTooCloseIsRefused() {
    List<Navigation.Point> two = new ArrayList<>();
    two.add(new Navigation.Point(39.9, 32.8, "Düz devam et.", Protocol.STRAIGHT));
    two.add(new Navigation.Point(39.9 + 10 / M_PER_DEG, 32.8, "Hedefe ulaştın.", Protocol.ARRIVED));
    try {
      RouteSimplifier.forWristband(two);
      fail();
    } catch (IllegalArgumentException e) {
      assertTrue(e.getMessage(), e.getMessage().contains("30 metreden kısa"));
    }
  }
}
