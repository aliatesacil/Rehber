package org.rehber.bileklik;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.*;
import android.bluetooth.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.Icon;
import android.location.*;
import android.net.Uri;
import android.os.*;
import android.provider.MediaStore;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.telephony.SmsManager;
import android.telephony.TelephonyManager;
import android.text.InputType;
import android.view.*;
import android.view.accessibility.AccessibilityManager;
import android.widget.*;
import androidx.core.content.ContextCompat;
import androidx.core.content.FileProvider;
import androidx.exifinterface.media.ExifInterface;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.*;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import java.io.*;
import java.time.LocalDate;
import java.time.LocalTime;
import java.util.*;
import org.json.*;

@SuppressLint("SetTextI18n")
public final class MainActivity extends Activity implements BleLink.Listener, LocationListener {
  private final Handler handler = new Handler(Looper.getMainLooper());
  /** File decoding and parsing never run on the main thread. */
  private final java.util.concurrent.ExecutorService io =
      java.util.concurrent.Executors.newSingleThreadExecutor();
  private BleLink ble;
  private UsbRouteLink usbRoute;
  private TextToSpeech tts;
  private TextRecognizer recognizer;
  private LocationManager locations;
  private Ui ui;
  private TextView status, link, batteryChip, modeChip, gpsChip, memoryChip, navChip, routeInfo,
      readText, recorderInfo;
  private Button speedButton, smartModeButton, quickConnectButton, recordToggleButton;
  private LinearLayout soundMonitorTile, quietModeTile;
  private TextView soundMonitorLabel, quietModeLabel;
  private SoundAlertMonitor soundMonitor;
  private SpeechRecognizer speechRecognizer;
  private AudioCuePlayer audioCue;
  private int pendingAudioAction = 0; // 0 = voice command, 1 = sound monitor
  private boolean soundMonitorDesired = false;
  private boolean resumeSoundAfterVoice = false;
  private boolean voiceDispatched = false;
  private boolean quietMode = false;
  private boolean temporarySlowSpeech = false;
  private LinearLayout devices, recentList;
  private TextView deviceState;
  private final ArrayList<String> recent = new ArrayList<>();
  private String lastRead = "";
  private String lastRawRead = "";
  private String lastBleAddress = "";
  private String pendingInstantMode = InstantReadActivity.MODE_TEXT;
  private SmartTextAnalyzer.QuestionIntent pendingInstantIntent =
      SmartTextAnalyzer.QuestionIntent.FULL;
  private LightSeeker.Level cachedLightLevel = null;
  private long cachedLightAtMs = 0L;
  private int lastWearFitCode = Protocol.FIT_UNKNOWN;
  private double fixLat = Double.NaN, fixLon = Double.NaN;
  private double recLat = Double.NaN, recLon = Double.NaN;
  private float recAcc = Float.NaN;
  private ProgressBar ocrProgress;
  private boolean visible = false,
      ttsReady = false,
      armed = false,
      usb = false,
      seenTelemetry = false,
      low = true,
      navigating = false,
      recording = false,
      smartMode = true,
      ocrBusy = false,
      hold = false;
  private UserProfile profile = UserProfile.STANDARD;
  private Button profileButton;
  private int lastBatteryMv = 0;
  private WaitCoach waitCoach = new WaitCoach();
  private WaitCoach.Task waitTask = WaitCoach.Task.ANSWER;
  private int whereRequest = 0;
  private final Runnable waitPoll =
      new Runnable() {
        @Override
        public void run() {
          if (!waitCoach.isActive()) return;
          WaitCoach.Cue cue = waitCoach.poll(SystemClock.elapsedRealtime());
          if (cue == WaitCoach.Cue.TICK) waitTick();
          else if (WaitCoach.isSpoken(cue)) say(WaitCoach.phrase(cue, waitTask, profile));
          if (cue == WaitCoach.Cue.TIMEOUT) {
            whereRequest++;
            return;
          }
          handler.postDelayed(this, 100);
        }
      };
  private static final float[] SPEECH_RATES = {0.85f, 1.0f, 1.35f, 1.75f};
  private static final String[] SPEECH_RATE_LABELS = {"Yavaş", "Normal", "Hızlı", "Çok hızlı"};
  private int speechRateIndex = 1;
  private final RouteRecorder recorder = new RouteRecorder();
  private final WearGuide wearGuide = new WearGuide();
  private String lastSpeech = "Henüz okunmuş metin yok.", lastHold = "";
  private long lastGps = 0, lastHoldTime = 0;
  private List<Navigation.Point> route;
  private Navigation navigation;
  private final Set<String> found = new HashSet<>();
  private File photo;
  private Uri photoUri;
  private Bitmap ocrBitmap;
  private static final int PERMS = 10,
      CAPTURE = 11,
      IMAGE = 12,
      ROUTE = 13,
      LIGHT = 14,
      INSTANT_READ = 15,
      CAMERA_PERM = 16,
      COLOR_CAPTURE = 17,
      AUDIO_PERM = 18,
      SMS_PERM = 19;

  // Emergency SMS flow: decisions in EmergencyPlan, Android plumbing below.
  private static final String ACTION_SOS_SENT = "org.rehber.bileklik.SOS_SMS_SENT";
  private static final String SOS_CHANNEL_ID = "rehber_emergency";
  private static final int SOS_NOTIFICATION_ID = 112;
  private EmergencyContactStore emergencyContacts;
  /** Persisted in {@link EmergencyContactStore}, so recreating the activity does not reset it. */
  private EmergencyPlan.Gate sosGate;
  /** Token of the provisional gate record for the SMS batch in {@link #sosDelivery}. */
  private long sosGateToken = Long.MIN_VALUE;
  private EmergencyPlan.Reason pendingSosReason = EmergencyPlan.Reason.MANUAL_SOS;
  private EmergencyPlan.Session sosSession;
  private AlertDialog sosDialog, contactsDialog;
  private TextView sosMessageView;
  private EmergencyPlan.Fix sosFix;
  private LocationListener sosLocationListener;
  private EmergencyPlan.Delivery sosDelivery;
  private BroadcastReceiver smsSentReceiver;
  private int sosBatch = 0;
  private String lastSosMessage = "";
  private String pendingSosMessage;
  private boolean captureContactByVoice = false;
  private boolean offlineSpeechHintGiven = false;
  private final Runnable sosTick =
      new Runnable() {
        @Override
        public void run() {
          EmergencyPlan.Session s = sosSession;
          if (s == null || !s.isActive()) return;
          long now = SystemClock.elapsedRealtime();
          if (s.due(now)) {
            dispatchEmergency();
            return;
          }
          if (sosMessageView != null) sosMessageView.setText(sosCountdownText(s.secondsLeft(now)));
          if (audioCue != null) audioCue.vibrateTap(60L, profile);
          handler.postDelayed(this, 1000);
        }
      };
  private final Runnable sosReportTimeout = () -> reportDelivery(true);

  @Override
  public void onCreate(Bundle saved) {
    super.onCreate(saved);
    SharedPreferences prefs = getSharedPreferences("rehber_prefs", MODE_PRIVATE);
    speechRateIndex = Math.max(0, Math.min(SPEECH_RATES.length - 1, prefs.getInt("speech_rate_idx", 1)));
    smartMode = prefs.getBoolean("smart_read_mode", true);
    quietMode = prefs.getBoolean("quiet_mode", false);
    profile = UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
    waitCoach = new WaitCoach(profile.waitTiming());
    wearGuide.setProfile(profile);
    lastBleAddress = prefs.getString("last_ble_address", "");
    audioCue = new AudioCuePlayer(this);
    emergencyContacts = new EmergencyContactStore(this);
    sosGate = emergencyContacts.loadGate(bootId(), SystemClock.elapsedRealtime());
    buildUi(saved);
    ble = new BleLink(this, this);
    usbRoute = new UsbRouteLink(this, text -> { if (visible) say(text); else status.setText(text); });
    soundMonitor =
        new SoundAlertMonitor(
            new SoundAlertMonitor.Callback() {
              @Override
              public boolean isTtsSpeaking() {
                return tts != null && tts.isSpeaking();
              }

              @Override
              public void onSoundAlert(SoundAlertDetector.Alert alert) {
                if (!visible || isDestroyed()) return;
                if (ble != null && ble.isReady() && armed && !usb && !low && alert.bleCue >= 0) {
                  ble.send(alert.bleCue);
                }
                if (alert == SoundAlertDetector.Alert.DOORBELL) say(alert.turkishMessage);
                else sayUrgent(alert.turkishMessage);
              }
            });
    locations = getSystemService(LocationManager.class);
    recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
    // Pre-warm ML Kit model asynchronously so the very first scan avoids cold-load lag (~400-800 ms).
    io.execute(
        () -> {
          Bitmap warm = null;
          try {
            warm = Bitmap.createBitmap(32, 32, Bitmap.Config.ARGB_8888);
            final Bitmap ref = warm;
            recognizer
                .process(InputImage.fromBitmap(ref, 0))
                .addOnCompleteListener(t -> ref.recycle());
          } catch (RuntimeException ignored) {
            if (warm != null) warm.recycle();
          }
        });
    tts =
        new TextToSpeech(
            this,
            result -> {
              if (result == TextToSpeech.SUCCESS) {
                int lang = tts.setLanguage(new Locale("tr", "TR"));
                ttsReady =
                    lang != TextToSpeech.LANG_MISSING_DATA
                        && lang != TextToSpeech.LANG_NOT_SUPPORTED;
                if (ttsReady) {
                  tts.setSpeechRate(SPEECH_RATES[speechRateIndex]);
                  tts.setOnUtteranceProgressListener(
                      new UtteranceProgressListener() {
                        @Override
                        public void onStart(String utteranceId) {}

                        @Override
                        public void onDone(String utteranceId) {
                          if (utteranceId != null && utteranceId.endsWith("-last")) {
                            if (audioCue != null) audioCue.abandonSpeechDuckFocus();
                            if (temporarySlowSpeech) {
                              temporarySlowSpeech = false;
                              runOnUiThread(
                                  () -> {
                                    if (tts != null && ttsReady)
                                      tts.setSpeechRate(SPEECH_RATES[speechRateIndex]);
                                  });
                            }
                          }
                        }

                        @Override
                        public void onError(String utteranceId) {
                          if (audioCue != null) audioCue.abandonSpeechDuckFocus();
                          restoreSpeechRateIfSlow();
                        }

                        @Override
                        public void onStop(String utteranceId, boolean interrupted) {
                          if (audioCue != null) audioCue.abandonSpeechDuckFocus();
                          restoreSpeechRateIfSlow();
                        }
                      });
                }
                if (!ttsReady)
                  status.setText(
                      "Türkçe ses paketi bulunamadı. Telefonun metin okuma ayarlarından yükle.");
              }
            });
    if (saved != null && saved.getString("photo") != null) {
      photo = new File(saved.getString("photo"));
      photoUri = FileProvider.getUriForFile(this, getPackageName() + ".files", photo);
    }
  }

  private TextView chipView(LinearLayout parent) {
    TextView c = ui.chip();
    c.setVisibility(View.GONE);
    parent.addView(c, ui.wrap(8));
    return c;
  }

  /** Compact fixed header: brand, live connection badge and the last status (a live region). */
  private View header() {
    LinearLayout hero = ui.column();
    hero.setBackground(ui.heroBackground(28));

    LinearLayout top = ui.row();
    ImageView mark = new ImageView(this);
    mark.setImageResource(R.drawable.ic_watch);
    mark.setImageTintList(ColorStateList.valueOf(ui.color(R.color.on_hero)));
    mark.setBackground(ui.rounded(ui.color(R.color.glass), ui.color(R.color.glass_stroke), 14));
    mark.setPadding(ui.dp(8), ui.dp(8), ui.dp(8), ui.dp(8));
    mark.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    top.addView(mark, new LinearLayout.LayoutParams(ui.dp(38), ui.dp(38)));

    TextView name = ui.text("REHBER", 16, R.color.on_hero);
    name.setTypeface(ui.black);
    name.setLetterSpacing(0.14f);
    LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(0, -2, 1);
    ip.setMarginStart(ui.dp(12));
    top.addView(name, ip);

    link = ui.chip();
    link.setTextSize(15);
    ui.chip(link, "Bağlı değil", Ui.Tone.NEUTRAL);
    top.addView(link, new LinearLayout.LayoutParams(-2, -2));
    hero.addView(top);

    LinearLayout statusPanel = ui.column();
    // Rounded rectangle, not a pill: status messages often wrap to two or three lines.
    statusPanel.setPadding(ui.dp(14), ui.dp(10), ui.dp(14), ui.dp(12));
    if (Build.VERSION.SDK_INT >= 28) statusPanel.setScreenReaderFocusable(true);
    TextView statusLabel = ui.label("SON DURUM");
    statusLabel.setTextColor(ui.color(R.color.on_hero_muted));
    statusPanel.addView(statusLabel);
    status = ui.text("Bilekliğine bağlanarak başla.", 17, R.color.on_hero);
    status.setTypeface(ui.medium);
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    statusPanel.addView(status, ui.matchWrap(4));
    // Tap to hear it again (like Soundscape's "My Location"): no separate repeat button needed.
    statusPanel.setBackground(
        ui.pressableLight(
            ui.rounded(ui.color(R.color.glass), ui.color(R.color.glass_stroke), Ui.R_SMALL),
            Ui.R_SMALL));
    statusPanel.setClickable(true);
    statusPanel.setFocusable(true);
    statusPanel.setAccessibilityDelegate(
        new View.AccessibilityDelegate() {
          @Override
          public void onInitializeAccessibilityNodeInfo(
              View host, android.view.accessibility.AccessibilityNodeInfo info) {
            super.onInitializeAccessibilityNodeInfo(host, info);
            info.addAction(
                new android.view.accessibility.AccessibilityNodeInfo.AccessibilityAction(
                    android.view.accessibility.AccessibilityNodeInfo.ACTION_CLICK,
                    "yeniden dinle"));
          }
        });
    Ui.onTap(
        statusPanel,
        () -> {
          if (tts != null && tts.isSpeaking()) {
            bargeInStopSpeechAndWait();
          } else {
            speak(status.getText().toString(), false);
          }
        });
    TextView hint = ui.text("Dokun: dinle veya sustur", 13, R.color.on_hero_muted);
    hint.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    statusPanel.addView(hint, ui.matchWrap(4));
    hero.addView(statusPanel, ui.matchWrap(12));
    return hero;
  }

  private static final int TAB_READ = 0, TAB_BRACELET = 1, TAB_ROUTE = 2;
  private final View[] pages = new View[3];
  private LinearLayout tabs;
  private int tab = TAB_READ;

  private View headerView;
  private final LinearLayout[] pageContent = new LinearLayout[3];
  private int headerHeight, insetLeft, insetRight;

  private void selectTab(int index) {
    tab = index;
    for (int i = 0; i < pages.length; i++)
      pages[i].setVisibility(i == index ? View.VISIBLE : View.GONE);
    ui.selectTab(tabs, index);
    syncHeader();
  }

  /** The header slides up with the visible page's content and returns when scrolled back. */
  private void syncHeader() {
    if (headerView == null || pages[tab] == null) return;
    headerView.setTranslationY(-Math.min(pages[tab].getScrollY(), headerHeight));
  }

  /** Pages start below the header; their top padding follows the header's measured height. */
  private void applyPagePadding() {
    for (LinearLayout p : pageContent)
      if (p != null)
        p.setPadding(
            ui.dp(16) + insetLeft, headerHeight + ui.dp(12), ui.dp(16) + insetRight, ui.dp(24));
  }

  /** One scrolling page per tab; content padding follows the window insets. */
  private LinearLayout page(FrameLayout host, int index) {
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.setClipToPadding(false);
    scroll.setVerticalScrollBarEnabled(false);
    LinearLayout content = ui.column();
    content.setClipChildren(false);
    content.setClipToPadding(false);
    content.setPadding(ui.dp(16), ui.dp(8), ui.dp(16), ui.dp(24));
    scroll.addView(content);
    scroll.setOnScrollChangeListener(
        (v, x, y, oldX, oldY) -> {
          if (v == pages[tab]) syncHeader();
        });
    host.addView(scroll, new FrameLayout.LayoutParams(-1, -1));
    pages[index] = scroll;
    pageContent[index] = content;
    return content;
  }

  /** Read tab: instant live camera reader first, quick color/light tools, then text and replay. */
  private void buildReadPage(LinearLayout root) {
    ui.heroAction(
        root,
        "Hızlı oku (Canlı)",
        "Kamera hemen açılır, yazıyı görünce otomatik okur",
        R.drawable.ic_camera,
        () -> launchInstant(InstantReadActivity.MODE_TEXT));
    ui.tileRow(
        root,
        ui.squareButton(
            "Renk tanı", R.drawable.ic_image, 88, 30, () -> launchInstant(InstantReadActivity.MODE_COLOR)),
        ui.squareButton(
            "Işık ölç", R.drawable.ic_camera, 88, 30, () -> launchInstant(InstantReadActivity.MODE_LIGHT)));
    soundMonitorTile =
        ui.squareButton(
            "Çevre sesi: Kapalı", R.drawable.ic_warning, 88, 28, this::toggleSoundMonitor);
    soundMonitorLabel = (TextView) soundMonitorTile.getChildAt(1);
    updateSoundMonitorUi(false);
    ui.tileRow(
        root,
        ui.squareButton("Sesli komut", R.drawable.ic_volume, 88, 28, this::requestVoiceCommand),
        soundMonitorTile);
    ui.tileRow(
        root,
        ui.squareButton("Saat ve pil", R.drawable.ic_info, 88, 28, this::speakStatusNow),
        ui.squareButton(
            "Işığı bul", R.drawable.ic_image, 88, 28,
            () -> launchInstant(InstantReadActivity.MODE_LIGHT_SEEK)));
    quietModeTile =
        ui.squareButton(
            quietMode ? "Sessiz mod: Açık" : "Sessiz mod: Kapalı",
            R.drawable.ic_vibration,
            88,
            28,
            this::toggleQuietMode);
    quietModeLabel = (TextView) quietModeTile.getChildAt(1);
    updateQuietModeUi();
    ui.tileRow(
        root,
        ui.squareButton("Sessiz saat", R.drawable.ic_watch, 88, 28, this::triggerSilentClock),
        quietModeTile);
    ui.tileRow(
        root,
        ui.squareButton(
            "Para tanı", R.drawable.ic_camera, 88, 28,
            () -> launchInstant(InstantReadActivity.MODE_MONEY)),
        ui.squareButton(
            "Karekod oku", R.drawable.ic_image, 88, 28,
            () -> launchInstant(InstantReadActivity.MODE_QR)));
    ui.listAction(
        root,
        "Acil yardım",
        "Acil kişilere konumunla SMS; kişi yoksa paylaşım ekranı (yaşlı/çocukta onaylı)",
        R.drawable.ic_warning,
        Ui.Tone.WARN,
        this::requestCaregiverSos);
    ui.listAction(
        root,
        "Acil kişiler",
        "En fazla 3 cep numarası: ekle, sil, sesli dinle",
        R.drawable.ic_share,
        Ui.Tone.NEUTRAL,
        this::showEmergencyContactsDialog);
    ui.listAction(
        root,
        "112'yi ara",
        "Numara tuşlanır; aramayı sen başlatırsın",
        R.drawable.ic_warning,
        Ui.Tone.BAD,
        this::dialEmergency);
    ui.listAction(
        root,
        "Fotoğraf çek (Klasik)",
        "Sistem kamerasıyla tek kare çek ve oku",
        R.drawable.ic_camera,
        Ui.Tone.NEUTRAL,
        this::capture);
    ui.listAction(
        root,
        "Fotoğraftan oku",
        "Galeriden bir fotoğraf seç",
        R.drawable.ic_image,
        Ui.Tone.NEUTRAL,
        () -> openDocument("image/*", IMAGE));

    LinearLayout reader = ui.column();
    reader.setBackground(ui.readerBackground());
    reader.setPadding(ui.dp(24), ui.dp(16), ui.dp(18), ui.dp(18));
    LinearLayout readerHead = ui.row();
    ImageView readerIcon = new ImageView(this);
    readerIcon.setImageResource(R.drawable.ic_volume);
    readerIcon.setImageTintList(ColorStateList.valueOf(ui.color(R.color.primary_text)));
    readerIcon.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    readerHead.addView(readerIcon, new LinearLayout.LayoutParams(ui.dp(20), ui.dp(20)));
    TextView resultLabel = ui.label("OKUNAN METİN");
    Ui.markHeading(resultLabel);
    LinearLayout.LayoutParams rl = new LinearLayout.LayoutParams(0, -2, 1);
    rl.setMarginStart(ui.dp(8));
    readerHead.addView(resultLabel, rl);
    reader.addView(readerHead);
    ocrProgress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
    ocrProgress.setIndeterminate(true);
    ocrProgress.setIndeterminateTintList(ColorStateList.valueOf(ui.color(R.color.primary)));
    ocrProgress.setVisibility(View.GONE);
    ocrProgress.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    reader.addView(ocrProgress, ui.matchWrap(8));
    readText = ui.text("Okunan metin burada görünecek.", 21, R.color.text_muted);
    readText.setTextIsSelectable(true);
    readText.setMinHeight(ui.dp(64));
    reader.addView(readText, ui.matchWrap(10));
    root.addView(reader, ui.matchWrap(20));

    // Result actions under the text, as in Lookout / Envision result screens.
    ui.tileRow(
        root,
        ui.squareButton("Tekrar dinle", R.drawable.ic_replay, 92, 32, this::replayRead),
        ui.squareButton("Paylaş", R.drawable.ic_share, 92, 32, this::shareRead));
    speedButton =
        ui.button(
            root,
            speechRateLabel(),
            R.drawable.ic_volume,
            Ui.Style.OUTLINE,
            this::cycleSpeechRate);
    speedButton.setContentDescription("Konuşma hızını değiştir. " + speechRateLabel());
    smartModeButton =
        ui.button(
            root,
            smartModeLabel(),
            R.drawable.ic_info,
            Ui.Style.OUTLINE,
            this::toggleSmartMode);
    smartModeButton.setContentDescription("Akıllı özet okuma modunu değiştir. " + smartModeLabel());
    profileButton =
        ui.button(root, profileLabel(), R.drawable.ic_info, Ui.Style.OUTLINE, this::cycleProfile);
    profileButton.setContentDescription("Kullanım profilini değiştir. " + profileLabel());

    // Recent reads (Lookout "Recent"): kept in memory only, gone when the app closes.
    ui.section(root, "SON OKUNANLAR");
    recentList = ui.column();
    root.addView(recentList, ui.matchWrap(0));
    renderRecent();

    ui.section(root, "DİĞER");
    ui.listAction(
        root,
        "Telefonsuz yazı okumayı kur",
        "eSIM ile bileklikten doğrudan okuma",
        R.drawable.ic_cellular,
        Ui.Tone.INFO,
        () -> startActivity(new Intent(this, CellularSetupActivity.class)));
    ui.note(
        root,
        "Fotoğraflar yalnız bu telefonda, geçici olarak işlenir.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);
  }

  private void replayRead() {
    if (lastRead.isEmpty()) say("Henüz okunmuş metin yok. Önce kamerayla oku.");
    else speak(lastRead);
  }

  /** Hands the read text to an app the user picks; nothing is sent without that choice. */
  private void shareRead() {
    if (lastRead.isEmpty()) {
      say("Paylaşılacak metin yok. Önce kamerayla oku.");
      return;
    }
    Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain");
    send.putExtra(Intent.EXTRA_TEXT, lastRead);
    try {
      startActivity(Intent.createChooser(send, "Metni paylaş"));
    } catch (ActivityNotFoundException e) {
      say("Paylaşacak uygulama bulunamadı.");
    }
  }

  private void addRecent(String text) {
    recent.remove(text);
    recent.add(0, text);
    while (recent.size() > 3) recent.remove(recent.size() - 1);
    renderRecent();
  }

  private void renderRecent() {
    recentList.removeAllViews();
    if (recent.isEmpty()) {
      ui.note(
          recentList,
          "Okuduğun metinler burada listelenir. Uygulama kapanınca silinir.",
          R.drawable.ic_info,
          Ui.Tone.NEUTRAL);
      return;
    }
    for (String text : recent) {
      String one = text.replaceAll("\\s+", " ").trim();
      String title = one.length() > 42 ? one.substring(0, 40).trim() + "…" : one;
      View row =
          ui.listAction(
              recentList, title, "Dokun, yeniden dinle", R.drawable.ic_volume, Ui.Tone.NEUTRAL,
              () -> {
                lastRawRead = text;
                lastRead = text;
                readText.setText(text);
                readText.setTextColor(ui.color(R.color.text));
                speak(text, false);
              });
      row.setContentDescription(one + ". Yeniden dinle.");
    }
  }

  /** Bracelet tab: status at a glance, connect, then feel the cues. */
  private void buildBraceletPage(LinearLayout root) {
    LinearLayout bracelet = ui.card(root);
    ((LinearLayout.LayoutParams) bracelet.getLayoutParams()).topMargin = ui.dp(4);
    // Wearable companion style: the device itself first, its state right under it.
    LinearLayout device = ui.column();
    device.setGravity(Gravity.CENTER_HORIZONTAL);
    ImageView watch =
        ui.badge(R.drawable.ic_watch, ui.color(R.color.surface_variant), ui.color(R.color.text),
            80, 40);
    device.addView(watch);
    TextView deviceName = ui.heading("Rehber bileklik", 22);
    deviceName.setGravity(Gravity.CENTER);
    device.addView(deviceName, ui.wrap(12));
    deviceState = ui.chip();
    deviceState.setTextSize(16);
    ui.chip(deviceState, "Bağlı değil", Ui.Tone.NEUTRAL);
    device.addView(deviceState, ui.wrap(8));
    bracelet.addView(device, ui.matchWrap(4));
    TextView[] stats = ui.statGrid(bracelet, "PİL", "MOD", "GPS", "ROTA HAFIZASI");
    batteryChip = stats[0];
    modeChip = stats[1];
    gpsChip = stats[2];
    memoryChip = stats[3];
    quickConnectButton =
        ui.button(
            bracelet,
            "Son bilekliğe hızlı bağlan",
            R.drawable.ic_watch,
            Ui.Style.PRIMARY,
            () ->
                withPermissions(
                    () -> {
                      if (lastBleAddress.isEmpty()) say("Kayıtlı bileklik yok. Önce bul ve bağlan.");
                      else ble.connectAddress(lastBleAddress);
                    }));
    quickConnectButton.setVisibility(lastBleAddress.isEmpty() ? View.GONE : View.VISIBLE);
    ui.button(
        bracelet,
        "Bilekliği bul ve bağlan",
        R.drawable.ic_bluetooth,
        Ui.Style.OUTLINE,
        () ->
            withPermissions(
                () -> {
                  found.clear();
                  devices.removeAllViews();
                  ble.scan();
                }));
    devices = ui.column();
    bracelet.addView(devices);

    LinearLayout cues = ui.card(root);
    ui.cardTitle(
        cues, R.drawable.ic_vibration, "Titreşimi dene", "Tüm yön işaretlerini yürüyüş öncesi tanı.");
    ui.tileRow(
        cues,
        ui.squareButton("Sol", R.drawable.ic_left, () -> testCue(Protocol.LEFT)),
        ui.squareButton("Sağ", R.drawable.ic_right, () -> testCue(Protocol.RIGHT)));
    ui.tileRow(
        cues,
        ui.squareButton("Düz", R.drawable.ic_navigation, () -> testCue(Protocol.STRAIGHT)),
        ui.squareButton("Varış", R.drawable.ic_gps, () -> testCue(Protocol.ARRIVED)));
    ui.button(
        cues,
        "Bilekliğimi titreştir",
        R.drawable.ic_vibration,
        Ui.Style.OUTLINE,
        () -> testCue(Protocol.FIND));

    // Eyes-free wear guide: the right spot and tightness is what makes the band "not felt".
    LinearLayout comfort = ui.card(root);
    ui.cardTitle(
        comfort,
        R.drawable.ic_watch,
        "Takma ve konfor",
        "Doğru yer ve sıkılıkta bileklik kolda hissedilmez. Adım adım dinle.");
    ui.tileRow(
        comfort,
        ui.squareButton("Sonraki adım", R.drawable.ic_chevron, () -> say(wearGuide.next())),
        ui.squareButton("Tekrarla", R.drawable.ic_replay, () -> say(wearGuide.repeat())));
  }

  /** Route tab: safety first, then choose a route and follow it by phone or on the bracelet. */
  private void buildRoutePage(LinearLayout root) {
    ui.note(
        root,
        "Deneysel yardımcı. Bastonunu kullanmaya devam et; bu cihaz engel veya güvenli geçiş"
            + " algılamaz.",
        R.drawable.ic_warning,
        Ui.Tone.WARN);

    LinearLayout pick = ui.card(root);
    ui.cardTitle(
        pick, R.drawable.ic_folder, "1. Rotayı seç", "Önceden yürünerek kontrol edilmiş rota.");
    routeInfo =
        ui.note(
            pick,
            "Henüz rota seçilmedi. GPS hassas yön veya güvenli yol garantisi vermez.",
            R.drawable.ic_file,
            Ui.Tone.NEUTRAL);
    ui.button(pick, "Rota dosyası seç", R.drawable.ic_folder, Ui.Style.OUTLINE,
        () -> openDocument("*/*", ROUTE));

    LinearLayout phone = ui.card(root);
    ui.cardTitle(
        phone,
        R.drawable.ic_navigation,
        "2. Telefonla takip et",
        "Telefon GPS’i yönü bilekliğe titreşimle bildirir.");
    navChip = chipView(phone);
    ui.chip(navChip, "Rota takibi açık • ekran açık kalmalı", Ui.Tone.OK);
    ui.button(
        phone,
        "Rota takibini başlat",
        R.drawable.ic_navigation,
        Ui.Style.PRIMARY,
        () -> withPermissions(this::startNavigation));
    // Soundscape-style "tap to hear" buttons: ask the route instead of waiting for it.
    ui.tileRow(
        phone,
        ui.squareButton("Sıradaki adım", R.drawable.ic_navigation, 92, 32,
            () -> say(nextStep())),
        ui.squareButton("Kalan yol", R.drawable.ic_gps, 92, 32, () -> say(remaining())));
    ui.button(
        phone,
        "Neredeyim? / Konumu paylaş",
        R.drawable.ic_share,
        Ui.Style.OUTLINE,
        () -> withPermissions(this::shareCurrentLocation));
    ui.note(
        phone,
        "Ekrandan ayrılınca veya kamera açılınca takip durur.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);

    LinearLayout standalone = ui.card(root);
    ui.cardTitle(
        standalone,
        R.drawable.ic_gps,
        "Ya da bileklikle takip et",
        "Kameralı bağımsız model; telefon kapalıyken de sürer.");
    ui.button(standalone, "Rotayı kabloyla kaydet", R.drawable.ic_usb, Ui.Style.OUTLINE,
        this::uploadUsbRoute);
    ui.button(
        standalone,
        "USB aktarımını iptal et",
        R.drawable.ic_close,
        Ui.Style.DANGER_OUTLINE,
        () -> {
          usbRoute.cancel();
          say("Aktarım iptal istendi. READ düğmesini bırak; kayıt sonucu doğrulanmadan kullanma.");
        });
    ui.steps(
        standalone,
        "Rotayı “Rotayı kabloyla kaydet” ile USB veri bağlantısı üzerinden kaydet.",
        "Kabloyu çıkar, READ düğmesini en az 3 saniye basılı tut.",
        "İki kısa sol titreşim, başlatma isteğinin alındığını bildirir; yön göstermez.",
        "Durdurmak için STOP düğmesine bas.");
    ui.note(
        standalone,
        "Konum ve hareket yönü hazır olmadan yön işareti verilmez. Bluetooth düğmeleri telefon"
            + " destekli önceki modele aittir.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);

    LinearLayout recCard = ui.card(root);
    ui.cardTitle(
        recCard,
        R.drawable.ic_save,
        "Yeni rota kaydet (Refakatçiyle)",
        "Yürürken 25–200 metre aralıkla nokta ekle, hemen kullan veya paylaş.");
    recorderInfo =
        ui.note(
            recCard,
            "Kayıt kapalı. Kayıtlı nokta: 0.",
            R.drawable.ic_gps,
            Ui.Tone.NEUTRAL);
    recordToggleButton =
        ui.button(
            recCard,
            "Rota kaydını başlat",
            R.drawable.ic_gps,
            Ui.Style.PRIMARY,
            this::toggleRecording);
    ui.tileRow(
        recCard,
        ui.squareButton("Nokta: Sol", R.drawable.ic_left, 88, 28, () -> recordPoint(Protocol.LEFT)),
        ui.squareButton("Nokta: Sağ", R.drawable.ic_right, 88, 28, () -> recordPoint(Protocol.RIGHT)));
    ui.tileRow(
        recCard,
        ui.squareButton(
            "Nokta: Düz", R.drawable.ic_navigation, 88, 28, () -> recordPoint(Protocol.STRAIGHT)),
        ui.squareButton(
            "Nokta: Varış", R.drawable.ic_gps, 88, 28, () -> recordPoint(Protocol.ARRIVED)));
    ui.tileRow(
        recCard,
        ui.squareButton("Sonu geri al", R.drawable.ic_delete, 88, 28, this::undoRecordedPoint),
        ui.squareButton("Rotayı uygula", R.drawable.ic_save, 88, 28, this::applyRecordedRoute));
    ui.button(
        recCard,
        "Kaydedilen rotayı JSON paylaş",
        R.drawable.ic_share,
        Ui.Style.OUTLINE,
        this::shareRecordedRoute);
  }

  private void buildUi(Bundle saved) {
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));

    // Status bar scrim matching the top of the header gradient (edge-to-edge on API 35).
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    FrameLayout host = new FrameLayout(this);
    screen.addView(host, new LinearLayout.LayoutParams(-1, 0, 1));
    LinearLayout readPage = page(host, TAB_READ);
    LinearLayout braceletPage = page(host, TAB_BRACELET);
    LinearLayout routePage = page(host, TAB_ROUTE);
    buildReadPage(readPage);
    buildBraceletPage(braceletPage);
    buildRoutePage(routePage);

    // Header overlays the pages and scrolls away with them. It is the first child so TalkBack
    // reaches it first; translationZ keeps it drawn (and touched) above the page content.
    headerView = header();
    headerView.setTranslationZ(ui.dp(2));
    host.addView(headerView, 0, new FrameLayout.LayoutParams(-1, -2, Gravity.TOP));
    headerView.addOnLayoutChangeListener(
        (v, left, top, right, bottom, oldLeft, oldTop, oldRight, oldBottom) -> {
          int h = bottom - top;
          if (h != headerHeight) {
            headerHeight = h;
            v.post(
                () -> {
                  applyPagePadding();
                  syncHeader();
                });
          }
        });

    // Bottom dock: STOP is always one tap away, the tabs sit under it.
    LinearLayout dock = ui.column();
    // Flat dock separated from the content by a hairline instead of a shadow.
    GradientDrawable dockFill = new GradientDrawable();
    dockFill.setColor(ui.color(R.color.surface));
    GradientDrawable dockLine = new GradientDrawable();
    dockLine.setColor(ui.color(R.color.outline));
    android.graphics.drawable.LayerDrawable dockBg =
        new android.graphics.drawable.LayerDrawable(
            new android.graphics.drawable.Drawable[] {dockFill, dockLine});
    dockBg.setLayerGravity(1, Gravity.TOP | Gravity.FILL_HORIZONTAL);
    dockBg.setLayerHeight(1, Math.max(1, ui.dp(1)));
    dock.setBackground(dockBg);
    Button stop =
        ui.button(
            dock,
            "DURDUR",
            R.drawable.ic_stop,
            Ui.Style.DANGER,
            () -> {
              boolean sosCancelled = cancelEmergency();
              stopNavigation("Durduruldu.", false);
              stopRecording(false);
              stopSoundMonitor(false, true);
              bargeInStopSpeechAndWait();
              if (usbRoute != null) usbRoute.cancel();
              if (ble != null) ble.send(Protocol.STOP_ALL);
              if (sosCancelled) sayUrgent("Acil mesaj iptal edildi.");
            });
    stop.setContentDescription("Durdur. Sesi, rotayı ve aktarımı durdurur.");
    stop.setTextSize(20);
    stop.setTypeface(ui.bold);
    stop.setLetterSpacing(0.04f);
    ((LinearLayout.LayoutParams) stop.getLayoutParams()).topMargin = 0;
    tabs =
        ui.tabBar(
            new String[] {"Oku", "Bileklik", "Rota"},
            new int[] {R.drawable.ic_volume, R.drawable.ic_watch, R.drawable.ic_navigation},
            this::selectTab);
    dock.addView(tabs, ui.matchWrap(8));
    screen.addView(dock, new LinearLayout.LayoutParams(-1, -2));

    selectTab(saved == null ? TAB_READ : saved.getInt("tab", TAB_READ));

    screen.setOnApplyWindowInsetsListener(
        (v, in) -> {
          int l = in.getSystemWindowInsetLeft(), rr = in.getSystemWindowInsetRight();
          scrim.getLayoutParams().height = in.getSystemWindowInsetTop();
          scrim.requestLayout();
          headerView.setPadding(ui.dp(18) + l, ui.dp(10), ui.dp(18) + rr, ui.dp(14));
          insetLeft = l;
          insetRight = rr;
          applyPagePadding();
          dock.setPadding(
              ui.dp(16) + l, ui.dp(12), ui.dp(16) + rr, ui.dp(2) + in.getSystemWindowInsetBottom());
          return in;
        });
    setContentView(screen);
  }

  @Override
  public boolean onKeyDown(int keyCode, KeyEvent event) {
    if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN) {
      // Single-action hardware barge-in: silences TTS, cancels waiting & wristband immediately.
      bargeInStopSpeechAndWait();
      if (ble != null) ble.send(Protocol.STOP_ALL);
      status.setText("Durduruldu.");
      return true;
    }
    if (keyCode == KeyEvent.KEYCODE_VOLUME_UP) {
      if ((tts != null && tts.isSpeaking()) || waitCoach.isActive()) {
        bargeInStopSpeechAndWait();
      } else {
        requestVoiceCommand();
      }
      return true;
    }
    return super.onKeyDown(keyCode, event);
  }

  private void restoreSpeechRateIfSlow() {
    if (!temporarySlowSpeech) return;
    temporarySlowSpeech = false;
    runOnUiThread(
        () -> {
          if (tts != null && ttsReady) tts.setSpeechRate(SPEECH_RATES[speechRateIndex]);
        });
  }

  private void bargeInStopSpeechAndWait() {
    endWait();
    whereRequest++;
    if (speechRecognizer != null) speechRecognizer.cancel();
    if (tts != null) tts.stop();
    restoreSpeechRateIfSlow();
    if (audioCue != null) {
      audioCue.abandonSpeechDuckFocus();
      audioCue.cancelVibration();
    }
  }

  /** Connection badge in the bracelet card, derived from link state and the last status text. */
  private void refreshLink(String message) {
    if (link == null) return;
    if (ble != null && ble.isReady()) {
      if (armed && !usb && !low) setLink("Hazır", Ui.Tone.OK);
      else setLink("Bağlı", Ui.Tone.INFO);
    } else if (message != null && message.startsWith("Bileklik aranıyor")) {
      setLink("Aranıyor…", Ui.Tone.WARN);
    } else if (message != null && message.startsWith("Bağlanıyor")) {
      setLink("Bağlanıyor…", Ui.Tone.WARN);
    } else {
      setLink("Bağlı değil", Ui.Tone.NEUTRAL);
    }
  }

  private void setLink(String text, Ui.Tone tone) {
    ui.chip(link, text, tone);
    if (deviceState != null) ui.chip(deviceState, text, tone);
  }

  private void showRouteInfo(String text, Ui.Tone tone) {
    routeInfo.setText(text);
    int bg =
        ui.color(
            tone == Ui.Tone.OK
                ? R.color.ok_container
                : tone == Ui.Tone.BAD ? R.color.danger_container : R.color.surface_variant);
    int fg =
        ui.color(
            tone == Ui.Tone.OK
                ? R.color.on_ok_container
                : tone == Ui.Tone.BAD ? R.color.on_danger_container : R.color.text);
    routeInfo.setBackground(ui.rounded(bg, 0, 16));
    routeInfo.setTextColor(fg);
    Ui.tintDrawables(routeInfo, fg);
  }

  private void showNavigating() {
    if (navChip != null) navChip.setVisibility(navigating ? View.VISIBLE : View.GONE);
  }

  private Runnable afterPermission;

  private void uploadUsbRoute() {
    stopNavigation("Telefonla rota takibi durduruldu.", false);
    if (route == null) { say("Önce yürünerek kontrol edilmiş rota dosyasını seç."); return; }
    final byte[] bytes;
    try { bytes = RouteBinary.encode(route); }
    catch (IllegalArgumentException e) { say(e.getMessage()); return; }
    java.util.List<android.hardware.usb.UsbDevice> attached = usbRoute.devices();
    if (attached.isEmpty()) { say("Uyumlu bileklik USB bağlantısı yok. USB host destekli telefon ve bilekliğin veri bağlantısını kullan."); return; }
    if (attached.size() == 1) { usbRoute.send(attached.get(0), bytes); return; }
    String[] labels = new String[attached.size()];
    for (int i = 0; i < labels.length; i++) labels[i] = "Bileklik USB " + (i + 1) + " • " + attached.get(i).getDeviceName();
    new AlertDialog.Builder(this).setTitle("Rotanın kaydedileceği bilekliği seç")
      .setItems(labels, (dialog, index) -> usbRoute.send(attached.get(index), bytes))
      .setNegativeButton("Vazgeç", null).show();
  }

  private boolean has(String p) {
    return checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED;
  }

  private void withPermissions(Runnable work) {
    ArrayList<String> missing = new ArrayList<>();
    if (!has(Manifest.permission.ACCESS_FINE_LOCATION)) {
      missing.add(Manifest.permission.ACCESS_FINE_LOCATION);
      missing.add(Manifest.permission.ACCESS_COARSE_LOCATION);
    }
    if (Build.VERSION.SDK_INT >= 31) {
      if (!has(Manifest.permission.BLUETOOTH_SCAN)) missing.add(Manifest.permission.BLUETOOTH_SCAN);
      if (!has(Manifest.permission.BLUETOOTH_CONNECT))
        missing.add(Manifest.permission.BLUETOOTH_CONNECT);
    }
    if (missing.isEmpty()) work.run();
    else {
      afterPermission = work;
      requestPermissions(missing.toArray(new String[0]), PERMS);
    }
  }

  @Override
  public void onRequestPermissionsResult(int request, String[] p, int[] grants) {
    super.onRequestPermissionsResult(request, p, grants);
    if (request == AUDIO_PERM) {
      boolean granted = grants.length > 0 && grants[0] == PackageManager.PERMISSION_GRANTED;
      if (!granted) {
        captureContactByVoice = false;
        say("Mikrofon izni gerekli. İzin vermeden düğmelerle kullanmaya devam edebilirsin.");
      } else if (pendingAudioAction == 1) {
        startSoundMonitorNow();
      } else {
        startVoiceCommandNow();
      }
      return;
    }
    if (request == SMS_PERM) {
      boolean smsAsked = Arrays.asList(p).contains(Manifest.permission.SEND_SMS);
      boolean granted = has(Manifest.permission.SEND_SMS);
      String message = pendingSosMessage;
      pendingSosMessage = null;
      if (message != null) {
        if (granted) sendEmergencySms(pendingSosReason, emergencyContacts.load(), message);
        else {
          sayUrgent("SMS izni verilmedi; paylaşım ekranı açılıyor.");
          escalateToShare(pendingSosReason, message, true, null);
        }
      } else if (smsAsked) {
        say(
            granted
                ? "SMS izni verildi. Acil durumda kayıtlı kişilere otomatik SMS gider."
                : "SMS izni verilmedi. Acil durumda paylaşım ekranı açılır; telefon kilitliyken"
                    + " mesaj gönderilemeyebilir.");
      } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
          && !has(Manifest.permission.POST_NOTIFICATIONS)) {
        say(
            "Bildirim izni verilmedi. Uygulama arka plandayken acil mesaj gönderilemezse uyarı"
                + " gösterilemez.");
      }
      return;
    }
    if (request == CAMERA_PERM) {
      boolean granted = grants.length > 0 && grants[0] == PackageManager.PERMISSION_GRANTED;
      if (granted) {
        startInstantActivity(pendingInstantMode);
      } else if (InstantReadActivity.MODE_QR.equals(pendingInstantMode)) {
        say("Karekod okumak için kamera izni gerekli.");
      } else {
        // Graceful fallback to external system camera intent (needs no CAMERA permission).
        if (InstantReadActivity.MODE_LIGHT.equals(pendingInstantMode)) captureFor(LIGHT);
        else if (InstantReadActivity.MODE_COLOR.equals(pendingInstantMode))
          captureFor(COLOR_CAPTURE);
        else captureFor(CAPTURE);
      }
      return;
    }
    if (request != PERMS) return;
    boolean ok = grants.length > 0;
    for (int g : grants) ok &= g == PackageManager.PERMISSION_GRANTED;
    Runnable work = afterPermission;
    afterPermission = null;
    if (ok && work != null) work.run();
    else
      say(
          "Yakındaki cihazlar ve hassas konum izni gerekli. İzinleri telefon ayarlarından"
              + " açabilirsin. Yazı okumayı izin vermeden kullanabilirsin.");
  }

  @Override
  public void status(String message) {
    status.setText(message);
    refreshLink(message);
    if (visible && message.contains("kesildi") && !isTalkBackActive()) speak(message, true);
  }

  @Override
  public void ready(boolean ready) {
    if (ready) {
      String addr = ble.connectedAddress();
      if (addr != null && !addr.isEmpty()) {
        lastBleAddress = addr;
        getSharedPreferences("rehber_prefs", MODE_PRIVATE)
            .edit()
            .putString("last_ble_address", addr)
            .apply();
        if (quickConnectButton != null) quickConnectButton.setVisibility(View.VISIBLE);
      }
      // Sync user profile and quiet/school mode to firmware using BLE v1 extensions.
      ble.send(Protocol.commandForProfile(profile));
      ble.send(quietMode ? Protocol.QUIET_ON : Protocol.QUIET_OFF);
    } else {
      armed = false;
      if (navigating) stopNavigation("Bağlantı yok. Yönlendirme durdu.", true);
    }
    refreshLink(null);
  }

  @Override
  public void found(BluetoothDevice d) {
    if (!visible || !found.add(d.getAddress())) return;
    String address = d.getAddress();
    ui.button(
        devices,
        "Rehber • " + address.substring(Math.max(0, address.length() - 5)),
        R.drawable.ic_watch,
        Ui.Style.OUTLINE,
        () -> {
          devices.removeAllViews();
          ble.connect(d);
        });
  }

  @Override
  public void event(byte[] p) {
    boolean wasArmed = armed;
    boolean wasUsb = usb;
    int flags = p[5] & 255;
    armed = (flags & 4) != 0;
    usb = (flags & 1) != 0;
    low = (flags & 2) != 0;
    int mv = (p[3] & 255) | ((p[4] & 255) << 8);
    lastBatteryMv = mv;
    boolean standalone = (flags & 32) != 0;
    ui.stat(
        batteryChip,
        "%" + QuickAnswer.spokenPercent(QuickAnswer.lipoPercent(mv))
            + String.format(Locale.forLanguageTag("tr-TR"), " • %.2f V", mv / 1000.0)
            + (low ? " • düşük" : usb ? " • şarjda" : ""),
        low ? Ui.Tone.BAD : usb ? Ui.Tone.INFO : Ui.Tone.OK);
    if (usb) ui.stat(modeChip, "USB bağlı; titreşim kapalı", Ui.Tone.WARN);
    else if (low) ui.stat(modeChip, "Pil düşük; titreşim kapalı", Ui.Tone.BAD);
    else if (standalone) ui.stat(modeChip, "Bağımsız mod açık", Ui.Tone.INFO);
    else if (armed) ui.stat(modeChip, "Titreşim hazır", Ui.Tone.OK);
    else ui.stat(modeChip, "Telefonlu mod için iki düğmeyi birlikte tut", Ui.Tone.WARN);
    if (!standalone) ui.stat(gpsChip, "Bileklik GPS’i kapalı", Ui.Tone.NEUTRAL);
    else if ((flags & 128) != 0) ui.stat(gpsChip, "Konum / rota bekleniyor", Ui.Tone.WARN);
    else ui.stat(gpsChip, "Rota takibi açık", Ui.Tone.OK);
    if ((flags & 64) != 0) ui.stat(memoryChip, "Rota kayıtlı", Ui.Tone.OK);
    else ui.stat(memoryChip, "Rota yok; yükle", Ui.Tone.NEUTRAL);
    refreshLink(null);
    if (navigating && (!armed || usb || low))
      stopNavigation("Bileklik hazır değil. Yönlendirme durdu.", true);
    if (seenTelemetry && visible && usb != wasUsb) {
      say(usb ? "Bileklik şarja oturdu." : "Bileklik şarjdan çıkarıldı. Kullanıma hazır.");
    }
    seenTelemetry = true;
    if (armed && !wasArmed && visible) say("Bileklik etkinleştirildi.");
    int eventId = p[1] & 255;
    // Safety events are acted on even when the app is in the background.
    if (eventId == Protocol.EVT_FALL_CONFIRMED || eventId == Protocol.EVT_SOS_TRIGGERED) {
      if (audioCue != null) audioCue.vibrateTap(250L, profile);
      startEmergency(
          eventId == Protocol.EVT_FALL_CONFIRMED
              ? EmergencyPlan.Reason.FALL_CONFIRMED
              : EmergencyPlan.Reason.BRACELET_SOS);
      return;
    }
    // FALL_CANCELLED, or the wearer's physical STOP (event 4): after FALL_CONFIRMED the
    // bracelet reports a STOP press only as STOPPED. A STOPPED that merely echoes the phone's own
    // STOP/STOP_ALL (PoC firmware, e.g. the STOP sent by onPause) must not cancel a fall alert.
    long sincePhoneStop =
        ble == null ? Long.MAX_VALUE : ble.msSinceStopWritten(SystemClock.elapsedRealtime());
    if (EmergencyPlan.braceletEventCancels(eventId, sincePhoneStop) && cancelEmergency()) {
      sayUrgent("Acil mesaj iptal edildi.");
    }
    if (!visible) return;
    int resultCode = p[6] & 255;
    switch (eventId) {
      case Protocol.EVT_ACK:
        if (resultCode != 0) {
          // Gracefully ignore extended-opcode rejections from legacy v03 bracelets (<= STOP_ALL).
          int lastOp = ble != null ? ble.lastSentOpcode() : -1;
          if (!Protocol.isExtendedCommand(lastOp)) {
            status.setText(
                "Titreşim komutu reddedildi. Etkinleştirme, pil ve USB durumunu kontrol et; iki"
                    + " saniye arayla dene.");
          }
        }
        break;
      case Protocol.EVT_READ:
        launchInstant(InstantReadActivity.MODE_TEXT);
        break;
      case Protocol.EVT_REPEAT:
        speak(lastSpeech, false);
        break;
      case Protocol.EVT_STOPPED:
        stopNavigation("Bileklikten durduruldu. Devam etmek için iki düğmeyi birlikte tut.", false);
        bargeInStopSpeechAndWait();
        break;
      case Protocol.EVT_LINK_LOST:
        stopNavigation("Telefon iletişimi durdu. Bilekliği yeniden etkinleştir.", true);
        break;
      case Protocol.EVT_ASK_VOICE:
        // Wristband push-to-talk Q&A trigger: start hands-free voice immediately.
        requestVoiceCommand();
        break;
      case Protocol.EVT_FALL_SUSPECTED: {
        String msg = Protocol.describeExtendedEvent(eventId, resultCode);
        if (audioCue != null) audioCue.vibrateTap(180L, profile);
        sayUrgent(msg);
        break;
      }
      case Protocol.EVT_FALL_CANCELLED:
        say(Protocol.describeExtendedEvent(eventId, resultCode));
        break;
      case Protocol.EVT_LIGHT_STATE: {
        cachedLightAtMs = SystemClock.elapsedRealtime();
        cachedLightLevel =
            resultCode == Protocol.LIGHT_DARK
                ? LightSeeker.Level.DARK
                : resultCode == Protocol.LIGHT_DIM
                    ? LightSeeker.Level.DIM
                    : resultCode == Protocol.LIGHT_GLARE
                        ? LightSeeker.Level.VERY_BRIGHT
                        : LightSeeker.Level.BRIGHT;
        String msg = Protocol.describeExtendedEvent(eventId, resultCode);
        if (!msg.isEmpty()) say(msg);
        break;
      }
      case Protocol.EVT_THERMAL_STATE: {
        String msg = Protocol.describeExtendedEvent(eventId, resultCode);
        if (!msg.isEmpty()) {
          if (resultCode >= Protocol.THERMAL_CRITICAL) sayUrgent(msg);
          else say(msg);
        }
        break;
      }
      case Protocol.EVT_FIT_ADVICE: {
        lastWearFitCode = resultCode;
        String msg = Protocol.describeExtendedEvent(eventId, resultCode);
        if (!msg.isEmpty() && resultCode != Protocol.FIT_GOOD) say(msg);
        break;
      }
      default:
        break;
    }
  }

  private boolean isTalkBackActive() {
    AccessibilityManager am = getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && am.isTouchExplorationEnabled();
  }

  private String speechRateLabel() {
    return String.format(
        Locale.forLanguageTag("tr-TR"),
        "Konuşma hızı: %s (%.2fx)",
        SPEECH_RATE_LABELS[speechRateIndex],
        SPEECH_RATES[speechRateIndex]);
  }

  private void cycleSpeechRate() {
    speechRateIndex = (speechRateIndex + 1) % SPEECH_RATES.length;
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putInt("speech_rate_idx", speechRateIndex)
        .apply();
    if (ttsReady && tts != null) tts.setSpeechRate(SPEECH_RATES[speechRateIndex]);
    String label = speechRateLabel();
    if (speedButton != null) {
      speedButton.setText(label);
      speedButton.setContentDescription("Konuşma hızını değiştir. " + label);
    }
    say("Konuşma hızı " + SPEECH_RATE_LABELS[speechRateIndex].toLowerCase(Locale.forLanguageTag("tr-TR")) + " olarak ayarlandı.");
  }

  private void say(String s) {
    sayInternal(s, false);
  }

  /** Urgent safety speech (smoke alarm, siren, car horn, fall/SOS): bypasses quiet/school mode. */
  private void sayUrgent(String s) {
    sayInternal(s, true);
  }

  private void sayInternal(String s, boolean urgent) {
    if (s == null || s.trim().isEmpty()) return;
    lastSpeech = s;
    // Life-safety alerts use ASSERTIVE live region so TalkBack interrupts immediately; routine
    // updates use POLITE to avoid cutting off user navigation or double-speaking.
    // A live region in a background window is never announced, so urgent speech (SOS, fall,
    // failed emergency message) goes straight to TTS while the app is not on screen.
    if (isTalkBackActive() && (visible || !urgent)) {
      status.setAccessibilityLiveRegion(
          urgent
              ? View.ACCESSIBILITY_LIVE_REGION_ASSERTIVE
              : View.ACCESSIBILITY_LIVE_REGION_POLITE);
      if (s.contentEquals(status.getText())) {
        status.setText("");
        status.post(() -> status.setText(s));
      } else {
        status.setText(s);
      }
      return;
    }
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    status.setText(s);
    if (!quietMode || urgent) speak(s, urgent);
    else if (audioCue != null) audioCue.vibrateTap(30L, profile);
  }

  private String smartModeLabel() {
    return smartMode ? "Okuma modu: Akıllı (SKT/Fiyat/Dozaj önce)" : "Okuma modu: Tam metin";
  }

  private void toggleSmartMode() {
    smartMode = !smartMode;
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putBoolean("smart_read_mode", smartMode)
        .apply();
    String label = smartModeLabel();
    if (smartModeButton != null) {
      smartModeButton.setText(label);
      smartModeButton.setContentDescription("Akıllı özet okuma modunu değiştir. " + label);
    }
    say(
        smartMode
            ? "Akıllı okuma açık. Tarihi geçmiş SKT uyarısı, dozaj, tutar ve telefon önce okunur."
            : "Tam metin okuma seçildi.");
  }

  private void speak(String s) {
    speak(s, false);
  }

  private void speak(String s, boolean urgent) {
    if (s == null || s.trim().isEmpty()) return;
    lastSpeech = s;
    if (!ttsReady || tts == null) return;
    if (quietMode && !urgent) return;
    if (audioCue != null) audioCue.requestSpeechDuckFocus();
    Bundle params = new Bundle();
    params.putFloat(
        TextToSpeech.Engine.KEY_PARAM_VOLUME, urgent ? 1.0f : profile.ttsVolumeFraction());
    int max = Math.min(3000, TextToSpeech.getMaxSpeechInputLength());
    List<String> chunks = SpeechChunker.splitForLowLatency(s, max);
    for (int i = 0; i < chunks.size(); i++) {
      String id = i == chunks.size() - 1 ? "speech-" + i + "-last" : "speech-" + i;
      tts.speak(
          chunks.get(i),
          i == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD,
          params,
          id);
    }
  }

  /** Replays the last text slowly (0.85x) once, then restores the user's preferred speech rate. */
  private void replaySlow() {
    if (lastRead.isEmpty()) {
      say("Henüz okunmuş metin yok. Önce kamerayla oku.");
      return;
    }
    if (ttsReady && tts != null && !isTalkBackActive()) {
      temporarySlowSpeech = true;
      tts.setSpeechRate(SPEECH_RATES[0]);
      speak(lastRead, true);
    } else {
      say(lastRead);
    }
  }

  private boolean braceletReady() {
    if (ble == null || !ble.isReady() || !armed || usb || low) {
      say(
          "Önce bilekliği bağla. USB kablosunu çıkar ve iki düğmeyi birlikte bir buçuk saniye tut."
              + " Pilin yeterli olduğundan emin ol.");
      return false;
    }
    return true;
  }

  private void testCue(int cue) {
    if (braceletReady()) ble.send(cue);
  }

  private void openDocument(String type, int request) {
    stopNavigation("Rota takibi durduruldu.", false);
    Intent i =
        new Intent(Intent.ACTION_OPEN_DOCUMENT).setType(type).addCategory(Intent.CATEGORY_OPENABLE);
    try {
      startActivityForResult(i, request);
    } catch (ActivityNotFoundException e) {
      say("Dosya seçici bulunamadı.");
    }
  }

  private void toggleSoundMonitor() {
    if ((soundMonitor != null && soundMonitor.isRunning()) || soundMonitorDesired) {
      stopSoundMonitor(true, true);
      return;
    }
    pendingAudioAction = 1;
    if (has(Manifest.permission.RECORD_AUDIO)) startSoundMonitorNow();
    else requestPermissions(new String[] {Manifest.permission.RECORD_AUDIO}, AUDIO_PERM);
  }

  private void updateSoundMonitorUi(boolean active) {
    if (soundMonitorLabel != null) {
      soundMonitorLabel.setText(active ? "Çevre sesi: Açık" : "Çevre sesi: Kapalı");
    }
    if (soundMonitorTile != null) {
      soundMonitorTile.setContentDescription(
          active
              ? "Çevre sesi tanıma açık. Kapatmak için dokun."
              : "Çevre sesi tanıma kapalı. Yangın alarmı, siren, korna ve kapı zilini dinlemek için aç.");
    }
  }

  private void startSoundMonitorNow() {
    if (soundMonitor != null && soundMonitor.start()) {
      soundMonitorDesired = true;
      updateSoundMonitorUi(true);
      say("Çevre sesi tanıma açıldı. Yangın alarmı, siren, korna ve kapı zili kamera açıkken bile dinlenecek.");
    } else {
      soundMonitorDesired = false;
      updateSoundMonitorUi(false);
      say("Mikrofon başlatılamadı.");
    }
  }

  private void stopSoundMonitor(boolean announce, boolean clearDesired) {
    boolean was = (soundMonitor != null && soundMonitor.isRunning()) || soundMonitorDesired;
    if (clearDesired) soundMonitorDesired = false;
    if (soundMonitor != null) soundMonitor.stop();
    updateSoundMonitorUi(false);
    if (was && announce) say("Çevre sesi tanıma kapatıldı.");
  }

  private void requestVoiceCommand() {
    pendingAudioAction = 0;
    if (has(Manifest.permission.RECORD_AUDIO)) startVoiceCommandNow();
    else requestPermissions(new String[] {Manifest.permission.RECORD_AUDIO}, AUDIO_PERM);
  }

  private void startVoiceCommandNow() {
    if (!SpeechRecognizer.isRecognitionAvailable(this)) {
      captureContactByVoice = false;
      say("Bu telefonda sesli komut servisi bulunamadı.");
      return;
    }
    resumeSoundAfterVoice = soundMonitor != null && soundMonitor.isRunning();
    if (resumeSoundAfterVoice) soundMonitor.stop();
    if (tts != null) tts.stop();
    voiceDispatched = false;
    // "Heard you": an immediate tap + click instead of a spoken prompt that would delay the question.
    waitTick();
    if (speechRecognizer == null) {
      speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this);
      speechRecognizer.setRecognitionListener(
          new RecognitionListener() {
            @Override
            public void onReadyForSpeech(Bundle params) {
              status.setText(
                  captureContactByVoice
                      ? "Dinliyorum… Acil kişinin cep numarasını söyle."
                      : "Dinliyorum… (Saat kaç, Pil, Bu kaç lira, Oku, Renk, Işık, Yardım, Durdur)");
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
              restoreSoundAfterVoice();
              boolean capturing = captureContactByVoice;
              captureContactByVoice = false;
              if (voiceDispatched || !visible || SpeechErrorHint.isSilent(error)) return;
              String hint = SpeechErrorHint.forError(error, !offlineSpeechHintGiven);
              if (SpeechErrorHint.needsOfflinePack(error)) offlineSpeechHintGiven = true;
              else if (capturing)
                hint = "Numara anlaşılamadı. Rakamları tek tek söyle ya da Acil kişiler ekranından yaz.";
              say(hint);
            }

            @Override
            public void onPartialResults(Bundle partialResults) {
              if (voiceDispatched || captureContactByVoice || partialResults == null) return;
              ArrayList<String> list =
                  partialResults.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
              if (list == null || list.isEmpty()) return;
              VoiceCommandParser.Command cmd = VoiceCommandParser.parsePartial(list.get(0));
              if (cmd != VoiceCommandParser.Command.UNKNOWN) {
                voiceDispatched = true;
                if (speechRecognizer != null) speechRecognizer.cancel();
                restoreSoundAfterVoice();
                dispatchVoiceCommand(cmd, list.get(0));
              }
            }

            @Override
            public void onResults(Bundle results) {
              restoreSoundAfterVoice();
              if (voiceDispatched) return;
              ArrayList<String> list =
                  results == null
                      ? null
                      : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
              if (list == null || list.isEmpty()) {
                captureContactByVoice = false;
                say("Sesli komut algılanamadı.");
                return;
              }
              voiceDispatched = true;
              if (captureContactByVoice) {
                captureContactByVoice = false;
                handleSpokenContact(list.get(0));
                return;
              }
              dispatchVoiceCommand(VoiceCommandParser.parse(list.get(0)), list.get(0));
            }

            @Override
            public void onEvent(int eventType, Bundle params) {}
          });
    }
    Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
    intent.putExtra(
        RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR");
    // Keep recognition on the phone when the Turkish offline model exists (privacy, no network
    // wait); onError explains how to download it when it is missing.
    intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
    intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
    intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
    intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 600L);
    intent.putExtra(
        RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 450L);
    speechRecognizer.startListening(intent);
  }

  private void restoreSoundAfterVoice() {
    if (resumeSoundAfterVoice) {
      resumeSoundAfterVoice = false;
      boolean restarted = soundMonitor != null && visible && soundMonitor.start();
      updateSoundMonitorUi(restarted);
    }
  }

  private void dispatchVoiceCommand(VoiceCommandParser.Command cmd, String spoken) {
    switch (cmd) {
      case INSTANT_READ:
        launchInstant(InstantReadActivity.MODE_TEXT, SmartTextAnalyzer.QuestionIntent.FULL);
        break;
      case ASK_EXPIRY:
        answerTargetedOrScan(SmartTextAnalyzer.QuestionIntent.EXPIRY);
        break;
      case ASK_PRICE:
        answerTargetedOrScan(SmartTextAnalyzer.QuestionIntent.PRICE);
        break;
      case ASK_DOSAGE:
        answerTargetedOrScan(SmartTextAnalyzer.QuestionIntent.DOSAGE);
        break;
      case ASK_ALLERGEN:
        answerTargetedOrScan(SmartTextAnalyzer.QuestionIntent.ALLERGEN);
        break;
      case DETECT_COLOR:
        launchInstant(InstantReadActivity.MODE_COLOR);
        break;
      case CHECK_LIGHT:
        answerRoomLightFastOrScan();
        break;
      case REPEAT:
        replayRead();
        break;
      case REPEAT_SLOW:
        replaySlow();
        break;
      case SUMMARY_LAST:
        say(QuickAnswer.summarizeLastRead(lastRawRead.isEmpty() ? lastRead : lastRawRead, profile));
        break;
      case STOP: {
        boolean sosCancelled = cancelEmergency();
        stopNavigation("Sesli komutla durduruldu.", false);
        stopRecording(false);
        stopSoundMonitor(false, true);
        bargeInStopSpeechAndWait();
        if (ble != null) ble.send(Protocol.STOP_ALL);
        say(sosCancelled ? "Acil mesaj iptal edildi." : "Durduruldu.");
        break;
      }
      case IDENTIFY_MONEY:
        launchInstant(InstantReadActivity.MODE_MONEY);
        break;
      case READ_QR:
        launchInstant(InstantReadActivity.MODE_QR);
        break;
      case EMERGENCY_CONTACTS:
        showEmergencyContactsDialog();
        say(EmergencyPlan.listSpeech(emergencyContacts.load()));
        break;
      case ADD_EMERGENCY_CONTACT:
        startContactVoiceCapture();
        break;
      case DIAL_EMERGENCY:
        dialEmergency();
        break;
      case LOCATION:
        withPermissions(this::answerWhereAmI);
        break;
      case SHARE_LOCATION:
        withPermissions(this::shareCurrentLocation);
        break;
      case SOS_CAREGIVER:
        requestCaregiverSos();
        break;
      case TIME:
        say(currentTimeAnswer());
        break;
      case DATE:
        say(currentDateAnswer());
        break;
      case BATTERY:
        say(currentBatteryAnswer());
        break;
      case SILENT_CLOCK:
        triggerSilentClock();
        break;
      case TOGGLE_QUIET_MODE:
        toggleQuietMode();
        break;
      case WEAR_GUIDE:
        say(
            lastWearFitCode != Protocol.FIT_UNKNOWN
                ? QuickAnswer.wearFitStatus(lastWearFitCode) + " " + wearGuide.next()
                : wearGuide.next());
        break;
      case HELP:
        say(QuickAnswer.help(profile));
        break;
      case FIND_BRACELET:
        if (braceletReady()) {
          ble.send(Protocol.FIND);
          say("Bileklik titriyor. Titreşimi takip et.");
        }
        break;
      case FIND_LIGHT:
        launchInstant(InstantReadActivity.MODE_LIGHT_SEEK);
        break;
      case NEXT_STEP:
        say(nextStep());
        break;
      case REMAINING:
        say(remaining());
        break;
      case TOGGLE_SOUND_MONITOR:
        toggleSoundMonitor();
        break;
      default:
        say(QuickAnswer.unknown(spoken));
        break;
    }
  }

  /**
   * Answers SKT/price/dosage/allergen in <10 ms from the last scanned label when already present,
   * otherwise opens live camera targeted directly at that question intent.
   */
  private void answerTargetedOrScan(SmartTextAnalyzer.QuestionIntent intent) {
    if (!lastRawRead.isEmpty()) {
      SmartTextAnalyzer.Analysis a = SmartTextAnalyzer.analyze(lastRawRead, LocalDate.now());
      boolean hasHit =
          (intent == SmartTextAnalyzer.QuestionIntent.EXPIRY && a.expiry != null)
              || (intent == SmartTextAnalyzer.QuestionIntent.PRICE
                  && (a.price != null || a.banknote != null))
              || (intent == SmartTextAnalyzer.QuestionIntent.DOSAGE && a.dosage != null)
              || (intent == SmartTextAnalyzer.QuestionIntent.ALLERGEN && a.allergens != null);
      if (hasHit) {
        say(SmartTextAnalyzer.answerQuestion(lastRawRead, intent, profile, LocalDate.now()));
        return;
      }
    }
    launchInstant(InstantReadActivity.MODE_TEXT, intent);
  }

  /** Instant (<10 ms) cached room light answer if measured recently, otherwise live light check. */
  private void answerRoomLightFastOrScan() {
    long age = SystemClock.elapsedRealtime() - cachedLightAtMs;
    String cached = QuickAnswer.cachedRoomLight(cachedLightLevel, age, 20000L);
    if (cached != null) {
      say(cached);
      return;
    }
    if (ble != null && ble.isReady() && armed && !usb && !low) {
      ble.send(Protocol.LIGHT_CHECK);
    }
    launchInstant(InstantReadActivity.MODE_LIGHT);
  }

  /** Silent haptic time: taps time on wristband (BLE HAPTIC_CLOCK) and phone vibration motor. */
  private void triggerSilentClock() {
    LocalTime now = LocalTime.now();
    HapticClock.Pattern pat =
        HapticClock.encodeTime(
            now.getHour(), now.getMinute(), HapticClock.Timing.forProfile(profile));
    if (ble != null && ble.isReady() && armed && !usb && !low) {
      ble.send(Protocol.HAPTIC_CLOCK);
    }
    boolean vibrated = audioCue != null && audioCue.vibrateClock(pat, profile);
    String label = "Sessiz saat titreşimle bildiriliyor: " + QuickAnswer.time(now.getHour(), now.getMinute());
    status.setText(label);
    if (!vibrated && !quietMode) say(QuickAnswer.time(now.getHour(), now.getMinute()));
  }

  private void updateQuietModeUi() {
    if (quietModeLabel != null) {
      quietModeLabel.setText(quietMode ? "Sessiz mod: Açık" : "Sessiz mod: Kapalı");
    }
    if (quietModeTile != null) {
      quietModeTile.setContentDescription(
          quietMode
              ? "Sessiz okul veya toplantı modu açık. Kapatmak için dokun."
              : "Sessiz okul veya toplantı modu kapalı. Yalnız titreşimle kullanmak için aç.");
    }
  }

  private void toggleQuietMode() {
    quietMode = !quietMode;
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putBoolean("quiet_mode", quietMode)
        .apply();
    updateQuietModeUi();
    if (ble != null && ble.isReady()) {
      ble.send(quietMode ? Protocol.QUIET_ON : Protocol.QUIET_OFF);
    }
    if (audioCue != null) audioCue.vibrateTap(45L, profile);
    String msg = QuickAnswer.quietModeState(quietMode, profile);
    status.setText(msg);
    if (!quietMode) say(msg);
    else if (isTalkBackActive()) say(msg);
  }

  /** SOS button and voice command: the emergency plan (with Senior/Child confirmation). */
  private void requestCaregiverSos() {
    startEmergency(EmergencyPlan.Reason.MANUAL_SOS);
  }

  // ---- Emergency: countdown, SMS escalation, share-sheet fallback, 112 dial ---------------

  /** Entry point for the SOS button/voice command and bracelet SOS / confirmed-fall events. */
  private void startEmergency(EmergencyPlan.Reason reason) {
    long now = SystemClock.elapsedRealtime();
    EmergencyPlan.Session running = sosSession;
    if (running != null && running.isActive()) {
      // A fall during a manual countdown upgrades the message; it never restarts the wait.
      if (running.upgrade(reason, now, EmergencyPlan.countdownSeconds(profile, reason)))
        sayUrgent(sosCountdownText(running.secondsLeft(now)));
      return;
    }
    EmergencyPlan.Decision decision = sosGate.check(reason, now);
    if (decision == EmergencyPlan.Decision.DUPLICATE) {
      sayUrgent(EmergencyPlan.Gate.speech(decision));
      return;
    }
    if (decision == EmergencyPlan.Decision.RATE_LIMITED) {
      if (appOnScreen()) sayUrgent(EmergencyPlan.Gate.speech(decision));
      escalateToShare(
          reason,
          composeEmergencyMessage(reason),
          false,
          EmergencyPlan.backgroundRateLimitedSpeech());
      return;
    }
    if (EmergencyPlan.requiresConfirmation(profile, reason) && !isFinishing() && !isDestroyed()) {
      String msg =
          emergencyContacts.load().isEmpty()
              ? "Acil konum paylaşımı başlatılsın mı?"
              : "Acil kişilere konumunla SMS gönderilsin mi?";
      say(msg);
      new AlertDialog.Builder(this)
          .setTitle("Acil yardım onayı")
          .setMessage(msg)
          .setPositiveButton("Gönder", (d, w) -> beginCountdown(reason))
          .setNegativeButton("Vazgeç", (d, w) -> say("İptal edildi."))
          .show();
      return;
    }
    beginCountdown(reason);
  }

  private void beginCountdown(EmergencyPlan.Reason reason) {
    long now = SystemClock.elapsedRealtime();
    int seconds = EmergencyPlan.countdownSeconds(profile, reason);
    sosSession = new EmergencyPlan.Session(reason, now, seconds);
    sosFix = currentFix();
    startSosLocationUpdates();
    String text = sosCountdownText(seconds);
    sayUrgent(text);
    if (seconds <= 0) {
      dispatchEmergency();
      return;
    }
    showSosDialog(text);
    handler.removeCallbacks(sosTick);
    handler.postDelayed(sosTick, 1000);
  }

  private String sosCountdownText(int secondsLeft) {
    EmergencyPlan.Session s = sosSession;
    EmergencyPlan.Reason reason = s == null ? EmergencyPlan.Reason.MANUAL_SOS : s.reason();
    int contacts = emergencyContacts.load().size();
    EmergencyPlan.Channel channel =
        EmergencyPlan.channel(contacts, has(Manifest.permission.SEND_SMS), canSendSms());
    return EmergencyPlan.countdownSpeech(secondsLeft, channel, contacts, reason);
  }

  /** Large, TalkBack-labelled countdown with Cancel first; back also cancels. */
  private void showSosDialog(String text) {
    dismissSosDialog();
    if (isFinishing() || isDestroyed()) return;
    LinearLayout box = ui.column();
    box.setPadding(ui.dp(20), ui.dp(8), ui.dp(20), ui.dp(12));
    sosMessageView = ui.text(text, 20, R.color.text);
    box.addView(sosMessageView, ui.matchWrap(0));
    ui.button(
        box,
        "İptal",
        R.drawable.ic_close,
        Ui.Style.DANGER,
        () -> {
          if (cancelEmergency()) sayUrgent("Acil mesaj iptal edildi.");
        });
    ui.button(
        box,
        "Şimdi gönder",
        R.drawable.ic_warning,
        Ui.Style.PRIMARY,
        () -> {
          EmergencyPlan.Session s = sosSession;
          if (s != null) s.sendNow(SystemClock.elapsedRealtime());
          dispatchEmergency();
        });
    ui.button(box, "112'yi ara", R.drawable.ic_warning, Ui.Style.OUTLINE, this::dialEmergency);
    ScrollView scroll = new ScrollView(this);
    scroll.addView(box);
    sosDialog =
        new AlertDialog.Builder(this)
            .setTitle("Acil yardım")
            .setView(scroll)
            .setOnCancelListener(
                d -> {
                  if (cancelEmergency()) sayUrgent("Acil mesaj iptal edildi.");
                })
            .create();
    sosDialog.setCanceledOnTouchOutside(false);
    sosDialog.show();
  }

  private void dismissSosDialog() {
    if (sosDialog != null) {
      try {
        sosDialog.dismiss();
      } catch (IllegalArgumentException ignored) {
      }
    }
    sosDialog = null;
    sosMessageView = null;
  }

  /** Stops a running countdown; true when there was one to stop. */
  private boolean cancelEmergency() {
    EmergencyPlan.Session s = sosSession;
    boolean cancelled = s != null && s.cancel();
    handler.removeCallbacks(sosTick);
    if (cancelled) {
      dismissSosDialog();
      stopSosLocationUpdates();
    }
    return cancelled;
  }

  private void dispatchEmergency() {
    EmergencyPlan.Session s = sosSession;
    if (s == null || !s.isActive()) return;
    s.markDispatched();
    handler.removeCallbacks(sosTick);
    dismissSosDialog();
    EmergencyPlan.Reason reason = s.reason();
    // The gate records a send only when SMS starts (kept if a part succeeds) or the share sheet
    // really opens, so a failed attempt never blocks a retry.
    String message = composeEmergencyMessage(reason);
    stopSosLocationUpdates();
    lastSosMessage = message;
    List<String> contacts = emergencyContacts.load();
    boolean permission = has(Manifest.permission.SEND_SMS);
    boolean telephony = canSendSms();
    if (EmergencyPlan.channel(contacts.size(), permission, telephony) == EmergencyPlan.Channel.SMS) {
      sendEmergencySms(reason, contacts, message);
      return;
    }
    if (!contacts.isEmpty() && telephony && !permission
        && reason == EmergencyPlan.Reason.MANUAL_SOS && visible) {
      // The user is conscious and holding the phone: ask once, then send or fall back.
      pendingSosMessage = message;
      pendingSosReason = reason;
      sayUrgent("SMS izni gerekiyor. İzin verirsen mesaj hemen gönderilir.");
      requestPermissions(new String[] {Manifest.permission.SEND_SMS}, SMS_PERM);
      return;
    }
    if (appOnScreen()) {
      sayUrgent(EmergencyPlan.fallbackSpeech(contacts.size(), permission, telephony));
    }
    escalateToShare(reason, message, true, null);
  }

  private String composeEmergencyMessage(EmergencyPlan.Reason reason) {
    EmergencyPlan.Fix fix = EmergencyPlan.Fix.better(sosFix, currentFix());
    LocalTime now = LocalTime.now();
    return EmergencyPlan.compose(reason, fix, phoneBatteryPercent(), now.getHour(), now.getMinute());
  }

  private int phoneBatteryPercent() {
    BatteryManager bm = getSystemService(BatteryManager.class);
    int pct = bm == null ? -1 : bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
    return pct < 0 || pct > 100 ? -1 : pct;
  }

  private static EmergencyPlan.Fix fixFrom(Location l) {
    long age = (SystemClock.elapsedRealtimeNanos() - l.getElapsedRealtimeNanos()) / 1_000_000L;
    return new EmergencyPlan.Fix(
        l.getLatitude(), l.getLongitude(), l.hasAccuracy() ? l.getAccuracy() : Float.NaN, Math.max(0L, age));
  }

  /** Best known position without waiting: navigation fix, recorder fix, last known fixes. */
  @SuppressLint("MissingPermission")
  private EmergencyPlan.Fix currentFix() {
    long now = SystemClock.elapsedRealtime();
    EmergencyPlan.Fix best = null;
    if (!Double.isNaN(fixLat))
      best = new EmergencyPlan.Fix(fixLat, fixLon, Float.NaN, lastGps > 0 ? now - lastGps : -1L);
    if (!Double.isNaN(recLat))
      best = EmergencyPlan.Fix.better(best, new EmergencyPlan.Fix(recLat, recLon, recAcc, -1L));
    if (locations != null
        && (has(Manifest.permission.ACCESS_FINE_LOCATION)
            || has(Manifest.permission.ACCESS_COARSE_LOCATION))) {
      for (String provider : new String[] {LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}) {
        try {
          Location l = locations.getLastKnownLocation(provider);
          if (l != null) best = EmergencyPlan.Fix.better(best, fixFrom(l));
        } catch (SecurityException | IllegalArgumentException ignored) {
        }
      }
    }
    return best;
  }

  /** Fresh fixes during the countdown improve the link; never blocks or delays sending. */
  @SuppressLint("MissingPermission")
  private void startSosLocationUpdates() {
    if (locations == null || sosLocationListener != null) return;
    if (!has(Manifest.permission.ACCESS_FINE_LOCATION)
        && !has(Manifest.permission.ACCESS_COARSE_LOCATION)) return;
    // Anonymous class, not a lambda: before API 30 the framework calls every listener method.
    sosLocationListener =
        new LocationListener() {
          @Override
          public void onLocationChanged(Location l) {
            sosFix = EmergencyPlan.Fix.better(sosFix, fixFrom(l));
          }

          @Override
          public void onProviderEnabled(String p) {}

          @Override
          public void onProviderDisabled(String p) {}

          @Override
          public void onStatusChanged(String p, int s, Bundle extras) {}
        };
    for (String provider : new String[] {LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}) {
      try {
        if (locations.isProviderEnabled(provider))
          locations.requestLocationUpdates(provider, 1000L, 0f, sosLocationListener, Looper.getMainLooper());
      } catch (SecurityException | IllegalArgumentException ignored) {
      }
    }
  }

  private void stopSosLocationUpdates() {
    if (locations != null && sosLocationListener != null) {
      try {
        locations.removeUpdates(sosLocationListener);
      } catch (RuntimeException ignored) {
      }
    }
    sosLocationListener = null;
  }

  /** SMS needs a telephony radio and a ready SIM; tablets and SIM-less phones fall back. */
  /** The device can send SMS at all (SIM state aside). */
  private boolean hasSmsFeature() {
    PackageManager pm = getPackageManager();
    return Build.VERSION.SDK_INT >= 33
        ? pm.hasSystemFeature(PackageManager.FEATURE_TELEPHONY_MESSAGING)
        : pm.hasSystemFeature(PackageManager.FEATURE_TELEPHONY);
  }

  private boolean canSendSms() {
    if (!hasSmsFeature()) return false;
    try {
      TelephonyManager tm = getSystemService(TelephonyManager.class);
      return tm == null || tm.getSimState() == TelephonyManager.SIM_STATE_READY;
    } catch (RuntimeException e) {
      return true;
    }
  }

  private void sendEmergencySms(
      EmergencyPlan.Reason reason, List<String> contacts, String message) {
    lastSosMessage = message;
    pendingSosReason = reason;
    if (contacts.isEmpty()
        || checkSelfPermission(Manifest.permission.SEND_SMS) != PackageManager.PERMISSION_GRANTED) {
      if (appOnScreen()) sayUrgent(EmergencyPlan.fallbackSpeech(contacts.size(), false, true));
      escalateToShare(reason, message, true, null);
      return;
    }
    SmsManager sms;
    try {
      sms = Build.VERSION.SDK_INT >= 31 ? getSystemService(SmsManager.class) : SmsManager.getDefault();
    } catch (RuntimeException e) {
      sms = null;
    }
    if (sms == null) {
      if (appOnScreen()) sayUrgent(EmergencyPlan.fallbackSpeech(contacts.size(), true, false));
      escalateToShare(reason, message, true, null);
      return;
    }
    ensureSmsReceiver();
    ArrayList<String> parts = sms.divideMessage(message);
    int batch = ++sosBatch;
    EmergencyPlan.Delivery delivery = new EmergencyPlan.Delivery(contacts, parts.size());
    sosDelivery = delivery;
    // Provisional: merges a repeated trigger while in flight; dropped if no part succeeds.
    sosGateToken = sosGate.begin(reason, SystemClock.elapsedRealtime());
    saveSosGate();
    for (int i = 0; i < contacts.size(); i++) {
      ArrayList<PendingIntent> sent = new ArrayList<>();
      for (int j = 0; j < parts.size(); j++) {
        Intent result =
            new Intent(ACTION_SOS_SENT)
                .setPackage(getPackageName())
                .putExtra("batch", batch)
                .putExtra("contact", i);
        sent.add(
            PendingIntent.getBroadcast(
                this,
                (batch % 1000) * 1000 + i * 100 + j,
                result,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_ONE_SHOT));
      }
      try {
        sms.sendMultipartTextMessage(contacts.get(i), null, parts, sent, null);
      } catch (RuntimeException e) {
        delivery.markFailed(i);
      }
    }
    handler.removeCallbacks(sosReportTimeout);
    if (delivery.isComplete()) reportDelivery(false);
    else handler.postDelayed(sosReportTimeout, 30_000L);
  }

  private void ensureSmsReceiver() {
    if (smsSentReceiver != null) return;
    smsSentReceiver =
        new BroadcastReceiver() {
          @Override
          public void onReceive(Context context, Intent intent) {
            EmergencyPlan.Delivery d = sosDelivery;
            if (d == null || intent.getIntExtra("batch", -1) != sosBatch) return;
            d.onPart(intent.getIntExtra("contact", -1), getResultCode() == Activity.RESULT_OK);
            if (d.isComplete()) reportDelivery(false);
          }
        };
    ContextCompat.registerReceiver(
        this, smsSentReceiver, new IntentFilter(ACTION_SOS_SENT), ContextCompat.RECEIVER_NOT_EXPORTED);
  }

  private void reportDelivery(boolean timedOut) {
    handler.removeCallbacks(sosReportTimeout);
    EmergencyPlan.Delivery d = sosDelivery;
    if (d == null) return;
    sosDelivery = null;
    // Keep the gate record only when at least one SMS part really went out.
    sosGate.settle(sosGateToken, !d.noneSent());
    sosGateToken = Long.MIN_VALUE;
    saveSosGate();
    boolean shareNeeded = d.noneSent() && d.unknownCount() == 0;
    if (!shareNeeded || appOnScreen()) sayUrgent(d.summary(timedOut));
    if (shareNeeded) escalateToShare(pendingSosReason, lastSosMessage, true, null);
  }

  /**
   * Share-sheet fallback. On screen the chooser opens, and with {@code record} the gate counts
   * it only when it really opened. Off screen Android 10+ silently blocks activity starts, so
   * the reason is spoken ({@code backgroundSpeech}, or why SMS is impossible) and a
   * high-priority notification carries the chooser and a 112 dial action instead.
   */
  private void escalateToShare(
      EmergencyPlan.Reason reason, String message, boolean record, String backgroundSpeech) {
    boolean onScreen = appOnScreen();
    boolean canOpenUi = onScreen || Build.VERSION.SDK_INT < Build.VERSION_CODES.Q;
    if (!onScreen) {
      String why =
          backgroundSpeech != null
              ? backgroundSpeech
              : EmergencyPlan.backgroundFailureSpeech(
                  emergencyContacts.load().size(), has(Manifest.permission.SEND_SMS), canSendSms());
      postEmergencyNotification(message, why);
      sayUrgent(why);
    }
    if (canOpenUi && shareEmergencyText(message) && record) {
      sosGate.recordSent(reason, SystemClock.elapsedRealtime());
      saveSosGate();
    }
  }

  /**
   * The user can see and use this app right now (this screen or the camera reader in front,
   * display on and unlocked); otherwise Android 10+ blocks starting the share sheet.
   */
  private boolean appOnScreen() {
    boolean foreground = visible;
    if (!foreground) {
      ActivityManager.RunningAppProcessInfo info = new ActivityManager.RunningAppProcessInfo();
      ActivityManager.getMyMemoryState(info);
      foreground =
          info.importance <= ActivityManager.RunningAppProcessInfo.IMPORTANCE_FOREGROUND;
    }
    if (!foreground) return false;
    PowerManager power = getSystemService(PowerManager.class);
    KeyguardManager keyguard = getSystemService(KeyguardManager.class);
    return (power == null || power.isInteractive())
        && (keyguard == null || !keyguard.isKeyguardLocked());
  }

  /** True when the chooser was started. */
  private boolean shareEmergencyText(String message) {
    try {
      startActivity(emergencyShareIntent(message));
      return true;
    } catch (ActivityNotFoundException e) {
      sayUrgent("Paylaşacak uygulama bulunamadı. 112'yi aramak için 112'yi ara de.");
      return false;
    }
  }

  private static Intent emergencyShareIntent(String message) {
    Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain");
    send.putExtra(Intent.EXTRA_TEXT, message);
    return Intent.createChooser(send, "Acil mesajı paylaş");
  }

  /**
   * Heads-up notification when the emergency message could not go out while the app was off
   * screen: tapping it opens the share sheet with the message, the action dials 112 (the user
   * still presses call). The text holds no location; that stays inside the share intent.
   */
  private void postEmergencyNotification(String message, String why) {
    NotificationManager nm = getSystemService(NotificationManager.class);
    if (nm == null) return;
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
        && !has(Manifest.permission.POST_NOTIFICATIONS)) {
      return;
    }
    if (nm.getNotificationChannel(SOS_CHANNEL_ID) == null) {
      NotificationChannel channel =
          new NotificationChannel(
              SOS_CHANNEL_ID, "Acil durum", NotificationManager.IMPORTANCE_HIGH);
      channel.setDescription("Acil mesaj otomatik gönderilemediğinde uyarır.");
      channel.enableVibration(true);
      channel.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
      nm.createNotificationChannel(channel);
    }
    PendingIntent share =
        PendingIntent.getActivity(
            this,
            SOS_NOTIFICATION_ID,
            emergencyShareIntent(message),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    PendingIntent dial =
        PendingIntent.getActivity(
            this,
            SOS_NOTIFICATION_ID + 1,
            new Intent(Intent.ACTION_DIAL, Uri.parse("tel:112")),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    Notification n =
        new Notification.Builder(this, SOS_CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_warning)
            .setContentTitle("Acil mesaj gönderilemedi")
            .setContentText("Dokun: acil mesajı paylaş")
            .setStyle(new Notification.BigTextStyle().bigText(why))
            // Alarm category: heard under the default Do Not Disturb rules.
            .setCategory(Notification.CATEGORY_ALARM)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .setContentIntent(share)
            .addAction(
                new Notification.Action.Builder(
                        Icon.createWithResource(this, R.drawable.ic_share), "Mesajı paylaş", share)
                    .build())
            .addAction(
                new Notification.Action.Builder(
                        Icon.createWithResource(this, R.drawable.ic_warning), "112'yi ara", dial)
                    .build())
            .setAutoCancel(true)
            .build();
    try {
      nm.notify(SOS_NOTIFICATION_ID, n);
    } catch (SecurityException ignored) {
      // Permission revoked between the check and the call: the spoken message still went out.
    }
  }

  private void saveSosGate() {
    emergencyContacts.saveGate(sosGate, bootId());
  }

  /** Boot counter for the persisted gate's elapsed-realtime stamps (-1 when unavailable). */
  private long bootId() {
    try {
      return Settings.Global.getInt(getContentResolver(), Settings.Global.BOOT_COUNT, -1);
    } catch (RuntimeException e) {
      return -1L;
    }
  }

  /** Opens the dialer with 112 filled in; the user presses call. Never places the call itself. */
  private void dialEmergency() {
    sayUrgent("112 tuşlandı. Aramak için yeşil arama tuşuna bas.");
    try {
      startActivity(new Intent(Intent.ACTION_DIAL, Uri.parse("tel:112")));
    } catch (ActivityNotFoundException | SecurityException e) {
      sayUrgent("Arama ekranı açılamadı. 112'yi telefonun tuş takımından ara.");
    }
  }

  // ---- Emergency contacts: accessible dialog + voice capture -------------------------------

  private LinearLayout contactsBox;

  private void showEmergencyContactsDialog() {
    if (isFinishing() || isDestroyed()) return;
    if (contactsDialog != null && contactsDialog.isShowing()) {
      fillContactsBox();
      return;
    }
    contactsBox = ui.column();
    contactsBox.setPadding(ui.dp(20), ui.dp(8), ui.dp(20), ui.dp(8));
    fillContactsBox();
    ScrollView scroll = new ScrollView(this);
    scroll.addView(contactsBox);
    contactsDialog =
        new AlertDialog.Builder(this)
            .setTitle("Acil kişiler")
            .setView(scroll)
            .setNegativeButton("Kapat", null)
            .create();
    contactsDialog.show();
  }

  private void fillContactsBox() {
    LinearLayout box = contactsBox;
    if (box == null) return;
    box.removeAllViews();
    List<String> list = emergencyContacts.load();
    box.addView(
        ui.text(
            "Acil yardımda bu kişilere konumunla SMS gider. En fazla "
                + EmergencyPlan.MAX_CONTACTS
                + " cep numarası.",
            16,
            R.color.text_muted),
        ui.matchWrap(0));
    if (list.isEmpty()) box.addView(ui.text("Kayıtlı acil kişi yok.", 18, R.color.text), ui.matchWrap(8));
    for (String number : list) {
      Button remove =
          ui.button(
              box,
              "Sil: " + EmergencyPlan.display(number),
              R.drawable.ic_delete,
              Ui.Style.DANGER_OUTLINE,
              () -> {
                announce(emergencyContacts.remove(number).message);
                fillContactsBox();
              });
      remove.setContentDescription("Acil kişiyi sil: " + EmergencyPlan.spoken(number));
    }
    if (list.size() < EmergencyPlan.MAX_CONTACTS) {
      TextView label = ui.label("YENİ CEP NUMARASI");
      box.addView(label, ui.matchWrap(16));
      EditText input = new EditText(this);
      input.setId(View.generateViewId());
      input.setInputType(InputType.TYPE_CLASS_PHONE);
      input.setHint("Örnek: 0532 123 45 67");
      input.setTextSize(20);
      input.setMinHeight(ui.dp(56));
      label.setLabelFor(input.getId());
      box.addView(input, ui.matchWrap(4));
      ui.button(
          box,
          "Numarayı ekle",
          R.drawable.ic_save,
          Ui.Style.PRIMARY,
          () -> {
            EmergencyPlan.Change c = emergencyContacts.add(input.getText().toString());
            if (!c.ok) input.setError(c.message);
            announce(c.message);
            if (c.ok) {
              fillContactsBox();
              requestSmsPermissionIfNeeded();
            }
          });
      ui.button(
          box, "Numarayı sesle söyle", R.drawable.ic_volume, Ui.Style.OUTLINE,
          this::startContactVoiceCapture);
    }
    ui.button(
        box,
        "Kayıtlı numaraları dinle",
        R.drawable.ic_replay,
        Ui.Style.OUTLINE,
        () -> announce(EmergencyPlan.listSpeech(emergencyContacts.load())));
  }

  /** Speaks feedback; inside the contacts dialog TalkBack hears it from the dialog itself. */
  private void announce(String msg) {
    if (isTalkBackActive() && contactsDialog != null && contactsDialog.isShowing() && contactsBox != null) {
      lastSpeech = msg;
      status.setText(msg);
      contactsBox.announceForAccessibility(msg);
    } else {
      say(msg);
    }
  }

  /**
   * Called right after an emergency contact is saved, while the user is on screen: SMS (and,
   * on Android 13+, notification) permission must already be granted when an emergency comes,
   * because a fallen user cannot answer a prompt and a background app cannot show one.
   */
  private void requestSmsPermissionIfNeeded() {
    ArrayList<String> missing = new ArrayList<>();
    if (!has(Manifest.permission.SEND_SMS) && hasSmsFeature()) {
      missing.add(Manifest.permission.SEND_SMS);
    }
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
        && !has(Manifest.permission.POST_NOTIFICATIONS)) {
      missing.add(Manifest.permission.POST_NOTIFICATIONS);
    }
    if (!missing.isEmpty()) {
      pendingSosMessage = null;
      requestPermissions(missing.toArray(new String[0]), SMS_PERM);
    }
  }

  private void startContactVoiceCapture() {
    if (emergencyContacts.load().size() >= EmergencyPlan.MAX_CONTACTS) {
      say("En fazla 3 acil kişi kaydedilebilir. Önce birini sil.");
      showEmergencyContactsDialog();
      return;
    }
    if (contactsDialog != null && contactsDialog.isShowing()) contactsDialog.dismiss();
    captureContactByVoice = true;
    requestVoiceCommand();
  }

  private void handleSpokenContact(String text) {
    if (VoiceCommandParser.parse(text) == VoiceCommandParser.Command.STOP) {
      say("Numara ekleme iptal edildi.");
      return;
    }
    String digits = EmergencyPlan.digitsFromSpeech(text);
    if (digits == null) {
      say(
          "Numara anlaşılamadı: " + text
              + ". Rakamları tek tek söyle ya da Acil kişiler ekranından yaz.");
      return;
    }
    EmergencyPlan.Change c = emergencyContacts.add(digits);
    say(c.message);
    if (c.ok) requestSmsPermissionIfNeeded();
  }

  /** Centre half of a photo on a ~32x32 grid for the banknote colour cue. */
  private static int[] centerSamples(Bitmap bmp) {
    int w = bmp.getWidth(), h = bmp.getHeight();
    if (w <= 0 || h <= 0) return new int[0];
    int x0 = w / 4, x1 = Math.max(x0 + 1, w * 3 / 4), y0 = h / 4, y1 = Math.max(y0 + 1, h * 3 / 4);
    int stepX = Math.max(1, (x1 - x0) / 32), stepY = Math.max(1, (y1 - y0) / 32);
    int[] out = new int[((x1 - x0) / stepX + 1) * ((y1 - y0) / stepY + 1)];
    int n = 0;
    for (int y = y0; y < y1; y += stepY)
      for (int x = x0; x < x1 && n < out.length; x += stepX) out[n++] = bmp.getPixel(x, y) & 0x00FFFFFF;
    return Arrays.copyOf(out, n);
  }

  private String currentTimeAnswer() {
    java.time.LocalTime now = java.time.LocalTime.now();
    return QuickAnswer.time(now.getHour(), now.getMinute());
  }

  private String currentDateAnswer() {
    java.time.LocalDate d = java.time.LocalDate.now();
    return QuickAnswer.date(
        d.getYear(), d.getMonthValue(), d.getDayOfMonth(), d.getDayOfWeek().getValue());
  }

  private String currentBatteryAnswer() {
    int phone = -1;
    BatteryManager bm = getSystemService(BatteryManager.class);
    if (bm != null) phone = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
    boolean connected = ble != null && ble.isReady() && seenTelemetry;
    return QuickAnswer.battery(connected, lastBatteryMv, low, usb, phone);
  }

  /** Time, date and battery in one tap: all local, spoken without any wait. */
  private void speakStatusNow() {
    say(QuickAnswer.status(currentTimeAnswer(), currentDateAnswer(), currentBatteryAnswer()));
  }

  private String profileLabel() {
    return "Kullanım profili: " + profile.label;
  }

  private void cycleProfile() {
    boolean wasLarge = profile.highContrastLargeUi;
    profile = profile.next();
    speechRateIndex = profile.speechRateIndex;
    waitCoach = new WaitCoach(profile.waitTiming());
    wearGuide.setProfile(profile);
    if (ui != null) ui.setTremorGuardMs(profile.tremorGuardMs);
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putString("user_profile", profile.name())
        .putInt("speech_rate_idx", speechRateIndex)
        .apply();
    if (ttsReady && tts != null) tts.setSpeechRate(SPEECH_RATES[speechRateIndex]);
    if (ble != null && ble.isReady()) ble.send(Protocol.commandForProfile(profile));
    if (profileButton != null) {
      profileButton.setText(profileLabel());
      profileButton.setContentDescription("Kullanım profilini değiştir. " + profileLabel());
    }
    if (speedButton != null) {
      speedButton.setText(speechRateLabel());
      speedButton.setContentDescription("Konuşma hızını değiştir. " + speechRateLabel());
    }
    say(profile.spokenDescription);
    if (wasLarge != profile.highContrastLargeUi) {
      // Rebuild layout to apply Senior high-contrast large targets or restore standard scale.
      handler.postDelayed(
          () -> {
            if (!isFinishing() && !isDestroyed()) recreate();
          },
          1800);
    }
  }

  /** Starts the staged waiting feedback: immediate tap + ACK earcon now, ticks if it drags on. */
  private void beginWait(WaitCoach.Task task) {
    waitTask = task;
    handler.removeCallbacks(waitPoll);
    if (waitCoach.start(SystemClock.elapsedRealtime()) == WaitCoach.Cue.ACK) {
      if (status != null) status.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
      if (audioCue != null) {
        audioCue.vibrateTap(25L, profile);
        audioCue.playEarcon(AudioCuePlayer.Earcon.ACK, profile, quietMode);
      }
      if (ble != null && ble.isReady() && armed && !usb && !low) ble.send(Protocol.WAIT_ACK);
    }
    handler.postDelayed(waitPoll, 100);
  }

  /** The answer is here (or the user gave up): every waiting cue stops at once. */
  private void endWait() {
    waitCoach.finish(SystemClock.elapsedRealtime());
    handler.removeCallbacks(waitPoll);
  }

  /** The spinner replacement: scaled phone tap, wristband heartbeat, and presbycusis-safe earcon. */
  private void waitTick() {
    if (status != null) status.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
    if (audioCue != null) audioCue.vibrateTap(18L, profile);
    if (ble != null && ble.isReady() && armed && !usb && !low) ble.send(Protocol.WAIT_TICK);
    if (tts != null && tts.isSpeaking()) return;
    if (audioCue != null) audioCue.playEarcon(AudioCuePlayer.Earcon.TICK, profile, quietMode);
  }

  /**
   * "Neredeyim?": says what is already known at once (nearest route point), then the street
   * address when the system geocoder returns. The user never waits in silence for the network.
   */
  private void answerWhereAmI() {
    double lat = !Double.isNaN(fixLat) ? fixLat : recLat;
    double lon = !Double.isNaN(fixLon) ? fixLon : recLon;
    if (Double.isNaN(lat) && locations != null) {
      try {
        Location last = locations.getLastKnownLocation(LocationManager.GPS_PROVIDER);
        if (last == null) last = locations.getLastKnownLocation(LocationManager.NETWORK_PROVIDER);
        if (last != null) {
          lat = last.getLatitude();
          lon = last.getLongitude();
        }
      } catch (SecurityException ignored) {
      }
    }
    if (Double.isNaN(lat)) {
      say("Henüz konum alınmadı. Açık alanda Rota takibini başlatıp tekrar sor.");
      return;
    }
    String near = nearestRoutePoint(lat, lon);
    if (!near.isEmpty()) say(near);
    if (!Geocoder.isPresent()) {
      if (near.isEmpty()) say("Adres servisi bu telefonda yok. Konumunu paylaşmak için Konumumu paylaş de.");
      return;
    }
    final int request = ++whereRequest;
    final double qLat = lat, qLon = lon;
    final boolean spokeNear = !near.isEmpty();
    beginWait(WaitCoach.Task.LOCATION);
    io.execute(
        () -> {
          String address = "";
          try {
            @SuppressWarnings("deprecation")
            List<Address> found =
                new Geocoder(this, Locale.forLanguageTag("tr-TR")).getFromLocation(qLat, qLon, 1);
            if (found != null && !found.isEmpty()) address = spokenAddress(found.get(0));
          } catch (IOException | RuntimeException ignored) {
          }
          final String result = address;
          runOnUiThread(
              () -> {
                if (request != whereRequest || isDestroyed()) return;
                endWait();
                if (!visible) return;
                if (!result.isEmpty()) {
                  if (spokeNear) speakAfterCurrent(result);
                  else say(result);
                } else if (!spokeNear) {
                  say(WaitCoach.phrase(WaitCoach.Cue.TIMEOUT, WaitCoach.Task.LOCATION, profile));
                }
              });
        });
  }

  private String nearestRoutePoint(double lat, double lon) {
    if (route == null || route.isEmpty()) return "";
    double bestD = Double.MAX_VALUE;
    Navigation.Point bestP = route.get(0);
    for (Navigation.Point p : route) {
      double d = Navigation.distance(lat, lon, p.lat, p.lon);
      if (d < bestD) {
        bestD = d;
        bestP = p;
      }
    }
    return "En yakın rota noktasına yaklaşık " + meters(bestD) + " (" + bestP.instruction + ").";
  }

  /** Street first, then neighbourhood and district: the part a passer-by would say. */
  private static String spokenAddress(Address a) {
    StringBuilder sb = new StringBuilder();
    String street = a.getThoroughfare();
    if (street != null && !street.isEmpty()) {
      sb.append(street);
      String no = a.getSubThoroughfare();
      if (no != null && !no.isEmpty()) sb.append(" numara ").append(no);
    }
    for (String part : new String[] {a.getSubLocality(), a.getSubAdminArea(), a.getAdminArea()}) {
      if (part == null || part.isEmpty() || sb.indexOf(part) >= 0) continue;
      if (sb.length() > 0) sb.append(", ");
      sb.append(part);
    }
    return sb.length() == 0 ? "" : sb.append('.').toString();
  }

  /** Adds a sentence after the one being spoken instead of cutting it off. */
  private void speakAfterCurrent(String s) {
    lastSpeech = s;
    status.setText(s);
    if (quietMode || isTalkBackActive() || !ttsReady || tts == null) return;
    if (audioCue != null) audioCue.requestSpeechDuckFocus();
    Bundle params = new Bundle();
    params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, profile.ttsVolumeFraction());
    tts.speak(s, TextToSpeech.QUEUE_ADD, params, "speech-more-last");
  }

  private void launchInstant(String mode) {
    launchInstant(mode, SmartTextAnalyzer.QuestionIntent.FULL);
  }

  private void launchInstant(String mode, SmartTextAnalyzer.QuestionIntent intent) {
    if (!visible || ocrBusy) return;
    selectTab(TAB_READ);
    stopNavigation("Hızlı okuma için telefon GPS’iyle takip durduruldu.", false);
    stopRecording(false);
    pendingInstantMode = mode;
    pendingInstantIntent = intent == null ? SmartTextAnalyzer.QuestionIntent.FULL : intent;
    if (has(Manifest.permission.CAMERA)) {
      startInstantActivity(mode);
    } else {
      requestPermissions(new String[] {Manifest.permission.CAMERA}, CAMERA_PERM);
    }
  }

  private void startInstantActivity(String mode) {
    // Pause MainActivity's AudioRecord cleanly so InstantReadActivity runs concurrent audio+camera.
    if (soundMonitor != null && soundMonitor.isRunning()) soundMonitor.stop();
    Intent i = new Intent(this, InstantReadActivity.class);
    i.putExtra(InstantReadActivity.EXTRA_MODE, mode);
    i.putExtra(InstantReadActivity.EXTRA_SMART_MODE, smartMode);
    i.putExtra(InstantReadActivity.EXTRA_SOUND_MONITOR, soundMonitorDesired);
    i.putExtra(InstantReadActivity.EXTRA_QUIET_MODE, quietMode);
    i.putExtra(InstantReadActivity.EXTRA_INTENT, pendingInstantIntent.apiName);
    try {
      startActivityForResult(i, INSTANT_READ);
    } catch (ActivityNotFoundException | SecurityException e) {
      captureFor(CAPTURE);
    }
  }

  private void capture() {
    captureFor(CAPTURE);
  }

  private void captureFor(int request) {
    if (!visible || ocrBusy) return;
    selectTab(TAB_READ);
    stopNavigation("Kamera için telefon GPS’iyle takip durduruldu.", false);
    stopRecording(false);
    try {
      File folder = new File(getCacheDir(), "ocr");
      if (!folder.exists() && !folder.mkdirs()) throw new IOException("Klasör açılamadı");
      photo = new File(folder, "capture.jpg");
      photoUri = FileProvider.getUriForFile(this, getPackageName() + ".files", photo);
      Intent i = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
      i.putExtra(MediaStore.EXTRA_OUTPUT, photoUri);
      i.setClipData(ClipData.newRawUri("photo", photoUri));
      i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
      startActivityForResult(i, request);
    } catch (IOException | ActivityNotFoundException | SecurityException e) {
      say("Kamera açılamadı. Fotoğraftan yazı okumayı deneyebilirsin.");
    }
  }

  @Override
  protected void onSaveInstanceState(Bundle b) {
    super.onSaveInstanceState(b);
    if (photo != null) b.putString("photo", photo.getAbsolutePath());
    b.putInt("tab", tab);
  }

  @Override
  protected void onActivityResult(int request, int result, Intent data) {
    super.onActivityResult(request, result, data);
    if (request == INSTANT_READ) {
      if (result == RESULT_OK && data != null) {
        String kind = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_KIND);
        String text = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_TEXT);
        String speech = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_SPEECH);
        String lightName = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_LIGHT_LEVEL);
        if (lightName != null) {
          try {
            cachedLightLevel = LightSeeker.Level.valueOf(lightName);
            cachedLightAtMs = SystemClock.elapsedRealtime();
          } catch (IllegalArgumentException ignored) {
          }
        }
        if (InstantReadActivity.MODE_ALERT.equals(kind)) {
          int cue = data.getIntExtra(InstantReadActivity.EXTRA_RESULT_ALERT_CUE, -1);
          if (ble != null && ble.isReady() && armed && !usb && !low && cue >= 0) {
            ble.send(cue);
          }
          if (speech != null && !speech.trim().isEmpty()) sayUrgent(speech);
          return;
        }
        // The scanner already sends the redacted QR payload; redact again so a Wi-Fi password or
        // 2FA seed can never reach the screen, TalkBack, the recent list, repeat or a summary.
        if (InstantReadActivity.MODE_QR.equals(kind)) text = QrContent.redact(text);
        if (text != null && !text.trim().isEmpty()) {
          if (InstantReadActivity.MODE_TEXT.equals(kind)
              || InstantReadActivity.MODE_QR.equals(kind)) {
            // Redacted QR text stays visible and selectable so a sighted helper can copy it.
            readText.setText(text);
            readText.setTextColor(ui.color(R.color.text));
            lastRawRead = text;
            lastRead = speech != null && !speech.isEmpty() ? speech : text;
            addRecent(text);
          } else if (InstantReadActivity.MODE_MONEY.equals(kind)) {
            readText.setText(text);
            readText.setTextColor(ui.color(R.color.text));
            lastRead = text;
            addRecent(text);
          }
          say(speech != null && !speech.isEmpty() ? speech : text);
        }
      }
      return;
    }
    if (result != RESULT_OK) {
      if (request == CAPTURE || request == LIGHT || request == COLOR_CAPTURE) deletePhoto();
      return;
    }
    Uri uri =
        (request == CAPTURE || request == LIGHT || request == COLOR_CAPTURE)
            ? photoUri
            : data == null ? null : data.getData();
    if (uri == null) return;
    if (request == ROUTE) loadRoute(uri);
    else if (request == LIGHT) checkLight(uri);
    else if (request == COLOR_CAPTURE) checkColor(uri);
    else recognize(uri);
  }

  /** Worker thread: reads and validates the route file; the result is applied on the main thread. */
  private void loadRoute(Uri uri) {
    io.execute(
        () -> {
          ArrayList<Navigation.Point> candidate = new ArrayList<>();
          String name = null, error = null;
          try (InputStream in = getContentResolver().openInputStream(uri)) {
            if (in == null) throw new IOException("Dosya açılamadı");
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buffer = new byte[4096];
            int count;
            while ((count = in.read(buffer)) != -1) {
              out.write(buffer, 0, count);
              if (out.size() > 200000) throw new IOException("Dosya çok büyük");
            }
            byte[] bytes = out.toByteArray();
            if (bytes.length > 200000) throw new IOException("Dosya çok büyük");
            JSONObject json =
                new JSONObject(new String(bytes, java.nio.charset.StandardCharsets.UTF_8));
            if (json.getInt("version") != 1 || !json.getBoolean("walked_and_reviewed"))
              throw new IllegalArgumentException("Rota yürünerek kontrol edilmiş olmalı");
            JSONArray points = json.getJSONArray("points");
            for (int j = 0; j < points.length(); j++) {
              JSONObject v = points.getJSONObject(j);
              candidate.add(
                  new Navigation.Point(
                      v.getDouble("lat"),
                      v.getDouble("lon"),
                      v.getString("instruction"),
                      v.getInt("cue")));
            }
            new Navigation(candidate);
            name = json.getString("name");
          } catch (Exception e) {
            error = String.valueOf(e.getMessage());
          }
          final String routeName = name, failure = error;
          runOnUiThread(
              () -> {
                if (isDestroyed()) return;
                if (failure == null) {
                  route = candidate;
                  showRouteInfo(routeName + " • " + candidate.size() + " nokta", Ui.Tone.OK);
                  say("Rota yüklendi. Başlangıç noktasında, bir refakatçiyle dene.");
                } else {
                  route = null;
                  showRouteInfo("Geçerli rota yüklenmedi.", Ui.Tone.BAD);
                  say("Rota açılamadı: " + failure);
                }
              });
        });
  }

  private void recognize(Uri uri) {
    if (ocrBusy) return;
    ocrBusy = true;
    selectTab(TAB_READ);
    status.setText("Yazı okunuyor…");
    ocrProgress.setVisibility(View.VISIBLE);
    beginWait(WaitCoach.Task.READ_TEXT);
    io.execute(
        () -> {
          Bitmap image = null;
          int rotation = 0;
          try {
            BitmapFactory.Options options = new BitmapFactory.Options();
            options.inJustDecodeBounds = true;
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              BitmapFactory.decodeStream(in, null, options);
            }
            if (options.outWidth <= 0 || options.outHeight <= 0)
              throw new IOException("Görüntü okunamadı");
            int sample = 1;
            while (Math.max(options.outWidth, options.outHeight) / sample > 2048) sample *= 2;
            options.inSampleSize = sample;
            options.inJustDecodeBounds = false;
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              image = BitmapFactory.decodeStream(in, null, options);
            }
            if (image == null) throw new IOException("Görüntü açılamadı");
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              if (in != null) {
                ExifInterface exif = new ExifInterface(in);
                int v = exif.getAttributeInt(ExifInterface.TAG_ORIENTATION, 1);
                rotation = v == 6 ? 90 : v == 3 ? 180 : v == 8 ? 270 : 0;
              }
            }
          } catch (IOException | RuntimeException e) {
            if (image != null) image.recycle();
            image = null;
          }
          final Bitmap decoded = image;
          final int angle = rotation;
          runOnUiThread(() -> runOcr(decoded, angle));
        });
  }

  /** Fast grid-sampled luminance (0..255) for actionable dark/glare feedback and light check. */
  private static float meanLuma(Bitmap bmp) {
    int w = bmp.getWidth(), h = bmp.getHeight();
    if (w <= 0 || h <= 0) return 0f;
    int stepX = Math.max(1, w / 48), stepY = Math.max(1, h / 48);
    long sum = 0;
    int count = 0;
    for (int y = 0; y < h; y += stepY) {
      for (int x = 0; x < w; x += stepX) {
        int c = bmp.getPixel(x, y);
        sum += (77 * Color.red(c) + 150 * Color.green(c) + 29 * Color.blue(c)) >> 8;
        count++;
      }
    }
    return count == 0 ? 0f : (float) sum / count;
  }

  /** Ambient light check: speaks dark / dim / bright and discards the temporary photo. */
  private void checkLight(Uri uri) {
    if (ocrBusy) return;
    ocrBusy = true;
    status.setText("Işık ölçülüyor…");
    ocrProgress.setVisibility(View.VISIBLE);
    io.execute(
        () -> {
          float luma = -1f;
          Bitmap sample = null;
          try {
            BitmapFactory.Options options = new BitmapFactory.Options();
            options.inSampleSize = 8;
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              sample = BitmapFactory.decodeStream(in, null, options);
            }
            if (sample != null) luma = meanLuma(sample);
          } catch (IOException | RuntimeException ignored) {
          } finally {
            if (sample != null) sample.recycle();
          }
          final float measured = luma;
          runOnUiThread(
              () -> {
                finishOcr();
                if (isDestroyed() || !visible) return;
                if (measured < 0) say("Işık ölçülemedi. Yeniden dene.");
                else if (measured < 45f) say("Ortam karanlık. Işık kapalı olabilir.");
                else if (measured < 110f) say("Ortam loş. Okuma için ek ışık gerekebilir.");
                else say("Ortam aydınlık. Işık açık.");
              });
        });
  }

  /** Fallback color classification when CAMERA permission is denied (uses system camera photo). */
  private void checkColor(Uri uri) {
    if (ocrBusy) return;
    ocrBusy = true;
    status.setText("Renk belirleniyor…");
    ocrProgress.setVisibility(View.VISIBLE);
    io.execute(
        () -> {
          ColorClassifier.Result res = null;
          Bitmap sample = null;
          try {
            BitmapFactory.Options options = new BitmapFactory.Options();
            options.inSampleSize = 4;
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              sample = BitmapFactory.decodeStream(in, null, options);
            }
            if (sample != null) res = ColorClassifier.classifyBitmap(sample);
          } catch (IOException | RuntimeException ignored) {
          } finally {
            if (sample != null) sample.recycle();
          }
          final String msg = res == null ? "Renk algılanamadı. Yeniden dene." : res.message;
          runOnUiThread(
              () -> {
                finishOcr();
                if (!isDestroyed() && visible) say(msg);
              });
        });
  }

  /** Speaks current position / nearest waypoint and shares a coordinate link on demand. */
  @SuppressWarnings("MissingPermission")
  private void shareCurrentLocation() {
    double lat = !Double.isNaN(fixLat) ? fixLat : recLat;
    double lon = !Double.isNaN(fixLon) ? fixLon : recLon;
    if (Double.isNaN(lat) && locations != null) {
      try {
        Location last = locations.getLastKnownLocation(LocationManager.GPS_PROVIDER);
        if (last == null) last = locations.getLastKnownLocation(LocationManager.NETWORK_PROVIDER);
        if (last != null) {
          lat = last.getLatitude();
          lon = last.getLongitude();
        }
      } catch (SecurityException ignored) {
      }
    }
    if (Double.isNaN(lat)) {
      say("Henüz konum alınmadı. Açık alanda Rota takibini veya Rota kaydını başlatıp tekrar dene.");
      return;
    }
    String coords = String.format(Locale.US, "%.6f, %.6f", lat, lon);
    String url = String.format(Locale.US, "https://maps.google.com/?q=%.6f,%.6f", lat, lon);
    String near = "";
    if (route != null && !route.isEmpty()) {
      double bestD = Double.MAX_VALUE;
      Navigation.Point bestP = route.get(0);
      for (Navigation.Point p : route) {
        double d = Navigation.distance(lat, lon, p.lat, p.lon);
        if (d < bestD) {
          bestD = d;
          bestP = p;
        }
      }
      near = " En yakın rota noktasına yaklaşık " + meters(bestD) + " (" + bestP.instruction + ").";
    }
    say("Konum paylaşılıyor." + near);
    Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain");
    send.putExtra(Intent.EXTRA_TEXT, "REHBER konum paylaşımı: " + coords + "\n" + url);
    try {
      startActivity(Intent.createChooser(send, "Konumumu paylaş"));
    } catch (ActivityNotFoundException e) {
      say("Konum paylaşacak uygulama bulunamadı.");
    }
  }

  /** Main thread: ML Kit runs the recognition itself off the main thread. */
  private void runOcr(Bitmap image, int rotation) {
    if (isDestroyed()) {
      if (image != null) image.recycle();
      deletePhoto();
      return;
    }
    if (image == null) {
      finishOcr();
      say("Fotoğraf işlenemedi. Yeniden dene.");
      return;
    }
    ocrBitmap = image;
    final Bitmap source = image;
    final float luma = meanLuma(ocrBitmap);
    try {
      recognizer
          .process(InputImage.fromBitmap(ocrBitmap, rotation))
          .addOnSuccessListener(
              result -> {
                String text = result.getText().trim();
                readText.setText(text.isEmpty() ? "Yazı bulunamadı." : text);
                readText.setTextColor(
                    ui.color(text.isEmpty() ? R.color.text_muted : R.color.text));
                String spoken =
                    text.isEmpty() ? "" : SmartTextAnalyzer.formatForSpeech(text, smartMode);
                if (!text.isEmpty()
                    && !source.isRecycled()
                    && BanknoteRecognizer.looksLikeBanknote(text)) {
                  // A photographed banknote: name the value only when text and colour agree.
                  spoken =
                      BanknoteRecognizer.recognize(
                              text, BanknoteRecognizer.HueSignature.fromRgb(centerSamples(source)))
                          .speechFor(profile);
                }
                if (!text.isEmpty()) {
                  lastRawRead = text;
                  lastRead = spoken.isEmpty() ? text : spoken;
                  addRecent(text);
                }
                if (visible) {
                  if (!text.isEmpty()) say(spoken.isEmpty() ? text : spoken);
                  else if (luma < 35f)
                    say("Ortam çok karanlık. Işığı aç veya ışığa dön, sonra tekrar dene.");
                  else if (luma > 240f)
                    say("Görüntü çok parlak veya parlıyor. Açıyı hafifçe değiştir.");
                  else
                    say(
                        "Yazı bulunamadı. Kamerayı sabit tut, metinden 20–30 santimetre"
                            + " uzaklaş.");
                }
              })
          .addOnFailureListener(
              e -> {
                if (visible) say("Yazı okunamadı. Fotoğrafı yeniden çek.");
              })
          .addOnCompleteListener(task -> finishOcr());
    } catch (RuntimeException e) {
      finishOcr();
      say("Fotoğraf işlenemedi. Yeniden dene.");
    }
  }

  private void finishOcr() {
    endWait();
    ocrBusy = false;
    if (ocrProgress != null) ocrProgress.setVisibility(View.GONE);
    if (ocrBitmap != null) {
      ocrBitmap.recycle();
      ocrBitmap = null;
    }
    deletePhoto();
  }

  private void deletePhoto() {
    if (photo != null && photo.exists()) photo.delete();
    if (photoUri != null)
      revokeUriPermission(
          photoUri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
  }

  private void startNavigation() {
    if (route == null) {
      say("Önce kontrol edilmiş rota dosyası seç.");
      return;
    }
    if (!braceletReady()) return;
    if (locations == null || !locations.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
      say("Telefonun konum özelliğini aç.");
      return;
    }
    stopNavigation("", false);
    stopRecording(false);
    navigation = new Navigation(route);
    navigating = true;
    hold = false;
    lastGps = SystemClock.elapsedRealtime();
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    try {
      locations.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000, 0, this);
      showNavigating();
      say("Rota takibi başladı. Uygulama ekranda açık kalmalı.");
    } catch (SecurityException e) {
      stopNavigation("Hassas konum izni gerekli.", true);
    }
  }

  private boolean hasFix() {
    return navigating && !hold && !Double.isNaN(fixLat);
  }

  private static String meters(double m) {
    return (Math.round(m / 5.0) * 5) + " metre";
  }

  /** The instruction waiting at the next waypoint, with an approximate distance while tracking. */
  private String nextStep() {
    if (route == null) return "Önce kontrol edilmiş rota dosyası seç.";
    if (!navigating || navigation == null)
      return "Rota takibi kapalı. İlk noktada: " + route.get(0).instruction;
    int i = Math.min(navigation.index(), route.size() - 1);
    Navigation.Point p = route.get(i);
    String s = "Sıradaki noktada: " + p.instruction;
    if (hasFix())
      s += ". Yaklaşık " + meters(Navigation.distance(fixLat, fixLon, p.lat, p.lon)) + " ileride.";
    return s;
  }

  /** Remaining distance along the reviewed waypoints (not a street route). */
  private String remaining() {
    if (route == null) return "Önce kontrol edilmiş rota dosyası seç.";
    int i = navigating && navigation != null ? Math.min(navigation.index(), route.size() - 1) : 0;
    double total = 0;
    for (int j = i + 1; j < route.size(); j++)
      total +=
          Navigation.distance(
              route.get(j - 1).lat, route.get(j - 1).lon, route.get(j).lat, route.get(j).lon);
    int left = route.size() - i;
    if (hasFix()) {
      Navigation.Point p = route.get(i);
      total += Navigation.distance(fixLat, fixLon, p.lat, p.lon);
      return "Varışa yaklaşık " + meters(total) + ", " + left + " nokta kaldı.";
    }
    return (navigating ? "Konum bekleniyor. " : "Rota takibi kapalı. ")
        + "Rota boyu yaklaşık " + meters(total) + ", " + left + " nokta.";
  }

  private void stopNavigation(String reason, boolean announce) {
    boolean was = navigating;
    navigating = false;
    showNavigating();
    hold = false;
    fixLat = fixLon = Double.NaN;
    if (locations != null) locations.removeUpdates(this);
    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    if (ble != null) ble.send(Protocol.STOP);
    if (!reason.isEmpty() && (was || announce)) {
      if (announce) say(reason);
      else status.setText(reason);
    }
  }

  private void toggleRecording() {
    if (recording) {
      stopRecording(true);
      return;
    }
    withPermissions(
        () -> {
          if (locations == null || !locations.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
            say("Rota kaydı için telefonun konum özelliğini aç.");
            return;
          }
          stopNavigation("Rota kaydı için takip durduruldu.", false);
          recording = true;
          recLat = recLon = Double.NaN;
          recAcc = Float.NaN;
          getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
          try {
            locations.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000, 0, this);
            if (recordToggleButton != null) recordToggleButton.setText("Kaydı durdur");
            updateRecorderStatus();
            say(
                "Rota kaydı başladı. GPS doğruluğu 12 metre altına inince başlangıç noktasını"
                    + " ekle.");
          } catch (SecurityException e) {
            stopRecording(false);
            say("Hassas konum izni gerekli.");
          }
        });
  }

  private void stopRecording(boolean announce) {
    boolean was = recording;
    recording = false;
    recLat = recLon = Double.NaN;
    recAcc = Float.NaN;
    if (!navigating) {
      if (locations != null) locations.removeUpdates(this);
      getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    if (recordToggleButton != null) recordToggleButton.setText("Rota kaydını başlat");
    updateRecorderStatus();
    if (was && announce) say("Rota kaydı durduruldu. Kayıtlı " + recorder.size() + " nokta.");
  }

  private void recordPoint(int cue) {
    if (!recording) {
      say("Önce Rota kaydını başlat düğmesine bas.");
      return;
    }
    if (Double.isNaN(recLat)) {
      say("Henüz GPS konumu alınmadı. Açık alanda birkaç saniye bekle.");
      return;
    }
    try {
      Navigation.Point added = recorder.addWaypoint(recLat, recLon, recAcc, cue, null);
      updateRecorderStatus();
      say(
          recorder.size()
              + ". nokta eklendi: "
              + added.instruction
              + (cue == Protocol.ARRIVED ? " Şimdi Rotayı uygula diyebilirsin." : ""));
    } catch (IllegalArgumentException e) {
      say(e.getMessage());
    }
  }

  private void undoRecordedPoint() {
    Navigation.Point removed = recorder.undoLast();
    updateRecorderStatus();
    if (removed == null) say("Geri alınacak kayıtlı nokta yok.");
    else say("Son nokta silindi. Kalan nokta: " + recorder.size() + ".");
  }

  private void applyRecordedRoute() {
    try {
      List<Navigation.Point> ready = recorder.finish();
      route = ready;
      stopRecording(false);
      showRouteInfo("Kaydedilen rota • " + ready.size() + " nokta", Ui.Tone.OK);
      say("Kaydedilen rota etkinleştirildi. " + ready.size() + " nokta hazır.");
    } catch (IllegalArgumentException e) {
      say(e.getMessage());
    }
  }

  private void shareRecordedRoute() {
    try {
      String json = recorder.toJson("Rehber kaydı");
      Intent send = new Intent(Intent.ACTION_SEND).setType("application/json");
      send.putExtra(Intent.EXTRA_SUBJECT, "rehber-rota.json");
      send.putExtra(Intent.EXTRA_TEXT, json);
      startActivity(Intent.createChooser(send, "Rota JSON dosyasını paylaş"));
    } catch (IllegalArgumentException e) {
      say(e.getMessage());
    } catch (ActivityNotFoundException e) {
      say("Paylaşacak uygulama bulunamadı.");
    }
  }

  private void updateRecorderStatus() {
    if (recorderInfo == null) return;
    StringBuilder sb = new StringBuilder();
    sb.append(recording ? "Kayıt açık" : "Kayıt kapalı");
    sb.append(" • Nokta: ").append(recorder.size());
    if (recording) {
      if (Double.isNaN(recLat)) sb.append(" • GPS bekleniyor");
      else {
        sb.append(" • GPS ±").append(Math.round(recAcc)).append(" m");
        double d = recorder.distanceFromLast(recLat, recLon);
        if (d >= 0) sb.append(" • Son noktadan ").append(Math.round(d)).append(" m");
      }
    }
    if (recorder.isComplete()) sb.append(" • Uygulanmaya hazır");
    recorderInfo.setText(sb.toString());
  }

  @Override
  public void onLocationChanged(Location l) {
    if (!visible) return;
    if (recording) {
      recLat = l.getLatitude();
      recLon = l.getLongitude();
      recAcc = l.hasAccuracy() ? l.getAccuracy() : Float.NaN;
      updateRecorderStatus();
      return;
    }
    if (!navigating) return;
    long now = SystemClock.elapsedRealtime();
    long fix = l.getElapsedRealtimeNanos() / 1000000;
    long age = now - fix;
    Navigation.Result r =
        navigation.update(
            l.getLatitude(),
            l.getLongitude(),
            l.hasAccuracy() ? l.getAccuracy() : Float.NaN,
            age,
            fix,
            l.hasSpeed() ? l.getSpeed() : 0);
    if (!r.hold) {
      lastGps = fix;
      fixLat = l.getLatitude();
      fixLon = l.getLongitude();
    }
    if (r.hold) {
      if (!hold) ble.send(Protocol.STOP);
      hold = true;
      if (!r.speech.equals(lastHold) || now - lastHoldTime > 15000) {
        lastHold = r.speech;
        lastHoldTime = now;
        say(r.speech);
      }
      return;
    }
    hold = false;
    if (r.cue >= 0) {
      ble.send(r.cue);
      say(r.speech);
    } else if (!r.speech.isEmpty()) {
      say(r.speech);
    }
    if (r.finished) {
      navigating = false;
      showNavigating();
      locations.removeUpdates(this);
      getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
  }

  @Override
  public void onProviderDisabled(String p) {
    if (navigating) stopNavigation("Konum kapatıldı. Yönlendirme durdu.", true);
    if (recording) stopRecording(true);
  }

  @Override
  public void onProviderEnabled(String p) {}

  @Override
  public void onStatusChanged(String p, int s, Bundle extras) {}

  private final Runnable pulse =
      new Runnable() {
        public void run() {
          if (!visible) return;
          long now = SystemClock.elapsedRealtime();
          if (ble.isReady()) {
            if (now - ble.lastReceive() > 12000) {
              ble.disconnect();
              say("Bileklikten yanıt yok. Yeniden bağlan.");
            } else ble.send(Protocol.HEARTBEAT);
          }
          if (navigating && now - lastGps > 10000)
            stopNavigation("Güncel konum alınamıyor. Yönlendirme durdu.", true);
          handler.postDelayed(this, 2000);
        }
      };

  @Override
  protected void onResume() {
    super.onResume();
    visible = true;
    handler.removeCallbacks(pulse);
    handler.post(pulse);
    if (soundMonitorDesired && soundMonitor != null && !soundMonitor.isRunning()
        && has(Manifest.permission.RECORD_AUDIO)) {
      updateSoundMonitorUi(soundMonitor.start());
    }
  }

  @Override
  protected void onPause() {
    visible = false;
    handler.removeCallbacks(pulse);
    if (ble != null) ble.stopScan();
    if (usbRoute != null) usbRoute.cancel();
    stopNavigation("Uygulama arka planda. Telefon GPS’iyle takip durdu.", false);
    stopRecording(false);
    stopSoundMonitor(false, false);
    if (speechRecognizer != null) speechRecognizer.cancel();
    captureContactByVoice = false;
    endWait();
    whereRequest++;
    if (tts != null) tts.stop();
    restoreSpeechRateIfSlow();
    if (audioCue != null) audioCue.abandonSpeechDuckFocus();
    super.onPause();
  }

  @Override
  protected void onDestroy() {
    cancelEmergency();
    stopSosLocationUpdates();
    if (smsSentReceiver != null) {
      try {
        unregisterReceiver(smsSentReceiver);
      } catch (IllegalArgumentException ignored) {
      }
      smsSentReceiver = null;
    }
    if (contactsDialog != null) contactsDialog.dismiss();
    handler.removeCallbacksAndMessages(null);
    if (audioCue != null) {
      audioCue.close();
      audioCue = null;
    }
    if (soundMonitor != null) soundMonitor.stop();
    if (speechRecognizer != null) {
      speechRecognizer.destroy();
      speechRecognizer = null;
    }
    if (ble != null) ble.close();
    if (usbRoute != null) usbRoute.close();
    if (tts != null) {
      tts.stop();
      tts.shutdown();
    }
    io.shutdownNow();
    if (recognizer != null) recognizer.close();
    if (ocrBitmap != null) {
      ocrBitmap.recycle();
      ocrBitmap = null;
    }
    if (isFinishing()) deletePhoto();
    super.onDestroy();
  }
}
