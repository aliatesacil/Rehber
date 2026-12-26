package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import org.junit.Test;

/** BLE first-setup record and frames: docs/architecture/TELEFONSUZ_AJAN.md §3. */
public class SetupBlobTest {
  static final String URL = "https://rehber.example.org";
  static final String TOKEN = "t".repeat(40);

  static String pem(int bytes) {
    String head = SetupBlob.PEM_BEGIN + "\n", tail = SetupBlob.PEM_END + "\n";
    int body = bytes - head.length() - tail.length();
    StringBuilder b = new StringBuilder(head);
    while (body > 0) {
      int line = Math.min(64, body - 1);
      if (line == 0) {
        b.append('\n');
        body--;
        continue;
      }
      b.append("A".repeat(line)).append('\n');
      body -= line + 1;
    }
    String out = b.append(tail).toString();
    assertEquals(bytes, out.getBytes(StandardCharsets.UTF_8).length);
    return out;
  }

  /** One TLV as parsed back from a blob. */
  static final class Tlv {
    final int type;
    final byte[] value;

    Tlv(int type, byte[] value) {
      this.type = type;
      this.value = value;
    }

    String text() {
      return new String(value, StandardCharsets.UTF_8);
    }
  }

  static List<Tlv> parse(byte[] blob) {
    assertArrayEquals(SetupBlob.MAGIC, Arrays.copyOf(blob, 4));
    List<Tlv> out = new ArrayList<>();
    int i = 4;
    while (i < blob.length) {
      assertTrue("TLV header past end", i + 3 <= blob.length);
      int type = blob[i] & 255, len = (blob[i + 1] & 255) | ((blob[i + 2] & 255) << 8);
      assertTrue("TLV value past end", i + 3 + len <= blob.length);
      out.add(new Tlv(type, Arrays.copyOfRange(blob, i + 3, i + 3 + len)));
      i += 3 + len;
    }
    return out;
  }

  static Tlv find(SetupBlob.Settings s, int type) {
    for (Tlv t : parse(SetupBlob.build(s))) if (t.type == type) return t;
    fail("missing TLV " + type);
    return null;
  }

  static SetupBlob.Settings minimal() {
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.profile = 1;
    return s;
  }

  static SetupBlob.Invalid rejects(SetupBlob.Settings s, SetupBlob.Field field) {
    try {
      SetupBlob.build(s);
    } catch (SetupBlob.Invalid e) {
      assertEquals(field, e.field);
      assertNotNull(e.getMessage());
      assertFalse(e.getMessage().isEmpty());
      return e;
    }
    fail("accepted, expected " + field);
    return null;
  }

  // ---- CRC and frame layout ----------------------------------------------------------------

  @Test
  public void crcIsZlibCrc32() {
    assertEquals(0xCBF43926L, SetupBlob.crc32("123456789".getBytes(StandardCharsets.US_ASCII)));
    assertEquals(0L, SetupBlob.crc32(new byte[0]));
  }

  @Test
  public void beginCommitAbortAreByteExact() {
    byte[] blob = "123456789".getBytes(StandardCharsets.US_ASCII); // 9 bytes, CRC CBF43926
    assertArrayEquals(
        new byte[] {0x01, 0x09, 0x00, 0x26, 0x39, (byte) 0xF4, (byte) 0xCB},
        SetupBlob.begin(blob));
    assertArrayEquals(new byte[] {0x03}, SetupBlob.commit());
    assertArrayEquals(new byte[] {0x04}, SetupBlob.abort());
  }

  @Test
  public void dataFrameCarriesLittleEndianOffset() {
    byte[] blob = new byte[600];
    for (int i = 0; i < blob.length; i++) blob[i] = (byte) i;
    byte[] f = SetupBlob.data(blob, 0x0123, 4);
    assertArrayEquals(new byte[] {0x02, 0x23, 0x01, 0x23, 0x24, 0x25, 0x26}, f);
  }

  @Test
  public void framesAtDefaultMtuCarry17ByteDataAndRebuildTheBlob() {
    SetupBlob.Settings s = minimal();
    s.baseUrl = URL;
    s.token = TOKEN;
    byte[] blob = SetupBlob.build(s);
    List<byte[]> frames = SetupBlob.frames(blob, SetupBlob.dataPayloadForMtu(23));
    assertArrayEquals(SetupBlob.begin(blob), frames.get(0));
    assertArrayEquals(SetupBlob.commit(), frames.get(frames.size() - 1));
    int expectedData = (blob.length + 16) / 17;
    assertEquals(expectedData + 2, frames.size());
    ByteArrayOutputStream joined = new ByteArrayOutputStream();
    for (int i = 1; i < frames.size() - 1; i++) {
      byte[] f = frames.get(i);
      assertEquals(SetupBlob.FRAME_DATA, f[0]);
      assertTrue("each write fits ATT MTU 23", f.length <= 20);
      int offset = (f[1] & 255) | ((f[2] & 255) << 8);
      assertEquals("offset equals bytes sent so far", joined.size(), offset);
      if (i < frames.size() - 2) assertEquals(17, f.length - 3);
      joined.write(f, 3, f.length - 3);
    }
    assertArrayEquals(blob, joined.toByteArray());
    for (byte[] f : frames) assertTrue(f.length <= 20);
  }

  @Test
  public void maximumBlobSplitsInto240ByteFramesAfterMtu247() {
    byte[] blob = new byte[SetupBlob.MAX_BYTES];
    for (int i = 0; i < blob.length; i++) blob[i] = (byte) (i * 7);
    int payload = SetupBlob.dataPayloadForMtu(247);
    assertEquals(240, payload);
    List<byte[]> frames = SetupBlob.frames(blob, payload);
    assertEquals(13 + 2, frames.size()); // 12 × 240 + 192
    long crc = SetupBlob.crc32(blob);
    byte[] begin = frames.get(0);
    assertEquals(0x01, begin[0]);
    assertEquals(0x00, begin[1]); // 3072 = 0x0C00
    assertEquals(0x0C, begin[2]);
    assertEquals(crc, (begin[3] & 255L) | (begin[4] & 255L) << 8 | (begin[5] & 255L) << 16
        | (begin[6] & 255L) << 24);
    byte[] last = frames.get(13);
    assertEquals(2880, (last[1] & 255) | ((last[2] & 255) << 8));
    assertEquals(192, last.length - 3);
    for (int i = 1; i <= 12; i++) assertEquals(243, frames.get(i).length);
    for (byte[] f : frames) assertTrue("fits MTU 247 write", f.length <= 244);
  }

  @Test
  public void payloadSizeFollowsMtu() {
    assertEquals(17, SetupBlob.DEFAULT_DATA_PAYLOAD);
    assertEquals(17, SetupBlob.dataPayloadForMtu(23));
    assertEquals(17, SetupBlob.dataPayloadForMtu(0));
    assertEquals(94, SetupBlob.dataPayloadForMtu(100));
    assertEquals(240, SetupBlob.dataPayloadForMtu(247));
    assertEquals(240, SetupBlob.dataPayloadForMtu(517));
  }

  @Test
  public void framesRejectBadSizes() {
    for (int n : new int[] {0, 7, 3073}) {
      try {
        SetupBlob.frames(new byte[n], 17);
        fail("length " + n);
      } catch (IllegalArgumentException expected) {
      }
    }
    for (int p : new int[] {0, 241}) {
      try {
        SetupBlob.frames(new byte[8], p);
        fail("payload " + p);
      } catch (IllegalArgumentException expected) {
      }
    }
    assertEquals(3, SetupBlob.frames(new byte[8], 240).size());
    assertEquals(SetupBlob.MAX_BYTES + 2, SetupBlob.frames(new byte[SetupBlob.MAX_BYTES], 1).size());
  }

  // ---- Blob layout ---------------------------------------------------------------------------

  @Test
  public void smallBlobIsByteExact() {
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.profile = 1;
    s.quiet = 0;
    s.speechRateWpm = 300;
    assertArrayEquals(
        new byte[] {
          'R', 'S', 'T', '1',
          0x20, 0x01, 0x00, 0x01,
          0x24, 0x02, 0x00, 0x2C, 0x01,
          0x26, 0x01, 0x00, 0x00
        },
        SetupBlob.build(s));
  }

  @Test
  public void fullBlobKeepsContractOrderAndValues() {
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.factoryReset = true;
    s.wifi.add(new SetupBlob.WifiNetwork("Ev ağı", "parola123"));
    s.wifi.add(new SetupBlob.WifiNetwork("Kafe", ""));
    s.baseUrl = URL;
    s.token = TOKEN;
    s.rootCaPem = pem(600);
    s.profile = SetupBlob.PROFILE_SENIOR;
    s.fallMode = SetupBlob.FALL_ON;
    s.cloudConsent = 1;
    s.wrist = SetupBlob.WRIST_RIGHT;
    s.speechRateWpm = 140;
    s.userName = "Ayşe";
    s.quiet = 1;
    s.contacts = Arrays.asList("+905321112233", "+4930123456");
    List<Tlv> t = parse(SetupBlob.build(s));
    int[] types = new int[t.size()];
    for (int i = 0; i < types.length; i++) types[i] = t.get(i).type;
    assertArrayEquals(
        new int[] {
          0x7F, 0x01, 0x02, 0x01, 0x02, 0x10, 0x11, 0x12, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25,
          0x26, 0x30, 0x30
        },
        types);
    assertEquals(0, t.get(0).value.length);
    assertEquals("Ev ağı", t.get(1).text());
    assertEquals("parola123", t.get(2).text());
    assertEquals("Kafe", t.get(3).text());
    assertEquals("open network: empty password follows its SSID", 0, t.get(4).value.length);
    assertEquals(URL, t.get(5).text());
    assertEquals(TOKEN, t.get(6).text());
    assertEquals(600, t.get(7).value.length);
    assertArrayEquals(new byte[] {2}, t.get(8).value);
    assertArrayEquals(new byte[] {1}, t.get(9).value);
    assertArrayEquals(new byte[] {1}, t.get(10).value);
    assertArrayEquals(new byte[] {1}, t.get(11).value);
    assertArrayEquals(new byte[] {(byte) 140, 0}, t.get(12).value);
    assertEquals("Ayşe", t.get(13).text());
    assertEquals(5, t.get(13).value.length); // UTF-8 bytes, not chars
    assertArrayEquals(new byte[] {1}, t.get(14).value);
    assertEquals("+905321112233", t.get(15).text());
    assertEquals("+4930123456", t.get(16).text());
  }

  @Test
  public void leftOutFieldsAreNotSent() {
    List<Tlv> t = parse(SetupBlob.build(minimal()));
    assertEquals(1, t.size());
    assertEquals(SetupBlob.T_PROFILE, t.get(0).type);
  }

  @Test
  public void emptyContactListClearsAndNullKeeps() {
    SetupBlob.Settings s = minimal();
    s.contacts = Collections.emptyList();
    List<Tlv> t = parse(SetupBlob.build(s));
    assertEquals(SetupBlob.T_CONTACTS_CLEAR, t.get(1).type);
    assertEquals(0, t.get(1).value.length);
    s.contacts = null;
    for (Tlv x : parse(SetupBlob.build(s))) assertNotEquals(SetupBlob.T_CONTACTS_CLEAR, x.type);
  }

  @Test
  public void bareFactoryResetIsPaddedToMinimumAndStaysFirst() {
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.factoryReset = true;
    byte[] b = SetupBlob.build(s);
    assertEquals(10, b.length);
    List<Tlv> t = parse(b);
    assertEquals(SetupBlob.T_FACTORY_RESET, t.get(0).type);
    assertEquals(SetupBlob.T_CONTACTS_CLEAR, t.get(1).type);
  }

  @Test
  public void emptyOrTooSmallIsRejected() {
    rejects(new SetupBlob.Settings(), SetupBlob.Field.EMPTY);
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.contacts = Collections.emptyList(); // 7 bytes alone
    rejects(s, SetupBlob.Field.EMPTY);
    try {
      SetupBlob.build(null);
      fail();
    } catch (SetupBlob.Invalid expected) {
      assertEquals(SetupBlob.Field.EMPTY, expected.field);
    }
  }

  @Test
  public void sizeLimitIs3072() {
    SetupBlob.Settings s = minimal();
    s.rootCaPem = pem(2800);
    s.baseUrl = "https://" + "a".repeat(112);
    s.token = "x".repeat(128);
    for (int i = 0; i < 3; i++) s.wifi.add(new SetupBlob.WifiNetwork("s".repeat(32), "p".repeat(64)));
    SetupBlob.Invalid e = rejects(s, SetupBlob.Field.SIZE);
    assertTrue(e.getMessage(), e.getMessage().contains("3072"));
    s.wifi.clear();
    assertTrue(SetupBlob.build(s).length <= SetupBlob.MAX_BYTES);
  }

  // ---- Field rules ---------------------------------------------------------------------------

  @Test
  public void wifiRules() {
    String[] badSsid = {"", "s".repeat(33), "ğ".repeat(17) /* 34 bytes */, null, "Ev\nağı"};
    for (String ssid : badSsid) {
      SetupBlob.Settings s = minimal();
      s.wifi.add(new SetupBlob.WifiNetwork(ssid, ""));
      assertEquals(0, rejects(s, SetupBlob.Field.WIFI_SSID).index);
    }
    for (String password : new String[] {"1234567", "p".repeat(65), "ş".repeat(33), "parola\t12"}) {
      SetupBlob.Settings s = minimal();
      s.wifi.add(new SetupBlob.WifiNetwork("ok", "12345678"));
      s.wifi.add(new SetupBlob.WifiNetwork("ag", password));
      assertEquals(1, rejects(s, SetupBlob.Field.WIFI_PASSWORD).index);
    }
    SetupBlob.Settings s = minimal();
    s.wifi.add(new SetupBlob.WifiNetwork("s".repeat(32), "p".repeat(64)));
    s.wifi.add(new SetupBlob.WifiNetwork("ğ".repeat(16), "12345678"));
    s.wifi.add(new SetupBlob.WifiNetwork("a", null));
    assertEquals(1 + 6, parse(SetupBlob.build(s)).size());
    s.wifi.add(new SetupBlob.WifiNetwork("d", ""));
    rejects(s, SetupBlob.Field.WIFI_COUNT);
  }

  @Test
  public void baseUrlRules() {
    for (String url :
        new String[] {
          "http://rehber.example", "https://rehber.example/", "rehber.example",
          "https://" + "a".repeat(113), "https://", "https://reh ber.example",
          "https://rehber.example\n", "https://rehbér.example"
        }) {
      SetupBlob.Settings s = minimal();
      s.baseUrl = url;
      rejects(s, SetupBlob.Field.BASE_URL);
    }
    for (String url :
        new String[] {"https://" + "a".repeat(112), "https://10.0.0.2:8443", URL + "/rehber"}) {
      SetupBlob.Settings s = minimal();
      s.baseUrl = url;
      assertEquals(url, find(s, SetupBlob.T_BASE_URL).text());
    }
  }

  @Test
  public void tokenRules() {
    for (String token :
        new String[] {
          "a".repeat(31), "a".repeat(129), "a".repeat(31) + " ", "a".repeat(31) + "ş",
          "a".repeat(31) + "\u007f", "a".repeat(32) + "\n", ""
        }) {
      SetupBlob.Settings s = minimal();
      s.token = token;
      SetupBlob.Invalid e = rejects(s, SetupBlob.Field.TOKEN);
      assertFalse("never echoes the secret", e.getMessage().contains("aaaa"));
    }
    for (String token : new String[] {"a".repeat(32), "~".repeat(128), "!A-._~+/=" + "b".repeat(23)}) {
      SetupBlob.Settings s = minimal();
      s.token = token;
      assertEquals(token, find(s, SetupBlob.T_TOKEN).text());
    }
  }

  @Test
  public void rootCaRules() {
    for (String ca :
        new String[] {
          pem(127), "x".repeat(200), pem(2801),
          (SetupBlob.PEM_BEGIN + "\n" + "A".repeat(200)), ""
        }) {
      SetupBlob.Settings s = minimal();
      s.rootCaPem = ca;
      rejects(s, SetupBlob.Field.ROOT_CA);
    }
    for (int n : new int[] {128, 2800}) {
      SetupBlob.Settings s = minimal();
      s.rootCaPem = pem(n);
      assertEquals(n, find(s, SetupBlob.T_ROOT_CA).value.length);
    }
  }

  @Test
  public void pemIsNormalisedToLfWithOneTrailingNewline() {
    assertEquals("a\nb\n", SetupBlob.normalizePem("  a\r\nb\r\n\r\n"));
    assertEquals("a\nb\n", SetupBlob.normalizePem("a\rb"));
    assertEquals("", SetupBlob.normalizePem(" \n "));
    assertNull(SetupBlob.normalizePem(null));
  }

  @Test
  public void oneByteChoicesAndRate() {
    int[][] ranges = {{0, 3}, {0, 2}, {0, 1}, {0, 1}, {0, 1}};
    SetupBlob.Field[] fields = {
      SetupBlob.Field.PROFILE, SetupBlob.Field.FALL, SetupBlob.Field.CLOUD, SetupBlob.Field.WRIST,
      SetupBlob.Field.QUIET
    };
    for (int f = 0; f < fields.length; f++) {
      for (int v = ranges[f][0] - 1; v <= ranges[f][1] + 1; v++) {
        SetupBlob.Settings s = new SetupBlob.Settings();
        s.speechRateWpm = 165;
        set(s, f, v);
        if (v < ranges[f][0] || v > ranges[f][1]) rejects(s, fields[f]);
        else {
          int type = f == 0 ? SetupBlob.T_PROFILE : f == 1 ? SetupBlob.T_FALL
              : f == 2 ? SetupBlob.T_CLOUD : f == 3 ? SetupBlob.T_WRIST : SetupBlob.T_QUIET;
          assertArrayEquals(new byte[] {(byte) v}, find(s, type).value);
        }
      }
    }
    for (int rate : new int[] {99, 301, 0, 65536 + 165}) {
      SetupBlob.Settings s = minimal();
      s.speechRateWpm = rate;
      rejects(s, SetupBlob.Field.SPEECH_RATE);
    }
    for (int rate : new int[] {100, 300}) {
      SetupBlob.Settings s = minimal();
      s.speechRateWpm = rate;
      assertArrayEquals(
          new byte[] {(byte) rate, (byte) (rate >> 8)}, find(s, SetupBlob.T_SPEECH_RATE).value);
    }
  }

  private static void set(SetupBlob.Settings s, int field, int v) {
    switch (field) {
      case 0:
        s.profile = v;
        break;
      case 1:
        s.fallMode = v;
        break;
      case 2:
        s.cloudConsent = v;
        break;
      case 3:
        s.wrist = v;
        break;
      default:
        s.quiet = v;
        break;
    }
  }

  @Test
  public void userNameRules() {
    for (String name : new String[] {"a".repeat(33), "ş".repeat(17), "Ali\nVeli", "Ali\u0000"}) {
      SetupBlob.Settings s = minimal();
      s.userName = name;
      rejects(s, SetupBlob.Field.USER_NAME);
    }
    for (String name : new String[] {"", "a".repeat(32), "ş".repeat(16), "Ayşe Gül Öztürk"}) {
      SetupBlob.Settings s = minimal();
      s.userName = name;
      assertEquals(name, find(s, SetupBlob.T_USER_NAME).text());
    }
  }

  @Test
  public void contactRules() {
    for (String c :
        new String[] {
          "+0532111223", "905321112233", "+123456", "+1234567890123456", "+90 532 111 22 33",
          "+90532111223a", "", null
        }) {
      SetupBlob.Settings s = minimal();
      s.contacts = Arrays.asList("+905321112233", c);
      assertEquals(1, rejects(s, SetupBlob.Field.CONTACT).index);
    }
    SetupBlob.Settings s = minimal();
    s.contacts = Arrays.asList("+1234567", "+123456789012345", "+905321112233");
    assertEquals(4, parse(SetupBlob.build(s)).size());
    s.contacts = Arrays.asList("+1234567", "+1234568", "+1234569", "+1234560");
    rejects(s, SetupBlob.Field.CONTACT_COUNT);
    assertTrue(SetupBlob.isE164("+905321112233"));
    assertFalse(SetupBlob.isE164("05321112233"));
  }

  // ---- Results and protocol ------------------------------------------------------------------

  @Test
  public void resultCodesHaveDistinctTurkishMessages() {
    assertTrue(SetupBlob.resultMessage(SetupBlob.RESULT_SAVED).startsWith("Ayarlar bilekliğe kaydedildi."));
    assertTrue(SetupBlob.resultMessage(SetupBlob.RESULT_WINDOW_CLOSED).contains("kurulum penceresi kapalı"));
    assertTrue(SetupBlob.resultMessage(SetupBlob.RESULT_WINDOW_CLOSED).contains("kurulum kipini aç"));
    java.util.Set<String> seen = new java.util.HashSet<>();
    for (int code = 0; code <= 6; code++) assertTrue(seen.add(SetupBlob.resultMessage(code)));
    // the link check (firmware/poc/LinkCheck.h): 16 + Result, each with its own fix
    for (int code = 16; code <= 25; code++) {
      assertTrue(SetupBlob.isLinkResult(code));
      assertTrue(seen.add(SetupBlob.resultMessage(code)));
      assertFalse(SetupBlob.resultMessage(code).contains("bilinmeyen"));
    }
    assertFalse(SetupBlob.isLinkResult(SetupBlob.RESULT_SAVED) || SetupBlob.isLinkResult(26));
    assertTrue(SetupBlob.resultMessage(SetupBlob.RESULT_LINK_BAD_PASSWORD).contains("şifre"));
    assertTrue(SetupBlob.resultMessage(SetupBlob.RESULT_LINK_NO_NETWORK).contains("2,4 GHz"));
    // The wristband calls "too often" (429) a server error as well; the settings are saved by then.
    assertTrue(SetupBlob.resultMessage(SetupBlob.RESULT_LINK_SERVER_ERROR).contains("Bir dakika bekleyip"));
    assertTrue(SetupBlob.resultMessage(9).contains("9"));
    assertEquals(
        SetupBlob.resultMessage(SetupBlob.RESULT_CRC),
        Protocol.describeExtendedEvent(Protocol.EVT_SETUP_RESULT, SetupBlob.RESULT_CRC));
  }

  @Test
  public void setupResultEventAndCharacteristicMatchContract() {
    assertEquals(16, Protocol.EVT_SETUP_RESULT);
    assertEquals("b87a0003-1e75-4bd0-a6f5-2d7b739a1000", Protocol.SETUP.toString());
    byte[] e = {1, 16, 7, (byte) 0xD4, 0x0E, 4, 0, 0};
    e[7] = Protocol.crc(e, 7);
    assertTrue(Protocol.validEvent(e));
    assertEquals(SetupBlob.RESULT_SAVED, e[6]);
  }
}
