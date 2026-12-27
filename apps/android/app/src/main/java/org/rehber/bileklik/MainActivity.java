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
import android.location.*;
import android.net.Uri;
import android.os.*;
import android.provider.MediaStore;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.text.InputType;
import android.view.*;
import android.view.accessibility.AccessibilityManager;
import android.widget.*;
import androidx.core.content.FileProvider;
import androidx.exifinterface.media.ExifInterface;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.*;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import java.io.*;
import java.time.LocalDate;
import java.time.LocalTime;
import java.util.*;

@SuppressLint("SetTextI18n")
public final class MainActivity extends Activity
    implements BleLink.Listener, LocationListener, SelfVoice.Speaks {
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
  private TextView status, batteryChip, modeChip, gpsChip, memoryChip, navChip, routeInfo,
      readText, recorderInfo;
  private SoundAlertMonitor soundMonitor;
  /** Which sounds are announced, bit (SoundKind.code - 1); the wristband's default 0x3F. */
  private int soundMask = SoundKind.DEFAULT_MASK;
  private SpeechRecognizer speechRecognizer;
  private AudioCuePlayer audioCue;
  private int pendingAudioAction = 0; // 0 = voice command, 1 = sound monitor
  private boolean soundMonitorDesired = false;
  private boolean resumeSoundAfterVoice = false;
  private boolean quietMode = false;
  private boolean temporarySlowSpeech = false;
  private LinearLayout devices, recentList;
  private final ArrayList<String> recent = new ArrayList<>();
  private String lastRead = "";
  private String lastRawRead = "";
  private String lastBleAddress = "";
  private String pendingInstantMode = InstantReadActivity.MODE_TEXT;
  /** The next money-mode launch counts several notes (BanknoteTally). */
  private boolean pendingMoneyTally = false;
  /** The next camera screen names itself (opened from a shortcut or tile). */
  private boolean pendingInstantAnnounce = false;
  /** A shortcut / tile action (ticket checked) waiting for this screen to be in front. */
  private String pendingQuick;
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
  /** The last read text, sentence by sentence. */
  private ReadingCursor reading = new ReadingCursor("");
  /** The user's own names for things, and the code read last (LabelBook.keyOf), if it was one. */
  private LabelBook labels;
  private String lastLabelKey;
  private int lastBatteryMv = 0;
  private WaitCoach waitCoach = new WaitCoach();
  private WaitCoach.Task waitTask = WaitCoach.Task.ANSWER;
  private int whereRequest = 0;
  private final Runnable waitPoll =
      new Runnable() {
        @Override
        public void run() {
          if (!waitCoach.isActive()) return;
          if (voice.open()) {
            handler.postDelayed(this, 100);
            return;
          }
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
  /** Named routes kept on this phone (files/routes, never backed up). */
  private RouteLibrary routeLibrary;
  /** Name of the active route (file, library or recording); null when unnamed. */
  private String routeName;
  /** Library route waiting for the "save as" document picker (ACTION_CREATE_DOCUMENT). */
  private String pendingExportId;
  /** Optional companion note for the next recorded point; spoken on the phone at that point. */
  private EditText pointNote;
  private final WearGuide wearGuide = new WearGuide();
  private String lastSpeech = "Henüz okunmuş metin yok.", lastHold = "";
  private long lastGps = 0, lastHoldTime = 0;
  private List<Navigation.Point> route;
  private Navigation navigation;
  private final Set<String> found = new HashSet<>();
  private File photo;
  private Uri photoUri;
  private Bitmap ocrBitmap;
  static final int PERMS = 10,
      CAPTURE = 11,
      IMAGE = 12,
      ROUTE = 13,
      LIGHT = 14,
      INSTANT_READ = 15,
      CAMERA_PERM = 16,
      COLOR_CAPTURE = 17,
      AUDIO_PERM = 18,
      SMS_PERM = 19,
      WRISTBAND_SETUP = 20,
      ROUTE_EXPORT = 21,
      BACKGROUND_PERM = 22;
  /** "Arka planda çalış" (off by default): see BackgroundPolicy and RehberLinkService. */
  private boolean backgroundMode = false;
  /** Between onPause and onResume while background mode keeps the work running. */
  private boolean background = false;
  private long lastReconnectAt = 0L;
  /** The band the system reports presence for (CompanionDeviceManager), or null. */
  private String companionAddress;
  /** This instance's presence listener (cleared on destroy only if it is still the registered one). */
  private final BandPresence.Listener presenceListener = this::onBandPresence;
  private final BatteryWarning batteryWarning = new BatteryWarning();
  private final Diagnostics.EventLog eventLog = new Diagnostics.EventLog(8);
  /** Set when the setup screen saved; spoken once this screen is back in front. */
  private boolean announceSetupDone = false;
  static final String AFTER_SETUP_SPEECH =
      "Bileklik kuruldu. Günlük kullanımda telefona gerek yok: okuma tuşunu basılı tutup"
          + " bilekliğe konuş, kendi sesli asistanı cevaplar. Bu uygulama isteğe bağlı yardımcı"
          + " olarak kalır.";

  // Emergency flow: decisions in EmergencyPlan / EmergencyFlow, the countdown, SMS and the
  // off-screen notification in EmergencyCenter (it outlives this screen in background mode);
  // this screen is its UI (emergencyHost below).
  private EmergencyCenter emergency;
  private EmergencyContactStore emergencyContacts;
  private EmergencyPlan.Reason pendingSosReason = EmergencyPlan.Reason.MANUAL_SOS;
  private AlertDialog sosDialog, sosQuestion, contactsDialog;
  private SosQuestion askedForSos; // what sosQuestion shows
  private final VoiceTurn voice = new VoiceTurn(this::stopMayGoOn);
  /** What had to be said while the user was speaking: it comes before the answer. */
  private final ArrayList<String> waitingToSay = new ArrayList<>();
  private TextView sosMessageView;
  private String pendingSosMessage;
  private boolean captureContactByVoice = false;
  private boolean offlineSpeechHintGiven = false;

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
    companionAddress = CompanionPairing.normalize(prefs.getString(CompanionPairing.PREF_ADDRESS, ""));
    // Near / away reports of the associated band (Android 12+): reconnect at once, not by polling.
    BandPresence.setListener(presenceListener);
    if (companionAddress != null && Build.VERSION.SDK_INT >= CompanionPairing.PRESENCE_MIN_SDK) {
      final String band = companionAddress;
      io.execute(() -> new AndroidCompanionGateway(getApplicationContext()).observePresence(band));
    }
    backgroundMode = prefs.getBoolean(BackgroundPolicy.PREF_KEY, false);
    audioCue = new AudioCuePlayer(this);
    emergencyContacts = new EmergencyContactStore(this);
    routeLibrary = new RouteLibrary(new File(getFilesDir(), "routes"));
    labels = new LabelBook(new File(getFilesDir(), "adlar"));
    if (saved != null) pendingExportId = saved.getString("export_id");
    // Before the link opens: band fall/SOS events go to it once (LinkHub's safety sink).
    emergency = EmergencyCenter.get(this);
    buildUi(saved);
    // One process-wide link (LinkHub): the setup screen reuses it instead of opening another,
    // and in background mode RehberLinkService may already hold it open (app reopened).
    ble = LinkHub.get(this).attach(this);
    emergency.attachHost(emergencyHost);
    Ears.add(ear);
    Ears.whenOver(sayWhatWaited);
    if (ble != null && ble.isReady()) ready(true);
    RehberLinkService.setOnUserStop(this::backgroundStoppedByUser);
    usbRoute = new UsbRouteLink(this, text -> { if (visible) say(text); else status.setText(text); });
    soundMonitor =
        new SoundAlertMonitor(
            new SoundAlertMonitor.Callback() {
              @Override
              public boolean isTtsSpeaking() {
                return tts != null && tts.isSpeaking();
              }

              @Override
              public void onModelSound(SoundKind kind) {
                if ((!visible && !background) || isDestroyed()) return;
                if (ble != null && ble.isReady() && armed && !usb && !low && kind.bleCue >= 0)
                  ble.send(kind.bleCue);
                if (kind.safety) sayUrgent(kind.message);
                else say(kind.message);
              }

              @Override
              public void onSoundAlert(SoundAlertDetector.Alert alert) {
                if ((!visible && !background) || isDestroyed()) return;
                if (ble != null && ble.isReady() && armed && !usb && !low && alert.bleCue >= 0) {
                  ble.send(alert.bleCue);
                }
                if (alert == SoundAlertDetector.Alert.DOORBELL) say(alert.turkishMessage);
                else sayUrgent(alert.turkishMessage);
              }
            });
    soundMask = prefs.getInt(SoundKind.PREF_KEY, SoundKind.DEFAULT_MASK);
    soundMonitor.setMask(soundMask);
    // The wristband's sound model (door knock, baby, glass …); without it only the rules run.
    io.execute(
        () -> {
          try (InputStream in = getAssets().open(SoundModel.ASSET)) {
            SoundModel m = SoundModel.read(in);
            runOnUiThread(
                () -> {
                  if (soundMonitor != null) soundMonitor.setModel(m);
                });
          } catch (IOException | RuntimeException ignored) {
            // rules only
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
                            runOnUiThread(sayWhatWaited); // after urgent words that ended the listening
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
                if (ttsReady) welcomeOnce();
                else
                  status.setText(
                      "Türkçe ses paketi bulunamadı. Telefonun metin okuma ayarlarından yükle.");
              }
            });
    // Recreated (e.g. a system setting changed) while the band stayed connected.
    if (ble != null && ble.isReady()) ready(true);
    if (saved != null && saved.getString("photo") != null) {
      photo = new File(saved.getString("photo"));
      photoUri = FileProvider.getUriForFile(this, getPackageName() + ".files", photo);
    }
    if (saved == null) takeQuickAction(getIntent());
  }

  @Override
  protected void onNewIntent(Intent intent) {
    super.onNewIntent(intent);
    setIntent(intent);
    takeQuickAction(intent);
  }

  /**
   * Shortcuts and tiles reach this exported screen through QuickActionActivity with a single-use
   * ticket; an action without a valid ticket (another app) is ignored.
   */
  private void takeQuickAction(Intent intent) {
    if (intent == null) return;
    String action = intent.getStringExtra(QuickActions.EXTRA_ACTION);
    String ticket = intent.getStringExtra(QuickActions.EXTRA_TICKET);
    intent.removeExtra(QuickActions.EXTRA_ACTION);
    intent.removeExtra(QuickActions.EXTRA_TICKET);
    if (action != null && QuickActions.redeem(action, ticket, SystemClock.elapsedRealtime()))
      pendingQuick = action;
  }

  private void runQuickAction(String action) {
    if (!visible || isFinishing()) return;
    switch (action) {
      case QuickActions.READ:
        pendingInstantAnnounce = true;
        launchInstant(InstantReadActivity.MODE_TEXT);
        break;
      case QuickActions.COLOR:
        pendingInstantAnnounce = true;
        launchInstant(InstantReadActivity.MODE_COLOR);
        break;
      case QuickActions.MONEY:
        pendingInstantAnnounce = true;
        launchInstant(InstantReadActivity.MODE_MONEY);
        break;
      case QuickActions.SOS:
        requestCaregiverSos();
        break;
      case QuickActions.ASSISTANT:
        openPhoneAssistant(false);
        break;
      default:
        break;
    }
    if (!visible || ocrBusy) pendingInstantAnnounce = false;
  }

  // ---- Pages ---------------------------------------------------------------------------------
  // What is where, and why, is written down in AppMap; here the rows are drawn and run.

  private final java.util.EnumMap<AppMap.Page, ScrollView> pages = new java.util.EnumMap<>(AppMap.Page.class);
  private final java.util.EnumMap<AppMap.Item, Ui.Row> rows = new java.util.EnumMap<>(AppMap.Item.class);
  private AppMap.Page page = AppMap.Page.HOME;
  /** Where a page opened by itself (a read text) goes back to; null = its parent. */
  private AppMap.Page returnTo;
  private final java.util.EnumMap<AppMap.Page, TextView> titles = new java.util.EnumMap<>(AppMap.Page.class);
  /** The bracelet's link, shown where it matters: the home page and its own page. */
  private final ArrayList<TextView> links = new ArrayList<>();
  private Button backButton;
  private Object backHandle;

  /** Fixed on every page: the way back and the last message. The page's name starts the page. */
  private View header() {
    LinearLayout hero = ui.column();
    hero.setBackground(ui.heroBackground(20));

    LinearLayout top = ui.row();
    top.setGravity(Gravity.TOP);
    backButton = ui.backButton(this::goBack);
    top.addView(backButton);

    LinearLayout statusPanel = ui.column();
    statusPanel.setPadding(ui.dp(14), ui.dp(8), ui.dp(14), ui.dp(8));
    statusPanel.setMinimumHeight(ui.dp(56));
    statusPanel.setGravity(Gravity.CENTER_VERTICAL);
    if (Build.VERSION.SDK_INT >= 28) statusPanel.setScreenReaderFocusable(true);
    status = ui.text(WELCOME, 17, R.color.on_hero);
    status.setTypeface(ui.medium);
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    ScrollView message = ui.limitedHeight(status, 118);
    message.setFocusable(false);
    statusPanel.addView(message, ui.matchWrap(0));
    // Tap to hear it again: no separate repeat button needed.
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
          if (tts != null && tts.isSpeaking()) bargeInStopSpeechAndWait();
          else if (!voice.open()) speak(status.getText().toString(), false);
        });
    top.addView(statusPanel, new LinearLayout.LayoutParams(0, -2, 1));
    hero.addView(top);
    return hero;
  }

  /** Shows a page; the reading position moves to its name, or back to the row it was opened from. */
  private void openPage(AppMap.Page next) {
    AppMap.Page from = page;
    page = next;
    for (java.util.Map.Entry<AppMap.Page, ScrollView> e : pages.entrySet())
      e.getValue().setVisibility(e.getKey() == next ? View.VISIBLE : View.GONE);
    backButton.setVisibility(next == AppMap.Page.HOME ? View.GONE : View.VISIBLE);
    // Back leaves the app only from the home page.
    if (next == AppMap.Page.HOME) {
      Ui.releaseBack(getWindow(), backHandle);
      backHandle = null;
    } else if (backHandle == null) backHandle = Ui.holdBack(getWindow(), this::goBack);
    if (from == next) return;
    final View title = titles.get(next);
    View focus = title;
    if (from.parent == next)
      for (AppMap.Item i : AppMap.Item.values()) if (i.opens == from && i.page == next) focus = rows.get(i).view;
    if (focus == title) pages.get(next).scrollTo(0, 0);
    final View target = focus;
    handler.postDelayed(
        () -> {
          if (page != next || !visible) return;
          moveReading(target);
        },
        120);
  }

  /**
   * The pages share one window, so the row that was touched is gone when the next page stands
   * there: without this TalkBack would start again from anywhere on it. A new window needs none.
   */
  @android.annotation.SuppressLint("AccessibilityFocus")
  private static void moveReading(View target) {
    target.performAccessibilityAction(
        android.view.accessibility.AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS, null);
    SelfVoice.focus(target);
    // With a keyboard or a switch the same place is the next stop, not the top of the window.
    if (!target.isInTouchMode()) target.requestFocus();
  }

  private void goBack() {
    AppMap.Page to = returnTo != null ? returnTo : page.parent;
    returnTo = null;
    if (to != null) openPage(to);
  }

  @Override
  public void onBackPressed() {
    if (page == AppMap.Page.HOME) super.onBackPressed();
    else goBack();
  }

  /** A text was read: its page comes up, and Back returns to where the reading was started. */
  private void showReadPage() {
    if (page == AppMap.Page.READ) return;
    returnTo = page;
    openPage(AppMap.Page.READ);
  }

  private void buildPage(AppMap.Page p, FrameLayout host) {
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    LinearLayout root = ui.column();
    root.setPadding(ui.dp(16), ui.dp(4), ui.dp(16), ui.dp(16));
    scroll.addView(root);
    host.addView(scroll, new FrameLayout.LayoutParams(-1, -1));
    pages.put(p, scroll);
    LinearLayout name = ui.row();
    TextView title = ui.heading(p == AppMap.Page.HOME ? "Rehber" : p.title, 26);
    title.setFocusable(true);
    ui.showFocus(title);
    title.setPadding(ui.dp(4), ui.dp(6), ui.dp(8), ui.dp(6));
    titles.put(p, title);
    name.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
    if (p == AppMap.Page.HOME || p == AppMap.Page.BRACELET) {
      TextView link = ui.chip();
      link.setTextSize(15);
      links.add(link);
      name.addView(link, new LinearLayout.LayoutParams(-2, -2));
    }
    root.addView(name, ui.matchWrap(4));
    if (p == AppMap.Page.READ) readPanel(root);
    if (p == AppMap.Page.ROUTE) routePanel(root);
    if (p == AppMap.Page.BRACELET) braceletPanel(root);
    if (p == AppMap.Page.ROUTE_PREPARE) recorderPanel(root);
    for (AppMap.Group g : AppMap.groups(p)) {
      if (!g.title.isEmpty()) {
        TextView h = ui.heading(g.title, 18);
        h.setPadding(ui.dp(4), 0, 0, 0);
        root.addView(h, ui.matchWrap(20));
      }
      for (AppMap.Item i : g.items) {
        Ui.Row row = ui.new Row(i, () -> run(i));
        rows.put(i, row);
        LinearLayout.LayoutParams rp = ui.matchWrap(p == AppMap.Page.HOME ? 6 : 8);
        if (p == AppMap.Page.HOME) {
          // The eight rows share the whole height: as large as the phone allows, none below the edge.
          row.view.setMinimumHeight(ui.dp(50));
          rp.weight = 1;
        }
        root.addView(row.view, rp);
        if (i == AppMap.Item.SCAN) {
          devices = ui.column();
          root.addView(devices);
        }
      }
    }
    if (p == AppMap.Page.READ) {
      // Recent reads: kept in memory only, gone when the app closes.
      TextView h = ui.heading("Daha önce okunanlar", 18);
      h.setPadding(ui.dp(4), 0, 0, 0);
      root.addView(h, ui.matchWrap(20));
      recentList = ui.column();
      root.addView(recentList, ui.matchWrap(0));
      renderRecent();
    }
    if (p == AppMap.Page.ROUTE_PREPARE)
      ui.steps(
          root,
          "Rotayı “Kabloyla aktar” ile bilekliğe kaydet.",
          "Kabloyu çıkar, okuma düğmesini en az 3 saniye basılı tut.",
          "İki kısa sol titreşim, başlatma isteğinin alındığını bildirir; yön göstermez.",
          "Durdurmak için bilekliğin durdurma düğmesine bas.");
  }

  private void readPanel(LinearLayout root) {
    LinearLayout reader = ui.column();
    reader.setBackground(ui.readerBackground());
    reader.setPadding(ui.dp(24), ui.dp(14), ui.dp(18), ui.dp(16));
    ocrProgress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
    ocrProgress.setIndeterminate(true);
    ocrProgress.setIndeterminateTintList(ColorStateList.valueOf(ui.color(R.color.primary)));
    ocrProgress.setVisibility(View.GONE);
    ocrProgress.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    reader.addView(ocrProgress, ui.matchWrap(0));
    readText = ui.text("Henüz okunmuş yazı yok.", 21, R.color.text_muted);
    readText.setTextIsSelectable(true);
    readText.setMinHeight(ui.dp(48));
    reader.addView(readText, ui.matchWrap(0));
    root.addView(reader, ui.matchWrap(8));
  }

  private void routePanel(LinearLayout root) {
    ui.note(
        root,
        "Deneysel yardımcı. Bastonunu kullanmaya devam et; engel veya güvenli geçiş algılamaz.",
        R.drawable.ic_warning,
        Ui.Tone.WARN);
    routeInfo = ui.note(root, "Henüz rota seçilmedi.", R.drawable.ic_file, Ui.Tone.NEUTRAL);
    navChip = ui.chip();
    ui.chip(navChip, "Rota takibi açık • ekran açık kalmalı", Ui.Tone.OK);
    navChip.setVisibility(View.GONE);
    root.addView(navChip, ui.wrap(8));
  }

  private void braceletPanel(LinearLayout root) {
    TextView[] stats = ui.statGrid(root, "PİL", "DURUM", "KONUM", "KAYITLI ROTA");
    batteryChip = stats[0];
    modeChip = stats[1];
    gpsChip = stats[2];
    memoryChip = stats[3];
  }

  private void recorderPanel(LinearLayout root) {
    recorderInfo =
        ui.note(root, "Kayıt kapalı. Kayıtlı nokta: 0.", R.drawable.ic_gps, Ui.Tone.NEUTRAL);
    TextView noteLabel = ui.label("SONRAKİ NOKTANIN NOTU (İSTEĞE BAĞLI)");
    root.addView(noteLabel, ui.matchWrap(14));
    pointNote = new EditText(this);
    pointNote.setId(View.generateViewId());
    noteLabel.setLabelFor(pointNote.getId());
    pointNote.setSingleLine(true);
    pointNote.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
    pointNote.setFilters(new android.text.InputFilter[] {new android.text.InputFilter.LengthFilter(160)});
    pointNote.setHint("Örnek: fırının önündeki yaya geçidi");
    pointNote.setTextSize(18);
    pointNote.setMinHeight(ui.dp(56));
    root.addView(pointNote, ui.matchWrap(4));
  }

  /** What each row does; AppMapTest checks that none is forgotten. */
  private void run(AppMap.Item item) {
    if (item.opens != null) {
      returnTo = null;
      openPage(item.opens);
      return;
    }
    if (calledInstead()) return;
    if (item.kind == AppMap.Kind.SWITCH) {
      turn(item, SwitchWish.Turn.FLIP);
      return;
    }
    switch (item) {
      case READ_NOW: launchInstant(InstantReadActivity.MODE_TEXT); break;
      case ASK_ASSISTANT: openPhoneAssistant(false); break;

      case REPLAY: replayRead(); break;
      case SENTENCE_NEXT: say(reading.next()); break;
      case SENTENCE_BACK: say(reading.previous()); break;
      case SPELL: say(reading.spell()); break;
      case SHARE_TEXT: shareRead(); break;
      case NAME_THING: askThingName(lastLabelKey, lastLabelKey == null ? "" : labels.nameOf(lastLabelKey)); break;
      case PICK_PHOTO: openDocument("image/*", IMAGE); break;
      case TAKE_PHOTO: capture(); break;

      case MONEY: launchInstant(InstantReadActivity.MODE_MONEY); break;
      case MONEY_COUNT: launchMoneyTally(); break;
      case COLOR: launchInstant(InstantReadActivity.MODE_COLOR); break;
      case CODE: launchInstant(InstantReadActivity.MODE_QR); break;
      case LIGHT: launchInstant(InstantReadActivity.MODE_LIGHT); break;
      case LIGHT_FIND: launchInstant(InstantReadActivity.MODE_LIGHT_SEEK); break;
      case MY_THINGS: showThings(); break;

      case WHERE_AM_I: withPermissions(this::answerWhereAmI); break;
      case ROUTE_START: withPermissions(this::startNavigation); break;
      case ROUTE_NEXT: say(nextStep()); break;
      case ROUTE_LEFT: say(remaining()); break;
      case SHARE_LOCATION: withPermissions(this::shareCurrentLocation); break;
      case ROUTES: showRouteLibrary(); break;

      case POINT_LEFT: recordPoint(Protocol.LEFT); break;
      case POINT_RIGHT: recordPoint(Protocol.RIGHT); break;
      case POINT_STRAIGHT: recordPoint(Protocol.STRAIGHT); break;
      case POINT_ARRIVED: recordPoint(Protocol.ARRIVED); break;
      case POINT_UNDO: undoRecordedPoint(); break;
      case RECORD_USE: applyRecordedRoute(); break;
      case RECORD_SHARE: shareRecordedRoute(); break;
      case ROUTE_FILE: openDocument("*/*", ROUTE); break;
      case ROUTE_SAVE: saveActiveRoute(); break;
      case ROUTE_CABLE: uploadUsbRoute(); break;
      case ROUTE_CABLE_STOP:
        usbRoute.cancel();
        say("Aktarım iptal istendi. Bileklikteki okuma düğmesini bırak; kayıt sonucu doğrulanmadan kullanma.");
        break;

      case CONNECT:
        withPermissions(
            () -> {
              if (lastBleAddress.isEmpty()) say("Kayıtlı bileklik yok. Önce Yeni bileklik ara satırını seç.");
              else ble.connectAddress(lastBleAddress);
            });
        break;
      case SCAN:
        withPermissions(
            () -> {
              found.clear();
              devices.removeAllViews();
              ble.scan();
            });
        break;
      case FIND:
        if (braceletReady()) {
          ble.send(Protocol.FIND);
          say("Bileklik titriyor. Titreşimi takip et.");
        }
        break;
      case STATUS: speakStatusNow(); break;
      case SILENT_CLOCK: triggerSilentClock(); break;
      case CUES: showCues(); break;
      case WEAR: say(wearGuide.next()); break;
      case SETUP: openWristbandSetup(false); break;
      case DIAGNOSTICS: speakDiagnostics(); break;

      case SPEED: chooseSpeed(); break;
      case SOUND_KINDS: chooseSounds(); break;
      case TOUR: say(TOUR); break;
      case PROFILE: chooseProfile(); break;
      case ACCOUNTS: openAssistant(false); break;
      case PHONE_FREE: startActivity(new Intent(this, CellularSetupActivity.class)); break;
      case ARM: startActivity(new Intent(this, ArmRecorderActivity.class)); break;

      case SOS: requestCaregiverSos(); break;
      case CALL_112: dialEmergency(); break;
      case CONTACTS: showEmergencyContactsDialog(); break;
      case DRILL: chooseSosDrill(); break;
      default: break;
    }
  }

  /** A switch is touched or spoken to; what it does or how it is gets said either way. */
  private void turn(AppMap.Item row, SwitchWish.Turn wish) {
    boolean on = isOn(row);
    // Wanted but without the microphone: "aç" tries again.
    if (row == AppMap.Item.SOUND_MONITOR && wish == SwitchWish.Turn.ON)
      on = soundMonitor != null && soundMonitor.isRunning();
    if (wish.changes(on)) {
      set(row, !on);
      return;
    }
    String state = SwitchWish.state(SwitchWish.of(row), wish, on);
    if (row == AppMap.Item.QUIET) sayAboutQuiet(state);
    else say(state);
  }

  private boolean isOn(AppMap.Item row) {
    switch (row) {
      case SOUND_MONITOR: return (soundMonitor != null && soundMonitor.isRunning()) || soundMonitorDesired;
      case RECORD: return recording;
      case BACKGROUND: return backgroundMode;
      case IMPORTANT_FIRST: return smartMode;
      case QUIET: return quietMode;
      case SELF_VOICE: return SelfVoice.wanted(this);
      case ROTATE: return RehberApp.screenTurns(this);
      default: throw new IllegalArgumentException(row + " is no switch");
    }
  }

  private void set(AppMap.Item row, boolean on) {
    switch (row) {
      case SOUND_MONITOR: setSoundMonitor(on); break;
      case RECORD: if (on) startRecording(); else stopRecording(true); break;
      case BACKGROUND: turnBackgroundMode(on); break;
      case IMPORTANT_FIRST: setSmartMode(on); break;
      case QUIET: setQuietMode(on); break;
      case SELF_VOICE: setSelfVoice(on); break;
      case ROTATE: setTurning(on); break;
      default: throw new IllegalArgumentException(row + " is no switch");
    }
  }

  /** Every switch and value row shows what is true now. */
  private void refreshRows() {
    if (rows.isEmpty()) return;
    for (AppMap.Item i : AppMap.Item.values()) if (i.kind == AppMap.Kind.SWITCH) rows.get(i).set(isOn(i));
    rows.get(AppMap.Item.SPEED).set(SPEECH_RATE_LABELS[speechRateIndex]);
    rows.get(AppMap.Item.PROFILE).set(profile.label);
    rows.get(AppMap.Item.NAME_THING).view.setVisibility(lastLabelKey == null ? View.GONE : View.VISIBLE);
    rows.get(AppMap.Item.CONNECT).view.setVisibility(lastBleAddress.isEmpty() ? View.GONE : View.VISIBLE);
  }

  static final String WELCOME = "Hazır. Konuşmak için en altta soldaki Konuş, susturmak için sağdaki Durdur düğmesi.";
  static final String TOUR =
      "Her sayfanın en altında iki büyük düğme var. Soldaki Konuş: basıp ne istediğini söyle; örneğin"
          + " yazıyı oku, bu kaç lira, saat kaç, acil yardım. Ekranda duyduğun her seçeneğin adını da"
          + " söyleyebilirsin. Sağdaki Durdur: konuşmayı ve her işi"
          + " susturur. Üstte sayfanın adı ve son söylenen söz durur; söze dokunursan yeniden okunur."
          + " Ortada seçenekler alt alta dizilidir, her biri ekran boyunca uzanır. İlk seçenek Yazı oku,"
          + " son seçenek Acil yardım. İçeride Geri düğmesi sol üsttedir. Telefonun ses açma tuşu Konuş,"
          + " ses kısma tuşu Durdur gibi çalışır. Bir sayfada ne olduğunu duymak için Konuş'a basıp bu"
          + " sayfada ne var de.";

  /**
   * The very first start speaks by itself: someone who cannot see the screen and has no screen
   * reader learns how to get one here. With TalkBack the last message tells the same.
   */
  private void welcomeOnce() {
    SharedPreferences prefs = getSharedPreferences("rehber_prefs", MODE_PRIVATE);
    if (!visible || prefs.getBoolean("welcomed", false)) return;
    prefs.edit().putBoolean("welcomed", true).apply();
    say(isTalkBackActive() ? "Rehber'e hoş geldin. Tanıtım için Konuş düğmesine basıp uygulamayı tanıt de." : SelfVoice.INVITE);
  }

  /** The four direction cues, felt one after another without reopening anything. */
  private void showCues() {
    if (isFinishing() || isDestroyed()) return;
    LinearLayout box = ui.column();
    box.setPadding(ui.dp(20), ui.dp(4), ui.dp(20), ui.dp(4));
    String[] names = {"Sol", "Sağ", "Düz", "Varış"};
    int[] icons = {R.drawable.ic_left, R.drawable.ic_right, R.drawable.ic_navigation, R.drawable.ic_gps};
    int[] cues = {Protocol.LEFT, Protocol.RIGHT, Protocol.STRAIGHT, Protocol.ARRIVED};
    for (int i = 0; i < names.length; i++) {
      final int cue = cues[i];
      ui.button(box, names[i], icons[i], Ui.Style.OUTLINE, () -> testCue(cue));
    }
    ScrollView scroll = new ScrollView(this);
    scroll.addView(box);
    SelfVoice.show(
        new AlertDialog.Builder(this)
            .setTitle("Dokun, bilekliğinde hisset")
            .setView(scroll)
            .setPositiveButton("Kapat", null));
  }

  /** Opens first setup; the current or last bracelet is offered for the connection. */
  private void openWristbandSetup(boolean byVoice) {
    String address = ble != null ? ble.connectedAddress() : null;
    Intent i =
        new Intent(this, WristbandSetupActivity.class)
            .putExtra(
                WristbandSetupActivity.EXTRA_ADDRESS,
                address != null && !address.isEmpty() ? address : lastBleAddress)
            .putExtra(WristbandSetupActivity.EXTRA_BY_VOICE, byVoice);
    try {
      startActivityForResult(i, WRISTBAND_SETUP);
    } catch (ActivityNotFoundException e) {
      say("Kurulum ekranı açılamadı.");
    }
  }

  /**
   * The optional management screen of the server assistant (TELEFONSUZ_AJAN.md §4.15): the only
   * part of the app that uses the network, and only towards the user's own REHBER server.
   */
  private void openAssistant(boolean byVoice) {
    try {
      startActivity(
          new Intent(this, AssistantActivity.class).putExtra(AssistantActivity.EXTRA_BY_VOICE, byVoice));
    } catch (ActivityNotFoundException e) {
      say("Asistan ekranı açılamadı.");
    }
  }

  /** "Asistana sor": the wristband's server assistant asked from the phone (§4.1). */
  private void openPhoneAssistant(boolean byVoice) {
    try {
      startActivity(
          new Intent(this, PhoneAssistantActivity.class)
              .putExtra(
                  PhoneAssistantActivity.EXTRA_ENTRY,
                  byVoice ? PhoneAssistantActivity.ENTRY_VOICE : PhoneAssistantActivity.ENTRY_MAIN));
    } catch (ActivityNotFoundException e) {
      say("Asistan ekranı açılamadı.");
    }
  }

  /** "Konuş" takes any question: what is no phone command goes on to the user's own server. */
  private void askAssistant(String question) {
    try {
      startActivity(
          new Intent(this, PhoneAssistantActivity.class)
              .putExtra(PhoneAssistantActivity.EXTRA_ENTRY, PhoneAssistantActivity.ENTRY_VOICE)
              .putExtra(PhoneAssistantActivity.EXTRA_ASK, question));
    } catch (ActivityNotFoundException e) {
      say(QuickAnswer.unknown(question));
    }
  }

  // ---- The user's own names for things ---------------------------------------------------------

  /** Main thread. Keeps what was read for "baştan dinle", the sentences and the letters. */
  private void remember(String raw, String spoken, String labelKey) {
    lastRead = spoken == null || spoken.isEmpty() ? raw : spoken;
    reading = new ReadingCursor(raw);
    lastLabelKey = labelKey;
    readText.setText(raw);
    readText.setTextColor(ui.color(R.color.text));
    addRecent(raw);
    refreshRows();
  }

  private void nameThing(String name) {
    if (lastLabelKey == null) {
      say("Önce Eşya ya da barkod ile eşyanın barkodunu okut, sonra adını söyle.");
      return;
    }
    String old = labels.nameOf(lastLabelKey);
    if (!labels.put(lastLabelKey, name)) {
      say("Ad kaydedilemedi.");
      return;
    }
    String saved = labels.nameOf(lastLabelKey);
    say(
        old == null || old.equals(saved)
            ? "Kaydettim: " + saved + ". Bu kodu bir daha gösterince adını söylerim."
            : "Adı " + old + " idi, " + saved + " yaptım.");
  }

  private void askThingName(String key, String now) {
    if (key == null) {
      nameThing(""); // tells what to do first
      return;
    }
    askName("Eşyanın adı", "EŞYANIN ADI", "Örnek: biber salçası", now, name -> {
      lastLabelKey = key;
      nameThing(name);
    });
  }

  private void showThings() {
    if (isFinishing() || isDestroyed()) return;
    List<LabelBook.Entry> all = labels.all();
    if (all.isEmpty()) {
      say(
          "Henüz ad verdiğin eşya yok. Tanı sayfasında Eşya ya da barkod ile barkodu okut, sonra"
              + " Konuş düğmesine basıp örneğin bunun adı tuz de.");
      return;
    }
    String[] names = new String[all.size()];
    for (int i = 0; i < names.length; i++) names[i] = all.get(i).name;
    SelfVoice.show(
        new AlertDialog.Builder(this)
            .setTitle("Ad verdiğim eşyalar, " + names.length)
            .setItems(names, (d, which) -> showThing(all.get(which)))
            .setNegativeButton("Kapat", null));
  }

  private void showThing(LabelBook.Entry e) {
    if (isFinishing() || isDestroyed()) return;
    SelfVoice.show(
        new AlertDialog.Builder(this)
            .setTitle(e.name)
            .setItems(
                new String[] {"Adını değiştir", "Sil"},
                (d, which) -> {
                  if (which == 0) askThingName(e.key, e.name);
                  else
                    askDelete(
                        "Eşyayı sil",
                        e.name + " adı silinsin mi? Geri alınamaz.",
                        () -> say(labels.remove(e.key) ? e.name + " silindi." : "Silinemedi."));
                })
            .setNegativeButton("Vazgeç", null));
  }

  /** What cannot be brought back is asked first. */
  private void askDelete(String title, String question, Runnable delete) {
    if (isFinishing() || isDestroyed()) return;
    say(question);
    SelfVoice.shown(
        new AlertDialog.Builder(this)
            .setTitle(title)
            .setMessage(question)
            .setPositiveButton("Sil", (d, w) -> delete.run())
            .setNegativeButton("Vazgeç", (d, w) -> say("Silinmedi."))
            .show(),
        false);
  }

  // ---- The app's own voice (SelfVoice) ----------------------------------------------------------

  @Override
  public void quiet() {
    if (tts != null && tts.isSpeaking()) tts.stop();
  }

  private void setSelfVoice(boolean on) {
    if (isTalkBackActive()) {
      say("TalkBack zaten açık; ekranı o okuyor.");
      return;
    }
    SelfVoice.set(this, on);
  }

  private void setTurning(boolean turns) {
    RehberApp.setScreenTurns(this, turns);
    refreshRows();
    say(
        turns
            ? "Telefonu yan çevirince ekran da döner. Dönmüyorsa telefonun kendi otomatik döndürme ayarını aç."
            : "Ekran hep dik durur.");
  }

  /** Turned on or off anywhere, also with two fingers. */
  void selfVoiceChanged() {
    refreshRows();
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
      startActivity(ShareChooser.create(this, send, "Metni paylaş"));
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
              recentList, title, "Dokun, yeniden dinle", R.drawable.ic_volume,
              () -> {
                lastRawRead = text;
                lastRead = text;
                lastLabelKey = null;
                reading = new ReadingCursor(text);
                readText.setText(text);
                readText.setTextColor(ui.color(R.color.text));
                refreshRows();
                speak(text, false);
              });
      row.setContentDescription(one + ". Yeniden dinle.");
    }
  }

  private void buildUi(Bundle saved) {
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));

    // Status bar scrim in the header's tone (edge-to-edge on API 35).
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    // The header never scrolls away: Geri and the last message stay where the hand remembers them.
    View headerView = header();
    screen.addView(headerView, new LinearLayout.LayoutParams(-1, -2));
    FrameLayout host = new FrameLayout(this);
    screen.addView(host, new LinearLayout.LayoutParams(-1, 0, 1));
    for (AppMap.Page p : AppMap.Page.values()) buildPage(p, host);

    // Bottom dock, the same on every page: the lower left corner listens, the lower right stops.
    LinearLayout dock = ui.dock(screen);
    ui.dockButton(dock, "Konuş", "Konuş", R.drawable.ic_mic, Ui.Style.PRIMARY, this::requestVoiceCommand);
    ui.dockButton(
        dock,
        "Durdur",
        "Durdur",
        R.drawable.ic_stop,
        Ui.Style.DANGER,
        () -> {
          boolean sosCancelled = cancelEmergency();
          stopNavigation("Durduruldu.", false);
          stopRecording(false);
          stopSoundMonitor(false, true);
          bargeInStopSpeechAndWait();
          if (usbRoute != null) usbRoute.cancel();
          stopTheWristband();
          if (sosCancelled) sayUrgent("Acil mesaj iptal edildi.");
        });

    AppMap.Page first = AppMap.Page.HOME;
    if (saved != null) {
      try {
        first = AppMap.Page.valueOf(saved.getString("page", first.name()));
        String back = saved.getString("page_back");
        returnTo = back == null ? null : AppMap.Page.valueOf(back);
      } catch (IllegalArgumentException ignored) {
        // a page of another version: the home page
      }
    }
    page = first;
    openPage(first);
    refreshRows();
    refreshLink(null);

    ui.onEdges(
        screen,
        e -> {
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
          ui.headerEdges(headerView, e);
          host.setPadding(e.left, 0, e.right, 0);
          ui.dockEdges(dock, e);
        });
    setContentView(screen);
  }

  /** While the wristband waits for the end of its call, STOP_ALL says that the call was cancelled (EmergencyCenter). */
  private void stopTheWristband() {
    if (ble == null) return;
    boolean waits = emergency != null && emergency.wrist.waits(SystemClock.elapsedRealtime());
    ble.send(waits ? Protocol.STOP : Protocol.STOP_ALL);
  }

  @Override
  public boolean onKeyDown(int keyCode, KeyEvent event) {
    if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN) {
      // Single-action hardware barge-in: silences TTS, cancels waiting & wristband immediately.
      bargeInStopSpeechAndWait();
      stopTheWristband();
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
    cancelListening();
    stopSpeechAndWait();
  }

  /** Without cancelling the recogniser: after "dur" a late "düştüm" may still come (VoiceTurn). */
  private void stopSpeechAndWait() {
    waitingToSay.clear();
    endWait();
    whereRequest++;
    if (tts != null) tts.stop();
    restoreSpeechRateIfSlow();
    if (audioCue != null) {
      audioCue.abandonSpeechDuckFocus();
      audioCue.cancelVibration();
    }
  }

  /** Connection badge in the bracelet card, derived from link state and the last status text. */
  private void refreshLink(String message) {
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
    for (TextView c : links) {
      ui.chip(c, text, tone);
      c.setContentDescription("Bileklik: " + text);
    }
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
    final String fitted;
    try {
      // Up to 500 phone points become at most 100 RBR2 points the wristband accepts.
      RouteSimplifier.Result fit = RouteSimplifier.forWristband(route);
      bytes = RouteBinary.encode(fit.points);
      fitted = fit.speech();
    } catch (IllegalArgumentException e) { say(e.getMessage()); return; }
    java.util.List<android.hardware.usb.UsbDevice> attached = usbRoute.devices();
    if (attached.isEmpty()) { say("Uyumlu bileklik USB bağlantısı yok. USB host destekli telefon ve bilekliğin veri bağlantısını kullan."); return; }
    if (!fitted.isEmpty()) say(fitted);
    if (attached.size() == 1) { usbRoute.send(attached.get(0), bytes); return; }
    String[] labels = new String[attached.size()];
    for (int i = 0; i < labels.length; i++) labels[i] = "Bileklik USB " + (i + 1) + " • " + attached.get(i).getDeviceName();
    SelfVoice.show(new AlertDialog.Builder(this).setTitle("Rotanın kaydedileceği bilekliği seç")
      .setItems(labels, (dialog, index) -> usbRoute.send(attached.get(index), bytes))
      .setNegativeButton("Vazgeç", null));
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
      SelfVoice.ask(this, missing.toArray(new String[0]), PERMS);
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
    if (request == BACKGROUND_PERM) {
      if (Build.VERSION.SDK_INT >= 31 && !has(Manifest.permission.BLUETOOTH_CONNECT)) {
        say("Yakındaki cihazlar izni verilmedi; arka planda çalışma açılamadı.");
        return;
      }
      enableBackgroundMode();
      if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
          && !has(Manifest.permission.POST_NOTIFICATIONS))
        say("Bildirim izni verilmedi; çalıştığını gösteren bildirim görünmeyebilir.");
      return;
    }
    if (request == SMS_PERM) {
      boolean smsAsked = Arrays.asList(p).contains(Manifest.permission.SEND_SMS);
      boolean granted = has(Manifest.permission.SEND_SMS);
      String message = pendingSosMessage;
      pendingSosMessage = null;
      if (message != null) {
        if (granted) emergency.sendSms(pendingSosReason, message);
        else {
          sayUrgent("SMS izni verilmedi; paylaşım ekranı açılıyor.");
          emergency.escalateToShare(pendingSosReason, message, true, null);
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
    // Off screen (background mode) no live region is announced: a lost link is spoken, because
    // fall and SOS alerts from the band depend on it.
    if (message.contains("kesildi") && (visible ? !isTalkBackActive() : background))
      sayUrgent(message);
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
        refreshRows();
      }
      // Sync user profile and quiet/school mode to firmware using BLE v1 extensions.
      ble.profileSync().connected(SystemClock.elapsedRealtime());
      sendProfile.run();
      ble.send(quietMode ? Protocol.QUIET_ON : Protocol.QUIET_OFF);
      // A wristband that has just shown that it borrows the phone's position: the service needs the
      // location type now, off screen Android does not give it any more.
      if (visible && backgroundMode && PhonePosition.mayAsk(this, lastBleAddress)) syncBackgroundService();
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
    eventLog.add(SystemClock.elapsedRealtime(), eventId, p[6] & 255);
    int acknowledged = ble == null ? -1 : ble.profileSync().acknowledged();
    if (acknowledged >= 0) knownProfile(ble.connectedAddress(), acknowledged);
    String lowBattery = batteryWarning.onEvent(eventId, low, usb, mv);
    if (lowBattery != null && (visible || background)) say(lowBattery);
    // Fall / SOS, and the FALL_CANCELLED / STOP that may cancel them, are acted on once by
    // EmergencyCenter (LinkHub's safety sink, before this listener): also in the background and
    // with this screen gone. Here only the wrist tap of the screen's profile.
    if (EmergencyFlow.startsEmergency(eventId)) {
      if (audioCue != null) audioCue.vibrateTap(250L, profile);
      return;
    }
    if (!visible && !background) return;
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
        if (visible) launchInstant(InstantReadActivity.MODE_TEXT);
        break;
      case Protocol.EVT_CAMERA_RESULT: {
        // The band plays a successful answer itself; the phone names a failure.
        String msg = Protocol.describeExtendedEvent(eventId, resultCode);
        if (!msg.isEmpty()) say(msg);
        else status.setText("Bileklik okumayı tamamladı.");
        break;
      }
      case Protocol.EVT_REPEAT:
        speak(lastSpeech, false);
        break;
      case Protocol.EVT_STOPPED:
        // The prototype answers the phone's own STOP with this event too: only the button on the
        // wrist ends something here, never a sentence that is being said or a route just started.
        if (!EmergencyPlan.braceletEventCancels(
            eventId, ble == null ? Long.MAX_VALUE : ble.msSinceStopWritten(SystemClock.elapsedRealtime()))) break;
        stopNavigation("Bileklikten durduruldu. Devam etmek için iki düğmeyi birlikte tut.", false);
        bargeInStopSpeechAndWait();
        break;
      case Protocol.EVT_LINK_LOST:
        stopNavigation("Telefon iletişimi durdu. Bilekliği yeniden etkinleştir.", true);
        break;
      case Protocol.EVT_ASK_VOICE:
        // Wristband push-to-talk Q&A trigger: start hands-free voice immediately.
        if (visible) requestVoiceCommand();
        else saySosQuestion();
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

  /** One tap opens the values, the current one marked; the choice is heard at the new speed. */
  private void chooseSpeed() {
    if (isFinishing() || isDestroyed()) return;
    SelfVoice.show(
        new AlertDialog.Builder(this)
            .setTitle("Konuşma hızı")
            .setSingleChoiceItems(
                SPEECH_RATE_LABELS,
                speechRateIndex,
                (d, which) -> {
                  d.dismiss();
                  setSpeed(which);
                })
            .setNegativeButton("Vazgeç", null));
  }

  private void setSpeed(int index) {
    speechRateIndex = Math.max(0, Math.min(SPEECH_RATES.length - 1, index));
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putInt("speech_rate_idx", speechRateIndex)
        .apply();
    if (ttsReady && tts != null) tts.setSpeechRate(SPEECH_RATES[speechRateIndex]);
    refreshRows();
    say("Konuşma hızı: " + SPEECH_RATE_LABELS[speechRateIndex].toLowerCase(Locale.forLanguageTag("tr-TR")) + ".");
  }

  private void say(String s) {
    sayInternal(s, false);
  }

  /** Urgent safety speech (smoke alarm, siren, car horn, fall/SOS): bypasses quiet/school mode. */
  private void sayUrgent(String s) {
    sayInternal(s, true);
  }

  private void sayInternal(String s, boolean urgent) {
    if (s == null || s.trim().isEmpty() || waits(s, urgent)) return;
    if (urgent) withNobodyListening(s, all -> show(all, true));
    else show(withWhatWaited(s), false);
  }

  /** Someone is speaking to the phone, here, to the camera or to the assistant: only what is urgent does not wait. */
  private boolean waits(String s, boolean urgent) {
    if (urgent || !Ears.listening()) return false;
    if (!waitingToSay.contains(s)) waitingToSay.add(s);
    return true;
  }

  /** Urgent words end the listening, wherever it is: the microphone would hear them as the user's (Ears). */
  private void withNobodyListening(String s, java.util.function.Consumer<String> speech) {
    Runnable heard = Ears.close(SystemClock.elapsedRealtime());
    speech.accept(Ears.speaking(s));
    lastSpeech = s; // "tekrar et" is for this, not for the invitation to say it again
    if (heard != null) heard.run();
  }

  private final Ears.Ear ear =
      new Ears.Ear() {
        @Override
        public boolean listens() {
          return voice.open();
        }

        @Override
        public Runnable close() {
          boolean number = captureContactByVoice;
          VoiceTurn.Act cut = voice.cut();
          speechRecognizer.stopListening(); // not cancel(): it may owe a call for help
          endListening();
          if (cut == null || !(cut.call || (!number && stopMayGoOn()))) return null;
          return () -> cutShort(cut, number);
        }
      };

  private String withWhatWaited(String s) {
    waitingToSay.remove(s);
    waitingToSay.add(s);
    String all = String.join(" ", waitingToSay);
    waitingToSay.clear();
    return all;
  }

  private void show(String s, boolean urgent) {
    lastSpeech = s;
    // Life-safety alerts use ASSERTIVE live region so TalkBack interrupts immediately; routine
    // updates use POLITE to avoid cutting off user navigation or double-speaking.
    // A live region in a background window is never announced, so urgent speech (SOS, fall,
    // failed emergency message) goes straight to TTS while the app is not on screen.
    // In background mode a live region is never announced, so all speech goes to TTS then.
    // While the microphone is still closing TalkBack would keep silent (Ears): spoken here then.
    boolean unheard = urgent && isTalkBackActive() && Ears.closing(SystemClock.elapsedRealtime());
    if (isTalkBackActive() && !unheard && (visible || (!urgent && !background))) {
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
    status.setAccessibilityLiveRegion(
        unheard ? View.ACCESSIBILITY_LIVE_REGION_NONE : View.ACCESSIBILITY_LIVE_REGION_POLITE);
    status.setText(s);
    if (!quietMode || urgent) speak(s, urgent);
    else if (audioCue != null) audioCue.vibrateTap(30L, profile);
  }

  private void setSmartMode(boolean on) {
    smartMode = on;
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putBoolean("smart_read_mode", smartMode)
        .apply();
    refreshRows();
    say(
        smartMode
            ? "Akıllı okuma açık. Tarihi geçmiş SKT uyarısı, dozaj, tutar ve telefon önce okunur."
            : "Tam metin okuma seçildi.");
  }

  private void speak(String s) {
    speak(s, false);
  }

  private void speak(String s, boolean urgent) {
    if (s == null || s.trim().isEmpty() || waits(s, urgent)) return;
    if (!urgent) s = withWhatWaited(s);
    lastSpeech = s;
    if (!ttsReady || tts == null) return;
    if (quietMode && !urgent) return;
    if (audioCue != null) audioCue.requestSpeechDuckFocus();
    Bundle params = new Bundle();
    params.putFloat(
        TextToSpeech.Engine.KEY_PARAM_VOLUME, urgent ? 1.0f : profile.ttsVolumeFraction());
    int max = Math.min(3000, TextToSpeech.getMaxSpeechInputLength());
    // Doses, dates, amounts and times are spoken the Turkish way; the screen keeps the written form.
    List<String> chunks = SpeechChunker.splitForLowLatency(TrSpeechNormalizer.forTts(s), max);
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
      withNobodyListening(lastRead, all -> speak(all, true));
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

  private void setSoundMonitor(boolean on) {
    if (!on) {
      stopSoundMonitor(true, true);
      return;
    }
    pendingAudioAction = 1;
    if (has(Manifest.permission.RECORD_AUDIO)) startSoundMonitorNow();
    else SelfVoice.ask(this, new String[] {Manifest.permission.RECORD_AUDIO}, AUDIO_PERM);
  }

  private void updateSoundMonitorUi(boolean active) {
    refreshRows();
  }

  private void startSoundMonitorNow() {
    if (soundMonitor != null && soundMonitor.start()) {
      soundMonitorDesired = true;
      updateSoundMonitorUi(true);
      syncBackgroundService();
      say("Çevre sesi tanıma açıldı. " + SoundKind.describe(soundMask));
    } else {
      soundMonitorDesired = false;
      updateSoundMonitorUi(false);
      say("Mikrofon başlatılamadı.");
    }
  }

  private void stopSoundMonitor(boolean announce, boolean clearDesired) {
    boolean was = (soundMonitor != null && soundMonitor.isRunning()) || soundMonitorDesired;
    if (clearDesired) soundMonitorDesired = resumeSoundAfterVoice = false;
    if (soundMonitor != null) soundMonitor.stop();
    updateSoundMonitorUi(false);
    if (was && announce) say("Çevre sesi tanıma kapatıldı.");
  }

  private void requestVoiceCommand() {
    pendingAudioAction = 0;
    if (has(Manifest.permission.RECORD_AUDIO)) startVoiceCommandNow();
    else SelfVoice.ask(this, new String[] {Manifest.permission.RECORD_AUDIO}, AUDIO_PERM);
  }

  private void startVoiceCommandNow() {
    if (!SpeechRecognizer.isRecognitionAvailable(this)) {
      captureContactByVoice = false;
      say("Bu telefonda sesli komut servisi bulunamadı.");
      return;
    }
    if (voice.open()) {
      // Pressed again while speaking: that was all.
      finishListening();
      return;
    }
    resumeSoundAfterVoice = soundMonitor != null && soundMonitor.isRunning();
    if (resumeSoundAfterVoice) soundMonitor.stop();
    emergency.quiet();
    // "Heard you": an immediate tap + click instead of a spoken prompt that would delay the question.
    waitTick();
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
              if (!voice.open()) return;
              // Not read aloud: it names commands, and the click and the tap have said that the phone listens.
              status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
              status.setText(
                  captureContactByVoice
                      ? "Dinliyorum… Acil kişinin cep numarasını söyle."
                      : "Dinliyorum… (Saat kaç, Pil, Bu kaç lira, Oku, Renk, Işık, Ne yapabilirsin, Durdur)");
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
              if (voice.partial(sentence(partialResults), SystemClock.elapsedRealtime())) silenceNow();
              emergency.holdFor(voice);
              watchVoice();
            }

            @Override
            public void onResults(Bundle results) {
              if (!voice.open()) {
                VoiceTurn.Act late = voice.late(sentence(results));
                // In the dark nobody can answer the question that would take the countdown's place.
                if (late != null && !(late.takesBack && !visible)) obey(late, false);
                return;
              }
              VoiceTurn.Act act = voice.result(sentence(results));
              boolean number = captureContactByVoice;
              endListening();
              if (act == null) say("Sesli komut algılanamadı.");
              else obey(act, number);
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
    voice.start(SystemClock.elapsedRealtime(), captureContactByVoice);
    watchVoice();
    speechRecognizer.startListening(intent);
  }

  static String sentence(Bundle results) {
    ArrayList<String> list =
        results == null ? null : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
    return list == null || list.isEmpty() ? null : list.get(0);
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
    handler.removeCallbacks(voiceWatch);
    if (voice.open()) handler.postDelayed(voiceWatch, voice.waitMs(SystemClock.elapsedRealtime()));
  }

  private void finishListening() {
    voice.finish(SystemClock.elapsedRealtime());
    if (speechRecognizer != null) speechRecognizer.stopListening();
    watchVoice();
  }

  /** The microphone goes back to the sound monitor. */
  private void endListening() {
    handler.removeCallbacks(voiceWatch);
    captureContactByVoice = false;
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    restoreSoundAfterVoice();
  }

  /** Stops listening without an answer. */
  private void cancelListening() {
    voice.close();
    if (speechRecognizer != null) speechRecognizer.cancel();
    endListening();
  }

  /**
   * No result will come: what was heard counts, else the reason is said. {@code slow}: nothing broke,
   * the wait is over; the recogniser is left alone, because its result may still be a call for help.
   */
  private void voiceFailed(int error, boolean slow) {
    boolean number = captureContactByVoice;
    VoiceTurn.Act act = slow ? voice.giveUp() : voice.failed();
    if (slow) endListening();
    else cancelListening();
    // An answer or "gerek yok" is no command by itself, but it counts while someone is being called.
    if (act != null && (act.call || (!number
        && (act.command != VoiceCommandParser.Command.UNKNOWN || stopMayGoOn())))) {
      obey(act, number);
      return;
    }
    String hint = SpeechErrorHint.forError(error, !offlineSpeechHintGiven);
    if (SpeechErrorHint.needsOfflinePack(error)) offlineSpeechHintGiven = true;
    else if (number)
      hint = "Numara anlaşılamadı. Rakamları tek tek söyle ya da Acil kişiler ekranından yaz.";
    say(hint);
  }

  /** The sentence is over: a call for help first, then the number that was asked for, then a command. */
  private void obey(VoiceTurn.Act act, boolean number) {
    if (act.takesBack && !emergency.takeBack()) return;
    if (act.call) {
      waitingToSay.clear();
      if (act.stopToo()) {
        // Nothing is sent to the wristband: its STOP would also end its own fall alarm, and with it this call.
        endNavigation();
        stopRecording(false);
        stopSoundMonitor(false, true);
      }
      dispatchVoiceCommand(act.command, act.said, act.then == null ? null : () -> obey(act.then, number));
      return;
    }
    if (number) handleSpokenContact(act.said);
    else dispatchVoiceCommand(act.command, act.said);
    sayWhatWaited.run(); // when the command had no answer to put it in front of
  }

  private final Runnable sayWhatWaited =
      () -> {
        if (!this.waitingToSay.isEmpty() && !Ears.listening())
          say(this.waitingToSay.remove(this.waitingToSay.size() - 1));
      };

  /**
   * The sentence was interrupted (the screen went dark, a call came in, a row was touched): a call
   * for help, or the answer while one runs, is not lost; any other command is. True when it acted.
   */
  private boolean cutShort(VoiceTurn.Act act, boolean number) {
    if (act.call) obey(act, number);
    else if (number || !stopMayGoOn()) return false;
    else if (act.command == VoiceCommandParser.Command.STOP) obey(act, false);
    else return answeredSosQuestion(act.said) || emergency.cancelByRefusal(act.said);
    return true;
  }

  /** Touched while the phone listens: the finger is quicker, unless help was called for. */
  private boolean calledInstead() {
    if (!voice.open()) return false;
    boolean number = captureContactByVoice;
    VoiceTurn.Act cut = voice.failed();
    cancelListening();
    return cut != null && cutShort(cut, number);
  }

  /** "Dur" was heard: silence at once. What runs ends with the sentence: it may become "durak nerede". */
  private void silenceNow() {
    if (tts != null) tts.stop();
    if (audioCue != null) audioCue.cancelVibration();
  }

  private void restoreSoundAfterVoice() {
    if (resumeSoundAfterVoice) {
      resumeSoundAfterVoice = false;
      boolean restarted = soundMonitor != null && (visible || background) && soundMonitor.start();
      updateSoundMonitorUi(restarted);
    }
  }

  /** "İptal etme" and "dur gitme" must not stop a call for help: then the whole sentence decides. */
  private boolean stopMayGoOn() {
    return emergency.isActive() || sosQuestionOpen();
  }

  void dispatchVoiceCommand(VoiceCommandParser.Command cmd, String spoken) {
    dispatchVoiceCommand(cmd, spoken, null);
  }

  /** {@code afterNo}: what is done when the question "Acil yardım mı istiyorsun?" is answered with no. */
  private void dispatchVoiceCommand(VoiceCommandParser.Command cmd, String spoken, Runnable afterNo) {
    if (answeredSosQuestion(spoken)) return;
    if (cmd != VoiceCommandParser.Command.STOP && emergency.cancelByRefusal(spoken)) return;
    // Whatever stands on a row can be said: it does what touching the row does.
    AppMap.Item row = AppMap.chosen(spoken);
    SwitchWish wish = SwitchWish.in(spoken);
    if (row != null && row.kind == AppMap.Kind.SWITCH) {
      turn(row, wish == null ? SwitchWish.Turn.FLIP : wish.turn);
      return;
    }
    if (row != null) {
      run(row);
      if (row.opens != null) say(row.title + " sayfası.");
      return;
    }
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
        closeSosQuestion();
        stopNavigation("Sesli komutla durduruldu.", false);
        stopRecording(false);
        stopSoundMonitor(false, true);
        stopSpeechAndWait();
        stopTheWristband();
        say(sosCancelled ? "Acil mesaj iptal edildi." : "Durduruldu.");
        break;
      }
      case IDENTIFY_MONEY:
        launchInstant(InstantReadActivity.MODE_MONEY);
        break;
      case COUNT_MONEY:
        launchMoneyTally();
        break;
      case RESET_COUNT:
        say("Toplam, para sayarken sıfırlanır. Paraları say de, sonra sıfırla de.");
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
      case EMERGENCY_DRILL:
        run(AppMap.Item.DRILL);
        break;
      case EMERGENCY_PAGE:
        run(AppMap.Item.OPEN_EMERGENCY);
        say(AppMap.Item.OPEN_EMERGENCY.title + " sayfası.");
        break;
      case DIAL_EMERGENCY:
        dialEmergency();
        break;
      case SETUP_BRACELET:
        openWristbandSetup(true);
        break;
      case ASSISTANT_SETTINGS:
        openAssistant(true);
        break;
      case ASK_ASSISTANT:
        openPhoneAssistant(true);
        break;
      case GO_BACK:
        if (page == AppMap.Page.HOME) say("Ana sayfadasın.");
        else goBack();
        break;
      case GO_HOME:
        returnTo = null;
        openPage(AppMap.Page.HOME);
        say("Ana sayfa.");
        break;
      case OPEN_SETTINGS:
        returnTo = null;
        openPage(AppMap.Page.SETTINGS);
        say("Ayarlar sayfası.");
        break;
      case DESCRIBE_PAGE:
        say(AppMap.describe(page));
        break;
      case TOUR:
        say(TOUR);
        break;
      case NEXT_SENTENCE:
        say(reading.next());
        break;
      case PREVIOUS_SENTENCE:
        say(reading.previous());
        break;
      case SPELL:
        say(reading.spell());
        break;
      case FASTER:
        setSpeed(speechRateIndex + 1);
        break;
      case SLOWER:
        setSpeed(speechRateIndex - 1);
        break;
      case SCREEN_VOICE:
      case TOGGLE_QUIET_MODE:
      case TOGGLE_SOUND_MONITOR:
      case SWITCH_ROW:
        turn(wish.thing.row, wish.turn);
        break;
      case TOGGLE_FLASH:
        say("Flaş yalnız kamera açıkken yanar. Önce yazı oku de, sonra flaşı aç.");
        break;
      case NAME_THING:
        nameThing(LabelBook.nameIn(spoken));
        break;
      case MY_THINGS:
        showThings();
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
      case CONFIRM_SOS:
        askForSos(spoken, afterNo);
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
      default:
        // Not a command of the phone: the user's own assistant may know, when there is one.
        if (DeviceVault.open(this).has()) askAssistant(spoken);
        else say(QuickAnswer.unknown(spoken));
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
              || (intent == SmartTextAnalyzer.QuestionIntent.DOSAGE
                  && a.dosage != null && !a.uncertain.contains(SmartTextAnalyzer.Field.USAGE))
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

  private void setQuietMode(boolean on) {
    quietMode = on;
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putBoolean("quiet_mode", quietMode)
        .apply();
    refreshRows();
    if (ble != null && ble.isReady()) {
      ble.send(quietMode ? Protocol.QUIET_ON : Protocol.QUIET_OFF);
    }
    if (audioCue != null) audioCue.vibrateTap(45L, profile);
    sayAboutQuiet(QuickAnswer.quietModeState(quietMode, profile));
  }

  /** Whether the phone is in quiet mode cannot be felt: this one sentence is always said aloud. */
  private void sayAboutQuiet(String text) {
    boolean quiet = quietMode;
    quietMode = false;
    say(text);
    quietMode = quiet;
  }

  /** SOS button and voice command: the emergency plan (with Senior/Child confirmation). */
  private void requestCaregiverSos() {
    emergency.start(EmergencyPlan.Reason.MANUAL_SOS);
  }

  /**
   * "Acil yardım mı istiyorsun?": danger was reported or a call is in doubt. Nothing starts before
   * the yes, which may also be spoken (volume up or the bracelet's voice button).
   */
  private void askForSos(String spoken, Runnable afterNo) {
    if (isFinishing() || isDestroyed()) return;
    if (emergency.isActive()) {
      sayUrgent(
          emergency.countdownText(emergency.secondsLeft(), HeadlessPolicy.CancelHint.SCREEN_AND_VOICE));
      return;
    }
    closeSosQuestion();
    SosQuestion asked = new SosQuestion(spoken);
    askedForSos = asked;
    sosQuestion =
        new AlertDialog.Builder(this)
            .setTitle("Acil yardım")
            .setMessage(asked.text())
            .setPositiveButton(
                "Evet", (d, w) -> emergency.start(EmergencyPlan.Reason.MANUAL_SOS, true))
            .setNegativeButton(
                "Hayır",
                (d, w) -> {
                  String no = asked.declined();
                  if (afterNo == null) {
                    say(no == null ? QuickAnswer.help(profile) : no);
                    return;
                  }
                  closeSosQuestion(); // answered: the command is not one beside the open question
                  if (no != null) waitingToSay.add(no); // in front of the command's own answer
                  afterNo.run();
                })
            .setNeutralButton("112'yi ara", (d, w) -> dialEmergency())
            .setOnKeyListener((d, keyCode, event) -> volumeKeyInDialog(keyCode, event))
            .create();
    sosQuestion.setCanceledOnTouchOutside(false);
    sosQuestion.show();
    SelfVoice.shown(sosQuestion, false); // the question itself is being spoken
    saySosQuestion();
    if (!visible) askInTheDark();
  }

  private boolean sosQuestionOpen() {
    return sosQuestion != null && sosQuestion.isShowing();
  }

  private void saySosQuestion() {
    if (sosQuestionOpen()) sayUrgent(visible ? askedForSos.text() : askedForSos.textInTheDark());
  }

  private long sosQuestionUntil;
  /** Without an answer nothing is sent, as on the wristband; the question is still there when the screen is on again. */
  private final Runnable sosQuestionAgain =
      () -> {
        if (visible || !sosQuestionOpen() || SystemClock.elapsedRealtime() >= sosQuestionUntil) return;
        saySosQuestion();
        this.handler.postDelayed(this.sosQuestionAgain, SosQuestion.AGAIN_MS);
      };

  /** The screen is dark and the question open: said again, as long as the wristband waits for an answer. */
  private void askInTheDark() {
    sosQuestionUntil = SystemClock.elapsedRealtime() + SosQuestion.OPEN_MS;
    emergency.stayAwake(SosQuestion.OPEN_MS);
    handler.removeCallbacks(sosQuestionAgain);
    handler.postDelayed(sosQuestionAgain, SosQuestion.AGAIN_MS);
  }

  /** True when the sentence answered the open question or was no answer to it; else a command. */
  private boolean answeredSosQuestion(String spoken) {
    if (!sosQuestionOpen()) return false;
    switch (askedForSos.hear(spoken)) {
      case START:
        sosQuestion.getButton(AlertDialog.BUTTON_POSITIVE).performClick();
        return true;
      case DECLINE:
        sosQuestion.getButton(AlertDialog.BUTTON_NEGATIVE).performClick();
        return true;
      case AGAIN:
        sosQuestion.setMessage(askedForSos.text());
        sayUrgent(askedForSos.text());
        return true;
      default:
        return false;
    }
  }

  private void closeSosQuestion() {
    if (sosQuestion != null) sosQuestion.dismiss();
    sosQuestion = null;
  }

  /** A dialog takes the keys: without this volume up would not listen while one is open. */
  private boolean volumeKeyInDialog(int keyCode, KeyEvent event) {
    if (keyCode != KeyEvent.KEYCODE_VOLUME_UP && keyCode != KeyEvent.KEYCODE_VOLUME_DOWN) return false;
    if (event.getAction() == KeyEvent.ACTION_DOWN && event.getRepeatCount() == 0)
      onKeyDown(keyCode, event);
    return true;
  }

  // ---- Emergency: EmergencyCenter runs it, this screen is its UI ---------------------------

  /**
   * This screen as the emergency flow's UI: the countdown dialog, the child/senior confirmation,
   * the SMS permission prompt, the share sheet and its own speech path. The countdown, the SMS
   * and the off-screen notification belong to {@link EmergencyCenter}, so they never run twice
   * and, in background mode, go on when this screen is gone.
   */
  private final EmergencyCenter.Host emergencyHost =
      new EmergencyCenter.Host() {
        @Override
        public void countdown(EmergencyPlan.Reason reason, int secondsLeft) {
          closeSosQuestion(); // answered by it: "hayır" is for the countdown now
          String text = emergency.countdownText(secondsLeft, HeadlessPolicy.CancelHint.SCREEN_AND_VOICE);
          if (sosDialog == null) showSosDialog(text);
          else if (sosMessageView != null) sosMessageView.setText(text);
        }

        @Override
        public void countdownEnded() {
          dismissSosDialog();
        }

        @Override
        public boolean announce(String text) {
          MainActivity.this.sayUrgent(text);
          return true;
        }

        @Override
        public boolean visible() {
          return visible;
        }

        @Override
        public void sayUrgent(String text) {
          MainActivity.this.sayUrgent(text);
        }

        @Override
        public void quiet() {
          if (tts != null) tts.stop();
        }

        @Override
        public void countdownTick() {
          if (audioCue != null) audioCue.vibrateTap(60L, profile);
        }

        @Override
        public boolean confirm(String message, Runnable yes) {
          if (isFinishing() || isDestroyed()) return false;
          sayUrgent(message); // in quiet mode too: without the yes nothing is sent
          // The question is being spoken already.
          SelfVoice.shown(new AlertDialog.Builder(MainActivity.this)
              .setTitle("Acil yardım onayı")
              .setMessage(message)
              .setPositiveButton("Gönder", (d, w) -> yes.run())
              .setNegativeButton("Vazgeç", (d, w) -> say("İptal edildi.")).show(), false);
          return true;
        }

        @Override
        public void ask(VoiceTurn.Act act) {
          obey(act, false);
        }

        @Override
        public void requestSmsPermission(EmergencyPlan.Reason reason, String message) {
          pendingSosMessage = message;
          pendingSosReason = reason;
          SelfVoice.ask(MainActivity.this, new String[] {Manifest.permission.SEND_SMS}, SMS_PERM);
        }

        @Override
        public boolean startUi(Intent intent) {
          try {
            startActivity(intent);
            return true;
          } catch (ActivityNotFoundException e) {
            return false;
          }
        }

        @Override
        public EmergencyPlan.Fix fix() {
          return screenFix();
        }
      };

  /** Large, TalkBack-labelled countdown with Cancel first; back never cancels, it says how to stop. */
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
        () -> emergency.sendNow());
    ui.button(box, "112'yi ara", R.drawable.ic_warning, Ui.Style.OUTLINE, this::dialEmergency);
    box.addView(
        ui.text(
            "112 yalnız tuşlanır, aramayı sen başlatırsın. Acil kişilere SMS yine her zamanki gibi"
                + " gider.",
            15,
            R.color.text_muted),
        ui.matchWrap(10));
    ScrollView scroll = new ScrollView(this);
    scroll.addView(box);
    // Back does not cancel: targeting Android 16 it is a predictive edge swipe, easy to make by
    // accident. It repeats how to stop instead (İptal, "iptal", the band's STOP button).
    AlertDialog dialog =
        new AlertDialog.Builder(this)
            .setTitle("Acil yardım")
            .setView(scroll)
            .setCancelable(false)
            .setOnKeyListener(
                (d, keyCode, event) -> {
                  // Back before Android 16's predictive back (or without it).
                  if (keyCode != KeyEvent.KEYCODE_BACK) return volumeKeyInDialog(keyCode, event);
                  if (event.getAction() == KeyEvent.ACTION_UP && !event.isCanceled())
                    sayUrgent(HeadlessPolicy.SCREEN_BACK_HINT);
                  return true;
                })
            .create();
    dialog.setCanceledOnTouchOutside(false);
    sosDialog = dialog;
    dialog.show();
    SelfVoice.shown(dialog, false); // the countdown is being spoken
    Ui.holdBack(dialog.getWindow(), () -> sayUrgent(HeadlessPolicy.SCREEN_BACK_HINT));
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
    return emergency != null && emergency.cancel();
  }

  /** The position this screen knows (phone navigation, route recording), or null. */
  private EmergencyPlan.Fix screenFix() {
    long now = SystemClock.elapsedRealtime();
    EmergencyPlan.Fix best = null;
    if (!Double.isNaN(fixLat))
      best = new EmergencyPlan.Fix(fixLat, fixLon, Float.NaN, lastGps > 0 ? now - lastGps : -1L);
    if (!Double.isNaN(recLat))
      best = EmergencyPlan.Fix.better(best, new EmergencyPlan.Fix(recLat, recLon, recAcc, -1L));
    return best;
  }

  /** Opens the dialer with 112 filled in; the user presses call. Never places the call itself. */
  private void dialEmergency() {
    sayUrgent("112 tuşlandı. Aramak için arama tuşuna bas.");
    try {
      startActivity(new Intent(Intent.ACTION_DIAL, Uri.parse("tel:112")));
    } catch (ActivityNotFoundException | SecurityException e) {
      sayUrgent("Arama ekranı açılamadı. 112'yi telefonun tuş takımından ara.");
    }
  }

  // ---- Emergency contacts: accessible dialog + voice capture -------------------------------

  private LinearLayout contactsBox;
  /** Live region inside the contacts dialog (TalkBack hears results there, not behind it). */
  private TextView contactsLive;

  private void showEmergencyContactsDialog() {
    if (isFinishing() || isDestroyed()) return;
    if (contactsDialog != null && contactsDialog.isShowing()) {
      fillContactsBox();
      return;
    }
    LinearLayout wrap = ui.column();
    wrap.setPadding(ui.dp(20), ui.dp(8), ui.dp(20), ui.dp(8));
    contactsLive = ui.text("", 17, R.color.text);
    contactsLive.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    contactsLive.setVisibility(View.GONE);
    wrap.addView(contactsLive, ui.matchWrap(0));
    contactsBox = ui.column();
    wrap.addView(contactsBox, ui.matchWrap(0));
    fillContactsBox();
    ScrollView scroll = new ScrollView(this);
    scroll.addView(wrap);
    contactsDialog =
        new AlertDialog.Builder(this)
            .setTitle("Acil kişiler")
            .setView(scroll)
            .setNegativeButton("Kapat", null)
            .create();
    contactsDialog.show();
    SelfVoice.shown(contactsDialog, true);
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
              () ->
                  askDelete(
                      "Acil kişiyi sil",
                      EmergencyPlan.spoken(number) + " silinsin mi? Acil yardımda bu kişiye artık mesaj gitmez.",
                      () -> {
                        announce(emergencyContacts.remove(number).message);
                        fillContactsBox();
                      }));
      remove.setContentDescription("Sil: " + EmergencyPlan.spoken(number));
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
            if (!c.ok) {
              input.setError(c.message);
              input.requestFocus();
            }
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

  /**
   * Speaks feedback; inside the contacts dialog it is also shown there, in a live region, so
   * TalkBack hears it from the dialog itself (announceForAccessibility is deprecated in Android 16).
   */
  private void announce(String msg) {
    boolean inDialog = contactsDialog != null && contactsDialog.isShowing() && contactsLive != null;
    if (inDialog) {
      contactsLive.setVisibility(View.VISIBLE);
      if (msg.contentEquals(contactsLive.getText())) {
        contactsLive.setText("");
        contactsLive.post(() -> contactsLive.setText(msg));
      } else {
        contactsLive.setText(msg);
      }
    }
    if (inDialog && isTalkBackActive()) {
      lastSpeech = msg;
      status.setText(msg);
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
    if (!has(Manifest.permission.SEND_SMS) && emergency.hasSmsFeature()) {
      missing.add(Manifest.permission.SEND_SMS);
    }
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
        && !has(Manifest.permission.POST_NOTIFICATIONS)) {
      missing.add(Manifest.permission.POST_NOTIFICATIONS);
    }
    if (!missing.isEmpty()) {
      pendingSosMessage = null;
      SelfVoice.ask(this, missing.toArray(new String[0]), SMS_PERM);
    }
  }

  private void startContactVoiceCapture() {
    if (emergencyContacts.load().size() >= EmergencyPlan.MAX_CONTACTS) {
      say("En fazla 3 acil kişi kaydedilebilir. Önce birini sil.");
      showEmergencyContactsDialog();
      return;
    }
    if (contactsDialog != null && contactsDialog.isShowing()) contactsDialog.dismiss();
    cancelListening();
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

  /** Centre of a photo on a ~32x32 grid for the banknote colour cue. */
  private static int[] centerSamples(Bitmap bmp) {
    int w = bmp.getWidth(), h = bmp.getHeight();
    if (w <= 0 || h <= 0) return new int[0];
    float edge = (1f - BanknoteRecognizer.WINDOW) / 2f;
    int x0 = (int) (w * edge), x1 = Math.max(x0 + 1, (int) (w * (1f - edge)));
    int y0 = (int) (h * edge), y1 = Math.max(y0 + 1, (int) (h * (1f - edge)));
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

  private void chooseProfile() {
    if (isFinishing() || isDestroyed()) return;
    UserProfile[] all = UserProfile.values();
    String[] names = new String[all.length];
    for (int i = 0; i < names.length; i++) names[i] = all[i].spokenDescription;
    SelfVoice.show(
        new AlertDialog.Builder(this)
            .setTitle("Kullanım profili")
            .setSingleChoiceItems(
                names,
                profile.ordinal(),
                (d, which) -> {
                  d.dismiss();
                  if (all[which] != profile) setProfile(all[which]);
                })
            .setNegativeButton("Vazgeç", null));
  }

  /** When it changes, until the wristband has acknowledged it, but not into a fall alarm there (ProfileSync). */
  private final Runnable sendProfile =
      () -> {
        this.handler.removeCallbacks(this.sendProfile);
        if (ble == null || !ble.isReady()) return; // the next connection sends it
        ProfileSync sync = ble.profileSync();
        int wanted = Protocol.commandForProfile(profile), known = knownProfile(ble.connectedAddress());
        long now = SystemClock.elapsedRealtime(), wait = sync.waitMs(wanted, known, now, emergency.isActive());
        if (wait <= 0) {
          ble.send(wanted);
          sync.sent(now);
          wait = sync.waitMs(wanted, known, now, false);
        }
        if (wait != ProfileSync.NEVER) this.handler.postDelayed(this.sendProfile, wait);
      };

  /** The profile that this wristband acknowledged last, or -1. */
  private int knownProfile(String address) {
    String[] known = getSharedPreferences("rehber_prefs", MODE_PRIVATE).getString("wristband_profile", "").split(" ");
    return known.length == 2 && known[0].equals(address) ? Integer.parseInt(known[1]) : -1;
  }

  private void knownProfile(String address, int opcode) {
    getSharedPreferences("rehber_prefs", MODE_PRIVATE).edit().putString("wristband_profile", address + " " + opcode).apply();
  }

  private void setProfile(UserProfile chosen) {
    boolean wasLarge = profile.highContrastLargeUi;
    profile = chosen;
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
    if (ble != null) ble.profileSync().changed(SystemClock.elapsedRealtime());
    sendProfile.run();
    refreshRows();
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
    tts.speak(TrSpeechNormalizer.forTts(s), TextToSpeech.QUEUE_ADD, params, "speech-more-last");
  }

  private void launchInstant(String mode) {
    launchInstant(mode, SmartTextAnalyzer.QuestionIntent.FULL);
  }

  private void launchMoneyTally() {
    pendingMoneyTally = true;
    launchInstant(InstantReadActivity.MODE_MONEY);
    // Not launched (busy or off screen): the flag must not leak into a later plain money read.
    if (!visible || ocrBusy) pendingMoneyTally = false;
  }

  private void launchInstant(String mode, SmartTextAnalyzer.QuestionIntent intent) {
    if (!visible || ocrBusy) return;
    stopNavigation("Hızlı okuma için telefon GPS’iyle takip durduruldu.", false);
    stopRecording(false);
    pendingInstantMode = mode;
    pendingInstantIntent = intent == null ? SmartTextAnalyzer.QuestionIntent.FULL : intent;
    if (has(Manifest.permission.CAMERA)) {
      startInstantActivity(mode);
    } else {
      SelfVoice.ask(this, new String[] {Manifest.permission.CAMERA}, CAMERA_PERM);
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
    i.putExtra(InstantReadActivity.EXTRA_ANNOUNCE, pendingInstantAnnounce);
    pendingInstantAnnounce = false;
    i.putExtra(
        InstantReadActivity.EXTRA_MONEY_TALLY,
        pendingMoneyTally && InstantReadActivity.MODE_MONEY.equals(mode));
    pendingMoneyTally = false;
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
    b.putString("page", page.name());
    if (returnTo != null) b.putString("page_back", returnTo.name());
    if (pendingExportId != null) b.putString("export_id", pendingExportId);
  }

  @Override
  protected void onActivityResult(int request, int result, Intent data) {
    super.onActivityResult(request, result, data);
    if (request == ROUTE_EXPORT) {
      String id = pendingExportId;
      pendingExportId = null;
      if (result == RESULT_OK && data != null && data.getData() != null && id != null)
        writeRouteExport(id, data.getData());
      return;
    }
    if (request == WRISTBAND_SETUP) {
      // Spoken from onResume: this window is not in front yet, so TalkBack would miss it.
      if (result == RESULT_OK) announceSetupDone = true;
      return;
    }
    if (request == INSTANT_READ) {
      if (result == InstantReadActivity.RESULT_NO_CAMERA) say(InstantReadActivity.NO_CAMERA);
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
        if (InstantReadActivity.MODE_VOICE.equals(kind)) {
          VoiceTurn.Act act =
              VoiceTurn.Act.carried(
                  data.getStringExtra(InstantReadActivity.EXTRA_RESULT_COMMAND),
                  text,
                  data.getStringExtra(InstantReadActivity.EXTRA_RESULT_THEN));
          // After onResume: until then this screen counts as dark, and a question is not shown.
          handler.post(() -> obey(act, false));
          return;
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
            String key = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_LABEL_KEY);
            if (key != null) speech = LabelBook.speech(labels.nameOf(key), speech);
            lastRawRead = text;
            remember(text, speech, key);
            showReadPage();
          } else if (InstantReadActivity.MODE_MONEY.equals(kind)) {
            remember(text, text, null);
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
            // Same parser and checks as the route library (RouteJson, unit-tested).
            RouteJson.Route parsed =
                RouteJson.parse(new String(bytes, java.nio.charset.StandardCharsets.UTF_8));
            candidate.addAll(parsed.points);
            name = parsed.name;
          } catch (Exception e) {
            error = String.valueOf(e.getMessage());
          }
          final String routeName = name, failure = error;
          runOnUiThread(
              () -> {
                if (isDestroyed()) return;
                if (failure == null) {
                  route = candidate;
                  this.routeName = routeName;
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
    showReadPage();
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
      say("Henüz konum alınmadı. Açık alanda rotayı ya da rota kaydını başlatıp tekrar dene.");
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
      startActivity(ShareChooser.create(this, send, "Konumumu paylaş"));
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
      readPhoto(source, rotation)
          .addOnSuccessListener(
              read -> {
                // Values the two readings did not share are already taken out of the text.
                String text = read.text;
                readText.setText(text.isEmpty() ? "Yazı bulunamadı." : text);
                readText.setTextColor(
                    ui.color(text.isEmpty() ? R.color.text_muted : R.color.text));
                String spoken =
                    SmartTextAnalyzer.answer(
                        text, read.analysis, SmartTextAnalyzer.QuestionIntent.FULL, profile, smartMode);
                if (read.unsurePlace) spoken += " Bütün kâğıt kadraja girecek kadar uzaklaşıp yeniden çek.";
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
                  remember(text, spoken, null);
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

  /**
   * A photograph has no next frame to compare with, so a text with an expiry date, dose or price is
   * read a second time from a rescaled copy; what the two readings do not share is left out.
   */
  private Task<CriticalValueLock.Decision> readPhoto(Bitmap image, int rotation) {
    return recognizer
        .process(InputImage.fromBitmap(image, rotation))
        .onSuccessTask(
            first -> {
              String text = first.getText().trim();
              List<String> unsure = image.isRecycled() ? null : InstantReadActivity.unsureWords(first, image, rotation);
              LocalDate today = LocalDate.now();
              Bitmap other =
                  CriticalValueLock.needsSecondReading(text, today) && !image.isRecycled()
                      ? rescaled(image) : null;
              if (other == null) return Tasks.forResult(CriticalValueLock.ofTwoReadings(text, "", unsure, today));
              return recognizer
                  .process(InputImage.fromBitmap(other, rotation))
                  .continueWith(
                      second -> {
                        other.recycle();
                        String again = second.isSuccessful() ? second.getResult().getText() : "";
                        return CriticalValueLock.ofTwoReadings(text, again, unsure, today);
                      });
            });
  }

  /** The same picture at another size, so that letters fall on other pixels; null without memory. */
  static Bitmap rescaled(Bitmap image) {
    float scale = Math.max(image.getWidth(), image.getHeight()) >= 1200 ? 0.75f : 1.5f;
    try {
      return Bitmap.createScaledBitmap(
          image, Math.max(1, Math.round(image.getWidth() * scale)),
          Math.max(1, Math.round(image.getHeight() * scale)), true);
    } catch (OutOfMemoryError | IllegalArgumentException e) {
      return null;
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
      if (backgroundMode && syncBackgroundService())
        say("Rota takibi başladı. Arka planda çalış açık: ekran kapansa da sürer.");
      else say("Rota takibi başladı. Uygulama ekranda açık kalmalı.");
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

  /** On this phone only; true when a route was being followed. */
  private boolean endNavigation() {
    boolean was = navigating;
    navigating = false;
    showNavigating();
    hold = false;
    fixLat = fixLon = Double.NaN;
    if (locations != null) locations.removeUpdates(this);
    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    return was;
  }

  private void stopNavigation(String reason, boolean announce) {
    boolean was = endNavigation();
    // Only for a route, or when the user said so: a wristband with firmware from before 26 December 2026
    // ends its own fall alarm too, and this is called whenever the screen goes dark.
    if (ble != null && (was || announce)) ble.send(Protocol.STOP);
    if (!reason.isEmpty() && (was || announce)) {
      if (announce) say(reason);
      else status.setText(reason);
    }
  }

  private void startRecording() {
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
            refreshRows();
            updateRecorderStatus();
            syncBackgroundService();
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
    refreshRows();
    updateRecorderStatus();
    if (was && announce) say("Rota kaydı durduruldu. Kayıtlı " + recorder.size() + " nokta.");
  }

  private void recordPoint(int cue) {
    if (!recording) {
      say("Önce Rota kaydı anahtarını aç.");
      return;
    }
    if (Double.isNaN(recLat)) {
      say("Henüz GPS konumu alınmadı. Açık alanda birkaç saniye bekle.");
      return;
    }
    try {
      String note = pointNote == null ? null : pointNote.getText().toString();
      Navigation.Point added =
          recorder.addWaypoint(
              recLat, recLon, recAcc, cue, RouteRecorder.instructionWithNote(cue, note));
      if (pointNote != null) pointNote.setText("");
      updateRecorderStatus();
      say(
          recorder.size()
              + ". nokta eklendi: "
              + added.instruction
              + (cue == Protocol.ARRIVED ? " Şimdi Bu rotayı kullan satırını seçebilirsin." : ""));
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
      routeName = null;
      stopRecording(false);
      showRouteInfo("Kaydedilen rota • " + ready.size() + " nokta", Ui.Tone.OK);
      say(
          "Kaydedilen rota etkinleştirildi. "
              + ready.size()
              + " nokta hazır. Saklamak için Etkin rotayı sakla satırını seç.");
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
      startActivity(ShareChooser.create(this, send, "Rota dosyasını paylaş"));
    } catch (IllegalArgumentException e) {
      say(e.getMessage());
    } catch (ActivityNotFoundException e) {
      say("Paylaşacak uygulama bulunamadı.");
    }
  }

  // ---- Route library: named routes on this phone, rename, delete, export to a file -----------

  private void showRouteLibrary() {
    io.execute(
        () -> {
          List<RouteLibrary.Entry> entries = routeLibrary.list();
          runOnUiThread(
              () -> {
                if (isFinishing() || isDestroyed()) return;
                if (entries.isEmpty()) {
                  say(
                      "Telefonda kayıtlı rota yok. Yeni rota hazırla sayfasında bir rota seçip ya da"
                          + " kaydedip Etkin rotayı sakla satırını seç.");
                  return;
                }
                String[] labels = new String[entries.size()];
                for (int i = 0; i < labels.length; i++) labels[i] = entries.get(i).label();
                final AlertDialog[] shown = new AlertDialog[1];
                // Each row also carries its actions as TalkBack custom actions: one swipe per
                // route, then "Kullan / Yeniden adlandır / Aktar / Sil" from the actions menu.
                ArrayAdapter<String> rows =
                    new ArrayAdapter<String>(this, android.R.layout.select_dialog_item, labels) {
                      @Override
                      public View getView(int position, View convert, ViewGroup parent) {
                        View row = super.getView(position, convert, parent);
                        RouteLibrary.Entry e = entries.get(position);
                        Ui.rowActions(
                            row,
                            "işlemleri aç",
                            () -> {
                              if (shown[0] != null && shown[0].isShowing()) shown[0].dismiss();
                              showRouteActions(e);
                            },
                            new String[] {"Bu rotayı kullan", "Yeniden adlandır", "Dosyaya aktar", "Sil"},
                            new Runnable[] {
                              () -> routeAction(shown[0], e, 0),
                              () -> routeAction(shown[0], e, 1),
                              () -> routeAction(shown[0], e, 2),
                              () -> routeAction(shown[0], e, 3)
                            });
                        return row;
                      }
                    };
                shown[0] =
                    SelfVoice.show(new AlertDialog.Builder(this)
                        .setTitle("Kayıtlı rotalarım (" + entries.size() + ")")
                        .setAdapter(rows, (d, which) -> showRouteActions(entries.get(which)))
                        .setNegativeButton("Kapat", null));
              });
        });
  }

  private void showRouteActions(RouteLibrary.Entry entry) {
    if (isFinishing() || isDestroyed()) return;
    String[] actions = {"Bu rotayı kullan", "Yeniden adlandır", "Dosyaya aktar", "Sil"};
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle(entry.label())
        .setItems(actions, (d, which) -> routeAction(null, entry, which))
        .setNegativeButton("Vazgeç", null));
  }

  /** 0 use, 1 rename, 2 export, 3 delete (asks first); closes the list it came from. */
  private void routeAction(AlertDialog from, RouteLibrary.Entry entry, int which) {
    if (from != null && from.isShowing()) from.dismiss();
    if (which == 0) useLibraryRoute(entry);
    else if (which == 1) askRouteName("Yeni ad", entry.name, name -> renameLibraryRoute(entry, name));
    else if (which == 2) exportLibraryRoute(entry);
    else confirmDeleteLibraryRoute(entry);
  }

  /** Runs a library operation off the main thread and speaks its Turkish result. */
  private void libraryTask(java.util.concurrent.Callable<String> work) {
    io.execute(
        () -> {
          String message;
          try {
            message = work.call();
          } catch (Exception e) {
            message = "Rota işlemi yapılamadı: " + e.getMessage();
          }
          final String m = message;
          runOnUiThread(
              () -> {
                if (!isDestroyed() && m != null) say(m);
              });
        });
  }

  private void useLibraryRoute(RouteLibrary.Entry entry) {
    io.execute(
        () -> {
          RouteJson.Route loaded = null;
          String error = null;
          try {
            loaded = routeLibrary.load(entry.id);
          } catch (IOException | IllegalArgumentException e) {
            error = e.getMessage();
          }
          final RouteJson.Route r = loaded;
          final String failure = error;
          runOnUiThread(
              () -> {
                if (isDestroyed()) return;
                if (r == null) {
                  say("Rota açılamadı: " + failure);
                  return;
                }
                stopNavigation("Rota değişti.", false);
                route = r.points;
                routeName = r.name;
                showRouteInfo(r.name + " • " + r.points.size() + " nokta", Ui.Tone.OK);
                say(r.name + " rotası seçildi. Başlangıç noktasında, bir refakatçiyle dene.");
              });
        });
  }

  private void saveActiveRoute() {
    if (route == null) {
      say("Kaydedilecek rota yok. Önce bir rota dosyası seç veya yeni rota kaydet.");
      return;
    }
    final List<Navigation.Point> toSave = route;
    askRouteName(
        "Rotaya ad ver",
        routeName == null ? "" : routeName,
        name ->
            libraryTask(
                () -> {
                  RouteLibrary.Entry e = routeLibrary.save(name, toSave);
                  runOnUiThread(() -> routeName = e.name);
                  return "Rota telefona kaydedildi: " + e.name + ".";
                }));
  }

  private void renameLibraryRoute(RouteLibrary.Entry entry, String name) {
    libraryTask(() -> "Yeni adı: " + routeLibrary.rename(entry.id, name).name + ".");
  }

  private void confirmDeleteLibraryRoute(RouteLibrary.Entry entry) {
    askDelete(
        "Rotayı sil",
        entry.name + " bu telefondan kalıcı olarak silinsin mi? Geri alınamaz.",
        () ->
            libraryTask(() -> routeLibrary.delete(entry.id) ? entry.name + " silindi." : "Rota silinemedi."));
  }

  /** The user picks where the file goes (system "save as"); nothing is shared automatically. */
  private void exportLibraryRoute(RouteLibrary.Entry entry) {
    Intent i =
        new Intent(Intent.ACTION_CREATE_DOCUMENT)
            .addCategory(Intent.CATEGORY_OPENABLE)
            .setType("application/json")
            .putExtra(Intent.EXTRA_TITLE, RouteLibrary.fileNameFor(entry.name));
    pendingExportId = entry.id;
    try {
      startActivityForResult(i, ROUTE_EXPORT);
    } catch (ActivityNotFoundException e) {
      pendingExportId = null;
      say("Dosya kaydetme ekranı bulunamadı. Rotayı JSON olarak paylaşabilirsin.");
    }
  }

  private void writeRouteExport(String id, Uri target) {
    libraryTask(
        () -> {
          byte[] json = routeLibrary.exportJson(id).getBytes(java.nio.charset.StandardCharsets.UTF_8);
          try (OutputStream out = getContentResolver().openOutputStream(target, "wt")) {
            if (out == null) throw new IOException("Dosya açılamadı");
            out.write(json);
          }
          return "Rota dosyaya aktarıldı.";
        });
  }

  private void askRouteName(String title, String initial, java.util.function.Consumer<String> done) {
    askName(title, "ROTA ADI", "Örnek: Ev - market", initial, done);
  }

  private void askName(
      String title, String labelText, String example, String initial, java.util.function.Consumer<String> done) {
    if (isFinishing() || isDestroyed()) return;
    LinearLayout box = ui.column();
    box.setPadding(ui.dp(20), ui.dp(8), ui.dp(20), ui.dp(8));
    TextView label = ui.label(labelText);
    box.addView(label, ui.matchWrap(0));
    EditText input = new EditText(this);
    input.setId(View.generateViewId());
    label.setLabelFor(input.getId());
    input.setSingleLine(true);
    input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
    input.setFilters(
        new android.text.InputFilter[] {
          new android.text.InputFilter.LengthFilter(RouteLibrary.MAX_NAME)
        });
    input.setHint(example);
    input.setTextSize(20);
    input.setMinHeight(ui.dp(56));
    input.setText(initial);
    input.setSelection(input.getText().length());
    box.addView(input, ui.matchWrap(4));
    AlertDialog dialog =
        SelfVoice.show(new AlertDialog.Builder(this)
            .setTitle(title)
            .setView(box)
            .setPositiveButton("Kaydet", null)
            .setNegativeButton("Vazgeç", null));
    // An empty name keeps the window open with the reason on the field, instead of closing it.
    dialog
        .getButton(AlertDialog.BUTTON_POSITIVE)
        .setOnClickListener(
            v -> {
              String name = RouteLibrary.cleanName(input.getText().toString());
              if (name.isEmpty()) {
                input.setError("Ad boş olamaz.");
                input.requestFocus();
                say("Ad boş olamaz.");
                return;
              }
              dialog.dismiss();
              done.accept(name);
            });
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
    if (!visible && !background) return;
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

  /**
   * Not only to keep the link alive: what the phone writes after the wristband's SOS or fall is also the
   * wristband's proof that the phone has it ("telefona gönderildi"). Do not remove the heartbeat or make it
   * rarer; the wristband waits 6.5 s, three of these ({@link BleLink#CALL_ANSWERS_MS}).
   */
  private final Runnable pulse =
      new Runnable() {
        public void run() {
          if (!visible && !background) return;
          long now = SystemClock.elapsedRealtime();
          boolean connecting = !ble.isReady() && ble.connectedAddress() != null;
          boolean observed =
              BandPresence.observing(Build.VERSION.SDK_INT, companionAddress, lastBleAddress);
          boolean borrows = PhonePosition.mayAsk(MainActivity.this, lastBleAddress);
          if (!borrows && BandPresence.shouldReconnect(
              background,
              ble.isReady(),
              connecting,
              !lastBleAddress.isEmpty(),
              observed,
              BandPresence.state(lastBleAddress),
              now - lastReconnectAt)) {
            lastReconnectAt = now;
            ble.connectAddress(lastBleAddress);
          }
          if (ble.isReady()) {
            if (now - ble.lastReceive() > 12000) {
              boolean rests = ble.rests();
              ble.disconnect();
              if (!rests) say("Bileklikten yanıt yok. Yeniden bağlan.");
            } else ble.send(Protocol.HEARTBEAT);
          }
          if (navigating && now - lastGps > 10000)
            stopNavigation("Güncel konum alınamıyor. Yönlendirme durdu.", true);
          if (borrows) waitForBand();
          if (background) RehberLinkService.update(backgroundState());
          handler.postDelayed(this, 2000);
        }
      };

  /** Off or out of reach between walks: Android links it when it is back ({@link BandPresence#shouldWait}). */
  private void waitForBand() {
    boolean mode = backgroundMode && RehberLinkService.isRunning();
    if (BandPresence.shouldWait(mode, ble.isReady(), ble.isBusy(), true, ble.msSinceItCame()))
      ble.awaitAddress(lastBleAddress);
  }

  /**
   * The system says the associated band came near or went away. Near while REHBER runs in the
   * background with the link down: connect now instead of at the next 30 s slot. Away: the pulse
   * stops retrying until it is near again (BandPresence).
   */
  private void onBandPresence(String address, BandPresence.State state) {
    if (ble == null || isDestroyed()) return;
    if (!BandPresence.observing(Build.VERSION.SDK_INT, companionAddress, lastBleAddress)
        || !CompanionPairing.sameBand(address, lastBleAddress)) return;
    boolean connecting = !ble.isReady() && ble.connectedAddress() != null;
    if (state == BandPresence.State.NEAR
        && BandPresence.connectOnAppear(background, ble.isReady(), connecting, !lastBleAddress.isEmpty())) {
      lastReconnectAt = SystemClock.elapsedRealtime();
      ble.connectAddress(lastBleAddress);
    }
  }

  // ---- Background mode ("Arka planda çalış") ----------------------------------------------

  private BackgroundPolicy.State backgroundState() {
    return new BackgroundPolicy.State(
        ble != null && ble.isReady(),
        navigating,
        recording,
        soundMonitor != null && soundMonitor.isRunning(),
        background);
  }

  private void turnBackgroundMode(boolean on) {
    if (!on) {
      setBackgroundMode(false);
      say("Arka planda çalışma kapatıldı. Uygulamadan çıkınca rota takibi ve çevre sesi durur.");
      return;
    }
    ArrayList<String> missing = new ArrayList<>();
    if (Build.VERSION.SDK_INT >= 31 && !has(Manifest.permission.BLUETOOTH_CONNECT))
      missing.add(Manifest.permission.BLUETOOTH_CONNECT);
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
        && !has(Manifest.permission.POST_NOTIFICATIONS))
      missing.add(Manifest.permission.POST_NOTIFICATIONS);
    if (!missing.isEmpty()) {
      SelfVoice.ask(this, missing.toArray(new String[0]), BACKGROUND_PERM);
      return;
    }
    enableBackgroundMode();
  }

  private void enableBackgroundMode() {
    String blocked =
        BackgroundPolicy.blockedSpeech(
            Build.VERSION.SDK_INT,
            Build.VERSION.SDK_INT < 31 || has(Manifest.permission.BLUETOOTH_CONNECT));
    if (!blocked.isEmpty()) {
      say(blocked);
      return;
    }
    setBackgroundMode(true);
    if (!syncBackgroundService()) {
      setBackgroundMode(false);
      say("Telefon arka planda çalışmaya izin vermedi.");
      return;
    }
    say(
        "Arka planda çalışma açıldı. Ekran kapansa ya da uygulamayı kapatsan da bileklik"
            + " bağlantısı ve düşme ile acil uyarısı sürer; rota takibi ve çevre sesi ekran"
            + " kapalıyken sürer. Bildirimdeki Durdur ile kapatabilirsin. Pil daha hızlı biter.");
  }

  private void setBackgroundMode(boolean on) {
    backgroundMode = on;
    getSharedPreferences("rehber_prefs", MODE_PRIVATE)
        .edit()
        .putBoolean(BackgroundPolicy.PREF_KEY, on)
        .apply();
    refreshRows();
    if (!on) {
      if (ble != null) ble.stopWaiting();
      RehberLinkService.stop(this);
    }
  }

  /** Foreground only: starts or re-types the service for what runs now; false if refused. */
  private boolean syncBackgroundService() {
    if (!backgroundMode) return false;
    int sdk = Build.VERSION.SDK_INT;
    int types =
        BackgroundPolicy.serviceTypes(
            sdk,
            sdk < 31 || has(Manifest.permission.BLUETOOTH_CONNECT),
            has(Manifest.permission.ACCESS_FINE_LOCATION)
                || has(Manifest.permission.ACCESS_COARSE_LOCATION),
            has(Manifest.permission.RECORD_AUDIO),
            BackgroundPolicy.wantsLocation(
                navigating, recording, PhonePosition.mayAsk(this, lastBleAddress)),
            soundMonitorDesired);
    if (!BackgroundPolicy.canStart(sdk, types)) return false;
    return RehberLinkService.start(this, types, backgroundState());
  }

  /** "Durdur" in the notification: the mode goes off and, off screen, the work stops now. */
  private void backgroundStoppedByUser() {
    setBackgroundMode(false);
    if (!visible) {
      background = false;
      handler.removeCallbacks(pulse);
      RehberLinkService.setScreenDriving(false);
      stopNavigation("Arka planda çalışma durduruldu. Telefon GPS’iyle takip durdu.", false);
      stopRecording(false);
      stopSoundMonitor(false, false);
    }
  }

  /** Per-sound on/off, the same 12 sounds (and bits) as the wristband; the kettle is band-only. */
  private void chooseSounds() {
    if (isFinishing() || isDestroyed()) return;
    List<SoundKind> kinds = new ArrayList<>();
    for (SoundKind k : SoundKind.values()) if (k.onPhone()) kinds.add(k);
    String[] labels = new String[kinds.size()];
    boolean[] checked = new boolean[kinds.size()];
    for (int i = 0; i < labels.length; i++) {
      labels[i] = kinds.get(i).label + (kinds.get(i).safety ? " (güvenlik)" : "");
      checked[i] = kinds.get(i).enabledIn(soundMask);
    }
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle("Hangi sesler dinlensin?")
        .setMultiChoiceItems(labels, checked, (d, which, on) -> checked[which] = on)
        .setPositiveButton(
            "Kaydet",
            (d, w) -> {
              int mask = soundMask & SoundKind.KETTLE.bit(); // band-only bit kept as it was
              for (int i = 0; i < checked.length; i++) if (checked[i]) mask |= kinds.get(i).bit();
              soundMask = mask;
              getSharedPreferences("rehber_prefs", MODE_PRIVATE)
                  .edit()
                  .putInt(SoundKind.PREF_KEY, mask)
                  .apply();
              if (soundMonitor != null) soundMonitor.setMask(mask);
              say(SoundKind.describe(mask));
            })
        .setNegativeButton("Vazgeç", null));
  }

  // ---- Diagnostics and SOS drill -------------------------------------------------------------

  private void speakDiagnostics() {
    if (ble != null) ble.requestRssi();
    // The RSSI answer takes a moment; read the snapshot after it.
    handler.postDelayed(
        () -> {
          if (isFinishing() || isDestroyed()) return;
          Diagnostics.Snapshot d = new Diagnostics.Snapshot();
          long now = SystemClock.elapsedRealtime();
          d.linkReady = ble != null && ble.isReady();
          d.rssiDbm = ble == null ? Diagnostics.UNKNOWN_RSSI : ble.lastRssi();
          d.msSinceLastPacket = ble == null || ble.lastReceive() <= 0 ? -1 : now - ble.lastReceive();
          d.seenTelemetry = seenTelemetry;
          d.batteryMv = lastBatteryMv;
          d.charging = usb;
          d.batteryLow = low;
          d.armed = armed;
          d.supportsSetup = ble != null && ble.supportsSetup();
          d.backgroundMode = backgroundMode;
          d.serviceRunning = RehberLinkService.isRunning();
          d.lastEvents = eventLog.describe(now);
          List<String> lines = Diagnostics.lines(d);
          showInfoDialog("Bileklik tanılama", String.join("\n", lines));
          say(Diagnostics.speech(d));
        },
        700);
  }

  private void chooseSosDrill() {
    if (isFinishing() || isDestroyed()) return;
    String[] kinds = {"Acil yardım düğmesi", "Bileklikteki acil düğmesi", "Düşme algılandı"};
    EmergencyPlan.Reason[] reasons = {
      EmergencyPlan.Reason.MANUAL_SOS,
      EmergencyPlan.Reason.BRACELET_SOS,
      EmergencyPlan.Reason.FALL_CONFIRMED
    };
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle("Tatbikat: hangi durum?")
        .setItems(kinds, (dlg, which) -> runSosDrill(reasons[which]))
        .setNegativeButton("Vazgeç", null));
  }

  /** Never sends: only EmergencyPlan text is built, spoken and shown. */
  private void runSosDrill(EmergencyPlan.Reason reason) {
    SosDrill.Inputs in = new SosDrill.Inputs();
    in.profile = profile;
    in.reason = reason;
    in.contacts = emergencyContacts.load();
    in.smsPermission = has(Manifest.permission.SEND_SMS);
    in.canSendSms = emergency.canSendSms();
    in.fix = emergency.currentFix();
    in.batteryPercent = emergency.phoneBatteryPercent();
    LocalTime t = LocalTime.now();
    in.hour = t.getHour();
    in.minute = t.getMinute();
    in.braceletConnected = ble != null && ble.isReady();
    in.backgroundMode = backgroundMode;
    in.notificationsAllowed =
        Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU
            || has(Manifest.permission.POST_NOTIFICATIONS);
    SosDrill.Plan plan = SosDrill.plan(in);
    showInfoDialog("TATBİKAT • gerçek mesaj gönderilmez", String.join("\n\n", plan.steps));
    say(plan.speech());
  }

  private void showInfoDialog(String title, String text) {
    if (isFinishing() || isDestroyed()) return;
    TextView body = ui.text(text, 17, R.color.text);
    body.setTextIsSelectable(true);
    body.setPadding(ui.dp(20), ui.dp(8), ui.dp(20), ui.dp(8));
    ScrollView scroll = new ScrollView(this);
    scroll.addView(body);
    SelfVoice.show(new AlertDialog.Builder(this).setTitle(title).setView(scroll).setPositiveButton("Kapat", null));
  }

  @Override
  protected void onResume() {
    super.onResume();
    visible = true;
    // The setup screen may have associated (or forgotten) a band meanwhile.
    SharedPreferences resumePrefs = getSharedPreferences("rehber_prefs", MODE_PRIVATE);
    companionAddress = CompanionPairing.normalize(resumePrefs.getString(CompanionPairing.PREF_ADDRESS, ""));
    String savedBand = resumePrefs.getString("last_ble_address", "");
    if (!savedBand.isEmpty() && (ble == null || !ble.isReady())) lastBleAddress = savedBand;
    background = false;
    handler.removeCallbacks(pulse);
    handler.post(pulse);
    // This screen's pulse keeps the link alive now; the service's own pulse pauses.
    RehberLinkService.setScreenDriving(true);
    // In the foreground: (re)start the service with the types for what runs now.
    if (backgroundMode && !syncBackgroundService())
      status.setText("Arka planda çalış açık ama telefon izin vermedi; ayarları kontrol et.");
    RehberLinkService.update(backgroundState());
    if (pendingQuick != null) {
      final String quick = pendingQuick;
      pendingQuick = null;
      // After the window is in front, so TalkBack and the camera screen get the focus in order.
      handler.postDelayed(() -> runQuickAction(quick), 350);
    }
    // Asked while the screen was dark: heard once more where it can be answered.
    if (sosQuestionOpen()) handler.postDelayed(this::saySosQuestion, 350);
    if (announceSetupDone) {
      announceSetupDone = false;
      // After TalkBack has read the returning window's title.
      handler.postDelayed(() -> say(AFTER_SETUP_SPEECH), 900);
    }
    if (soundMonitorDesired && soundMonitor != null && !soundMonitor.isRunning()
        && has(Manifest.permission.RECORD_AUDIO)) {
      updateSoundMonitorUi(soundMonitor.start());
    }
  }

  @Override
  protected void onPause() {
    // The screen went dark or a call came in while someone was speaking: what was heard so far
    // counts if it is a call for help. The microphone closes; the recogniser may still answer.
    boolean number = captureContactByVoice;
    if (voice.open() && speechRecognizer != null) speechRecognizer.stopListening();
    VoiceTurn.Act cut = voice.giveUp();
    visible = false;
    // "Arka planda çalış": heartbeat, navigation, recording and the sound monitor keep running.
    background = BackgroundPolicy.keepRunning(backgroundMode, RehberLinkService.isRunning());
    if (!background) handler.removeCallbacks(pulse);
    RehberLinkService.setScreenDriving(background);
    if (ble != null) ble.stopScan();
    if (usbRoute != null) usbRoute.pause();
    if (!background) {
      stopNavigation("Uygulama arka planda. Telefon GPS’iyle takip durdu.", false);
      stopRecording(false);
      stopSoundMonitor(false, false);
    } else {
      RehberLinkService.update(backgroundState());
    }
    endListening();
    endWait();
    whereRequest++;
    if (tts != null) tts.stop();
    restoreSpeechRateIfSlow();
    if (audioCue != null) audioCue.abandonSpeechDuckFocus();
    super.onPause();
    if (cut != null) cutShort(cut, number);
    if (background) sayWhatWaited.run();
    else waitingToSay.clear();
    if (sosQuestionOpen()) askInTheDark();
  }

  @Override
  protected void onDestroy() {
    boolean changing = isChangingConfigurations();
    // Background mode: the service keeps the link, the fall/SOS handling and a running countdown
    // (then shown as a notification) without this screen. Otherwise the countdown ends here.
    boolean serviceStays =
        !changing && HeadlessPolicy.keepServiceWithoutScreen(backgroundMode) && RehberLinkService.isRunning();
    if (emergency != null)
      emergency.detachHost(emergencyHost, HeadlessPolicy.keepCountdownWithoutScreen(changing, serviceStays));
    Ears.remove(ear);
    if (!changing) Ears.whenOver(null);
    dismissSosDialog();
    if (contactsDialog != null) contactsDialog.dismiss();
    closeSosQuestion();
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
    RehberLinkService.setOnUserStop(null);
    BandPresence.clearListener(presenceListener);
    if (!changing) {
      // The service's pulse takes over the link (background mode) …
      RehberLinkService.setScreenDriving(false);
      // … or, without background mode, nothing outlives this screen.
      if (!HeadlessPolicy.keepServiceWithoutScreen(backgroundMode)) RehberLinkService.stop(this);
    }
    LinkHub.get(this).detach(this, changing);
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
