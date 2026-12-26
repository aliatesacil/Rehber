package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * What the phone does with the §5 actions of an assistant answer (TELEFONSUZ_AJAN.md §5). The
 * actions are written for the wristband; on the phone none is ignored silently:
 *
 * <ul>
 *   <li>{@code stop}, {@code repeat}, {@code forget}: done on the phone (stop speaking, say the last
 *       answer again, clear the phone's conversation list).
 *   <li>{@code read}, {@code look}, {@code light}, {@code seek}: offered with the phone's own camera
 *       ({@link InstantReadActivity}, on-device; nothing is sent).
 *   <li>{@code sos}: the phone's own emergency flow and the 112 dialler are offered.
 *   <li>{@code remind}: the reminder lives on the wristband, so the phone says it will not ring and
 *       offers a timer in the phone's clock app.
 *   <li>Settings and wristband-only steps ({@code live}, {@code glass}, {@code clock} …): one short
 *       sentence saying they work on the wristband.
 * </ul>
 *
 * Unknown names are skipped, as on the wristband. Pure Java.
 */
final class AgentReplyPlan {
  enum Kind { STOP, REPEAT, FORGET, CAMERA, SOS, SETUP, TIMER, NOTE }

  static final class Step {
    final Kind kind;
    /** Sentence to show and say; "" for silent steps. */
    final String say;
    /** Label of the offered button, or null. */
    final String button;
    /** CAMERA: an {@link InstantReadActivity} mode and question intent ({@code apiName}). */
    final String cameraMode, question;
    /** TIMER: minutes from now. */
    final int minutes;

    Step(Kind kind, String say, String button, String cameraMode, String question, int minutes) {
      this.kind = kind;
      this.say = say;
      this.button = button;
      this.cameraMode = cameraMode;
      this.question = question;
      this.minutes = minutes;
    }
  }

  /** §5 settings: applied by the wristband, stored in its NVS. */
  static final Set<String> SETTINGS =
      Collections.unmodifiableSet(
          new HashSet<>(
              Arrays.asList(
                  "quiet", "volume", "profile", "rate", "obstacle", "fall", "cloud", "alerts",
                  "sounds", "speed")));

  static final String WRISTBAND_SETTING =
      "Bu ayar bileklikte geçerli; telefonda bir şey değişmedi. Bileklik takılıyken ona söyle.";
  static final String CAMERA_NOTE =
      "Bu iş bileklik kamerasıyla yapılır. İstersen telefonun kamerasıyla yapabilirsin; görüntü"
          + " telefondan çıkmaz.";
  static final String DESCRIBE_NOTE =
      "Ortamı betimlemek bileklikte yapılır. Telefonun kamerasıyla yalnız yazı okunur; görüntü"
          + " telefondan çıkmaz.";

  /** The SOS button of the phone, with 112 beside it. */
  static Step sos() {
    return new Step(
        Kind.SOS,
        "Acil yardım bileklikten gönderilir. Telefondan haber vermek için “Acil yardımı başlat”a bas"
            + " ya da 112'yi ara.",
        "Acil yardımı başlat",
        null,
        null,
        0);
  }

  static List<Step> plan(AgentApi.Answer answer) {
    List<Step> out = new ArrayList<>();
    boolean camera = false, setting = false;
    Set<String> noted = new HashSet<>();
    for (AgentApi.Action a : answer.actions) {
      switch (a.name) {
        case "stop":
          out.add(new Step(Kind.STOP, "", null, null, null, 0));
          break;
        case "repeat":
          out.add(new Step(Kind.REPEAT, "", null, null, null, 0));
          break;
        case "forget":
          out.add(
              new Step(Kind.FORGET, "Bu telefondaki konuşma listesi de silindi.", null, null, null, 0));
          break;
        case "read":
        case "look":
        case "light":
        case "seek":
          if (!camera) {
            camera = true;
            out.add(camera(a.name, answer.intent));
          }
          break;
        case "sos":
          out.add(sos());
          break;
        case "setup":
          out.add(
              new Step(
                  Kind.SETUP,
                  "Kurulum penceresi bileklikte açılır. Telefondan kurmak için bileklik kurulumunu aç.",
                  "Bileklik kurulumunu aç",
                  null,
                  null,
                  0));
          break;
        case "remind":
          out.add(remind(a.value));
          break;
        default:
          if (SETTINGS.contains(a.name)) {
            if (!setting) {
              setting = true;
              out.add(new Step(Kind.NOTE, WRISTBAND_SETTING, null, null, null, 0));
            }
          } else {
            String note = wristbandOnly(a.name);
            if (note != null && noted.add(note)) out.add(new Step(Kind.NOTE, note, null, null, null, 0));
          }
          break;
      }
    }
    return out;
  }

  /** The phone camera mode closest to the wristband's camera turn ({@code intent} names it). */
  static Step camera(String action, String intent) {
    String mode = InstantReadActivity.MODE_TEXT, question = SmartTextAnalyzer.QuestionIntent.FULL.apiName;
    String button = "Telefonun kamerasıyla oku", say = CAMERA_NOTE;
    String i = intent == null ? "" : intent;
    if (action.equals("light") || i.equals("light")) {
      mode = InstantReadActivity.MODE_LIGHT;
      button = "Telefonun kamerasıyla ışığı ölç";
    } else if (action.equals("seek") || i.equals("seek")) {
      mode = InstantReadActivity.MODE_LIGHT_SEEK;
      button = "Telefonun kamerasıyla ışığı bul";
    } else if (i.equals("color")) {
      mode = InstantReadActivity.MODE_COLOR;
      button = "Telefonun kamerasıyla rengi söyle";
    } else if (i.equals("money")) {
      mode = InstantReadActivity.MODE_MONEY;
      button = "Telefonun kamerasıyla parayı tanı";
    } else if (i.equals("qr")) {
      mode = InstantReadActivity.MODE_QR;
      button = "Telefonun kamerasıyla karekodu oku";
    } else if (i.startsWith("ask_")) {
      SmartTextAnalyzer.QuestionIntent q = SmartTextAnalyzer.QuestionIntent.fromApiName(i.substring(4));
      question = q.apiName;
    } else if (i.equals("describe")) {
      say = DESCRIBE_NOTE;
    }
    return new Step(Kind.CAMERA, say, button, mode, question, 0);
  }

  static Step remind(String value) {
    int minutes;
    try {
      minutes = Integer.parseInt(value);
    } catch (NumberFormatException e) {
      minutes = -1;
    }
    if (minutes == 0)
      return new Step(
          Kind.NOTE, "Bileklikteki hatırlatıcılar yalnız bileklikten silinir.", null, null, null, 0);
    if (minutes < 0 || minutes > 1440)
      return new Step(Kind.NOTE, "Hatırlatıcı bileklikte kurulur; bu telefon çalmaz.", null, null, null, 0);
    String span = durationAdjective(minutes);
    return new Step(
        Kind.TIMER,
        "Hatırlatıcı bileklikte kurulur; bu telefon çalmaz. İstersen telefonun saat uygulamasında "
            + span + " zamanlayıcı kurabilirsin.",
        "Telefonda " + span + " zamanlayıcı kur",
        null,
        null,
        minutes);
  }

  /** "45 dakikalık", "2 saatlik", "1 saat 30 dakikalık". */
  static String durationAdjective(int minutes) {
    return durationText(minutes) + (minutes % 60 == 0 ? "lik" : "lık");
  }

  /** "45 dakika", "2 saat", "1 saat 30 dakika". */
  static String durationText(int minutes) {
    int h = minutes / 60, m = minutes % 60;
    if (h == 0) return m + " dakika";
    if (m == 0) return h + " saat";
    return h + " saat " + m + " dakika";
  }

  /** Short sentence for wristband-only steps; null for names the phone does not know. */
  static String wristbandOnly(String name) {
    switch (name) {
      case "live":
        return "Canlı bakış bileklikte çalışır; telefonda yok.";
      case "glass":
        return "Kırık cam taraması bileklikte çalışır.";
      case "clock":
        return "Dokunsal saat bileklikte çalışır.";
      case "status":
        return "Pil ve bağlantı durumu bileklikte söylenir.";
      case "dir":
        return "Yön titreşimi bileklikte çalışır.";
      default:
        return null;
    }
  }

  private AgentReplyPlan() {}
}
