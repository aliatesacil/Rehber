package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.Test;

public class ProtocolAndContractTest {
  @Test
  public void bleProtocolV1ExtensionsMatchFirmwareOpcodesAndEvents() {
    // Verify exact command opcodes aligned with firmware Protocol.h
    assertEquals(0, Protocol.HEARTBEAT);
    assertEquals(7, Protocol.STOP_ALL);
    assertEquals(9, Protocol.WAIT_ACK);
    assertEquals(10, Protocol.WAIT_TICK);
    assertEquals(11, Protocol.ALERT_SMOKE);
    assertEquals(12, Protocol.ALERT_SIREN);
    assertEquals(13, Protocol.ALERT_HORN);
    assertEquals(14, Protocol.ALERT_DOORBELL);
    assertEquals(15, Protocol.HAPTIC_CLOCK);
    assertEquals(16, Protocol.QUIET_ON);
    assertEquals(17, Protocol.QUIET_OFF);
    assertEquals(18, Protocol.PROFILE_CHILD);
    assertEquals(19, Protocol.PROFILE_STANDARD);
    assertEquals(20, Protocol.PROFILE_SENIOR);
    assertEquals(21, Protocol.PROFILE_EXPERT);
    assertEquals(22, Protocol.LIGHT_CHECK);
    assertEquals(23, Protocol.SOS_SENT);
    assertEquals(24, Protocol.SOS_FAILED);

    // SoundAlertDetector maps directly to extended alert opcodes (horn != STOP)
    assertEquals(Protocol.ALERT_SMOKE, SoundAlertDetector.Alert.SMOKE_ALARM.bleCue);
    assertEquals(Protocol.ALERT_SIREN, SoundAlertDetector.Alert.SIREN.bleCue);
    assertEquals(Protocol.ALERT_HORN, SoundAlertDetector.Alert.CAR_HORN.bleCue);
    assertEquals(Protocol.ALERT_DOORBELL, SoundAlertDetector.Alert.DOORBELL.bleCue);

    // 4-byte command packet framing and CRC
    byte[] pkt = Protocol.command(Protocol.HAPTIC_CLOCK, 42);
    assertEquals(4, pkt.length);
    assertEquals(1, pkt[0]);
    assertEquals(15, pkt[1]);
    assertEquals(42, pkt[2]);
    assertEquals(Protocol.crc(pkt, 3), pkt[3]);

    assertTrue(Protocol.isLegacyCommand(Protocol.STOP_ALL));
    assertFalse(Protocol.isLegacyCommand(Protocol.WAIT_ACK));
    assertTrue(Protocol.isExtendedCommand(Protocol.WAIT_ACK));
    assertTrue(Protocol.isExtendedCommand(Protocol.LIGHT_CHECK));
    assertTrue(Protocol.isExtendedCommand(Protocol.SOS_SENT));
    assertTrue(Protocol.isExtendedCommand(Protocol.SOS_FAILED));
    assertTrue(Protocol.isUrgentCommand(Protocol.ALERT_SMOKE));
    assertTrue(Protocol.isUrgentCommand(Protocol.STOP_ALL));
    assertFalse(Protocol.isUrgentCommand(Protocol.WAIT_TICK));

    // Extended event descriptions
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_FALL_SUSPECTED, 25).contains("25 saniye"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_FALL_CONFIRMED, 0).contains("Acil"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_FALL_CANCELLED, 0).contains("iptal"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_SOS_TRIGGERED, 1).contains("Yakınına"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_LIGHT_STATE, Protocol.LIGHT_GLARE).contains("Parlama"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_THERMAL_STATE, Protocol.THERMAL_CRITICAL).contains("hemen çıkar".toLowerCase())
        || Protocol.describeExtendedEvent(Protocol.EVT_THERMAL_STATE, Protocol.THERMAL_CRITICAL).contains("Hemen çıkar"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_FIT_ADVICE, Protocol.FIT_TIGHT).contains("gevşet"));
  }

  @Test
  public void ocrServiceContractBuildsAlignedRequestsAndParsesStreamIntoWaitCoach() {
    String path =
        OcrServiceContract.buildAskPath(
            true, "Son kullanma tarihi ne?", OcrServiceContract.MODE_QA, UserProfile.SENIOR, true);
    assertTrue(path.startsWith("/v1/ask/stream?"));
    assertTrue(path.contains("mode=qa"));
    assertTrue(path.contains("profile=yasli"));
    assertTrue(path.contains("speech_rate=140"));
    assertTrue(path.contains("audio=1"));
    assertTrue(path.contains("question="));

    Map<String, String> headers =
        OcrServiceContract.buildRequestHeaders(
            "req-1", "SKT ne?", OcrServiceContract.MODE_QA, UserProfile.CHILD, true, false, false);
    assertEquals("keep-alive", headers.get("Connection"));
    assertEquals("application/x-ndjson", headers.get("Accept"));
    assertEquals("cocuk", headers.get(OcrServiceContract.HEADER_PROFILE));
    assertEquals("150", headers.get(OcrServiceContract.HEADER_SPEECH_RATE));
    assertEquals("req-1", headers.get(OcrServiceContract.HEADER_REQUEST_ID));

    // End-to-end streaming stages driving WaitCoach + SpeechChunker (NDJSON & SSE)
    WaitCoach coach = new WaitCoach(UserProfile.SENIOR.waitTiming());
    coach.start(0);

    OcrServiceContract.StreamEvent e1 =
        OcrServiceContract.parseStreamLine(
            "{\"stage\":\"enhancing_low_light\",\"luma\":28.4,\"torch_recommended\":true}");
    assertNotNull(e1);
    assertEquals(WaitCoach.Stage.BOOSTING_LOW_LIGHT, e1.waitStage);
    assertEquals(28.4f, e1.luma, 0.1f);
    assertTrue(e1.torchRecommended);
    List<String> stageChunks = OcrServiceContract.applyToWaitCoach(e1, coach, 400, UserProfile.SENIOR);
    assertEquals(1, stageChunks.size());
    assertTrue(stageChunks.get(0).contains("ışığı açıyorum"));

    // SSE formatted first_answer with unicode escape for Turkish 'ş' (\u015f)
    OcrServiceContract.StreamEvent e2 =
        OcrServiceContract.parseStreamLine(
            "data: {\"stage\":\"first_answer\",\"intent\":\"expiry\",\"expired\":true,"
                + "\"first_sentence\":\"Dikkat! Son kullanma tarihi ge\\u00e7mi\\u015f: 01.2024.\"}");
    assertNotNull(e2);
    assertTrue(e2.expired);
    assertEquals("expiry", e2.intent);
    List<String> ansChunks = OcrServiceContract.applyToWaitCoach(e2, coach, 900, UserProfile.SENIOR);
    assertFalse(ansChunks.isEmpty());
    assertEquals("Dikkat! Son kullanma tarihi geçmiş: 01.2024.", ansChunks.get(0));
    assertFalse("first_answer must finish WaitCoach immediately", coach.isActive());

    // Exact services/ocr/app.py full_text payload uses key "text"
    OcrServiceContract.StreamEvent eFull =
        OcrServiceContract.parseStreamLine(
            "{\"stage\":\"full_text\",\"text\":\"Parol 500 mg tablet. SKT 01.2024.\","
                + "\"expired\":true,\"expiring_soon\":false,\"low_light_enhanced\":true}");
    assertNotNull(eFull);
    assertEquals("Parol 500 mg tablet. SKT 01.2024.", eFull.fullText);
    assertEquals("Parol 500 mg tablet. SKT 01.2024.", eFull.speakableText());
    assertTrue(eFull.lowLightEnhanced);

    // Telemetry header parsing (exact services/ocr key=value X-Timing-Ms format + bare fallback)
    Map<String, String> telemHeaders = new HashMap<>();
    telemHeaders.put("X-Luma", "42.5");
    telemHeaders.put("X-Low-Light-Enhanced", "true");
    telemHeaders.put("X-Torch-Recommended", "0");
    telemHeaders.put("X-Glare-Detected", "true");
    telemHeaders.put("X-Room-Light-State", "dim");
    telemHeaders.put("X-Quality-Code", "glare");
    telemHeaders.put("X-Profile", "yasli");
    telemHeaders.put("X-Detected-Intent", "dosage");
    telemHeaders.put("X-Cache-Hit", "true");
    telemHeaders.put("X-Timing-Ms", "total=42.7,decode=2.1,ocr=38.0,tts=2.6,cache=0");
    OcrServiceContract.Telemetry t = OcrServiceContract.parseTelemetryHeaders(telemHeaders);
    assertEquals(42.5f, t.luma, 0.01f);
    assertTrue(t.lowLightEnhanced);
    assertFalse(t.torchRecommended);
    assertTrue(t.glareDetected);
    assertEquals("dim", t.roomLightState);
    assertEquals("glare", t.qualityCode);
    assertEquals(UserProfile.SENIOR, t.profile);
    assertEquals(SmartTextAnalyzer.QuestionIntent.DOSAGE, t.intent);
    assertTrue(t.cacheHit);
    assertEquals(43, t.timingMs);
    assertEquals(19, OcrServiceContract.parseTimingMs("19"));
  }
}
