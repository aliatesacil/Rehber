package org.rehber.bileklik;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.ImageFormat;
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
import com.google.mlkit.vision.barcode.BarcodeScanner;
import com.google.mlkit.vision.barcode.BarcodeScannerOptions;
import com.google.mlkit.vision.barcode.BarcodeScanning;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import java.nio.ByteBuffer;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Low-latency concurrent Vision + Audio Camera2 live reader for blind users:
 *  - ~7 FPS in-app YUV OCR with <2 ms pre-flight quality gate (covered/dark/glare/blur),
 *    real-stage {@link WaitCoach} updates, question-targeted direct answers, auto-torch with
 *    specular glare backoff, and <300 ms live color/light sensing.
 *  - Concurrent {@link SoundAlertMonitor} running at URGENT_AUDIO priority alongside Camera2 so
 *    smoke alarms, sirens, and car horns preempt vision immediately while doorbells notify inline.
 *  - Presbycusis-friendly (500-1800 Hz Senior) earcons and LightSeeker sonification with transient
 *    audio-focus ducking and strict TalkBack collision avoidance.
 */
@SuppressLint("SetTextI18n")
public final class InstantReadActivity extends Activity {
  public static final String EXTRA_MODE = "mode";
  public static final String EXTRA_SMART_MODE = "smart_mode";
  public static final String EXTRA_SOUND_MONITOR = "sound_monitor";
  public static final String EXTRA_QUESTION = "question";
  public static final String EXTRA_INTENT = "intent";
  public static final String EXTRA_QUIET_MODE = "quiet_mode";
  public static final String EXTRA_RESULT_TEXT = "result_text";
  public static final String EXTRA_RESULT_SPEECH = "result_speech";
  public static final String EXTRA_RESULT_KIND = "result_kind";
  public static final String EXTRA_RESULT_ALERT_CUE = "result_alert_cue";
  public static final String EXTRA_RESULT_LIGHT_LEVEL = "result_light_level";

  public static final String MODE_TEXT = "text";
  public static final String MODE_COLOR = "color";
  public static final String MODE_LIGHT = "light";
  /** Continuous "find the light" sweep: brighter = higher pitch and faster beeps. */
  public static final String MODE_LIGHT_SEEK = "light_seek";
  public static final String MODE_ALERT = "alert";
  /** Turkish lira banknote value: OCR words/numerals fused with the note's colour. */
  public static final String MODE_MONEY = "money";
  /** On-device QR reading (bundled ML Kit model); links are described, never opened. */
  public static final String MODE_QR = "qr";

  private Ui ui;
  private TextureView preview;
  private TextView hintView;
  private Button torchButton;
  private volatile String mode = MODE_TEXT;
  private volatile SmartTextAnalyzer.QuestionIntent activeIntent =
      SmartTextAnalyzer.QuestionIntent.FULL;
  private boolean smartMode = true;
  private boolean quietMode = false;
  private boolean wantSoundMonitor = false;
  private boolean resumeSoundAfterVoice = false;
  private boolean resumeLightSeekAfterVoice = false;
  private boolean voiceDispatched = false;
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
  /** Created on the camera thread the first time QR mode runs, so other modes never load it. */
  private BarcodeScanner qrScanner;
  private boolean offlineSpeechHintGiven = false;

  // Banknote and QR modes: stabilise across frames and coach the user if it takes a while.
  private final BanknoteRecognizer.LiveVoter moneyVoter = new BanknoteRecognizer.LiveVoter();
  private volatile String lastMoneyHint = null;
  private long nextGuideAt = 0L;
  private final Runnable liveGuide =
      new Runnable() {
        @Override
        public void run() {
          boolean money = MODE_MONEY.equals(mode);
          if (finished.get() || (!money && !MODE_QR.equals(mode))) return;
          long now = SystemClock.elapsedRealtime();
          if (now >= nextGuideAt && (tts == null || !tts.isSpeaking())) {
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
  private volatile boolean flashSupported = false;
  private volatile boolean torchOn = false;
  private volatile boolean autoTorchEnabled = false;
  private final AtomicBoolean autoTorchTried = new AtomicBoolean(false);
  private final AtomicBoolean darkHintSpoken = new AtomicBoolean(false);
  private final AtomicBoolean glareWarned = new AtomicBoolean(false);
  private final AtomicBoolean coveredWarned = new AtomicBoolean(false);
  private final AtomicInteger frameCount = new AtomicInteger(0);
  private long lastOcrAt = 0;
  private String lastCandidate = "";
  private int stableHits = 0;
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
          WaitCoach.Cue cue = waitCoach.poll(SystemClock.elapsedRealtime());
          if (cue == WaitCoach.Cue.TICK) tick();
          else if (WaitCoach.isSpoken(cue))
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
    buildUi();
  }

  private void buildUi() {
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    LinearLayout root = ui.column();
    root.setBackgroundColor(ui.color(R.color.bg));
    root.setPadding(ui.dp(16), ui.dp(24), ui.dp(16), ui.dp(24));

    String title =
        MODE_COLOR.equals(mode)
            ? "Hızlı renk tanıma"
            : MODE_LIGHT.equals(mode)
                ? "Hızlı ışık ölçümü"
                : MODE_LIGHT_SEEK.equals(mode)
                    ? "Işığı bul"
                    : MODE_MONEY.equals(mode)
                        ? "Para tanı"
                        : MODE_QR.equals(mode)
                            ? "Karekod oku"
                            : activeIntent == SmartTextAnalyzer.QuestionIntent.EXPIRY
                        ? "Son kullanma tarihi oku"
                        : activeIntent == SmartTextAnalyzer.QuestionIntent.PRICE
                            ? "Fiyat / tutar oku"
                            : activeIntent == SmartTextAnalyzer.QuestionIntent.DOSAGE
                                ? "İlaç dozu oku"
                                : activeIntent == SmartTextAnalyzer.QuestionIntent.ALLERGEN
                                    ? "Alerjen kontrolü"
                                    : "Hızlı canlı okuma";
    TextView heading = ui.heading(title, 22);
    root.addView(heading, ui.matchWrap(0));

    String initialHint =
        MODE_COLOR.equals(mode)
            ? "Kamerayı nesneye 15 santimetre yaklaştır. Renk otomatik okunur."
            : MODE_LIGHT.equals(mode)
                ? "Ortam ışığı ölçülüyor…"
                : MODE_LIGHT_SEEK.equals(mode)
                    ? "Kamerayı yavaşça çevir. Ses inceldikçe ve hızlandıkça ışığa yaklaşırsın."
                        + " Bitirmek için ekrana dokun."
                    : MODE_MONEY.equals(mode)
                        ? "Banknotu düz tut, kamerayı 15–20 santimetre uzakta tut. Değer yalnız"
                            + " yazı ve renk uyuşunca söylenir; hemen denemek için ekrana dokun."
                        : MODE_QR.equals(mode)
                            ? "Karekodu kameraya tut. Bağlantılar otomatik açılmaz, yalnız sesli"
                                + " okunur."
                            : "Yazıyı kameraya tut. Metin görününce otomatik okunur; hemen okumak için"
                        + " ekrana dokun veya Ses Aç tuşuna bas.";
    hintView = ui.text(initialHint, 17, R.color.text);
    hintView.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    root.addView(hintView, ui.matchWrap(10));

    FrameLayout previewBox = new FrameLayout(this);
    previewBox.setBackgroundColor(0xFF101418);
    previewBox.setClickable(true);
    previewBox.setFocusable(true);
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
    LinearLayout.LayoutParams pvParams = new LinearLayout.LayoutParams(-1, 0, 1);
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
    torchButton.setContentDescription("Kamera flaş ışığını aç veya kapat.");

    Button voiceBtn =
        ui.button(
            root,
            "Sesli komut (Oku / Para / Karekod / Renk / Işık)",
            R.drawable.ic_volume,
            Ui.Style.OUTLINE,
            this::startVoiceCommand);
    voiceBtn.setContentDescription(
        "Kamera açıkken sesli komut ver. Oku, bu kaç lira, karekodu oku, son kullanma tarihi,"
            + " fiyat, renk, ışık, flaş veya durdur diyebilirsin.");

    Button cancel =
        ui.button(
            root,
            "İptal",
            R.drawable.ic_close,
            Ui.Style.DANGER,
            this::bargeInCancel);
    cancel.setContentDescription("Kamerayı kapat, sesi sustur ve geri dön.");
    setContentView(root);
  }

  /** Immediate 0 ms single-action barge-in cancel: stops all audio, cues, and closes camera. */
  private void bargeInCancel() {
    stopSearchFeedback();
    if (tts != null) tts.stop();
    if (audioCue != null) {
      audioCue.abandonSpeechDuckFocus();
      audioCue.cancelVibration();
    }
    if (speechRecognizer != null) speechRecognizer.cancel();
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
    if (preview.isAvailable()) {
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
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, params, "hint");
          }
        });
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
    stopSearchFeedback();
    if (tts != null) tts.stop();
    if (audioCue != null) audioCue.abandonSpeechDuckFocus();
    if (soundMonitor != null) soundMonitor.stop();
    if (speechRecognizer != null) speechRecognizer.cancel();
    closeCamera();
    stopCameraThread();
    super.onPause();
  }

  @Override
  protected void onDestroy() {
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
    if (tts != null) tts.stop();
    resumeSoundAfterVoice = soundMonitor != null && soundMonitor.isRunning();
    if (resumeSoundAfterVoice) soundMonitor.stop();
    resumeLightSeekAfterVoice = seekRunning;
    if (resumeLightSeekAfterVoice) stopLightSeek();
    voiceDispatched = false;
    if (audioCue != null) audioCue.playEarcon(AudioCuePlayer.Earcon.ACK, profile, quietMode);
    if (speechRecognizer == null) {
      speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
      speechRecognizer.setRecognitionListener(
          new RecognitionListener() {
            @Override
            public void onReadyForSpeech(Bundle params) {
              if (hintView != null)
                hintView.setText(
                    "Dinliyorum… Oku, Bu kaç lira, Karekod, SKT, Renk, Işık, Flaş veya Durdur");
            }

            @Override
            public void onBeginningOfSpeech() {}

            @Override
            public void onRmsChanged(float rmsdB) {}

            @Override
            public void onBufferReceived(byte[] buffer) {}

            @Override
            public void onEndOfSpeech() {}

            @Override
            public void onError(int error) {
              restoreConcurrentAudio();
              if (SpeechErrorHint.isSilent(error) || voiceDispatched) return;
              String hint = SpeechErrorHint.forError(error, !offlineSpeechHintGiven);
              if (SpeechErrorHint.needsOfflinePack(error)) {
                offlineSpeechHintGiven = true;
                speakHint(hint);
              } else if (hintView != null) {
                hintView.setText(hint);
              }
            }

            @Override
            public void onPartialResults(Bundle partialResults) {
              if (voiceDispatched || partialResults == null) return;
              ArrayList<String> list =
                  partialResults.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
              if (list == null || list.isEmpty()) return;
              VoiceCommandParser.Command cmd = VoiceCommandParser.parsePartial(list.get(0));
              if (cmd != VoiceCommandParser.Command.UNKNOWN) {
                voiceDispatched = true;
                if (speechRecognizer != null) speechRecognizer.cancel();
                restoreConcurrentAudio();
                applyCameraVoiceCommand(cmd);
              }
            }

            @Override
            public void onResults(Bundle results) {
              restoreConcurrentAudio();
              if (voiceDispatched || results == null) return;
              ArrayList<String> list =
                  results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
              if (list == null || list.isEmpty()) return;
              VoiceCommandParser.Command cmd = VoiceCommandParser.parse(list.get(0));
              if (cmd != VoiceCommandParser.Command.UNKNOWN) {
                voiceDispatched = true;
                applyCameraVoiceCommand(cmd);
              }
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
    speechRecognizer.startListening(intent);
  }

  private void restoreConcurrentAudio() {
    if (resumeSoundAfterVoice) {
      resumeSoundAfterVoice = false;
      if (soundMonitor != null && !finished.get() && !isDestroyed()) soundMonitor.start();
    }
    if (resumeLightSeekAfterVoice) {
      resumeLightSeekAfterVoice = false;
      if (MODE_LIGHT_SEEK.equals(mode) && !finished.get() && !isDestroyed()) startLightSeek();
    }
  }

  private void applyCameraVoiceCommand(VoiceCommandParser.Command cmd) {
    switch (cmd) {
      case INSTANT_READ:
        mode = MODE_TEXT;
        activeIntent = SmartTextAnalyzer.QuestionIntent.FULL;
        forceSnap.set(true);
        if (hintView != null) hintView.setText("Hemen okunuyor…");
        break;
      case ASK_EXPIRY:
        mode = MODE_TEXT;
        activeIntent = SmartTextAnalyzer.QuestionIntent.EXPIRY;
        forceSnap.set(true);
        if (hintView != null) hintView.setText("Son kullanma tarihi aranıyor…");
        break;
      case ASK_PRICE:
        mode = MODE_TEXT;
        activeIntent = SmartTextAnalyzer.QuestionIntent.PRICE;
        forceSnap.set(true);
        if (hintView != null) hintView.setText("Fiyat aranıyor…");
        break;
      case ASK_DOSAGE:
        mode = MODE_TEXT;
        activeIntent = SmartTextAnalyzer.QuestionIntent.DOSAGE;
        forceSnap.set(true);
        if (hintView != null) hintView.setText("Dozaj aranıyor…");
        break;
      case ASK_ALLERGEN:
        mode = MODE_TEXT;
        activeIntent = SmartTextAnalyzer.QuestionIntent.ALLERGEN;
        forceSnap.set(true);
        if (hintView != null) hintView.setText("Alerjen kontrol ediliyor…");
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
        toggleTorch();
        break;
      case STOP:
        bargeInCancel();
        break;
      default:
        break;
    }
  }

  private final TextureView.SurfaceTextureListener surfaceListener =
      new TextureView.SurfaceTextureListener() {
        @Override
        public void onSurfaceTextureAvailable(SurfaceTexture surface, int width, int height) {
          openCamera();
        }

        @Override
        public void onSurfaceTextureSizeChanged(SurfaceTexture surface, int width, int height) {}

        @Override
        public boolean onSurfaceTextureDestroyed(SurfaceTexture surface) {
          return true;
        }

        @Override
        public void onSurfaceTextureUpdated(SurfaceTexture surface) {}
      };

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
              } catch (CameraAccessException | IllegalStateException ignored) {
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
    if (!flashSupported) {
      if (hintView != null) hintView.setText("Bu telefonda flaş bulunamadı.");
      return;
    }
    autoTorchEnabled = false;
    setTorch(!torchOn, true);
  }

  /** Thread-safe torch toggle: CaptureRequest mutations are confined to {@code camHandler}. */
  private void setTorch(boolean enable, boolean announce) {
    if (!flashSupported) return;
    Handler handler = camHandler;
    if (handler == null) return;
    handler.post(
        () -> {
          if (session == null || previewRequest == null || finished.get()) return;
          torchOn = enable;
          previewRequest.set(
              CaptureRequest.FLASH_MODE,
              enable ? CaptureRequest.FLASH_MODE_TORCH : CaptureRequest.FLASH_MODE_OFF);
          try {
            session.setRepeatingRequest(previewRequest.build(), null, handler);
          } catch (CameraAccessException | IllegalStateException ignored) {
          }
          runOnUiThread(
              () -> {
                if (torchButton != null)
                  torchButton.setText(enable ? "Flaş: Açık" : "Flaş: Kapalı");
                if (announce && hintView != null)
                  hintView.setText(enable ? "Flaş açıldı." : "Flaş kapatıldı.");
              });
        });
  }

  private void onFrameAvailable(ImageReader reader) {
    Image image = null;
    try {
      image = reader.acquireLatestImage();
      if (image == null) return;
      if (finished.get() || !processing.compareAndSet(false, true)) {
        image.close();
        return;
      }
      int count = frameCount.incrementAndGet();
      Image.Plane yPlane = image.getPlanes()[0];
      byte[] yBytes = copyPlane(yPlane.getBuffer());
      LightSeeker.FrameQuality quality =
          LightSeeker.assessYPlane(yBytes, yPlane.getRowStride(), image.getWidth(), image.getHeight());
      float luma = quality.meanLuma;

      // Pre-flight lens-covered / dark / glare handling (never tamper with torch in light modes).
      if (!MODE_LIGHT.equals(mode) && !MODE_LIGHT_SEEK.equals(mode) && count >= 4) {
        if (quality.code == LightSeeker.QualityCode.COVERED
            && coveredWarned.compareAndSet(false, true)) {
          speakHint(quality.code.turkishHint);
        }
        if (quality.torchRecommended && autoTorchTried.compareAndSet(false, true)) {
          if (flashSupported && !torchOn) {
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
        byte[] u = copyPlane(planes[1].getBuffer());
        byte[] v = copyPlane(planes[2].getBuffer());
        ColorClassifier.Result res =
            ColorClassifier.classifyYuvCenter(
                yBytes,
                planes[0].getRowStride(),
                u,
                v,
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
        processMoneyFrame(image, yBytes, quality);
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
      lastOcrAt = now;

      final Image frame = image;
      final boolean snapped = snap;
      final LightSeeker.FrameQuality frameQuality = quality;
      recognizer
          .process(InputImage.fromMediaImage(frame, sensorOrientation))
          .addOnSuccessListener(
              result -> {
                if (finished.get()) return;
                String text = result.getText().trim();
                if (text.length() < 2) {
                  stableHits = 0;
                  lastCandidate = "";
                  if (snapped) {
                    String hint =
                        frameQuality.code == LightSeeker.QualityCode.COVERED
                            ? frameQuality.code.turkishHint
                            : frameQuality.meanLuma < 35f
                                ? "Ortam çok karanlık. Işığı aç veya flaşı kullan."
                                : frameQuality.code == LightSeeker.QualityCode.GLARE
                                    ? frameQuality.code.turkishHint
                                    : "Yazı görünmedi. Kâğıdı 20–30 santimetre uzakta sabit tut.";
                    speakHint(hint);
                  }
                  return;
                }
                if (snapped || textMatches(lastCandidate, text)) {
                  stableHits++;
                } else {
                  lastCandidate = text;
                  stableHits = 1;
                }
                // A banknote held up for "read" or "price": switch to the fused money reader
                // instead of reading the note's legal text aloud.
                if ((activeIntent == SmartTextAnalyzer.QuestionIntent.FULL
                        || activeIntent == SmartTextAnalyzer.QuestionIntent.PRICE)
                    && BanknoteRecognizer.looksLikeBanknote(text)) {
                  switchToMoney("Banknot görüldü, değeri kontrol ediliyor…");
                  return;
                }
                // Crisp multi-word text locks on the very first clean frame (~350 ms faster).
                boolean fastClearLock = text.length() >= 18 && text.contains(" ");
                if (snapped || fastClearLock || stableHits >= 2) {
                  String speech =
                      activeIntent != SmartTextAnalyzer.QuestionIntent.FULL
                          ? SmartTextAnalyzer.answerQuestion(
                              text, activeIntent, profile, LocalDate.now())
                          : SmartTextAnalyzer.formatForSpeech(text, smartMode);
                  completeWith(
                      MODE_TEXT, text, speech.isEmpty() ? text : speech, frameQuality.lightLevel);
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
  private void processMoneyFrame(Image image, byte[] yBytes, LightSeeker.FrameQuality quality) {
    final boolean snapped = forceSnap.getAndSet(false);
    if (!admitThrottled(image, quality, snapped)) return;
    Image.Plane[] planes = image.getPlanes();
    byte[] u = copyPlane(planes[1].getBuffer());
    byte[] v = copyPlane(planes[2].getBuffer());
    final BanknoteRecognizer.HueSignature hue =
        BanknoteRecognizer.HueSignature.fromRgb(
            ColorClassifier.yuvCenterSamples(
                yBytes,
                planes[0].getRowStride(),
                u,
                v,
                planes[1].getRowStride(),
                planes[1].getPixelStride(),
                image.getWidth(),
                image.getHeight(),
                0.5f));
    final Image frame = image;
    final LightSeeker.Level light = quality.lightLevel;
    recognizer
        .process(InputImage.fromMediaImage(frame, sensorOrientation))
        .addOnSuccessListener(
            result -> {
              if (finished.get() || !MODE_MONEY.equals(mode)) return;
              BanknoteRecognizer.Result r = BanknoteRecognizer.recognize(result.getText(), hue);
              long frameAt = SystemClock.elapsedRealtime();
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

  /** Camera thread: bundled ML Kit QR model, first readable code wins; nothing is opened. */
  private void processQrFrame(Image image, LightSeeker.FrameQuality quality) {
    final boolean snapped = forceSnap.getAndSet(false);
    if (!admitThrottled(image, quality, snapped)) return;
    if (qrScanner == null) {
      qrScanner =
          BarcodeScanning.getClient(
              new BarcodeScannerOptions.Builder().setBarcodeFormats(Barcode.FORMAT_QR_CODE).build());
    }
    final Image frame = image;
    final LightSeeker.Level light = quality.lightLevel;
    qrScanner
        .process(InputImage.fromMediaImage(frame, sensorOrientation))
        .addOnSuccessListener(
            codes -> {
              if (finished.get() || !MODE_QR.equals(mode)) return;
              for (Barcode code : codes) {
                String raw = code.getRawValue();
                if (raw != null && !raw.trim().isEmpty()) {
                  // Only the redacted payload leaves the scanner: a Wi-Fi password or a 2FA
                  // seed must never reach the screen, TalkBack, the recent list or a summary.
                  completeWith(
                      MODE_QR, QrContent.redact(raw), QrContent.describe(raw).speech, light);
                  return;
                }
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

  private static boolean textMatches(String a, String b) {
    if (a == null || b == null || a.isEmpty() || b.isEmpty()) return false;
    String na = a.toLowerCase(Locale.ROOT).replaceAll("\\s+", " ").trim();
    String nb = b.toLowerCase(Locale.ROOT).replaceAll("\\s+", " ").trim();
    if (na.equals(nb)) return true;
    int minLen = Math.min(na.length(), nb.length());
    int maxLen = Math.max(na.length(), nb.length());
    if (minLen < 4 || maxLen > minLen * 1.45) return false;
    int prefix = Math.min(12, minLen);
    return na.substring(0, prefix).equals(nb.substring(0, prefix));
  }

  private static byte[] copyPlane(ByteBuffer buf) {
    ByteBuffer dup = buf.duplicate();
    dup.rewind();
    byte[] out = new byte[dup.remaining()];
    dup.get(out);
    return out;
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

  private void completeWith(String kind, String text, String speech, LightSeeker.Level lightLevel) {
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
          Intent out = new Intent();
          out.putExtra(EXTRA_RESULT_KIND, kind);
          out.putExtra(EXTRA_RESULT_TEXT, text);
          out.putExtra(EXTRA_RESULT_SPEECH, speech);
          if (lightLevel != null) out.putExtra(EXTRA_RESULT_LIGHT_LEVEL, lightLevel.name());
          setResult(RESULT_OK, out);
          finish();
        });
  }

  private void failAndClose() {
    if (!finished.compareAndSet(false, true)) return;
    runOnUiThread(
        () -> {
          setResult(RESULT_CANCELED);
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
