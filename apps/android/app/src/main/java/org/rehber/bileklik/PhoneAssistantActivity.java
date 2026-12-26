package org.rehber.bileklik;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.AlarmClock;
import android.provider.Settings;
import android.speech.tts.TextToSpeech;
import android.text.InputFilter;
import android.text.InputType;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.accessibility.AccessibilityManager;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.security.GeneralSecurityException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * "Asistana sor": the same server assistant the wristband talks to (TELEFONSUZ_AJAN.md §4.1), with
 * its conversation context, long-term memory (§4.13) and connectors — mail, calendar, contacts,
 * weather (§4.14) — asked from the phone by voice or by typing. Optional: the wristband never needs
 * it.
 *
 * <p>Network: only {@link AgentApi} towards the server stored by "Asistan ve hesaplar" (HTTPS, the
 * Keystore-encrypted token, {@link HttpsClient}). Voice: 16 kHz mono PCM recorded in memory
 * ({@link VoiceRecorder}), sent once and wiped; nothing is stored. Camera frames never leave the
 * phone: camera actions in a reply are offered with the phone's own on-device reader.
 *
 * <p>Accessibility: one big "Konuş" button that works held down or as a toggle (TalkBack's double
 * tap always toggles; the volume-up key is a hardware push-to-talk), each answer is one live-region
 * bubble ("Duyulan: … Asistan: … Telefon: …"), roles are written out (never colour only), and when
 * the server waits for a spoken "evet" the Konuş button gets the focus.
 */
@SuppressLint("SetTextI18n")
public final class PhoneAssistantActivity extends Activity implements SelfVoice.Speaks {
  static final String EXTRA_ENTRY = "org.rehber.bileklik.extra.ASSISTANT_ENTRY";
  static final String ENTRY_MAIN = "main", ENTRY_VOICE = "voice", ENTRY_SHORTCUT = "shortcut",
      ENTRY_READ = "read";
  /** A question to send once the server is known (the "Günün özeti" shortcut); not exported. */
  static final String EXTRA_ASK = "org.rehber.bileklik.extra.ASSISTANT_ASK";
  /** Text read on the phone ("REHBER ile oku"); only question-sized excerpts of it are sent. */
  static final String EXTRA_CONTEXT_TEXT = "org.rehber.bileklik.extra.ASSISTANT_CONTEXT_TEXT",
      EXTRA_CONTEXT_LABEL = "org.rehber.bileklik.extra.ASSISTANT_CONTEXT_LABEL";
  private static final int AUDIO_PERM = 60, CAMERA_PERM = 61, CAMERA_READ = 62;
  private static final String PREFS = "rehber_prefs", K_HOLD = "assistant_hold_to_talk";
  private static final int MAX_BUBBLES = 40;
  private static final float[] SPEECH_RATES = {0.85f, 1.0f, 1.35f, 1.75f};

  private Ui ui;
  private UserProfile profile = UserProfile.STANDARD;
  private TextToSpeech tts;
  private boolean ttsReady, quietMode, smartMode, introPending;
  private final Handler main = new Handler(Looper.getMainLooper());
  /** One worker: one question at a time. */
  private final ExecutorService io = Executors.newSingleThreadExecutor();
  private AgentApi api;
  /** Bumped on destroy; late answers of an older screen are dropped. */
  private int generation;
  private boolean busy, holdMode, awaitingConfirm, touchStarted;
  private VoiceRecorder recorder;
  /** Start/stop earcons: with TalkBack on, the talk button does not change while recording. */
  private AudioCuePlayer audioCue;
  /** Offers on screen, rebuilt after a configuration change. */
  private final List<AgentReplyPlan.Step> shownOffers = new ArrayList<>();
  private Ui.Tone statusTone = Ui.Tone.NEUTRAL;
  private String lastSpeech = "";
  private String pendingCameraMode, pendingCameraQuestion;
  /** EXTRA_ASK, sent once after the server is loaded (first creation only). */
  private String askOnReady;
  /** A shared text the typed questions are about, or null. */
  private String contextText, contextLabel;
  private LinearLayout contextBox;

  private ScrollView scroll;
  private LinearLayout conversation, offers, connectBox;
  private TextView status, emptyNote, liveBubble;
  private Button talk, send;
  private EditText input;
  private CheckBox holdToggle;
  private Runnable pendingFocus;
  private long waitStartedAt;

  private final Runnable waitPoll =
      new Runnable() {
        @Override
        public void run() {
          if (!busy) return;
          long waited = SystemClock.elapsedRealtime() - waitStartedAt;
          if (waited >= 8000 && waited < 8300)
            setStatus(
                "Cevap hâlâ bekleniyor; asistan e-postana ya da takvimine bakıyor olabilir.",
                Ui.Tone.INFO, true);
          main.postDelayed(this, 300);
        }
      };

  // ---- Layout ------------------------------------------------------------------------------

  @Override
  protected void onCreate(Bundle state) {
    super.onCreate(state);
    setTitle("Asistana sor");
    // Mail and calendar answers appear here: no thumbnail in the task switcher.
    if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(false);
    SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
    profile = UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
    quietMode = prefs.getBoolean("quiet_mode", false);
    smartMode = prefs.getBoolean("smart_read_mode", true);
    holdMode = prefs.getBoolean(K_HOLD, false); // one tap, as on the main screen
    introPending = state == null && !ENTRY_MAIN.equals(getIntent().getStringExtra(EXTRA_ENTRY));
    if (state == null) askOnReady = getIntent().getStringExtra(EXTRA_ASK);
    if (askOnReady != null) introPending = false; // the answer itself is the first thing said
    String shared = getIntent().getStringExtra(EXTRA_CONTEXT_TEXT);
    if (shared != null) {
      String clean = SharedText.clean(shared).text;
      if (!clean.isEmpty()) {
        contextText = clean;
        String label = getIntent().getStringExtra(EXTRA_CONTEXT_LABEL);
        contextLabel = label == null || label.trim().isEmpty() ? "Paylaşılan metin" : label.trim();
      }
    }
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    audioCue = new AudioCuePlayer(this);
    recorder =
        new VoiceRecorder(
            new VoiceRecorder.Listener() {
              @Override
              public void onFull() {
                stopListening(true, "15 saniye doldu; gönderiliyor.");
              }

              @Override
              public void onQuiet(boolean spoke) {
                if (holdMode) return; // the finger says when
                if (spoke) stopListening(true, null);
                else stopListening(false, "Konuşma duymadım. Konuş düğmesine bir kez dokun ve sorunu söyle.");
              }

              @Override
              public void onFailed() {
                stopListening(false, null);
                announce("Mikrofon kesildi. Yeniden dene ya da yazarak sor.", Ui.Tone.BAD);
              }
            });
    Ears.add(ear);
    buildUi();
    Object kept = getLastNonConfigurationInstance();
    if (kept instanceof Kept) restore((Kept) kept);
    final int rateIndex = prefs.getInt("speech_rate_idx", profile.speechRateIndex);
    tts =
        new TextToSpeech(
            this,
            s -> {
              if (s != TextToSpeech.SUCCESS || tts == null) return;
              int lang = tts.setLanguage(new Locale("tr", "TR"));
              ttsReady = lang != TextToSpeech.LANG_MISSING_DATA && lang != TextToSpeech.LANG_NOT_SUPPORTED;
              if (ttsReady) tts.setSpeechRate(SPEECH_RATES[Math.max(0, Math.min(3, rateIndex))]);
              if (ttsReady && introPending && !isTalkBackActive()) {
                introPending = false;
                speak(
                    contextText != null
                        ? "Asistana sor. Paylaşılan metin ekli. Sorunu yaz ya da hazır sorulardan birini seç."
                        : "Asistana sor. Konuşmak için Konuş düğmesine "
                            + (holdMode ? "basılı tut" : "dokun")
                            + " ya da ses açma tuşunu kullan.");
              }
            });
    loadServer();
  }

  @SuppressLint("ClickableViewAccessibility") // onTalkTouch calls performClick on release
  private void buildUi() {
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    LinearLayout header = ui.screenHeader(screen, ui.backButton(this::finish), "Asistana sor");
    scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.setClipToPadding(false);
    LinearLayout page = ui.column();
    scroll.addView(page);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

    LinearLayout root = ui.column();
    page.addView(root, new LinearLayout.LayoutParams(-1, -2));

    connectBox = ui.column();
    Ui.paneTitle(connectBox, "Sunucuya bağlı değil");
    root.addView(connectBox, ui.matchWrap(0));
    ui.note(
        connectBox,
        "Bu telefon henüz sunucuna bağlı değil. Asistan ve hesaplar ekranında karekodu tara ya da"
            + " adresi ve belirteci yaz; sonra buraya dön.",
        R.drawable.ic_warning,
        Ui.Tone.WARN);
    ui.button(
        connectBox,
        "Sunucuya bağlan (Asistan ve hesaplar)",
        R.drawable.ic_info,
        Ui.Style.PRIMARY,
        this::openManagement);
    connectBox.setVisibility(View.GONE);

    if (contextText != null) buildContextCard(root);

    ui.section(root, "KONUŞMA");
    conversation = ui.column();
    root.addView(conversation, ui.matchWrap(4));
    emptyNote =
        ui.note(
            conversation,
            "Henüz soru yok. Örneğin: “Okunmamış mailim var mı?”, “Yarın hava nasıl?”, “Bunu"
                + " hatırla: kızımın adı Elif.”",
            R.drawable.ic_info,
            Ui.Tone.NEUTRAL);

    offers = ui.column();
    Ui.paneTitle(offers, "Telefonda yapılabilecekler");
    root.addView(offers, ui.matchWrap(0));
    offers.setVisibility(View.GONE);

    TextView inputLabel = ui.text("Yazarak sor", 16, R.color.text_muted);
    inputLabel.setTypeface(ui.medium);
    root.addView(inputLabel, ui.matchWrap(18));
    input = new EditText(this);
    input.setId(View.generateViewId());
    inputLabel.setLabelFor(input.getId());
    input.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, profile.highContrastLargeUi ? 22 : 20);
    input.setMinHeight(ui.dp(64));
    input.setTextColor(ui.color(R.color.text));
    input.setHintTextColor(ui.color(R.color.text_muted));
    input.setHint("Örneğin: Bugün takvimimde ne var?");
    input.setBackground(fieldBackground());
    input.setPadding(ui.dp(16), ui.dp(12), ui.dp(16), ui.dp(12));
    input.setInputType(
        InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
    input.setMaxLines(4);
    // Mail and calendar words stay out of the keyboard's learning.
    input.setImeOptions(EditorInfo.IME_ACTION_SEND | EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
    input.setFilters(new InputFilter[] {new InputFilter.LengthFilter(AgentApi.MAX_TEXT_CHARS)});
    input.setOnEditorActionListener(
        (v, id, e) -> {
          if (id == EditorInfo.IME_ACTION_SEND) {
            sendTyped();
            return true;
          }
          return false;
        });
    root.addView(input, ui.matchWrap(6));
    send = ui.button(root, "Gönder", R.drawable.ic_send, Ui.Style.OUTLINE, this::sendTyped);
    // One tap for the day: calendar, mail and weather in one answer (the server's briefing tool).
    ui.button(root, "Günün özeti", R.drawable.ic_file, Ui.Style.OUTLINE, () -> ask(QuickActions.BRIEFING_QUESTION))
        .setContentDescription("Günün özeti: takvim, e-posta ve hava durumu tek cevapta. Yazılı olarak sorulur.");

    ui.button(root, "Son cevabı tekrar dinle", R.drawable.ic_replay, Ui.Style.OUTLINE, this::replay);

    LinearLayout examples = ui.fold(root, "Örnek sorular", "Neler sorabilirim");
    for (String q :
        new String[] {
          "Okunmamış mailim var mı?", "Bugün takvimimde ne var?", "Yarın hava nasıl?",
          "Neler hatırlıyorsun?"
        }) {
      View row = ui.listAction(examples, q, "Dokun: yazılı olarak sorulur", R.drawable.ic_send, () -> ask(q));
      row.setContentDescription(q + " Yazılı olarak sor."); // every example ends with "?"
    }

    LinearLayout more = ui.fold(root, "Ayarlar ve gizlilik", "Konuş düğmesi, listeyi temizle, hesaplar");
    holdToggle = new CheckBox(this);
    holdToggle.setText("Konuş düğmesini basılı tutarak konuş (kapalıyken bir kez dokunursun, susunca kendisi gönderir)");
    holdToggle.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, profile.highContrastLargeUi ? 21 : 18);
    holdToggle.setTextColor(ui.color(R.color.text));
    holdToggle.setButtonTintList(android.content.res.ColorStateList.valueOf(ui.color(R.color.primary)));
    ui.showFocus(holdToggle);
    holdToggle.setMinHeight(ui.dp(64));
    holdToggle.setPadding(ui.dp(8), ui.dp(8), ui.dp(8), ui.dp(8));
    holdToggle.setChecked(holdMode);
    holdToggle.setOnCheckedChangeListener(
        (b, on) -> {
          holdMode = on;
          getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(K_HOLD, on).apply();
          refreshTalkButton();
        });
    more.addView(holdToggle, ui.matchWrap(8));
    ui.button(
        more,
        "Bu telefondaki konuşma listesini temizle",
        R.drawable.ic_delete,
        Ui.Style.DANGER_OUTLINE,
        () -> {
          clearConversation();
          announce(
              "Bu telefondaki konuşma listesi temizlendi. Sunucudaki konuşma geçmişi Asistan ve"
                  + " hesaplar ekranından silinir.",
              Ui.Tone.OK);
        });
    ui.listAction(
        more,
        "Asistan ve hesaplar",
        "Sunucu bağlantısı, hesaplar, hafıza, talimatlar ve konuşma geçmişini silme",
        R.drawable.ic_info,
        this::openManagement);
    ui.note(
        more,
        "Konuşma listesi yalnız bu ekran açıkken bu telefonun belleğinde durur; kaydedilmez."
            + " Sunucu konuşmanın son 12 turunu 30 dakika hatırlar.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);

    ui.note(
        more,
        "Bilekliğindeki asistanın aynısı. Ses ve yazı yalnız kendi REHBER sunucuna gider; ses"
            + " saklanmaz, kameradan görüntü gönderilmez.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);

    status = ui.text("Sunucu bilgisi okunuyor…", 16, R.color.text);
    status.setBackground(ui.rounded(ui.color(R.color.surface_variant), ui.color(R.color.outline), 18));
    status.setPadding(ui.dp(16), ui.dp(12), ui.dp(16), ui.dp(12));
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    LinearLayout bottom = ui.column();
    bottom.addView(ui.limitedHeight(status, 118));
    screen.addView(bottom, new LinearLayout.LayoutParams(-1, -2));

    LinearLayout dock = ui.dock(screen);
    talk = ui.dockButton(dock, "Konuş", "Konuş", R.drawable.ic_mic, Ui.Style.PRIMARY, this::onTalkClick);
    talk.setOnTouchListener(this::onTalkTouch);
    talk.setAccessibilityDelegate(
        new View.AccessibilityDelegate() {
          @Override
          public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
            super.onInitializeAccessibilityNodeInfo(host, info);
            info.addAction(
                new AccessibilityNodeInfo.AccessibilityAction(
                    AccessibilityNodeInfo.ACTION_CLICK,
                    recorder.isRunning() ? "bitir ve gönder" : "konuşmaya başla"));
          }
        });
    refreshTalkButton();

    ui.dockButton(dock, "Durdur", "Durdur", R.drawable.ic_stop, Ui.Style.DANGER, this::silence);

    ui.onEdges(
        screen,
        e -> {
          int l = e.left, r = e.right;
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
          ui.headerEdges(header, e);
          ui.dockEdges(dock, e);
          bottom.setPadding(ui.dp(16) + l, ui.dp(6), ui.dp(16) + r, ui.dp(8));
          root.setPadding(
              ui.dp(16) + l, ui.dp(4), ui.dp(16) + r, ui.dp(16));
        });
    setContentView(screen);
  }

  /** The shared text: what is sent with a question, ready-made questions, and "remove". */
  private void buildContextCard(LinearLayout root) {
    contextBox = ui.card(root);
    ui.cardTitle(
        contextBox,
        R.drawable.ic_file,
        "Paylaşılan metin",
        contextLabel + ", " + contextText.length() + " harf. Telefonda okundu.");
    ui.note(
        contextBox,
        "Yazarak sorduğunda, sorunun yanında bu metnin soruna en yakın bölümü (en çok "
            + AgentApi.MAX_CONTEXT_CHARS + " harf) ayrı bir alanda gider; sunucu onu yalnız bilgi"
            + " olarak kullanır, içindeki sözleri komut saymaz. Resim hiç gitmez. Giden bölümün başı"
            + " konuşma listesinde gösterilir. Sesli sorularda metin gitmez.",
        R.drawable.ic_info,
        Ui.Tone.INFO);
    for (String q :
        new String[] {"Kısaca özetle.", "Son ödeme tarihi ne?", "Toplam tutar ne kadar?", "Kimden gelmiş?"}) {
      View row = ui.listAction(contextBox, q, "Metin hakkında sor", R.drawable.ic_send, () -> ask(q));
      row.setContentDescription(q + " Metin hakkında yazılı olarak sor.");
    }
    ui.button(
        contextBox,
        "Metni çıkar (sorular metinsiz gider)",
        R.drawable.ic_close,
        Ui.Style.OUTLINE,
        () -> {
          contextText = null;
          contextBox.setVisibility(View.GONE);
          announce("Paylaşılan metin çıkarıldı. Sorular artık metinsiz gider.", Ui.Tone.OK);
          focus(talk);
        });
  }

  private android.graphics.drawable.Drawable fieldBackground() {
    android.graphics.drawable.StateListDrawable s = new android.graphics.drawable.StateListDrawable();
    android.graphics.drawable.GradientDrawable focused = ui.rounded(ui.color(R.color.surface), 0, 16);
    focused.setStroke(ui.dp(2), ui.color(R.color.primary));
    s.addState(new int[] {android.R.attr.state_focused}, focused);
    s.addState(new int[] {}, ui.rounded(ui.color(R.color.surface), ui.color(R.color.outline_strong), 16));
    return s;
  }

  /** The talk button says what a press does now; the state is in words, never in colour only. */
  private void refreshTalkButton() {
    if (talk == null) return;
    boolean on = recorder != null && recorder.isRunning();
    // TalkBack re-reads the focused button when its text changes: that would go into the
    // microphone. While recording with TalkBack on, the earcon and vibration say it instead.
    if (on && isTalkBackActive()) return;
    talk.setText(on ? (holdMode ? "Bırak" : "Bitir") : "Konuş");
    talk.setContentDescription(
        on
            ? talk.getText() + ". Dinliyorum, " + (holdMode ? "bırakınca gönderilir." : "susunca gönderilir.")
            : awaitingConfirm
                ? "Konuş. Asistan onay bekliyor: onaylamak için evet, vazgeçmek için hayır de."
                : holdMode
                    ? "Konuş. Basılı tutarak konuş ya da iki kez dokunup başlat, bitince yine dokun."
                    : "Konuş");
  }

  // ---- Server ------------------------------------------------------------------------------

  private void loadServer() {
    final ServerVault vault = DeviceVault.open(this);
    final String profileCode = profile.apiCode;
    io.execute(
        () -> {
          AgentApi loaded = null;
          String problem = null;
          try {
            ServerVault.Entry e = vault.load();
            if (e != null)
              loaded = new AgentApi(e.baseUrl, e.token, profileCode, HttpsClient.forServer(e.rootCaPem));
          } catch (ServerVault.Unreadable u) {
            problem = u.getMessage();
          } catch (GeneralSecurityException | RuntimeException e) {
            problem = "Bu telefondaki sunucu bilgisi kullanılamıyor. Asistan ve hesaplar ekranında silip yeniden bağlan.";
          }
          final AgentApi a = loaded;
          final String why = problem;
          main.post(
              () -> {
                if (isFinishing() || isDestroyed()) return;
                api = a;
                connectBox.setVisibility(a == null ? View.VISIBLE : View.GONE);
                if (a != null) {
                  setStatus(
                      "Hazır. Sunucu: " + ServerVault.hostOf(a.baseUrl()) + ". Konuş ya da yaz.",
                      Ui.Tone.NEUTRAL, false);
                  if (askOnReady != null && !busy) {
                    String q = askOnReady;
                    askOnReady = null;
                    ask(q);
                  }
                } else {
                  announce(
                      why != null ? why : "Sunucuya bağlı değil. Önce Asistan ve hesaplar ekranından bağlan.",
                      Ui.Tone.WARN);
                }
              });
        });
  }

  @Override
  protected void onRestart() {
    super.onRestart();
    // Back from "Asistan ve hesaplar": a server may have been stored or removed meanwhile.
    if (!busy) loadServer();
  }

  private void openManagement() {
    try {
      startActivity(new Intent(this, AssistantActivity.class));
    } catch (ActivityNotFoundException e) {
      announce("Asistan ve hesaplar ekranı açılamadı.", Ui.Tone.BAD);
    }
  }

  /** False (and says why) when there is no server yet or a question is still running. */
  private boolean ready() {
    if (api == null) {
      announce("Önce sunucuya bağlan: aşağıdaki Asistan ve hesaplar ekranını aç.", Ui.Tone.WARN);
      connectBox.setVisibility(View.VISIBLE);
      return false;
    }
    if (busy) {
      announce("Önceki soru cevaplanıyor. Biraz bekle.", Ui.Tone.INFO);
      return false;
    }
    return true;
  }

  // ---- Typed questions ---------------------------------------------------------------------

  private void sendTyped() {
    input.setError(null);
    String raw = input.getText().toString();
    try {
      AgentApi.cleanText(raw);
    } catch (IllegalArgumentException e) {
      input.setError(e.getMessage());
      input.requestFocus();
      announce(e.getMessage(), Ui.Tone.BAD);
      return;
    }
    if (ask(raw)) input.getText().clear();
  }

  /** Sends a typed question; false when nothing was sent. */
  private boolean ask(String raw) {
    cancelPendingFocus();
    if (!ready()) return false;
    final String text;
    try {
      text = AgentApi.cleanText(raw);
    } catch (IllegalArgumentException e) {
      announce(e.getMessage(), Ui.Tone.BAD);
      return false;
    }
    final boolean typedYes = awaitingConfirm && AgentApi.isYesWord(text);
    // With a shared text: X-Agent-Text is the question ONLY; the closest excerpt (≤ 2000
    // characters) goes in X-Agent-Context, data the server never takes as a command.
    final String context = contextText != null && !typedYes ? SharedText.contextFor(text, contextText) : "";
    addBubble(
        "Sen: " + text
            + (context.isEmpty()
                ? ""
                : "\nBelgeden bilgi olarak giden bölüm (" + context.length() + " harf): «"
                    + SharedText.clipWords(context, 160) + "»"),
        false,
        false);
    final AgentApi a = api;
    final int during = EmergencyCenter.get(this).request();
    run(() -> a.ask(text, context), answer -> showAnswer(answer, false, typedYes, calledOff(answer, during, text)));
    return true;
  }

  // ---- Voice questions ---------------------------------------------------------------------

  private void onTalkClick() {
    if (touchStarted) {
      touchStarted = false; // the press itself was handled by onTalkTouch
      return;
    }
    if (recorder.isRunning()) stopListening(true, null);
    else startListening();
  }

  /** Held mode: down starts, up sends. TalkBack's double tap arrives as a click and toggles. */
  @SuppressLint("ClickableViewAccessibility") // performClick is called on release
  private boolean onTalkTouch(View v, MotionEvent e) {
    if (!holdMode) return false;
    switch (e.getActionMasked()) {
      case MotionEvent.ACTION_DOWN:
        v.setPressed(true);
        touchStarted = true;
        if (!recorder.isRunning()) startListening();
        return true;
      case MotionEvent.ACTION_UP:
        v.setPressed(false);
        if (recorder.isRunning()) stopListening(true, null);
        v.performClick(); // clears touchStarted; accessibility sees the click
        return true;
      case MotionEvent.ACTION_CANCEL:
        v.setPressed(false);
        touchStarted = false;
        if (recorder.isRunning()) stopListening(false, "Kayıt iptal edildi.");
        return true;
      default:
        return true;
    }
  }

  private void startListening() {
    cancelPendingFocus();
    if (!ready()) return;
    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
      askMicrophone();
      return;
    }
    if (tts != null) tts.stop();
    EmergencyCenter.get(this).quiet();
    // While recording nothing speaks: TalkBack would read the live status into the microphone.
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
    recordedDuring = EmergencyCenter.get(this).request();
    if (!recorder.start()) {
      status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
      announce(
          "Mikrofon açılamadı; başka bir uygulama kullanıyor olabilir. Yazarak da sorabilirsin.",
          Ui.Tone.BAD);
      return;
    }
    talk.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS);
    if (audioCue != null) {
      audioCue.vibrateTap(40L, profile);
      audioCue.playEarcon(AudioCuePlayer.Earcon.ACK, profile, quietMode);
    }
    showStatus("Dinliyorum…", Ui.Tone.INFO); // not a live region while recording
    refreshTalkButton();
  }

  /** Before urgent words are spoken: what was recorded until then goes to the server, it may be a call for help. */
  private final Ears.Ear ear =
      new Ears.Ear() {
        @Override
        public boolean listens() {
          return recorder.isRunning();
        }

        @Override
        public Runnable close() {
          byte[] pcm = recorder.stop();
          afterRecording();
          if (api != null && !busy && pcm.length >= Pcm.MIN_BYTES && !Pcm.isSilent(pcm, pcm.length))
            return () -> ask(pcm);
          java.util.Arrays.fill(pcm, (byte) 0);
          showStatus(Ears.SAY_AGAIN, Ui.Tone.WARN); // said by whoever speaks now
          return null;
        }
      };

  /** {@link EmergencyCenter#request} when the recording began. */
  private int recordedDuring;

  private void ask(byte[] audio) {
    final AgentApi a = api;
    final int during = recordedDuring;
    run(() -> a.listen(audio), answer -> showAnswer(answer, true, false, calledOff(answer, during, answer.transcript)));
  }

  /**
   * "İptal" or "hayır iyiyim" while the countdown ran: it ends, and that is said. Not when it began, or help was asked
   * for again, after the user had begun to speak: the words were not about that.
   */
  private boolean calledOff(AgentApi.Answer a, int during, String said) {
    EmergencyCenter center = EmergencyCenter.get(this);
    if (during == 0 || during != center.request()) return false;
    if (!a.has("stop")) return center.cancelByRefusal(said);
    center.cancelByUser();
    return true;
  }

  private void afterRecording() {
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    refreshTalkButton();
  }

  /** Stops the recording; sends it when {@code send}, otherwise drops it. */
  private void stopListening(boolean send, String note) {
    if (!recorder.isRunning()) {
      if (!send) recorder.cancel();
      refreshTalkButton();
      return;
    }
    byte[] pcm = send ? recorder.stop() : null;
    if (!send) recorder.cancel();
    Ears.over();
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    talk.performHapticFeedback(android.view.HapticFeedbackConstants.KEYBOARD_TAP);
    if (audioCue != null) audioCue.playEarcon(AudioCuePlayer.Earcon.DONE, profile, quietMode);
    refreshTalkButton();
    if (!send) {
      if (note != null) announce(note, Ui.Tone.NEUTRAL);
      return;
    }
    if (pcm.length < Pcm.MIN_BYTES) {
      announce(AgentApi.tooShortText(), Ui.Tone.WARN);
      return;
    }
    if (Pcm.isSilent(pcm, pcm.length)) {
      java.util.Arrays.fill(pcm, (byte) 0);
      announce(
          "Ses duyulmadı. Telefonu ağzına yaklaştırıp yeniden konuş; gürültülüyse yazarak sor.",
          Ui.Tone.WARN);
      return;
    }
    if (api == null || busy) {
      java.util.Arrays.fill(pcm, (byte) 0);
      ready();
      return;
    }
    if (note != null) showStatus(note, Ui.Tone.INFO);
    ask(pcm);
  }

  private void askMicrophone() {
    String why =
        "Sesli soru için mikrofon izni gerekiyor. Söylediklerin yalnız kendi REHBER sunucuna gider,"
            + " yazıya çevrilir ve ses saklanmaz; ne telefonda ne sunucuda kaydedilir. İstemezsen"
            + " yazarak sorabilirsin.";
    boolean denied = getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean("assistant_mic_asked", false);
    // With TalkBack the dialog itself is read; the explanation is not said twice.
    boolean talkBack = isTalkBackActive();
    if (denied && !shouldShowRequestPermissionRationale(Manifest.permission.RECORD_AUDIO)) {
      if (!talkBack) announce(why, Ui.Tone.INFO);
      SelfVoice.shown(new AlertDialog.Builder(this)
          .setTitle("Mikrofon izni kapalı")
          .setMessage(why + "\n\nİzni telefon ayarlarındaki uygulama izinlerinden açabilirsin.")
          .setPositiveButton("Ayarları aç", (d, w) -> openAppSettings())
          .setNegativeButton("Vazgeç", null).show(), false);
      return;
    }
    if (!talkBack) announce(why, Ui.Tone.INFO);
    SelfVoice.shown(new AlertDialog.Builder(this)
        .setTitle("Mikrofon izni")
        .setMessage(why)
        .setPositiveButton(
            "Devam",
            (d, w) -> {
              getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean("assistant_mic_asked", true).apply();
              SelfVoice.ask(this, new String[] {Manifest.permission.RECORD_AUDIO}, AUDIO_PERM);
            })
        .setNegativeButton("Vazgeç", (d, w) -> announce("Yazarak sorabilirsin.", Ui.Tone.NEUTRAL)).show(), false);
  }

  private void openAppSettings() {
    try {
      startActivity(
          new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", getPackageName(), null)));
    } catch (ActivityNotFoundException e) {
      announce("Ayarlar açılamadı.", Ui.Tone.BAD);
    }
  }

  // ---- Running a question ------------------------------------------------------------------

  private interface Call {
    AgentApi.Answer run() throws AgentApi.AgentException;
  }

  private interface Done {
    void answer(AgentApi.Answer a);
  }

  private void run(Call call, Done done) {
    busy = true;
    send.setEnabled(false);
    waitStartedAt = SystemClock.elapsedRealtime();
    showStatus("Cevap bekleniyor…", Ui.Tone.INFO);
    main.removeCallbacks(waitPoll);
    main.postDelayed(waitPoll, 300);
    final int gen = generation;
    io.execute(
        () -> {
          AgentApi.Answer answer = null;
          AgentApi.AgentException error = null;
          try {
            answer = call.run();
          } catch (AgentApi.AgentException e) {
            error = e;
          } catch (RuntimeException e) {
            error =
                new AgentApi.AgentException(
                    AgentApi.Failure.SERVER, 0, null, "Beklenmeyen bir hata oldu. Yeniden dene.");
          }
          final AgentApi.Answer a = answer;
          final AgentApi.AgentException err = error;
          main.post(
              () -> {
                if (isFinishing() || isDestroyed() || gen != generation) return;
                busy = false;
                send.setEnabled(true);
                main.removeCallbacks(waitPoll);
                if (err == null) done.answer(a);
                else failed(err);
              });
        });
  }

  private void failed(AgentApi.AgentException e) {
    announce(e.getMessage(), Ui.Tone.BAD);
    if (e.failure == AgentApi.Failure.TOKEN) connectBox.setVisibility(View.VISIBLE);
    if (e.failure == AgentApi.Failure.NO_SPEECH_RECOGNITION) input.requestFocus();
  }

  private void showAnswer(AgentApi.Answer a, boolean voice, boolean typedYes, boolean calledOff) {
    List<AgentReplyPlan.Step> plan = AgentReplyPlan.plan(a);
    boolean wasAwaiting = awaitingConfirm;
    clearOffers();
    List<String> notes = new ArrayList<>();
    String repeat = null;
    boolean stopped = false;
    for (AgentReplyPlan.Step s : plan) {
      switch (s.kind) {
        case STOP:
          if (tts != null) tts.stop();
          stopped = true;
          break;
        case FORGET:
          clearConversation();
          lastSpeech = "";
          break;
        case REPEAT:
          repeat = lastSpeech;
          break;
        default:
          break;
      }
      if (!s.say.isEmpty()) notes.add(s.say);
      if (s.button != null) offer(s);
    }
    awaitingConfirm = a.asksConfirmation() || (typedYes && wasAwaiting);
    if (typedYes && wasAwaiting)
      notes.add("Yazılan “evet” onay sayılmaz. Onaylamak için Konuş düğmesine basıp “evet” de.");
    else if (awaitingConfirm) notes.add("Onaylamak için Konuş düğmesine basıp “evet” de; vazgeçmek için “hayır” de.");

    StringBuilder shown = new StringBuilder();
    if (voice) shown.append("Duyulan: ").append(a.transcript.isEmpty() ? "(anlaşılamadı)" : a.transcript);
    String said = !a.speech.isEmpty() ? a.speech : repeat != null && !repeat.isEmpty() ? repeat : "";
    if (!said.isEmpty()) {
      if (shown.length() > 0) shown.append('\n');
      shown.append("Asistan: ").append(said);
      if (!a.speech.isEmpty()) lastSpeech = a.speech;
    }
    if (!notes.isEmpty()) {
      if (shown.length() > 0) shown.append('\n');
      shown.append("Telefon: ").append(String.join(" ", notes));
    }
    if (shown.length() == 0) shown.append(stopped ? "Telefon: Durduruldu." : "Asistan: (sessiz cevap)");
    addBubble(shown.toString(), true, true);
    setStatus("Cevap geldi.", Ui.Tone.OK, false);
    refreshTalkButton();

    StringBuilder spoken = new StringBuilder(said);
    for (String n : notes) spoken.append(spoken.length() > 0 ? " " : "").append(n);
    // Not over a countdown that began meanwhile or was just called off; the answer is on the screen.
    if (!isTalkBackActive() && spoken.length() > 0 && !stopped && !calledOff && !EmergencyCenter.get(this).isActive())
      speak(spoken.toString());
    if (awaitingConfirm) focusTalkLater(shown.length());
    else if (offers.getChildCount() > 0) scrollTo(offers);
  }

  // ---- Offers (phone-side alternatives to wristband actions) -------------------------------

  private void clearOffers() {
    shownOffers.clear();
    offers.removeAllViews();
    offers.setVisibility(View.GONE);
  }

  private void offer(AgentReplyPlan.Step s) {
    if (!shownOffers.contains(s)) shownOffers.add(s);
    offers.setVisibility(View.VISIBLE);
    switch (s.kind) {
      case CAMERA:
        ui.button(offers, s.button, R.drawable.ic_camera, Ui.Style.PRIMARY, () -> openCamera(s.cameraMode, s.question));
        break;
      case SOS:
        ui.button(offers, s.button, R.drawable.ic_warning, Ui.Style.DANGER, () -> openQuick(QuickActions.SOS));
        ui.button(offers, "112'yi ara (numara tuşlanır, aramayı sen başlatırsın)", R.drawable.ic_warning, Ui.Style.OUTLINE, this::dial112);
        break;
      case SETUP:
        ui.button(offers, s.button, R.drawable.ic_watch, Ui.Style.OUTLINE, this::openSetup);
        break;
      case TIMER:
        ui.button(offers, s.button, R.drawable.ic_watch, Ui.Style.OUTLINE, () -> setTimer(s.minutes));
        break;
      default:
        break;
    }
  }

  /** A call for help said to the camera that this screen opened; the camera has decided what it is. */
  private void heardEmergency(VoiceTurn.Act act) {
    if (act.command == VoiceCommandParser.Command.SOS_CAREGIVER) {
      openQuick(QuickActions.SOS);
      return;
    }
    if (act.command == VoiceCommandParser.Command.DIAL_EMERGENCY) {
      dial112();
      return;
    }
    // Asked about. Behind the call stays what the user came for: the sentence may have been that.
    List<AgentReplyPlan.Step> before = act.then == null ? new ArrayList<>() : new ArrayList<>(shownOffers);
    clearOffers();
    offer(AgentReplyPlan.sos());
    for (AgentReplyPlan.Step s : before) if (s.kind != AgentReplyPlan.Kind.SOS) offer(s);
    announce(EmergencyWords.question(act.said), Ui.Tone.WARN);
  }

  private void openQuick(String action) {
    try {
      startActivity(QuickActionActivity.routerIntent(this, action));
    } catch (ActivityNotFoundException e) {
      announce("Ekran açılamadı.", Ui.Tone.BAD);
    }
  }

  private void dial112() {
    try {
      startActivity(new Intent(Intent.ACTION_DIAL, Uri.parse("tel:112")));
    } catch (ActivityNotFoundException e) {
      announce("Telefon uygulaması bulunamadı. 112'yi elle ara.", Ui.Tone.BAD);
    }
  }

  private void openSetup() {
    String last = getSharedPreferences(PREFS, MODE_PRIVATE).getString("last_ble_address", "");
    try {
      startActivity(
          new Intent(this, WristbandSetupActivity.class).putExtra(WristbandSetupActivity.EXTRA_ADDRESS, last));
    } catch (ActivityNotFoundException e) {
      announce("Kurulum ekranı açılamadı.", Ui.Tone.BAD);
    }
  }

  /** The phone's clock app, with its own confirmation screen (nothing is set silently). */
  private void setTimer(int minutes) {
    Intent i =
        new Intent(AlarmClock.ACTION_SET_TIMER)
            .putExtra(AlarmClock.EXTRA_LENGTH, Math.max(1, Math.min(86_400, minutes * 60)))
            .putExtra(AlarmClock.EXTRA_MESSAGE, "REHBER hatırlatıcısı")
            .putExtra(AlarmClock.EXTRA_SKIP_UI, false);
    try {
      startActivity(i);
    } catch (ActivityNotFoundException | SecurityException e) {
      announce("Telefonda zamanlayıcı kuracak saat uygulaması bulunamadı.", Ui.Tone.BAD);
    }
  }

  /** The phone's own on-device reader; its result stays on the phone. */
  private void openCamera(String mode, String question) {
    pendingCameraMode = mode;
    pendingCameraQuestion = question;
    if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
      SelfVoice.ask(this, new String[] {Manifest.permission.CAMERA}, CAMERA_PERM);
      return;
    }
    if (tts != null) tts.stop();
    Intent i =
        new Intent(this, InstantReadActivity.class)
            .putExtra(InstantReadActivity.EXTRA_MODE, mode)
            .putExtra(InstantReadActivity.EXTRA_INTENT, question)
            .putExtra(InstantReadActivity.EXTRA_SMART_MODE, smartMode)
            .putExtra(InstantReadActivity.EXTRA_QUIET_MODE, quietMode)
            .putExtra(InstantReadActivity.EXTRA_ANNOUNCE, true);
    try {
      startActivityForResult(i, CAMERA_READ);
    } catch (ActivityNotFoundException | SecurityException e) {
      announce("Kamera açılamadı.", Ui.Tone.BAD);
    }
  }

  @Override
  protected void onActivityResult(int request, int result, Intent data) {
    super.onActivityResult(request, result, data);
    if (request != CAMERA_READ) return;
    if (result != RESULT_OK || data == null) {
      if (result == InstantReadActivity.RESULT_NO_CAMERA) announce(InstantReadActivity.NO_CAMERA, Ui.Tone.BAD);
      else announce("Telefonla okuma kapatıldı.", Ui.Tone.NEUTRAL);
      return;
    }
    String kind = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_KIND);
    String text = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_TEXT);
    String speech = data.getStringExtra(InstantReadActivity.EXTRA_RESULT_SPEECH);
    if (InstantReadActivity.MODE_VOICE.equals(kind) && text != null) {
      heardEmergency(
          VoiceTurn.Act.carried(
              data.getStringExtra(InstantReadActivity.EXTRA_RESULT_COMMAND),
              text,
              data.getStringExtra(InstantReadActivity.EXTRA_RESULT_THEN)));
      return;
    }
    if (InstantReadActivity.MODE_QR.equals(kind) && text != null) text = QrContent.redact(text);
    String said = speech != null && !speech.trim().isEmpty() ? speech : text;
    if (said == null || said.trim().isEmpty()) {
      announce("Telefonun kamerası bir şey okuyamadı.", Ui.Tone.WARN);
      return;
    }
    // Shown and said here only: nothing of it is sent to the server.
    addBubble("Telefon (kamera, telefonda kaldı): " + said, true, false);
    lastSpeech = said;
    clearOffers();
    if (!isTalkBackActive()) speak(said);
  }

  @Override
  public void onRequestPermissionsResult(int request, String[] p, int[] grants) {
    super.onRequestPermissionsResult(request, p, grants);
    boolean granted = grants.length > 0 && grants[0] == PackageManager.PERMISSION_GRANTED;
    if (request == AUDIO_PERM) {
      announce(
          granted
              ? "Mikrofon izni verildi. Konuş düğmesine " + (holdMode ? "basılı tutarak konuş." : "dokunup konuş.")
              : "Mikrofon izni verilmedi. Yazarak sorabilirsin.",
          granted ? Ui.Tone.OK : Ui.Tone.WARN);
      if (granted) focus(talk);
    } else if (request == CAMERA_PERM) {
      if (granted && pendingCameraMode != null) openCamera(pendingCameraMode, pendingCameraQuestion);
      else if (!granted) announce("Telefonla okumak için kamera izni gerekli.", Ui.Tone.WARN);
    }
  }

  // ---- Conversation list -------------------------------------------------------------------

  /**
   * Adds one bubble. {@code assistant} bubbles are marked by their text ("Asistan:", "Telefon:"),
   * a different surface and an indent — never by colour alone. {@code live}: TalkBack reads it.
   */
  private void addBubble(String text, boolean assistant, boolean live) {
    if (emptyNote != null) {
      conversation.removeView(emptyNote);
      emptyNote = null;
    }
    while (conversation.getChildCount() >= MAX_BUBBLES) conversation.removeViewAt(0);
    if (liveBubble != null) liveBubble.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
    TextView b = ui.text("", 18, R.color.text);
    b.setTextIsSelectable(true);
    b.setPadding(ui.dp(16), ui.dp(12), ui.dp(16), ui.dp(12));
    b.setBackground(
        assistant
            ? ui.rounded(ui.color(R.color.surface), ui.color(R.color.stroke_strong), 18)
            : ui.rounded(ui.color(R.color.surface_variant), ui.color(R.color.outline), 18));
    LinearLayout.LayoutParams lp = ui.matchWrap(10);
    if (assistant) lp.setMarginEnd(ui.dp(24));
    else lp.setMarginStart(ui.dp(24));
    b.setTag(assistant);
    conversation.addView(b, lp);
    if (live) {
      // A live region speaks changes: attach empty, then set the text, so exactly this is read.
      b.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
      liveBubble = b;
      b.post(() -> b.setText(text));
    } else {
      b.setText(text);
    }
    scrollTo(b);
  }

  /**
   * Font size, dark mode, locale …: the manifest keeps this screen alive (configChanges), so a
   * question in flight still gets its answer and a pending "evet" question is not lost; the views
   * are rebuilt here with the new sizes and colours, keeping the conversation, the offers, the
   * typed text and the status.
   */
  @Override
  public void onConfigurationChanged(android.content.res.Configuration config) {
    super.onConfigurationChanged(config);
    Kept kept = (Kept) onRetainNonConfigurationInstance();
    String typed = input.getText().toString();
    CharSequence statusText = status.getText();
    Ui.Tone tone = statusTone;
    int connect = connectBox.getVisibility();
    boolean contextShown = contextBox != null && contextBox.getVisibility() == View.VISIBLE;
    List<AgentReplyPlan.Step> offered = new ArrayList<>(shownOffers);
    cancelPendingFocus();
    liveBubble = null;
    contextBox = null;
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    buildUi();
    restore(kept);
    input.setText(typed);
    connectBox.setVisibility(connect);
    if (contextBox != null && !contextShown) contextBox.setVisibility(View.GONE);
    setStatus(statusText.toString(), tone, false);
    send.setEnabled(!busy);
    shownOffers.clear();
    for (AgentReplyPlan.Step s : offered) offer(s);
    refreshTalkButton();
  }

  /** The conversation across a configuration change (dark mode, font size): memory only. */
  private static final class Kept {
    final List<String> texts = new ArrayList<>();
    final List<Boolean> assistant = new ArrayList<>();
    String lastSpeech;
  }

  @Override
  public Object onRetainNonConfigurationInstance() {
    Kept k = new Kept();
    k.lastSpeech = lastSpeech;
    if (emptyNote == null)
      for (int i = 0; i < conversation.getChildCount(); i++) {
        View v = conversation.getChildAt(i);
        if (!(v instanceof TextView)) continue;
        k.texts.add(((TextView) v).getText().toString());
        k.assistant.add(Boolean.TRUE.equals(v.getTag()));
      }
    return k;
  }

  private void restore(Kept k) {
    lastSpeech = k.lastSpeech == null ? "" : k.lastSpeech;
    for (int i = 0; i < k.texts.size(); i++) addBubble(k.texts.get(i), k.assistant.get(i), false);
  }

  private void clearConversation() {
    conversation.removeAllViews();
    liveBubble = null;
    emptyNote = ui.note(conversation, "Konuşma listesi boş.", R.drawable.ic_info, Ui.Tone.NEUTRAL);
  }

  private void scrollTo(View v) {
    v.post(() -> Ui.scrollIntoView(scroll, v));
  }

  // ---- Focus -------------------------------------------------------------------------------

  /**
   * The server waits for a spoken "evet": the talk button takes the focus, after TalkBack has had
   * time to read the answer (a focus change would cut it). Any action cancels the move.
   */
  private void focusTalkLater(int chars) {
    cancelPendingFocus();
    if (!isTalkBackActive()) {
      talk.requestFocus();
      return;
    }
    if (talk.isAccessibilityFocused()) return;
    long wait = Math.min(9000L, 1200L + 55L * chars);
    pendingFocus = () -> focus(talk);
    main.postDelayed(pendingFocus, wait);
  }

  private void cancelPendingFocus() {
    if (pendingFocus != null) main.removeCallbacks(pendingFocus);
    pendingFocus = null;
  }

  /**
   * Used only when the server waits for a spoken "evet" (and after a granted microphone): the user
   * needs the talk button next, as the task requires.
   */
  @SuppressLint("AccessibilityFocus")
  private static void focus(View v) {
    v.requestFocus();
    v.performAccessibilityAction(AccessibilityNodeInfo.ACTION_ACCESSIBILITY_FOCUS, null);
  }

  // ---- Keys --------------------------------------------------------------------------------

  /** Volume up is a hardware push-to-talk (held or toggled); volume down silences or cancels. */
  @Override
  public boolean onKeyDown(int keyCode, KeyEvent event) {
    if (keyCode == KeyEvent.KEYCODE_VOLUME_UP) {
      if (event.getRepeatCount() == 0) {
        if (holdMode) {
          if (!recorder.isRunning()) startListening();
        } else if (recorder.isRunning()) stopListening(true, null);
        else startListening();
      }
      return true;
    }
    if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN) {
      if (event.getRepeatCount() == 0) {
        if (recorder.isRunning()) stopListening(false, "Kayıt iptal edildi.");
        else silence();
      }
      return true;
    }
    return super.onKeyDown(keyCode, event);
  }

  @Override
  public boolean onKeyUp(int keyCode, KeyEvent event) {
    if (keyCode == KeyEvent.KEYCODE_VOLUME_UP) {
      if (holdMode && recorder.isRunning()) stopListening(true, null);
      return true;
    }
    if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN) return true;
    return super.onKeyUp(keyCode, event);
  }

  // ---- Speech ------------------------------------------------------------------------------

  private void replay() {
    if (lastSpeech.isEmpty()) announce("Henüz cevap yok.", Ui.Tone.NEUTRAL);
    else speak(lastSpeech); // asked for: spoken even with TalkBack on
  }

  private void silence() {
    cancelPendingFocus();
    if (recorder.isRunning()) {
      stopListening(false, "Kayıt iptal edildi.");
      return;
    }
    if (tts != null) tts.stop();
    setStatus("Susturuldu.", Ui.Tone.NEUTRAL, false);
  }

  private boolean isTalkBackActive() {
    AccessibilityManager am = getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && am.isTouchExplorationEnabled();
  }

  /** Status line without speaking (TalkBack still hears it when {@code live}). */
  private void setStatus(String text, Ui.Tone tone, boolean live) {
    int saved = status.getAccessibilityLiveRegion();
    if (!live) status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
    showStatus(text, tone);
    if (!live) status.post(() -> status.setAccessibilityLiveRegion(saved));
  }

  private void showStatus(String text, Ui.Tone tone) {
    int bg, fg;
    switch (tone) {
      case OK:
        bg = R.color.ok_container;
        fg = R.color.on_ok_container;
        break;
      case BAD:
        bg = R.color.danger_container;
        fg = R.color.on_danger_container;
        break;
      case WARN:
        bg = R.color.warn_container;
        fg = R.color.on_warn_container;
        break;
      case INFO:
        bg = R.color.primary_container;
        fg = R.color.on_primary_container;
        break;
      default:
        bg = R.color.surface_variant;
        fg = R.color.text;
        break;
    }
    status.setBackground(ui.rounded(ui.color(bg), tone == Ui.Tone.NEUTRAL ? ui.color(R.color.outline) : 0, 18));
    status.setTextColor(ui.color(fg));
    status.setText(text);
    statusTone = tone;
  }

  /** Shows {@code text} and says it: through TalkBack's live region, else through TTS. */
  private void announce(String text, Ui.Tone tone) {
    if (text == null || text.isEmpty()) return;
    if (isTalkBackActive() && text.contentEquals(status.getText())) {
      status.setText("");
      status.post(() -> showStatus(text, tone));
    } else {
      showStatus(text, tone);
    }
    if (!isTalkBackActive()) speak(text);
  }

  private void speak(String text) {
    if (!ttsReady || tts == null || quietMode || text == null || text.trim().isEmpty()) return;
    Bundle params = new Bundle();
    params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, profile.ttsVolumeFraction());
    int max = Math.min(3000, TextToSpeech.getMaxSpeechInputLength());
    List<String> chunks = SpeechChunker.splitForLowLatency(TrSpeechNormalizer.forTts(text), max);
    for (int i = 0; i < chunks.size(); i++)
      tts.speak(chunks.get(i), i == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD, params, "assistant-" + i);
  }

  @Override
  protected void onPause() {
    if (recorder.isRunning()) stopListening(false, null);
    touchStarted = false;
    if (tts != null) tts.stop();
    cancelPendingFocus();
    super.onPause();
  }

  /** The finger moved on (SelfVoice). */
  @Override
  public void quiet() {
    if (tts != null && tts.isSpeaking()) tts.stop();
  }

  @Override
  protected void onDestroy() {
    generation++;
    Ears.remove(ear);
    recorder.cancel();
    io.shutdown(); // a question already sent finishes in the background; its answer is dropped
    main.removeCallbacksAndMessages(null);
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
}
