package org.rehber.bileklik;

/**
 * Turkish spoken hints for {@code SpeechRecognizer} errors when recognition is asked to stay on
 * the phone ({@code RecognizerIntent.EXTRA_PREFER_OFFLINE}).
 *
 * <p>The error codes are written as literals: codes 10–15 only exist as constants from API 31–34,
 * and older phones simply never report them, so nothing here touches a newer API.
 */
public final class SpeechErrorHint {
  public static final int NETWORK_TIMEOUT = 1;
  public static final int NETWORK = 2;
  public static final int AUDIO = 3;
  public static final int SERVER = 4;
  public static final int CLIENT = 5;
  public static final int SPEECH_TIMEOUT = 6;
  public static final int NO_MATCH = 7;
  public static final int RECOGNIZER_BUSY = 8;
  public static final int INSUFFICIENT_PERMISSIONS = 9;
  /** API 31+. */
  public static final int TOO_MANY_REQUESTS = 10;
  /** API 31+. */
  public static final int SERVER_DISCONNECTED = 11;
  /** API 31+: the recognizer has no model for tr-TR. */
  public static final int LANGUAGE_NOT_SUPPORTED = 12;
  /** API 31+: tr-TR exists but is not downloaded / not available offline right now. */
  public static final int LANGUAGE_UNAVAILABLE = 13;
  /** API 33+. */
  public static final int CANNOT_CHECK_SUPPORT = 14;
  /** API 34+. */
  public static final int CANNOT_LISTEN_TO_DOWNLOAD_EVENTS = 15;

  /** How to get the Turkish offline model; settings paths differ, the settings search does not. */
  public static final String OFFLINE_PACK_STEPS =
      "Telefon Ayarları'nın arama kutusuna çevrimdışı konuşma tanıma yaz ve Türkçe'yi indir."
          + " O zamana kadar düğmeleri kullanabilirsin.";

  /** True when the fix is downloading the Turkish offline speech model. */
  public static boolean needsOfflinePack(int error) {
    return error == LANGUAGE_NOT_SUPPORTED
        || error == LANGUAGE_UNAVAILABLE
        || error == NETWORK
        || error == NETWORK_TIMEOUT
        || error == SERVER
        || error == SERVER_DISCONNECTED;
  }

  /** CLIENT follows our own cancel() after an early partial match: never speak it. */
  public static boolean isSilent(int error) {
    return error == CLIENT;
  }

  /**
   * Turkish sentence for an error. {@code firstTime} adds the download steps; later repeats stay
   * short so the user is not lectured on every miss. Empty string means stay silent.
   */
  public static String forError(int error, boolean firstTime) {
    switch (error) {
      case CLIENT:
        return "";
      case NO_MATCH:
      case SPEECH_TIMEOUT:
        return "Sesli komut anlaşılamadı. Tekrar deneyebilirsin.";
      case RECOGNIZER_BUSY:
      case TOO_MANY_REQUESTS:
        return "Ses tanıma meşgul. Bir saniye sonra tekrar dene.";
      case INSUFFICIENT_PERMISSIONS:
        return "Mikrofon izni gerekli. İzin vermeden düğmelerle kullanmaya devam edebilirsin.";
      case AUDIO:
        return "Mikrofon kullanılamıyor. Başka bir uygulama mikrofonu kullanıyor olabilir.";
      case LANGUAGE_NOT_SUPPORTED:
      case LANGUAGE_UNAVAILABLE:
        return firstTime
            ? "Türkçe çevrimdışı ses tanıma bu telefonda hazır değil. " + OFFLINE_PACK_STEPS
            : "Türkçe çevrimdışı ses paketi eksik.";
      case NETWORK:
      case NETWORK_TIMEOUT:
      case SERVER:
      case SERVER_DISCONNECTED:
        return firstTime
            ? "Ses tanıma internete ulaşamadı; Türkçe çevrimdışı paket yüklü olmayabilir. "
                + OFFLINE_PACK_STEPS
            : "Ses tanıma çalışmadı; Türkçe çevrimdışı paket gerekli olabilir.";
      default:
        return "Sesli komut şu an çalışmadı. Tekrar deneyebilirsin.";
    }
  }

  private SpeechErrorHint() {}
}
