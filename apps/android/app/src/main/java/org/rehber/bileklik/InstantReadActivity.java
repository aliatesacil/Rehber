package org.rehber.bileklik;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.ImageFormat;
import android.graphics.Matrix;
import android.graphics.SurfaceTexture;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.media.Image;
import android.media.ImageReader;
import android.os.*;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.util.Size;
import android.view.*;
import android.view.accessibility.AccessibilityManager;
import android.widget.*;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.barcode.BarcodeScanner;
import com.google.mlkit.vision.barcode.BarcodeScannerOptions;
import com.google.mlkit.vision.barcode.BarcodeScanning;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.Text;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import java.nio.ByteBuffer;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Low-latency concurrent Vision + Audio Camera2 live reader for blind users:
 *  - ~7 FPS in-app YUV OCR with <2 ms pre-flight quality gate (covered/dark/glare/blur),
 *    real-stage {@link WaitCoach} updates, question-targeted direct answers, auto-torch with
 *    specular glare backoff, and <300 ms live color/light sensing.
 *  - An expiry date, dose, price or number is only spoken after two frames agreed on it
 *    ({@link CriticalValueLock}); an expiry question also looks for the İTS code on the box.
 *  - Concurrent {@link SoundAlertMonitor} running at URGENT_AUDIO priority alongside Camera2 so
 *    smoke alarms, sirens, and car horns preempt vision immediately while doorbells notify inline.
 *  - Presbycusis-friendly (500-1800 Hz Senior) earcons and LightSeeker sonification with transient
 *    audio-focus ducking and strict TalkBack collision avoidance.
 */
@SuppressLint("SetTextI18n")
public final class InstantReadActivity extends Activity implements SelfVoice.Speaks {
  public static final String EXTRA_MODE = "mode";
  public static final String EXTRA_SMART_MODE = "smart_mode";
  public static final String EXTRA_SOUND_MONITOR = "sound_monitor";
  public static final String EXTRA_QUESTION = "question";
  public static final String EXTRA_INTENT = "intent";
  public static final String EXTRA_QUIET_MODE = "quiet_mode";
  /** Money mode that keeps counting notes (BanknoteTally) instead of naming one and closing. */
  public static final String EXTRA_MONEY_TALLY = "money_tally";
  /**
   * Opened from outside the main screen (shortcut, tile, assistant offer): with TalkBack off the
   * screen names itself once ("Yazı oku. Yazıyı kameraya tut…"); TalkBack reads the
   * window title on its own.
   */
  public static final String EXTRA_ANNOUNCE = "announce";
  public static final String EXTRA_RESULT_TEXT = "result_text";
  public static final String EXTRA_RESULT_SPEECH = "result_speech";
  /** The camera gave no picture and the screen closed by itself: whoever opened it says {@link #NO_CAMERA}. */
  static final int RESULT_NO_CAMERA = RESULT_FIRST_USER;
  static final String NO_CAMERA = "Kamera açılamadı. Başka bir uygulama kullanıyor olabilir; biraz sonra yeniden dene.";
  public static final String EXTRA_RESULT_KIND = "result_kind";
  /** MODE_VOICE: the command, and the sentence that counts after a no (VoiceTurn.Act). */
  public static final String EXTRA_RESULT_COMMAND = "result_command";
  public static final String EXTRA_RESULT_THEN = "result_then";
  public static final String EXTRA_RESULT_ALERT_CUE = "result_alert_cue";
  public static final String EXTRA_RESULT_LIGHT_LEVEL = "result_light_level";
  /** MODE_QR: LabelBook.keyOf the code, for the user's own name; never the code itself. */
  public static final String EXTRA_RESULT_LABEL_KEY = "result_label_key";

  public static final String MODE_TEXT = "text";
  public static final String MODE_COLOR = "color";
  public static final String MODE_LIGHT = "light";
  /** Continuous "find the light" sweep: brighter = higher pitch and faster beeps. */
  public static final String MODE_LIGHT_SEEK = "light_seek";
  public static final String MODE_ALERT = "alert";
  /** Result only: an emergency sentence heard here, for the screen that opened the camera. */
  public static final String MODE_VOICE = "voice";
  /** Turkish lira banknote value: OCR words/numerals fused with the note's colour. */
  public static final String MODE_MONEY = "money";
  /** On-device QR reading (bundled ML Kit model); links are described, never opened. */
  public static final String MODE_QR = "qr";

  private Ui ui;
  private TextureView preview;
  private TextView hintView;
  private Button torchButton;
  private volatile String mode = MODE_TEXT;
  private volatile String labelKey;
  private volatile SmartTextAnalyzer.QuestionIntent activeIntent =
      SmartTextAnalyzer.QuestionIntent.FULL;
  private boolean smartMode = true;
  private boolean quietMode = false;
  private boolean wantSoundMonitor = false;
  private boolean resumeSoundAfterVoice = false;
  private boolean resumeLightSeekAfterVoice = false;
  /** While someone is speaking to the phone no frame is read, so no answer ends the sentence. */
  private final VoiceTurn voice = new VoiceTurn(() -> EmergencyCenter.get(this).isActive());
  private UserProfile profile = UserProfile.STANDARD;

  private SoundAlertMonitor soundMonitor;
  private SpeechRecognizer speechRecognizer;
  private AudioCuePlayer audioCue;

  private HandlerThread camThread;
  private volatile Handler camHandler;
  private CameraDevice camera;
  private CameraCaptureSession session;
  private CaptureRequest.Builder previewRequest;
  private Surface previewSurface;
  private ImageReader imageReader;
  private TextRecognizer recognizer;
  /** Created on the camera thread by {@link #codes()}, so modes without codes never load it. */
  private BarcodeScanner qrScanner;
  private boolean offlineSpeechHintGiven = false;
  /** EXTRA_ANNOUNCE: the title and first hint, spoken once TTS is ready (TalkBack off). */
  private volatile String announceOnReady;

  // Banknote and QR modes: stabilise across frames and coach the user if it takes a while.
  private final BanknoteRecognizer.LiveVoter moneyVoter = new BanknoteRecognizer.LiveVoter();
  /** Non-null while counting several notes; main thread only (ML Kit results arrive there). */
  private BanknoteTally tally;
  /** Live text mode: "Sola kaydır", "Biraz yaklaştır" … at most one hint every few seconds. */
  private FramingCoach.Coach framingCoach;
  private volatile String lastMoneyHint = null;
  private long nextGuideAt = 0L;
  private final Runnable liveGuide =
      new Runnable() {
        @Override
        public void run() {
          boolean money = MODE_MONEY.equals(mode);
          if (finished.get() || (!money && !MODE_QR.equals(mode))) return;
          long now = SystemClock.elapsedRealtime();
          if (now >= nextGuideAt && !voice.open() && (tts == null || !tts.isSpeaking())) {
            nextGuideAt = now + 8000L;
            String hint = money ? lastMoneyHint : null;
            speakHint(
                hint != null
                    ? hint
                    : money
                        ? "Parayı düz ve gergin tut, kamerayı 15–20 santimetre uzakta sabit tut."
                        : "Karekod arıyorum. Telefonu kodun 15–20 santimetre üstünde yavaşça"
                            + " gezdir.");
          }
          uiHandler.postDelayed(this, 500);
        }
      };

  private int sensorOrientation = 90;
  private volatile boolean frontCamera = false;
  /** The screen the activity is on; its rotation is read per frame (camera thread). */
  private volatile Display display;
  /** Screen rotation the preview transform was last made for; -1 before the first. */
  private volatile int previewDegrees = -1;
  /** Smallest camera box: the camera only runs while the preview surface has a size. */
  private static final int PREVIEW_MIN_DP = 200;
  private volatile boolean flashSupported = false;
  private volatile boolean torchOn = false;
  private volatile boolean autoTorchEnabled = false;
  private volatile boolean torchByUser = false;
  private volatile long answeredUntil;
  /** Not on screen (main thread). */
  private boolean away;
  private final AtomicBoolean autoTorchTried = new AtomicBoolean(false);
  private final AtomicBoolean darkHintSpoken = new AtomicBoolean(false);
  private final AtomicBoolean glareWarned = new AtomicBoolean(false);
  private final AtomicBoolean coveredWarned = new AtomicBoolean(false);
  private final AtomicInteger frameCount = new AtomicInteger(0);
  private long lastOcrAt = 0;
  /** When text may be spoken; main thread only (ML Kit results and waitPoll run there). */
  private CriticalValueLock lock;
  /** The date of the last code seen in this look; main thread. */
  private LocalDate codeDate;
  /** Light of the newest frame, for a read that ends between two frames. */
  private volatile LightSeeker.Level lastLight;
  /** Camera thread: lets blurred frames pass while sharper ones are around. */
  private final LightSeeker.BlurGate blurGate = new LightSeeker.BlurGate();
  /** Main thread: the upright copy for the small-print check, and when it last ran. */
  private long smallTextAt = 0;
  private final AtomicBoolean processing = new AtomicBoolean(false);
  private final AtomicBoolean forceSnap = new AtomicBoolean(false);
  private final AtomicBoolean finished = new AtomicBoolean(false);

  // Eyes-free feedback while the camera is still searching: ticks, real stages, then short hints.
  private final Handler uiHandler = new Handler(Looper.getMainLooper());
  private WaitCoach waitCoach = new WaitCoach(WaitCoach.Timing.liveCamera());
  private TextToSpeech tts;
  private volatile boolean ttsReady = false;
  private final Runnable waitPoll =
      new Runnable() {
        @Override
        public void run() {
          if (finished.get() || !waitCoach.isActive()) return;
          if (!MODE_TEXT.equals(mode)) {
            waitCoach.finish(SystemClock.elapsedRealtime());
            return;
          }
          if (voice.open()) {
            uiHandler.postDelayed(this, 100);
            return;
          }
          follow(lock.onTick(SystemClock.elapsedRealtime()));
          if (finished.get()) return;
          // Not over the answer to something the user just asked for ("Flaş kapatıldı").
          WaitCoach.Cue cue =
              SystemClock.elapsedRealtime() < answeredUntil
                  ? WaitCoach.Cue.NONE
                  : waitCoach.poll(SystemClock.elapsedRealtime());
          if (cue == WaitCoach.Cue.TICK) tick();
          // "Move the camera around" would undo "hold still" while a value is being confirmed.
          else if (WaitCoach.isSpoken(cue) && !lock.confirming())
            speakHint(WaitCoach.phrase(cue, WaitCoach.Task.READ_TEXT, profile));
          uiHandler.postDelayed(this, 100);
        }
      };

  // "Find the light" sonification.
  private final LightSeeker lightSeeker = new LightSeeker();
  private volatile LightSeeker.Cue seekCue = LightSeeker.cueFor(0);
  private volatile boolean seekRunning = false;
  private Thread seekThread;

  @Override
  protected void onCreate(Bundle saved) {
    super.onCreate(saved);
    String requested = getIntent().getStringExtra(EXTRA_MODE);
    if (MODE_COLOR.equals(requested)
        || MODE_LIGHT.equals(requested)
        || MODE_LIGHT_SEEK.equals(requested)
        || MODE_MONEY.equals(requested)
        || MODE_QR.equals(requested)) {
      mode = requested;
    }
    String intentName = getIntent().getStringExtra(EXTRA_INTENT);
    String question = getIntent().getStringExtra(EXTRA_QUESTION);
    if (intentName != null && !intentName.isEmpty()) {
      activeIntent = SmartTextAnalyzer.QuestionIntent.fromApiName(intentName);
    } else if (question != null && !question.trim().isEmpty()) {
      activeIntent = SmartTextAnalyzer.detectIntent(question);
    }

    SharedPreferences prefs = getSharedPreferences("rehber_prefs", MODE_PRIVATE);
    profile = UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
    quietMode = getIntent().getBooleanExtra(EXTRA_QUIET_MODE, prefs.getBoolean("quiet_mode", false));
    seekCue = LightSeeker.cueFor(0, profile);
    waitCoach = new WaitCoach(WaitCoach.Timing.liveCamera(profile.guidedPrompts));
    lock = new CriticalValueLock(activeIntent);
    audioCue = new AudioCuePlayer(this);

    final int rateIndex = prefs.getInt("speech_rate_idx", profile.speechRateIndex);
    tts =
        new TextToSpeech(
            this,
            result -> {
              if (result != TextToSpeech.SUCCESS || tts == null) return;
              int lang = tts.setLanguage(new Locale("tr", "TR"));
              ttsReady =
                  lang != TextToSpeech.LANG_MISSING_DATA && lang != TextToSpeech.LANG_NOT_SUPPORTED;
              float[] rates = {0.85f, 1.0f, 1.35f, 1.75f};
              if (ttsReady) {
                tts.setSpeechRate(rates[Math.max(0, Math.min(3, rateIndex))]);
                String intro = announceOnReady;
                announceOnReady = null;
                if (intro != null && !quietMode && !talkBackActive() && !finished.get())
                  tts.speak(TrSpeechNormalizer.forTts(intro), TextToSpeech.QUEUE_FLUSH, null, "intro");
                tts.setOnUtteranceProgressListener(
                    new UtteranceProgressListener() {
                      @Override
                      public void onStart(String utteranceId) {}

                      @Override
                      public void onDone(String utteranceId) {
                        if (audioCue != null) audioCue.abandonSpeechDuckFocus();
                      }

                      @Override
                      public void onError(String utteranceId) {
                        if (audioCue != null) audioCue.abandonSpeechDuckFocus();
                      }
                    });
              }
            });
    smartMode = getIntent().getBooleanExtra(EXTRA_SMART_MODE, true);
    framingCoach = new FramingCoach.Coach(profile);
    if (MODE_MONEY.equals(mode) && getIntent().getBooleanExtra(EXTRA_MONEY_TALLY, false))
      tally = new BanknoteTally();
    wantSoundMonitor = getIntent().getBooleanExtra(EXTRA_SOUND_MONITOR, false);
    recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
    soundMonitor =
        new SoundAlertMonitor(
            new SoundAlertMonitor.Callback() {
              @Override
              public boolean isTtsSpeaking() {
                // Our own hints and seek beeps must not be mistaken for an alarm.
                return seekRunning || (tts != null && tts.isSpeaking());
              }

              @Override
              public void onSoundAlert(SoundAlertDetector.Alert alert) {
                if (finished.get() || isDestroyed()) return;
                if (hintView != null) {
                  hintView.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
                  hintView.setText(alert.turkishMessage);
                }
                if (alert != SoundAlertDetector.Alert.DOORBELL) {
                  // Urgent environmental hazard preempts live vision immediately.
                  completeWithAlert(alert);
                }
              }
            });
    soundMonitor.setMask(prefs.getInt(SoundKind.PREF_KEY, SoundKind.DEFAULT_MASK));
    Ears.add(ear);
    buildUi();
  }

  private void buildUi() {
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    LinearLayout root = ui.column();
    root.setBackgroundColor(ui.color(R.color.bg));

    String title =
        MODE_COLOR.equals(mode)
            ? "Renk tanı"
            : MODE_LIGHT.equals(mode)
                ? "Ortam ışığı"
                : MODE_LIGHT_SEEK.equals(mode)
                    ? "Işığı bul"
                    : MODE_MONEY.equals(mode)
                        ? (tally != null ? "Banknotları say" : "Para tanı")
                        : MODE_QR.equals(mode)
                            ? "Eşya ya da barkod"
                            : activeIntent == SmartTextAnalyzer.QuestionIntent.EXPIRY
                        ? "Son kullanma tarihi oku"
                        : activeIntent == SmartTextAnalyzer.QuestionIntent.PRICE
                            ? "Fiyat / tutar oku"
                            : activeIntent == SmartTextAnalyzer.QuestionIntent.DOSAGE
                                ? "İlaç dozu oku"
                                : activeIntent == SmartTextAnalyzer.QuestionIntent.ALLERGEN
                                    ? "Alerjen kontrolü"
                                    : "Yazı oku";
    // The window title is what TalkBack announces when the screen opens (pane title).
    setTitle(title);

    String initialHint =
        MODE_COLOR.equals(mode)
            ? "Kamerayı nesneye 15 santimetre yaklaştır. Renk otomatik okunur."
            : MODE_LIGHT.equals(mode)
                ? "Ortam ışığı ölçülüyor…"
                : MODE_LIGHT_SEEK.equals(mode)
                    ? "Kamerayı yavaşça çevir. Ses inceldikçe ve hızlandıkça ışığa yaklaşırsın."
                        + " Bitirmek için ekrana dokun."
                    : MODE_MONEY.equals(mode) && tally != null
                        ? "Banknotları tek tek göster; her biri eklenir ve toplam söylenir. Sıradakini"
                            + " göstermeden önce banknotu kameradan çek. Toplamı duymak için ekrana"
                            + " dokun; sıfırla de ya da Toplamı sıfırla düğmesine bas."
                    : MODE_MONEY.equals(mode)
                        ? "Banknotu düz tut, kamerayı 15–20 santimetre uzakta tut. Değer yalnız"
                            + " yazı ve renk uyuşunca söylenir; hemen denemek için ekrana dokun."
                        : MODE_QR.equals(mode)
                            ? "Ambalajı kameranın önünde yavaşça çevir; barkod ya da karekod görününce"
                                + " okunur. Bağlantılar açılmaz."
                            : "Yazıyı kameraya tut. Metin görününce otomatik okunur; hemen okumak için"
                        + " ekrana dokun veya Ses Aç tuşuna bas.";
    if (getIntent().getBooleanExtra(EXTRA_ANNOUNCE, false)) announceOnReady = title + ". " + initialHint;
    hintView = ui.text(initialHint, 17, R.color.text);
    hintView.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    root.addView(hintView, ui.matchWrap(10));

    FrameLayout previewBox = new FrameLayout(this);
    previewBox.setBackgroundColor(0xFF101418);
    previewBox.setClickable(true);
    previewBox.setFocusable(true);
    ui.showFocus(previewBox);
    previewBox.setContentDescription(
        MODE_TEXT.equals(mode) || MODE_MONEY.equals(mode) || MODE_QR.equals(mode)
            ? "Kamera alanı. Hemen okumak için dokun."
            : MODE_LIGHT_SEEK.equals(mode)
                ? "Kamera alanı. Işık aramayı bitirmek için dokun."
                : "Kamera alanı. Şimdi ölçmek için dokun.");
    Ui.onTap(
        previewBox,
        () -> {
          if (tts != null && tts.isSpeaking()) {
            tts.stop();
            if (audioCue != null) audioCue.abandonSpeechDuckFocus();
          }
          forceSnap.set(true);
          previewBox.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
          if (!MODE_LIGHT_SEEK.equals(mode)) hintView.setText("Okunuyor…");
        });
    preview = new TextureView(this);
    preview.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    previewBox.addView(preview, new FrameLayout.LayoutParams(-1, -1));
    // The camera box takes the room left over, but never less than PREVIEW_MIN_DP: the camera
    // runs only while the preview surface has a size. When the buttons and large text do not fit
    // (landscape or split screen on a large screen, where Android 16 ignores the portrait lock)
    // the whole screen scrolls instead of cutting something off.
    LinearLayout.LayoutParams pvParams = new LinearLayout.LayoutParams(-1, ui.dp(PREVIEW_MIN_DP), 1);
    pvParams.topMargin = ui.dp(12);
    pvParams.bottomMargin = ui.dp(12);
    root.addView(previewBox, pvParams);

    torchButton =
        ui.button(
            root,
            "Flaş: Kapalı",
            R.drawable.ic_camera,
            Ui.Style.OUTLINE,
            this::toggleTorch);
    torchButton.setContentDescription("Flaş: Kapalı. Açmak için dokun.");

    if (tally != null) {
      ui.tileRow(
          root,
          ui.squareButton(
              "Toplamı sıfırla", R.drawable.ic_replay, 72, 24, () -> speakHint(tally.reset())),
          ui.squareButton(
              "Sonuncuyu çıkar", R.drawable.ic_delete, 72, 24, () -> speakHint(tally.undoLast())));
    }
    // Edge to edge (always from Android 15, no opt-out from Android 16): a dark band under the
    // status bar keeps its icons readable; the title and the buttons stay clear of the bars and cutout.
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.bar));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    LinearLayout header = ui.screenHeader(screen, ui.backButton(this::bargeInCancel), title);
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.addView(root);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
    LinearLayout dock = ui.dock(screen);
    ui.dockButton(
        dock, "Konuş", "Konuş. Oku, bu kaç lira, renk, fiyat, flaş ya da durdur diyebilirsin.",
        R.drawable.ic_mic, Ui.Style.PRIMARY, this::startVoiceCommand);
    ui.dockButton(dock, "Durdur", "Durdur ve kamerayı kapat", R.drawable.ic_stop, Ui.Style.DANGER, this::bargeInCancel);
    ui.onEdges(
        screen,
        e -> {
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
          ui.headerEdges(header, e);
          root.setPadding(ui.dp(16) + e.left, ui.dp(8), ui.dp(16) + e.right, ui.dp(8));
          ui.dockEdges(dock, e);
        });
    setContentView(screen);
  }

  /** Immediate 0 ms single-action barge-in cancel: stops all audio, cues, and closes camera. */
  private void bargeInCancel() {
    stopSearchFeedback();
    if (tts != null) tts.stop();
    if (audioCue != null) {
      audioCue.abandonSpeechDuckFocus();
      audioCue.cancelVibration();
    }
    cancelListening();
    if (tally != null && tally.count() > 0) {
      // Counting ends with its result, so the main screen can repeat the total.
      String summary = tally.summary();
      completeWith(MODE_MONEY, summary, summary, null);
      return;
    }
    if (finished.compareAndSet(false, true)) {
      setResult(RESULT_CANCELED);
      finish();
    }
  }

  @Override
  public boolean onKeyDown(int keyCode, KeyEvent event) {
    if (keyCode == KeyEvent.KEYCODE_VOLUME_UP) {
      if (tts != null && tts.isSpeaking()) {
        tts.stop();
        if (audioCue != null) audioCue.abandonSpeechDuckFocus();
      }
      forceSnap.set(true);
      if (hintView != null) {
        hintView.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
        if (!MODE_LIGHT_SEEK.equals(mode)) hintView.setText("Hemen okunuyor…");
      }
      return true;
    }
    if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN) {
      if (tts != null && tts.isSpeaking()) {
        // First press silences speech immediately (barge-in); second toggles flash.
        tts.stop();
        if (audioCue != null) audioCue.abandonSpeechDuckFocus();
        return true;
      }
      toggleTorch();
      return true;
    }
    return super.onKeyDown(keyCode, event);
  }

  @Override
  protected void onResume() {
    super.onResume();
    away = false;
    if (hintView != null) hintView.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
      setResult(RESULT_CANCELED);
      finish();
      return;
    }
    startCameraThread();
    if (wantSoundMonitor
        && soundMonitor != null
        && checkSelfPermission(Manifest.permission.RECORD_AUDIO)
            == PackageManager.PERMISSION_GRANTED) {
      soundMonitor.start();
    }
    display = Build.VERSION.SDK_INT >= 30 ? getDisplay() : legacyDisplay();
    if (preview.isAvailable()) {
      fitPreview();
      openCamera();
    } else {
      preview.setSurfaceTextureListener(surfaceListener);
    }
    startSearchFeedback();
  }

  /** "Heard you" tap + earcon at once; ticks and real stage hints only if search drags on. */
  private void startSearchFeedback() {
    uiHandler.removeCallbacks(waitPoll);
    if (MODE_LIGHT_SEEK.equals(mode)) {
      startLightSeek();
      return;
    }
    if (MODE_MONEY.equals(mode) || MODE_QR.equals(mode)) {
      if (audioCue != null) audioCue.playEarcon(AudioCuePlayer.Earcon.ACK, profile, quietMode);
      startLiveGuide();
      return;
    }
    if (!MODE_TEXT.equals(mode)) return;
    if (waitCoach.start(SystemClock.elapsedRealtime()) == WaitCoach.Cue.ACK) {
      if (hintView != null) hintView.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
      if (audioCue != null) {
        audioCue.vibrateTap(25L, profile);
        audioCue.playEarcon(AudioCuePlayer.Earcon.ACK, profile, quietMode);
      }
    }
    uiHandler.postDelayed(waitPoll, 100);
  }

  private void stopSearchFeedback() {
    waitCoach.finish(SystemClock.elapsedRealtime());
    uiHandler.removeCallbacks(waitPoll);
    uiHandler.removeCallbacks(liveGuide);
    stopLightSeek();
  }

  /** First coaching hint after 5 s without an answer, then every 8 s. */
  private void startLiveGuide() {
    uiHandler.removeCallbacks(liveGuide);
    nextGuideAt = SystemClock.elapsedRealtime() + 5000L;
    uiHandler.postDelayed(liveGuide, 500);
  }

  /** Main thread: leave whatever mode is running and start the banknote reader. */
  private void switchToMoney(String hint) {
    stopSearchFeedback();
    moneyVoter.reset();
    lastMoneyHint = null;
    mode = MODE_MONEY;
    if (hint != null && hintView != null) hintView.setText(hint);
    startLiveGuide();
  }

  private void tick() {
    if (hintView != null) hintView.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
    if (audioCue != null) audioCue.vibrateTap(18L, profile);
    if (tts != null && tts.isSpeaking()) return;
    if (audioCue != null) audioCue.playEarcon(AudioCuePlayer.Earcon.TICK, profile, quietMode);
  }

  private void reportQualityEvent(LightSeeker.FrameQuality quality, String overridePhrase) {
    OcrServiceContract.StreamEvent ev = OcrServiceContract.fromLocalQuality(quality);
    if (ev == null) return;
    runOnUiThread(
        () -> {
          if (finished.get() || !waitCoach.isActive()) return;
          java.util.List<String> chunks =
              OcrServiceContract.applyToWaitCoach(
                  ev, waitCoach, SystemClock.elapsedRealtime(), profile);
          String toSpeak =
              (overridePhrase != null && !overridePhrase.isEmpty())
                  ? overridePhrase
                  : (chunks.isEmpty() ? "" : chunks.get(0));
          if (!toSpeak.isEmpty()) speakHint(toSpeak);
        });
  }

  private boolean talkBackActive() {
    AccessibilityManager am = getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && am.isTouchExplorationEnabled();
  }

  /** Shows the hint and, unless TalkBack already reads the live region or quiet mode is on, speaks it. */
  private void speakHint(String text) {
    if (text == null || text.isEmpty() || finished.get()) return;
    runOnUiThread(
        () -> {
          if (hintView != null) hintView.setText(text);
          if (!quietMode && !talkBackActive() && ttsReady && tts != null) {
            if (audioCue != null) audioCue.requestSpeechDuckFocus();
            Bundle params = new Bundle();
            params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, profile.ttsVolumeFraction());
            tts.speak(TrSpeechNormalizer.forTts(text), TextToSpeech.QUEUE_FLUSH, params, "hint");
          }
        });
  }

  /** {@link #speakHint} for what the user asked for: the search goes on, its own hints wait. */
  private void answer(String text) {
    answeredUntil = SystemClock.elapsedRealtime() + WaitCoach.SPEECH_HOLD_MS;
    speakHint(text);
  }

  private void startLightSeek() {
    if (seekRunning) return;
    seekRunning = true;
    final float gain = 0.35f * profile.ttsVolumeFraction();
    seekThread =
        new Thread(
            () -> {
              final int rate = 16000;
              AudioTrack track = null;
              try {
                int min =
                    AudioTrack.getMinBufferSize(
                        rate, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
                track =
                    new AudioTrack.Builder()
                        .setAudioAttributes(
                            new AudioAttributes.Builder()
                                .setUsage(AudioAttributes.USAGE_ASSISTANCE_ACCESSIBILITY)
                                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                                .build())
                        .setAudioFormat(
                            new AudioFormat.Builder()
                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                .setSampleRate(rate)
                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                .build())
                        .setTransferMode(AudioTrack.MODE_STREAM)
                        .setBufferSizeInBytes(Math.max(min, 2048))
                        .build();
                track.play();
                while (seekRunning && !finished.get()) {
                  LightSeeker.Cue cue = seekCue;
                  short[] frame = new short[rate * cue.intervalMs / 1000];
                  boolean speaking = tts != null && tts.isSpeaking();
                  if (!speaking && !quietMode) {
                    short[] beep = LightSeeker.tone(cue.frequencyHz, 60, rate, gain);
                    System.arraycopy(beep, 0, frame, 0, Math.min(beep.length, frame.length));
                  }
                  if (track.write(frame, 0, frame.length) < 0) break;
                }
              } catch (RuntimeException ignored) {
              } finally {
                if (track != null) {
                  try {
                    track.pause();
                    track.flush();
                  } catch (RuntimeException ignored) {
                  }
                  track.release();
                }
              }
            },
            "rehber-light-seek");
    seekThread.start();
  }

  private void stopLightSeek() {
    seekRunning = false;
    Thread t = seekThread;
    seekThread = null;
    if (t != null) {
      try {
        t.join(400);
      } catch (InterruptedException ignored) {
        Thread.currentThread().interrupt();
      }
    }
  }

  @Override
  protected void onPause() {
    // As on the main screen: what was heard so far counts if it is a call for help.
    away = true;
    if (voice.open() && speechRecognizer != null) speechRecognizer.stopListening();
    VoiceTurn.Act cut = voice.giveUp();
    stopSearchFeedback();
    if (tts != null) tts.stop();
    if (audioCue != null) audioCue.abandonSpeechDuckFocus();
    if (soundMonitor != null) soundMonitor.stop();
    uiHandler.removeCallbacks(voiceWatch);
    closeCamera();
    stopCameraThread();
    super.onPause();
    if (cut != null) callWithoutThisScreen(cut);
  }

  /** The screen is going away: a call for help (or the end of one) is not lost with it. */
  private void callWithoutThisScreen(VoiceTurn.Act act) {
    EmergencyCenter center = EmergencyCenter.get(this);
    if (!act.call) {
      if (act.command == VoiceCommandParser.Command.STOP && center.isActive()) center.cancelByUser();
      else center.cancelByRefusal(act.said);
    } else if (act.command == VoiceCommandParser.Command.SOS_CAREGIVER) {
      // The countdown needs no screen; the one behind the camera shows it when it is back.
      center.start(EmergencyPlan.Reason.MANUAL_SOS);
      closeWithoutResult();
    } else if (act.command == VoiceCommandParser.Command.CONFIRM_SOS && center.ask(act)) {
      closeWithoutResult(); // a result would wait until the screen is on again
    } else {
      completeWith(act);
    }
  }

  private void closeWithoutResult() {
    if (!finished.compareAndSet(false, true)) return;
    setResult(RESULT_CANCELED);
    finish();
  }

  /** The finger moved on (SelfVoice). */
  @Override
  public void quiet() {
    if (tts != null && tts.isSpeaking()) tts.stop();
  }

  @Override
  protected void onDestroy() {
    Ears.remove(ear);
    if (soundMonitor != null) soundMonitor.stop();
    if (speechRecognizer != null) {
      speechRecognizer.destroy();
      speechRecognizer = null;
    }
    if (recognizer != null) recognizer.close();
    if (qrScanner != null) qrScanner.close();
    uiHandler.removeCallbacksAndMessages(null);
    stopLightSeek();
    if (audioCue != null) {
      audioCue.close();
      audioCue = null;
    }
    if (tts != null) {
      tts.stop();
      tts.shutdown();
      tts = null;
    }
    super.onDestroy();
  }

  private void startVoiceCommand() {
    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
      if (hintView != null) hintView.setText("Mikrofon izni gerekli. Ana ekrandan sesli komutu aç.");
      return;
    }
    if (!SpeechRecognizer.isRecognitionAvailable(this)) {
      if (hintView != null) hintView.setText("Sesli komut servisi bulunamadı.");
      return;
    }
    if (voice.open()) {
      // Pressed again while speaking: that was all.
      voice.finish(SystemClock.elapsedRealtime());
      if (speechRecognizer != null) speechRecognizer.stopListening();
      watchVoice();
      return;
    }
    if (tts != null) tts.stop();
    EmergencyCenter.get(this).quiet();
    resumeSoundAfterVoice = soundMonitor != null && soundMonitor.isRunning();
    if (resumeSoundAfterVoice) soundMonitor.stop();
    resumeLightSeekAfterVoice = seekRunning;
    if (resumeLightSeekAfterVoice) stopLightSeek();
    if (audioCue != null) audioCue.playEarcon(AudioCuePlayer.Earcon.ACK, profile, quietMode);
    // Only a recogniser that is still busy with the sentence before: a cancel() can answer with an error.
    if (voice.mayComeLate()) speechRecognizer.cancel();
    if (speechRecognizer == null) {
      speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
      speechRecognizer.setRecognitionListener(
          new RecognitionListener() {
            @Override
            public void onReadyForSpeech(Bundle params) {
              voice.ready(SystemClock.elapsedRealtime());
              watchVoice();
              if (hintView == null || !voice.open()) return;
              // Not read aloud, as on the main screen: it names commands.
              hintView.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
              hintView.setText(
                  "Dinliyorum… Oku, Bu kaç lira, Karekod, SKT, Renk, Işık, Flaş veya Durdur");
            }

            @Override
            public void onBeginningOfSpeech() {
              voice.speechBegan();
            }

            @Override
            public void onRmsChanged(float rmsdB) {}

            @Override
            public void onBufferReceived(byte[] buffer) {}

            @Override
            public void onEndOfSpeech() {
              voice.endOfSpeech(SystemClock.elapsedRealtime());
              watchVoice();
            }

            @Override
            public void onError(int error) {
              if (error == SpeechErrorHint.CLIENT && !voice.clientError(SystemClock.elapsedRealtime())) watchVoice();
              else if (voice.open()) voiceFailed(error, false);
            }

            @Override
            public void onPartialResults(Bundle partialResults) {
              if (voice.partial(MainActivity.sentence(partialResults), SystemClock.elapsedRealtime()))
                silenceNow();
              EmergencyCenter.get(InstantReadActivity.this).holdFor(voice);
              watchVoice();
            }

            @Override
            public void onResults(Bundle results) {
              if (!voice.open()) {
                VoiceTurn.Act late = voice.late(MainActivity.sentence(results));
                if (late != null && late.takesBack && away) return; // nobody can answer in the dark
                if (late != null && (away || late.takesBack)) callWithoutThisScreen(late);
                else if (late != null) applySpoken(late);
                return;
              }
              VoiceTurn.Act act = voice.result(MainActivity.sentence(results));
              endListening();
              if (act != null) applySpoken(act);
              else speakHint(SpeechErrorHint.forError(SpeechErrorHint.NO_MATCH, false));
            }

            @Override
            public void onEvent(int eventType, Bundle params) {}
          });
    }
    Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
    intent.putExtra(
        RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
    // Stay on the phone when a Turkish offline model exists; errors explain how to get one.
    intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
    intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
    intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
    intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 600L);
    intent.putExtra(
        RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 450L);
    voice.start(SystemClock.elapsedRealtime(), false);
    watchVoice();
    speechRecognizer.startListening(intent);
  }

  /** A recogniser that neither ends nor answers must not leave the user waiting (VoiceTurn). */
  private final Runnable voiceWatch =
      () -> {
        VoiceTurn.Next next = voice.next(SystemClock.elapsedRealtime());
        if (next == VoiceTurn.Next.GIVE_UP) {
          voiceFailed(SpeechErrorHint.NO_MATCH, voice.ending()); // else it may still be recording
          return;
        }
        if (next == VoiceTurn.Next.FINISH && speechRecognizer != null) speechRecognizer.stopListening();
        watchVoice();
      };

  private void watchVoice() {
    uiHandler.removeCallbacks(voiceWatch);
    if (voice.open()) uiHandler.postDelayed(voiceWatch, voice.waitMs(SystemClock.elapsedRealtime()));
  }

  private void endListening() {
    uiHandler.removeCallbacks(voiceWatch);
    restoreConcurrentAudio();
    Ears.over();
  }

  private final Ears.Ear ear =
      new Ears.Ear() {
        @Override
        public boolean listens() {
          return voice.open();
        }

        @Override
        public Runnable close() {
          VoiceTurn.Act cut = voice.cut();
          uiHandler.removeCallbacks(voiceWatch);
          speechRecognizer.stopListening(); // not cancel(): it may owe a call for help
          restoreConcurrentAudio();
          answeredUntil = SystemClock.elapsedRealtime() + WaitCoach.SPEECH_HOLD_MS; // the urgent words come first
          EmergencyCenter center = EmergencyCenter.get(InstantReadActivity.this);
          if (cut == null || !(cut.call || center.isActive())) {
            if (hintView != null) hintView.setText(Ears.SAY_AGAIN); // said by whoever speaks now
            return null;
          }
          return () -> {
            if (cut.call) applySpoken(cut);
            else if (cut.command == VoiceCommandParser.Command.STOP) center.cancelByUser();
            else center.cancelByRefusal(cut.said);
          };
        }
      };

  private void cancelListening() {
    voice.close();
    uiHandler.removeCallbacks(voiceWatch);
    if (speechRecognizer != null) speechRecognizer.cancel();
  }

  /** As on the main screen; {@code slow}: the recogniser is left alone, a call for help may come late. */
  private void voiceFailed(int error, boolean slow) {
    VoiceTurn.Act act = slow ? voice.giveUp() : voice.failed();
    if (!slow) cancelListening();
    endListening();
    if (act != null && (act.command != VoiceCommandParser.Command.UNKNOWN
        || EmergencyCenter.get(this).isActive())) {
      applySpoken(act);
      return;
    }
    speakHint(SpeechErrorHint.forError(error, !offlineSpeechHintGiven));
    if (SpeechErrorHint.needsOfflinePack(error)) offlineSpeechHintGiven = true;
  }

  /** "Dur" was heard: silence before the sentence ends; the camera closes after it. */
  private void silenceNow() {
    if (tts != null) tts.stop();
    if (audioCue != null) audioCue.cancelVibration();
  }

  private void applySpoken(VoiceTurn.Act act) {
    if (act.command != VoiceCommandParser.Command.STOP
        && EmergencyCenter.get(this).cancelByRefusal(act.said)) return;
    if (act.command == VoiceCommandParser.Command.UNKNOWN)
      speakHint(SpeechErrorHint.forError(SpeechErrorHint.NO_MATCH, false));
    else applyCameraVoiceCommand(act);
  }

  private void restoreConcurrentAudio() {
    if (hintView != null) hintView.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    if (resumeSoundAfterVoice) {
      resumeSoundAfterVoice = false;
      if (soundMonitor != null && !finished.get() && !isDestroyed()) soundMonitor.start();
    }
    if (resumeLightSeekAfterVoice) {
      resumeLightSeekAfterVoice = false;
      if (MODE_LIGHT_SEEK.equals(mode) && !finished.get() && !isDestroyed()) startLightSeek();
    }
  }

  /** Main thread: look for text (again) for this question; nothing read before counts. */
  private void searchText(SmartTextAnalyzer.QuestionIntent intent, String hint) {
    activeIntent = intent;
    lock.restart(intent);
    codeDate = null;
    framingCoach.restart();
    forceSnap.set(true);
    mode = MODE_TEXT;
    uiHandler.removeCallbacks(liveGuide);
    stopLightSeek();
    // Coming from money, QR or light mode the search feedback and its time limit were off.
    if (!waitCoach.isActive()) startSearchFeedback();
    if (hintView != null) hintView.setText(hint);
  }

  private void applyCameraVoiceCommand(VoiceTurn.Act act) {
    switch (act.command) {
      case INSTANT_READ:
        searchText(SmartTextAnalyzer.QuestionIntent.FULL, "Hemen okunuyor…");
        break;
      case ASK_EXPIRY:
        searchText(SmartTextAnalyzer.QuestionIntent.EXPIRY, "Son kullanma tarihi aranıyor…");
        break;
      case ASK_PRICE:
        searchText(SmartTextAnalyzer.QuestionIntent.PRICE, "Fiyat aranıyor…");
        break;
      case ASK_DOSAGE:
        searchText(SmartTextAnalyzer.QuestionIntent.DOSAGE, "Dozaj aranıyor…");
        break;
      case ASK_ALLERGEN:
        searchText(SmartTextAnalyzer.QuestionIntent.ALLERGEN, "Alerjen kontrol ediliyor…");
        break;
      case IDENTIFY_MONEY:
        // No forced snap: the first frame should not trigger an "unsure" hint before aiming.
        switchToMoney("Banknot değeri aranıyor…");
        break;
      case READ_QR:
        stopSearchFeedback();
        mode = MODE_QR;
        if (hintView != null) hintView.setText("Karekod aranıyor…");
        startLiveGuide();
        break;
      case DETECT_COLOR:
        stopSearchFeedback();
        mode = MODE_COLOR;
        forceSnap.set(true);
        if (hintView != null) hintView.setText("Renk ölçülüyor…");
        break;
      case CHECK_LIGHT:
        stopSearchFeedback();
        mode = MODE_LIGHT;
        forceSnap.set(true);
        if (hintView != null) hintView.setText("Işık ölçülüyor…");
        break;
      case FIND_LIGHT:
        stopSearchFeedback();
        mode = MODE_LIGHT_SEEK;
        if (torchOn) setTorch(false, false);
        if (hintView != null) hintView.setText("Işık aranıyor. Kamerayı yavaşça çevir.");
        startLightSeek();
        break;
      case TOGGLE_FLASH:
        turnTorch(SwitchWish.in(act.said).turn);
        break;
      case COUNT_MONEY:
        if (tally == null) tally = new BanknoteTally();
        switchToMoney("Paralar sayılıyor. Banknotları tek tek göster.");
        break;
      case RESET_COUNT:
        speakHint(tally != null ? tally.reset() : "Sayım açık değil. Paraları say de.");
        break;
      case STOP:
        // "İptal" during a countdown means the countdown, not only the camera.
        if (EmergencyCenter.get(this).isActive()) EmergencyCenter.get(this).cancelByUser();
        bargeInCancel();
        break;
      case SOS_CAREGIVER:
      case CONFIRM_SOS:
      case DIAL_EMERGENCY:
        // The countdown and its question belong to the screen behind the camera.
        completeWith(act);
        break;
      default:
        // Silence would leave the user waiting for something that never comes.
        speakHint("Kamera açıkken bunu yapamam. Oku, para, renk, karekod ya da durdur de.");
        break;
    }
  }

  private final TextureView.SurfaceTextureListener surfaceListener =
      new TextureView.SurfaceTextureListener() {
        @Override
        public void onSurfaceTextureAvailable(SurfaceTexture surface, int width, int height) {
          fitPreview();
          openCamera();
        }

        @Override
        public void onSurfaceTextureSizeChanged(SurfaceTexture surface, int width, int height) {
          fitPreview();
        }

        @Override
        public boolean onSurfaceTextureDestroyed(SurfaceTexture surface) {
          return true;
        }

        @Override
        public void onSurfaceTextureUpdated(SurfaceTexture surface) {}
      };

  @SuppressWarnings("deprecation") // API 26–29: getDisplay() of an activity is API 30
  private Display legacyDisplay() {
    return getWindowManager().getDefaultDisplay();
  }

  /** How far the screen is turned from the device's natural orientation, in degrees. */
  private int displayDegrees() {
    Display d = display;
    return d == null ? 0 : FramingCoach.surfaceDegrees(d.getRotation());
  }

  /**
   * Rotation of the current camera frame for ML Kit and the upright luma: the sensor's mounting
   * turned back by the screen's own rotation. 0 on a phone held upright (the portrait lock),
   * different on a large screen where Android 16 ignores the lock. Camera thread; a changed
   * screen rotation (also 90° to 270°, which brings no configuration change) turns the preview.
   */
  private int frameRotation() {
    int degrees = displayDegrees();
    if (degrees != previewDegrees) runOnUiThread(this::fitPreview);
    return FramingCoach.imageRotation(sensorOrientation, degrees, frontCamera);
  }

  /**
   * The preview shows the camera upright for the device's natural orientation; with the screen
   * turned it is turned back here and stretched over the box as before. UI thread.
   */
  private void fitPreview() {
    TextureView v = preview;
    int degrees = displayDegrees();
    previewDegrees = degrees;
    if (v == null || v.getWidth() == 0 || v.getHeight() == 0) return;
    float w = v.getWidth(), h = v.getHeight(), cx = w / 2f, cy = h / 2f;
    Matrix m = new Matrix();
    if (degrees == 90 || degrees == 270) {
      m.postRotate(-degrees, cx, cy);
      m.postScale(w / h, h / w, cx, cy);
    } else if (degrees == 180) {
      m.postRotate(180, cx, cy);
    }
    v.setTransform(m);
  }

  private void startCameraThread() {
    camThread = new HandlerThread("rehber-live-cam");
    camThread.start();
    camHandler = new Handler(camThread.getLooper());
  }

  private void stopCameraThread() {
    if (camThread != null) {
      camThread.quitSafely();
      try {
        camThread.join(500);
      } catch (InterruptedException ignored) {
        Thread.currentThread().interrupt();
      }
      camThread = null;
      camHandler = null;
    }
  }

  @SuppressLint("MissingPermission")
  private void openCamera() {
    Handler handler = camHandler;
    if (finished.get() || handler == null) return;
    CameraManager cm = getSystemService(CameraManager.class);
    if (cm == null) {
      failAndClose();
      return;
    }
    try {
      String chosenId = null;
      CameraCharacteristics chosenChars = null;
      for (String id : cm.getCameraIdList()) {
        CameraCharacteristics cc = cm.getCameraCharacteristics(id);
        Integer facing = cc.get(CameraCharacteristics.LENS_FACING);
        if (facing != null && facing == CameraCharacteristics.LENS_FACING_BACK) {
          chosenId = id;
          chosenChars = cc;
          break;
        }
      }
      if (chosenId == null) {
        String[] all = cm.getCameraIdList();
        if (all.length == 0) {
          failAndClose();
          return;
        }
        chosenId = all[0];
        chosenChars = cm.getCameraCharacteristics(chosenId);
      }
      Integer orient = chosenChars.get(CameraCharacteristics.SENSOR_ORIENTATION);
      sensorOrientation = orient == null ? 90 : orient;
      Integer chosenFacing = chosenChars.get(CameraCharacteristics.LENS_FACING);
      frontCamera = chosenFacing != null && chosenFacing == CameraCharacteristics.LENS_FACING_FRONT;
      Boolean hasFlash = chosenChars.get(CameraCharacteristics.FLASH_INFO_AVAILABLE);
      flashSupported = Boolean.TRUE.equals(hasFlash);
      Size captureSize = pickOptimalSize(chosenChars);
      imageReader =
          ImageReader.newInstance(
              captureSize.getWidth(), captureSize.getHeight(), ImageFormat.YUV_420_888, 2);
      imageReader.setOnImageAvailableListener(this::onFrameAvailable, handler);

      cm.openCamera(
          chosenId,
          new CameraDevice.StateCallback() {
            @Override
            public void onOpened(CameraDevice dev) {
              camera = dev;
              startPreviewSession(captureSize);
            }

            @Override
            public void onDisconnected(CameraDevice dev) {
              dev.close();
              camera = null;
            }

            @Override
            public void onError(CameraDevice dev, int error) {
              dev.close();
              camera = null;
              failAndClose();
            }
          },
          handler);
    } catch (CameraAccessException | RuntimeException e) {
      failAndClose();
    }
  }

  private static Size pickOptimalSize(CameraCharacteristics cc) {
    StreamConfigurationMap map = cc.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
    if (map == null) return new Size(1280, 720);
    Size[] sizes = map.getOutputSizes(ImageFormat.YUV_420_888);
    if (sizes == null || sizes.length == 0) return new Size(1280, 720);
    Size best = sizes[0];
    int bestScore = Integer.MIN_VALUE;
    for (Size s : sizes) {
      int w = s.getWidth(), h = s.getHeight();
      if (w > 1280 || h > 960) continue;
      int pixels = w * h;
      if (pixels > bestScore) {
        bestScore = pixels;
        best = s;
      }
    }
    return best;
  }

  private void startPreviewSession(Size captureSize) {
    Handler handler = camHandler;
    if (camera == null || imageReader == null || !preview.isAvailable() || handler == null) return;
    try {
      SurfaceTexture st = preview.getSurfaceTexture();
      if (st == null) return;
      st.setDefaultBufferSize(captureSize.getWidth(), captureSize.getHeight());
      if (previewSurface != null) {
        previewSurface.release();
        previewSurface = null;
      }
      previewSurface = new Surface(st);
      Surface readerSurface = imageReader.getSurface();
      previewRequest = camera.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
      previewRequest.addTarget(previewSurface);
      previewRequest.addTarget(readerSurface);
      previewRequest.set(
          CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE);
      previewRequest.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_ON);
      if (torchOn && flashSupported) {
        previewRequest.set(CaptureRequest.FLASH_MODE, CaptureRequest.FLASH_MODE_TORCH);
      }
      camera.createCaptureSession(
          Arrays.asList(previewSurface, readerSurface),
          new CameraCaptureSession.StateCallback() {
            @Override
            public void onConfigured(CameraCaptureSession s) {
              if (camera == null) return;
              session = s;
              try {
                session.setRepeatingRequest(previewRequest.build(), null, handler);
              } catch (CameraAccessException | IllegalStateException e) {
                // No picture will ever come: say so instead of waiting in silence. A session that
                // was just closed (the screen went away) is not a failure.
                if (session != null) failAndClose();
              }
            }

            @Override
            public void onConfigureFailed(CameraCaptureSession s) {
              failAndClose();
            }
          },
          handler);
    } catch (CameraAccessException | IllegalStateException e) {
      failAndClose();
    }
  }

  private void toggleTorch() {
    turnTorch(SwitchWish.Turn.FLIP);
  }

  private void turnTorch(SwitchWish.Turn wish) {
    if (!flashSupported) {
      answer("Bu telefonda flaş bulunamadı.");
      return;
    }
    if (wish != SwitchWish.Turn.ASK) {
      // From here on the user decides, not the light of the scene.
      autoTorchEnabled = false;
      torchByUser = true;
    }
    if (wish.changes(torchOn)) setTorch(!torchOn, true);
    else answer(SwitchWish.state(SwitchWish.Thing.FLASH, wish, torchOn));
  }

  /** Thread-safe torch toggle: CaptureRequest mutations are confined to {@code camHandler}. */
  private void setTorch(boolean enable, boolean announce) {
    if (!flashSupported) return;
    Handler handler = camHandler;
    if (handler == null) return;
    handler.post(
        () -> {
          if (finished.get()) return;
          if (session == null || previewRequest == null) {
            if (announce) answer("Kamera henüz hazır değil. Flaş için biraz sonra yeniden dene.");
            return;
          }
          previewRequest.set(
              CaptureRequest.FLASH_MODE,
              enable ? CaptureRequest.FLASH_MODE_TORCH : CaptureRequest.FLASH_MODE_OFF);
          try {
            session.setRepeatingRequest(previewRequest.build(), null, handler);
          } catch (CameraAccessException | IllegalStateException e) {
            // The button keeps telling the truth.
            if (announce) answer(enable ? "Flaş açılamadı." : "Flaş kapatılamadı.");
            return;
          }
          torchOn = enable;
          runOnUiThread(
              () -> {
                if (torchButton != null) {
                  torchButton.setText(enable ? "Flaş: Açık" : "Flaş: Kapalı");
                  // The state is in the spoken label too, not only in the visible text.
                  torchButton.setContentDescription(
                      enable ? "Flaş: Açık. Kapatmak için dokun." : "Flaş: Kapalı. Açmak için dokun.");
                }
              });
          if (announce) answer(enable ? "Flaş açıldı." : "Flaş kapatıldı.");
        });
  }

  private void onFrameAvailable(ImageReader reader) {
    Image image = null;
    try {
      image = reader.acquireLatestImage();
      if (image == null) return;
      if (finished.get() || voice.open() || !processing.compareAndSet(false, true)) {
        image.close();
        return;
      }
      int count = frameCount.incrementAndGet();
      Image.Plane yPlane = image.getPlanes()[0];
      // Read in place: most frames are dropped by the throttle below, so nothing is copied here.
      final ByteBuffer yBuffer = yPlane.getBuffer();
      LightSeeker.FrameQuality quality =
          LightSeeker.assessYPlane(yBuffer, yPlane.getRowStride(), image.getWidth(), image.getHeight());
      float luma = quality.meanLuma;
      lastLight = quality.lightLevel;

      // Pre-flight lens-covered / dark / glare handling (never tamper with torch in light modes).
      if (!MODE_LIGHT.equals(mode) && !MODE_LIGHT_SEEK.equals(mode) && count >= 4) {
        if (quality.code == LightSeeker.QualityCode.COVERED
            && coveredWarned.compareAndSet(false, true)) {
          speakHint(quality.code.turkishHint);
        }
        if (quality.torchRecommended && autoTorchTried.compareAndSet(false, true)) {
          if (flashSupported && !torchOn && !torchByUser) {
            autoTorchEnabled = true;
            setTorch(true, false);
            reportQualityEvent(quality, null);
            image.close();
            processing.set(false);
            return;
          } else if (darkHintSpoken.compareAndSet(false, true)) {
            speakHint("Ortam karanlık. Işığa dön veya ışığı aç.");
          }
        } else if ((quality.code == LightSeeker.QualityCode.GLARE
                || quality.code == LightSeeker.QualityCode.OVEREXPOSED)
            && count >= 6) {
          if (autoTorchEnabled && torchOn) {
            // Auto-torch caused specular glare on glossy medicine foil: back off torch smoothly.
            autoTorchEnabled = false;
            setTorch(false, false);
            speakHint("Parlama oluştu, flaşı kapattım. Açıyı hafifçe eğ.");
            image.close();
            processing.set(false);
            return;
          } else if (glareWarned.compareAndSet(false, true)) {
            reportQualityEvent(quality, quality.code.turkishHint);
          }
        }
      }

      if (MODE_LIGHT_SEEK.equals(mode)) {
        seekCue = LightSeeker.cueFor(luma, profile);
        LightSeeker.Level changed = lightSeeker.update(luma);
        boolean done = forceSnap.getAndSet(false);
        image.close();
        if (done) {
          String msg = "Işık arama bitti. " + seekCue.level.turkish;
          completeWith(MODE_LIGHT, msg, msg, seekCue.level);
          return;
        }
        if (changed != null) speakHint(changed.turkish);
        processing.set(false);
        return;
      }

      if (MODE_LIGHT.equals(mode)) {
        if (count < 3 && !forceSnap.get()) {
          image.close();
          processing.set(false);
          return;
        }
        LightSeeker.Level level = LightSeeker.levelFor(luma);
        String msg =
            level == LightSeeker.Level.DARK
                ? "Ortam karanlık. Işık kapalı olabilir."
                : level == LightSeeker.Level.DIM
                    ? "Ortam loş. Okuma için ek ışık gerekebilir."
                    : "Ortam aydınlık. Işık açık.";
        image.close();
        completeWith(MODE_LIGHT, msg, msg, level);
        return;
      }

      if (MODE_COLOR.equals(mode)) {
        if (count < 4 && !forceSnap.get()) {
          image.close();
          processing.set(false);
          return;
        }
        Image.Plane[] planes = image.getPlanes();
        ColorClassifier.Result res =
            ColorClassifier.classifyYuvCenter(
                yBuffer,
                planes[0].getRowStride(),
                planes[1].getBuffer(),
                planes[2].getBuffer(),
                planes[1].getRowStride(),
                planes[1].getPixelStride(),
                image.getWidth(),
                image.getHeight(),
                torchOn);
        image.close();
        completeWith(MODE_COLOR, res.message, res.message, quality.lightLevel);
        return;
      }

      if (MODE_MONEY.equals(mode)) {
        processMoneyFrame(image, yBuffer, quality);
        return;
      }
      if (MODE_QR.equals(mode)) {
        processQrFrame(image, quality);
        return;
      }

      // Live OCR mode: ~7 FPS throttle for ultra-fast lock without thermal throttling.
      long now = SystemClock.elapsedRealtime();
      boolean snap = forceSnap.getAndSet(false);
      if (!snap && now - lastOcrAt < 140) {
        image.close();
        processing.set(false);
        return;
      }
      // Reject clearly covered frames locally before invoking ML Kit unless user explicitly snapped.
      if (!snap && quality.code == LightSeeker.QualityCode.COVERED) {
        image.close();
        processing.set(false);
        return;
      }
      if (!snap
          && blurGate.skip(
              LightSeeker.sharpness(yBuffer, yPlane.getRowStride(), image.getWidth(), image.getHeight()), now)) {
        image.close();
        processing.set(false);
        return;
      }
      lastOcrAt = now;

      final Image frame = image;
      final boolean snapped = snap;
      final LightSeeker.FrameQuality frameQuality = quality;
      final int rotation = frameRotation();
      // Valid until frame.close() below, which runs after both results have been handled.
      final FramingCoach.Gray upright =
          FramingCoach.uprightLuma(
              yBuffer, yPlane.getRowStride(), image.getWidth(), image.getHeight(), rotation);
      InputImage input = InputImage.fromMediaImage(frame, rotation);
      Task<Text> print = recognizer.process(input);
      Task<?> work;
      if (activeIntent == SmartTextAnalyzer.QuestionIntent.EXPIRY) {
        // The İTS DataMatrix on a medicine box holds the date exactly; the print is an OCR guess.
        // The code comes first, but not when the print of the same frame says another date.
        Task<List<Barcode>> code = codes().process(input);
        work =
            Tasks.whenAllComplete(print, code)
                .addOnSuccessListener(
                    both -> {
                      Text read = print.isSuccessful() ? print.getResult() : null;
                      if (code.isSuccessful()) onExpiryCodes(code.getResult(), read == null ? "" : read.getText());
                      if (read != null) onText(read, upright, frameQuality, snapped);
                    });
      } else {
        work = print.addOnSuccessListener(result -> onText(result, upright, frameQuality, snapped));
      }
      work.addOnCompleteListener(
          t -> {
            try {
              frame.close();
            } catch (RuntimeException ignored) {
            }
            processing.set(false);
          });
    } catch (RuntimeException e) {
      if (image != null) {
        try {
          image.close();
        } catch (RuntimeException ignored) {
        }
      }
      processing.set(false);
    }
  }

  /** Main thread: one frame's text. The lock decides when it is read; see {@link #follow}. */
  private void onText(
      Text result, FramingCoach.Gray upright, LightSeeker.FrameQuality quality, boolean snapped) {
    if (finished.get() || voice.open() || !MODE_TEXT.equals(mode)) return;
    long now = SystemClock.elapsedRealtime();
    if (snapped) lock.onTap(now);
    String text = result.getText().trim();
    if (text.length() < 2) {
      FramingCoach.Coach.Decision aim = smallPrint(upright, quality, now, snapped);
      if (aim != null && aim.speak != null) speakHint(aim.speak);
      else if (snapped) {
        String hint =
            quality.code == LightSeeker.QualityCode.COVERED
                ? quality.code.turkishHint
                : quality.meanLuma < 35f
                    ? "Ortam çok karanlık. Işığı aç veya flaşı kullan."
                    : quality.code == LightSeeker.QualityCode.GLARE
                        ? quality.code.turkishHint
                        : "Yazı görünmedi. Kâğıdı 20–30 santimetre uzakta sabit tut.";
        speakHint(hint);
      }
      follow(lock.onFrame("", LocalDate.now(), null, false, now));
      return;
    }
    // A banknote held up for "read" or "price": switch to the fused money reader
    // instead of reading the note's legal text aloud.
    if ((activeIntent == SmartTextAnalyzer.QuestionIntent.FULL
            || activeIntent == SmartTextAnalyzer.QuestionIntent.PRICE)
        && BanknoteRecognizer.looksLikeBanknote(text)) {
      switchToMoney("Banknot görüldü, değeri kontrol ediliyor…");
      return;
    }
    // Framing coach: text cut at an edge or tiny -> one short hint, and the automatic
    // read waits a few seconds for the user to re-aim (a tap reads at once).
    List<FramingCoach.Word> words = wordsOf(result);
    FramingCoach.Coach.Decision aimHint =
        framingCoach.onFrame(
            FramingCoach.analyze(words, upright.width(), upright.height(), upright, 4), now, snapped);
    if (aimHint.speak != null) speakHint(aimHint.speak);
    follow(
        lock.onFrame(
            text,
            LocalDate.now(),
            unsureWords(words, upright.width(), upright.height()),
            aimHint.holdLock,
            now));
  }

  /** No words at all: is there print too small to read? A whole-frame pass, so at most twice a second. */
  private FramingCoach.Coach.Decision smallPrint(
      FramingCoach.Gray upright, LightSeeker.FrameQuality quality, long now, boolean snapped) {
    boolean other =
        quality.code == LightSeeker.QualityCode.COVERED
            || quality.code == LightSeeker.QualityCode.DARK
            || quality.code == LightSeeker.QualityCode.GLARE;
    if (other || (!snapped && now - smallTextAt < 500)) return null;
    smallTextAt = now;
    return framingCoach.onFrame(FramingCoach.detectSmallText(upright), now, snapped);
  }

  /** Main thread: speaks, hints or goes on waiting, as the lock says. */
  private void follow(CriticalValueLock.Decision d) {
    if (finished.get()) return;
    if (d.done()) {
      if (codeDate != null && d.analysis != null && d.analysis.expiryDate != null
          && LabelValues.printContradicts(d.text, codeDate)) {
        completeWith(MODE_TEXT, Gs1Code.NO_DATE_TEXT, Gs1Code.PRINT_DIFFERS, lastLight);
        return;
      }
      String speech = SmartTextAnalyzer.answer(d.text, d.analysis, activeIntent, profile, smartMode);
      completeWith(MODE_TEXT, d.text, speech.isEmpty() ? d.text : speech, lastLight);
      return;
    }
    SmartTextAnalyzer.Field asked = SmartTextAnalyzer.Field.of(activeIntent);
    if (asked == null || d.hint == CriticalValueLock.Hint.NONE) return;
    speakHint(
        d.hint == CriticalValueLock.Hint.CONFIRMING
            ? SmartTextAnalyzer.confirming(asked, profile)
            : SmartTextAnalyzer.turnHint(asked, profile));
  }

  /**
   * Main thread: an expiry question answered from a GS1 / İTS code in the frame. When the print says
   * another date this frame gives no answer: a misread print is right in the next one, and a print
   * that stays the same ends in {@link #follow} without a date.
   */
  private void onExpiryCodes(List<Barcode> found, String print) {
    if (finished.get() || voice.open() || !MODE_TEXT.equals(mode)
        || activeIntent != SmartTextAnalyzer.QuestionIntent.EXPIRY) return;
    List<String> raw = new ArrayList<>();
    for (Barcode code : found)
      if (code.getRawValue() != null) raw.add(withSymbology(code.getFormat(), code.getRawValue()));
    LocalDate today = LocalDate.now();
    Gs1Code.CodeExpiry expiry = Gs1Code.expiryOf(raw, today);
    if (expiry == null) return;
    codeDate = expiry.date;
    if (codeDate == null || !LabelValues.printContradicts(print, codeDate))
      completeWith(MODE_TEXT, expiry.text(), expiry.speech(today), lastLight);
  }

  /** ML Kit word boxes -> FramingCoach (boxes are in the upright, rotated image). */
  static List<FramingCoach.Word> wordsOf(Text result) {
    List<FramingCoach.Word> words = new ArrayList<>();
    for (Text.TextBlock block : result.getTextBlocks())
      for (Text.Line line : block.getLines())
        for (Text.Element e : line.getElements()) {
          android.graphics.Rect b = e.getBoundingBox();
          if (b == null) continue;
          float c = e.getConfidence();
          // 0 means "not reported" by some model versions: then every word counts.
          words.add(
              new FramingCoach.Word(
                  b.left, b.top, b.width(), b.height(), c > 0 ? c * 100.0 : Double.NaN, e.getText()));
        }
    return words;
  }

  /** Words whose number no second reading of the same picture can confirm: cut, or not the total. */
  private static List<String> unsureWords(List<FramingCoach.Word> words, int width, int height) {
    List<String> out = FramingCoach.edgeWords(words, width, height);
    out.addAll(FramingCoach.notTheTotal(words));
    return out;
  }

  /** The same for a photograph that ML Kit was given with this rotation. */
  static List<String> unsureWords(Text result, android.graphics.Bitmap photo, int rotation) {
    boolean upright = rotation % 180 == 0;
    return unsureWords(
        wordsOf(result),
        upright ? photo.getWidth() : photo.getHeight(),
        upright ? photo.getHeight() : photo.getWidth());
  }

  /** Throttled like live OCR; returns false (frame released) when this frame should be skipped. */
  private boolean admitThrottled(Image image, LightSeeker.FrameQuality quality, boolean snap) {
    long now = SystemClock.elapsedRealtime();
    if ((!snap && now - lastOcrAt < 140) || (!snap && quality.code == LightSeeker.QualityCode.COVERED)) {
      image.close();
      processing.set(false);
      return false;
    }
    lastOcrAt = now;
    return true;
  }

  /** Camera thread: colour signature now (planes are valid), OCR async, fuse on the main thread. */
  private void processMoneyFrame(Image image, ByteBuffer yBuffer, LightSeeker.FrameQuality quality) {
    final boolean snapped = forceSnap.getAndSet(false);
    if (!admitThrottled(image, quality, snapped)) return;
    Image.Plane[] planes = image.getPlanes();
    final BanknoteRecognizer.HueSignature hue =
        BanknoteRecognizer.HueSignature.fromRgb(
            ColorClassifier.yuvCenterSamples(
                yBuffer,
                planes[0].getRowStride(),
                planes[1].getBuffer(),
                planes[2].getBuffer(),
                planes[1].getRowStride(),
                planes[1].getPixelStride(),
                image.getWidth(),
                image.getHeight(),
                BanknoteRecognizer.WINDOW));
    final Image frame = image;
    final LightSeeker.Level light = quality.lightLevel;
    recognizer
        .process(InputImage.fromMediaImage(frame, frameRotation()))
        .addOnSuccessListener(
            result -> {
              if (finished.get() || voice.open() || !MODE_MONEY.equals(mode)) return;
              BanknoteRecognizer.Result r = BanknoteRecognizer.recognize(result.getText(), hue);
              long frameAt = SystemClock.elapsedRealtime();
              if (tally != null) {
                BanknoteTally.Added added = tally.offer(r, frameAt);
                if (added != null) {
                  if (audioCue != null) audioCue.vibrateTap(60L, profile);
                  speakHint(added.speech);
                  nextGuideAt = frameAt + 8000L;
                } else if (snapped) {
                  speakHint(tally.summary());
                  nextGuideAt = frameAt + 8000L;
                }
                // The guide repeats why a note is unsure, never a value (it would sound counted).
                lastMoneyHint =
                    r.verdict == BanknoteRecognizer.Verdict.UNSURE
                        ? r.speech
                        : "Toplam " + tally.total() + " lira. Sıradaki banknottan önce bunu kameradan çek.";
                return;
              }
              BanknoteRecognizer.Result done = moneyVoter.offer(r, frameAt);
              if (done == null && snapped) {
                // Never an earlier note's value: best() expires it once the note has moved.
                BanknoteRecognizer.Result best = moneyVoter.best(frameAt);
                if (best != null && best.isConfident()) done = best;
                else {
                  // Never guess on a tap: say why and keep looking.
                  speakHint(r.speech);
                  nextGuideAt = SystemClock.elapsedRealtime() + 8000L;
                }
              }
              if (done != null) {
                String speech = done.speechFor(profile);
                completeWith(MODE_MONEY, speech, speech, light);
              } else if (r.verdict != BanknoteRecognizer.Verdict.NO_NOTE || lastMoneyHint == null) {
                lastMoneyHint = r.speech;
              }
            })
        .addOnCompleteListener(
            t -> {
              try {
                frame.close();
              } catch (RuntimeException ignored) {
              }
              processing.set(false);
            });
  }

  /**
   * The raw value as {@link QrContent#describe} expects it: 1-D product barcodes carry their
   * ISO 15424 symbology prefix so a 13-digit EAN is never confused with a number in a QR code.
   */
  static String withSymbology(int format, String raw) {
    if (format == Barcode.FORMAT_EAN_13 || format == Barcode.FORMAT_UPC_A) return Gs1Code.EAN13_PREFIX + raw;
    if (format == Barcode.FORMAT_EAN_8) return Gs1Code.EAN8_PREFIX + raw;
    return raw;
  }

  /** İTS/GS1 and payment codes outrank a web link when one frame holds several codes. */
  private static boolean priorityCode(String raw) {
    return Gs1Code.looksLikeEmv(raw) || Gs1Code.looksLikeGs1(raw);
  }

  /** Camera thread: the bundled code scanner, loaded the first time a mode needs it. */
  private BarcodeScanner codes() {
    if (qrScanner == null) {
      qrScanner =
          BarcodeScanning.getClient(
              new BarcodeScannerOptions.Builder()
                  .setBarcodeFormats(
                      Barcode.FORMAT_QR_CODE,
                      Barcode.FORMAT_DATA_MATRIX,
                      Barcode.FORMAT_EAN_13,
                      Barcode.FORMAT_EAN_8,
                      Barcode.FORMAT_UPC_A,
                      Barcode.FORMAT_CODE_128)
                  .build());
    }
    return qrScanner;
  }

  /**
   * Camera thread: bundled ML Kit model for QR, GS1 DataMatrix (the İTS code on medicine boxes),
   * EAN-13/8, UPC-A and Code 128; a medicine or payment code wins, else the first readable one;
   * nothing is opened.
   */
  private void processQrFrame(Image image, LightSeeker.FrameQuality quality) {
    final boolean snapped = forceSnap.getAndSet(false);
    if (!admitThrottled(image, quality, snapped)) return;
    final Image frame = image;
    final LightSeeker.Level light = quality.lightLevel;
    codes()
        .process(InputImage.fromMediaImage(frame, frameRotation()))
        .addOnSuccessListener(
            codes -> {
              if (finished.get() || voice.open() || !MODE_QR.equals(mode)) return;
              String chosen = null;
              for (Barcode code : codes) {
                String raw = code.getRawValue();
                if (raw == null || raw.trim().isEmpty()) continue;
                String value = withSymbology(code.getFormat(), raw);
                if (chosen == null || (priorityCode(value) && !priorityCode(chosen))) chosen = value;
              }
              if (chosen != null) {
                // Only the redacted payload leaves the scanner: a Wi-Fi password or a 2FA
                // seed must never reach the screen, TalkBack, the recent list or a summary.
                labelKey = LabelBook.keyOf(chosen);
                completeWith(
                    MODE_QR, QrContent.redact(chosen), QrContent.describe(chosen).speech, light);
                return;
              }
              if (snapped) {
                speakHint(
                    "Karekod görünmedi. Telefonu kodun 15–20 santimetre üstünde sabit tut ve ışığı"
                        + " artır.");
              }
            })
        .addOnCompleteListener(
            t -> {
              try {
                frame.close();
              } catch (RuntimeException ignored) {
              }
              processing.set(false);
            });
  }

  private void completeWithAlert(SoundAlertDetector.Alert alert) {
    if (!finished.compareAndSet(false, true)) return;
    runOnUiThread(
        () -> {
          Intent out = new Intent();
          out.putExtra(EXTRA_RESULT_KIND, MODE_ALERT);
          out.putExtra(EXTRA_RESULT_TEXT, alert.turkishMessage);
          out.putExtra(EXTRA_RESULT_SPEECH, alert.turkishMessage);
          out.putExtra(EXTRA_RESULT_ALERT_CUE, alert.bleCue);
          setResult(RESULT_OK, out);
          finish();
        });
  }

  /** The main screen does what was heard here; it does not look for a command a second time. */
  private void completeWith(VoiceTurn.Act act) {
    completeWith(
        MODE_VOICE,
        act.said,
        act.said,
        null,
        new Intent()
            .putExtra(EXTRA_RESULT_COMMAND, act.command.name())
            .putExtra(EXTRA_RESULT_THEN, act.then == null ? null : act.then.said));
  }

  private void completeWith(String kind, String text, String speech, LightSeeker.Level lightLevel) {
    completeWith(kind, text, speech, lightLevel, new Intent());
  }

  private void completeWith(String kind, String text, String speech, LightSeeker.Level lightLevel, Intent out) {
    if (!finished.compareAndSet(false, true)) return;
    runOnUiThread(
        () -> {
          waitCoach.finish(SystemClock.elapsedRealtime());
          uiHandler.removeCallbacks(waitPoll);
          uiHandler.removeCallbacks(liveGuide);
          seekRunning = false;
          if (tts != null) tts.stop();
          if (audioCue != null) {
            audioCue.abandonSpeechDuckFocus();
            audioCue.playEarcon(AudioCuePlayer.Earcon.DONE, profile, quietMode);
          }
          if (hintView != null) hintView.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
          out.putExtra(EXTRA_RESULT_KIND, kind);
          out.putExtra(EXTRA_RESULT_TEXT, text);
          out.putExtra(EXTRA_RESULT_SPEECH, speech);
          if (lightLevel != null) out.putExtra(EXTRA_RESULT_LIGHT_LEVEL, lightLevel.name());
          if (labelKey != null) out.putExtra(EXTRA_RESULT_LABEL_KEY, labelKey);
          setResult(RESULT_OK, out);
          finish();
        });
  }

  private void failAndClose() {
    if (!finished.compareAndSet(false, true)) return;
    runOnUiThread(
        () -> {
          setResult(RESULT_NO_CAMERA);
          finish();
        });
  }

  private void closeCamera() {
    try {
      if (session != null) {
        session.close();
        session = null;
      }
      if (camera != null) {
        camera.close();
        camera = null;
      }
      if (previewSurface != null) {
        previewSurface.release();
        previewSurface = null;
      }
      if (imageReader != null) {
        imageReader.close();
        imageReader = null;
      }
    } catch (RuntimeException ignored) {
    }
  }
}
