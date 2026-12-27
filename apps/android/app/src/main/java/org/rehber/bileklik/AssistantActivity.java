package org.rehber.bileklik;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.text.InputType;
import android.text.method.HideReturnsTransformationMethod;
import android.text.method.PasswordTransformationMethod;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityManager;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.IOException;
import java.security.GeneralSecurityException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * "Asistan ve hesaplar": optional management of the server assistant from the phone
 * (docs/architecture/TELEFONSUZ_AJAN.md §4.15) — connection, status, accounts (§4.14), long-term
 * memory (§4.13), standing instructions (§4.11) and privacy. The bracelet does not need the phone
 * for daily use; this screen only changes settings on the user's own REHBER server.
 *
 * <p>Network: only {@link ManageApi} towards the stored server address, HTTPS, off the main thread
 * (one worker thread, results posted back). No camera data is ever sent. The token is kept only
 * after "Bu telefondan yönet", encrypted with a Keystore key ({@link DeviceVault}); secrets are
 * never logged, the window is FLAG_SECURE and password fields are cleared once sent.
 */
@SuppressLint("SetTextI18n")
public final class AssistantActivity extends Activity implements SelfVoice.Speaks {
  /** Opened by a voice command: speak a short orientation when TalkBack is off. */
  static final String EXTRA_BY_VOICE = "org.rehber.bileklik.extra.ASSISTANT_BY_VOICE";

  private static final int QR_PHOTO = 50, CAMERA_PERM = 51;
  private static final String PREFS = "rehber_prefs", K_SETUP_URL = "setup_base_url";
  private static final String STATE_AWAITING_GOOGLE = "awaiting_google",
      STATE_QR_PENDING = "qr_pending";

  private Ui ui;
  private TextToSpeech tts;
  private boolean ttsReady, quietMode, speakIntro;
  private final Handler main = new Handler(Looper.getMainLooper());
  /** One worker: requests run one at a time, in order. */
  private final ExecutorService io = Executors.newSingleThreadExecutor();
  private ServerVault vault;
  /** Non-null while a server is stored and readable. */
  private ManageApi api;
  private boolean busy, awaitingGoogle;
  /** Bumped when the connection goes away; late results of an older connection are dropped. */
  private int generation;

  private TextView result, qrStatus, connectedText, statusText, accountsText, googleNote;
  private LinearLayout connectForm, connectedBox, memoryList, instructionList;
  private final List<View> managedCards = new ArrayList<>();
  private EditText urlField, tokenField, memoryField, instructionField, imapHost, imapPort,
      imapUser, imapPassword, smtpHost, smtpPort, caldavUrl, caldavUser, caldavPassword,
      weatherPlace;
  /** Changes the server rate-limits (10 a minute per token) and the first connection: disabled together after a 429. */
  private final List<Button> limitedButtons = new ArrayList<>();
  private long limitedUntil;
  private CheckBox starttls;
  /**
   * The camera app is taking the setup-QR photo (it shows the token). Kept in the saved state: if
   * the system ends this activity meanwhile, the recreated one still reads and deletes the photo.
   */
  private boolean qrPending;

  // ---- Layout ------------------------------------------------------------------------------

  @Override
  public void onCreate(Bundle state) {
    super.onCreate(state);
    // The token and account passwords are typed here: no screenshots, no task-switcher preview.
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
    setTitle("Asistan ve hesaplar");
    SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
    UserProfile profile =
        UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
    quietMode = prefs.getBoolean("quiet_mode", false);
    speakIntro = state == null && getIntent().getBooleanExtra(EXTRA_BY_VOICE, false);
    awaitingGoogle = state != null && state.getBoolean(STATE_AWAITING_GOOGLE, false);
    qrPending = state != null && state.getBoolean(STATE_QR_PENDING, false);
    if (!qrPending) SetupQrPhoto.deleteStale(this); // a photo left by an earlier, killed scan
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    vault = DeviceVault.open(this);

    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    LinearLayout header = ui.screenHeader(screen, ui.backButton(this::finish), "Asistan ve hesaplar");
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.setClipToPadding(false);
    LinearLayout page = ui.column();
    scroll.addView(page);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));


    LinearLayout root = ui.column();
    page.addView(root, new LinearLayout.LayoutParams(-1, -2));
    root.addView(ui.text("İsteğe bağlı. Bileklik telefonsuz çalışır; bu ekran yalnız sunucudaki asistanın"
                + " ayarları içindir. Telefon yalnız kendi REHBER sunucunla konuşur; kameradan hiçbir"
                + " görüntü gönderilmez.", 16, R.color.text_muted), ui.matchWrap(12));

    // Results stay on screen (outside the scroll view) so TalkBack hears the live region from
    // whichever card the action was in.
    LinearLayout footer = ui.column();
    footer.setBackgroundColor(ui.color(R.color.bg));
    result =
        ui.note(footer, "Sunucu bilgisi okunuyor…", R.drawable.ic_info, Ui.Tone.NEUTRAL);
    result.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    // No line limit: a long server sentence is never cut at large font sizes.
    screen.addView(footer, new LinearLayout.LayoutParams(-1, -2));

    ui.onEdges(
        screen,
        e -> {
          int l = e.left, r = e.right;
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
          ui.headerEdges(header, e);
          root.setPadding(ui.dp(16) + l, ui.dp(4), ui.dp(16) + r, ui.dp(20));
          footer.setPadding(
              ui.dp(12) + l, 0, ui.dp(12) + r, ui.dp(10) + e.bottom);
        });

    buildConnectionCard(root, prefs);
    buildStatusCard(root);
    buildAccountsCard(root);
    buildMailCard(root);
    buildCalendarCard(root);
    buildWeatherCard(root);
    buildMemoryCard(root);
    buildInstructionsCard(root);
    buildPrivacyCard(root);
    setManaged(false);

    setContentView(screen);
    tts =
        new TextToSpeech(
            this,
            status -> {
              if (status != TextToSpeech.SUCCESS || tts == null) return;
              int lang = tts.setLanguage(new Locale("tr", "TR"));
              ttsReady =
                  lang != TextToSpeech.LANG_MISSING_DATA && lang != TextToSpeech.LANG_NOT_SUPPORTED;
              if (ttsReady && speakIntro && !isTalkBackActive()) {
                speakIntro = false;
                speak(
                    "Asistan ve hesaplar açıldı. Bu ekran dokunarak kullanılır; ekran okuyucuyu açman"
                        + " ya da bir yakınından yardım alman kolaylaştırır.");
              }
            });
    loadVault();
  }

  @Override
  protected void onSaveInstanceState(Bundle out) {
    super.onSaveInstanceState(out);
    out.putBoolean(STATE_AWAITING_GOOGLE, awaitingGoogle);
    out.putBoolean(STATE_QR_PENDING, qrPending);
  }

  private void buildConnectionCard(LinearLayout root, SharedPreferences prefs) {
    LinearLayout card = ui.card(root);
    ui.cardTitle(
        card,
        R.drawable.ic_bluetooth,
        "Bağlantı",
        "Kendi REHBER sunucuna bağlan. Bileklikteki belirteç kullanılır; hafıza ve talimatlar bu"
            + " belirtece bağlıdır.");

    connectForm = ui.column();
    card.addView(connectForm);
    ui.button(
        connectForm,
        "Sunucu karekodunu tara (adres ve belirteç)",
        R.drawable.ic_camera,
        Ui.Style.PRIMARY,
        this::scanSetupQr);
    qrStatus = ui.text("", 16, R.color.text_muted);
    qrStatus.setVisibility(View.GONE);
    qrStatus.setPadding(ui.dp(14), ui.dp(8), ui.dp(14), ui.dp(8));
    connectForm.addView(qrStatus, ui.matchWrap(6));
    urlField = field(connectForm, "Sunucu adresi (https:// ile başlar)", Kind.URL);
    urlField.setHint("https://sunucu.ornek.org");
    urlField.setText(prefs.getString(K_SETUP_URL, ""));
    tokenField = field(connectForm, "Cihaz belirteci (32–128 karakter)", Kind.SECRET);
    showToggle(connectForm, "Belirteci göster", tokenField);
    ui.note(
        connectForm,
        "“Bu telefondan yönet”e basarsan sunucu adresi ve belirteç yalnız bu telefonda saklanır:"
            + " belirteç, telefonun güvenli anahtar deposundaki (Android Keystore) dışarı"
            + " çıkarılamayan bir anahtarla şifrelenir; yedeklenmez ve Gizlilik bölümünden"
            + " silinebilir.",
        R.drawable.ic_info,
        Ui.Tone.INFO);
    limited(ui.button(
        connectForm, "Bu telefondan yönet", R.drawable.ic_save, Ui.Style.PRIMARY, this::onManageHere));

    Ui.paneTitle(connectForm, "Sunucuya bağlan");
    connectedBox = ui.column();
    Ui.paneTitle(connectedBox, "Bağlı sunucu");
    card.addView(connectedBox);
    connectedText = ui.text("", 17, R.color.text);
    connectedText.setPadding(0, ui.dp(10), 0, 0);
    connectedBox.addView(connectedText, ui.matchWrap(6));
    ui.button(
        connectedBox,
        "Bağlantıyı dene",
        R.drawable.ic_replay,
        Ui.Style.OUTLINE,
        () -> refreshAll(true));
    ui.button(
        connectedBox,
        "Bu telefondaki sunucu bilgisini sil",
        R.drawable.ic_delete,
        Ui.Style.DANGER_OUTLINE,
        this::confirmForgetVault);
    connectedBox.setVisibility(View.GONE);
  }

  private void buildStatusCard(LinearLayout root) {
    LinearLayout card = managed(ui.card(root));
    ui.cardTitle(card, R.drawable.ic_info, "Durum", "Sunucu, yerel model ve açık özellikler.");
    statusText = ui.text("Durum henüz alınmadı.", 17, R.color.text);
    card.addView(statusText, ui.matchWrap(14));
    ui.button(card, "Durumu yenile", R.drawable.ic_replay, Ui.Style.OUTLINE, () -> refreshAll(true));
  }

  private void buildAccountsCard(LinearLayout root) {
    LinearLayout card = managed(ui.card(root));
    ui.cardTitle(
        card,
        R.drawable.ic_info,
        "Hesaplar",
        "Asistan e-postanı, takvimini, kişilerini ve hava durumunu bu hesaplardan okur. Model yine"
            + " sunucudaki yerel modeldir.");
    accountsText = ui.text("Hesap durumu henüz alınmadı.", 17, R.color.text);
    card.addView(accountsText, ui.matchWrap(14));
    ui.button(
        card, "Hesap durumunu yenile", R.drawable.ic_replay, Ui.Style.OUTLINE, this::refreshConnectors);
    limited(ui.button(card, "Google hesabını bağla", R.drawable.ic_save, Ui.Style.PRIMARY, this::connectGoogle));
    googleNote = ui.note(card, "", R.drawable.ic_warning, Ui.Tone.WARN);
    googleNote.setVisibility(View.GONE);
    googleNote.setTextIsSelectable(true); // a helper may copy the redirect address from here
    limited(
        ui.button(
            card,
            "Google bağlantısını kaldır",
            R.drawable.ic_delete,
            Ui.Style.DANGER_OUTLINE,
            () -> confirmRevoke("google", "Google")));
    TextView tryLabel = ui.text("Bağlantıyı dene (zararsız bir okuma yapar)", 16, R.color.text_muted);
    tryLabel.setTypeface(ui.medium);
    Ui.markHeading(tryLabel);
    card.addView(tryLabel, ui.matchWrap(18));
    for (String tool : ManageApi.SERVICES) {
      String label = ManageApi.serviceLabel(tool);
      limited(ui.button(card, label + " dene", R.drawable.ic_volume, Ui.Style.OUTLINE, () -> testConnector(tool)));
    }
  }

  private void buildMailCard(LinearLayout root) {
    LinearLayout card = managed(ui.card(root));
    ui.cardTitle(
        card,
        R.drawable.ic_file,
        "E-posta (IMAP ve SMTP)",
        "Google dışındaki e-posta için. Şifre olarak hesabının uygulama şifresini yaz. Şifre yalnız"
            + " sunucuya gider, bu telefonda saklanmaz ve gönderince kutudan silinir.");
    imapHost = field(card, "IMAP sunucusu (örneğin imap.ornek.com)", Kind.HOST);
    imapPort = field(card, "IMAP portu (993)", Kind.NUMBER);
    imapPort.setText("993");
    imapUser = field(card, "Kullanıcı adı ya da e-posta adresi", Kind.EMAIL);
    imapUser.setAutofillHints(View.AUTOFILL_HINT_EMAIL_ADDRESS, View.AUTOFILL_HINT_USERNAME);
    imapPassword = field(card, "Uygulama şifresi", Kind.SECRET);
    smtpHost = field(card, "SMTP sunucusu, gönderim için (isteğe bağlı)", Kind.HOST);
    smtpPort = field(card, "SMTP portu (465; ya da STARTTLS ile 587)", Kind.NUMBER);
    smtpPort.setText("465");
    starttls = checkBox(card, "STARTTLS kullan (yalnız 587 portu için)", false);
    // The server accepts SMTP on 465 (TLS) or 587 with STARTTLS: keep the box in step with the port.
    smtpPort.addTextChangedListener(
        new android.text.TextWatcher() {
          @Override
          public void beforeTextChanged(CharSequence c, int a, int b, int d) {}

          @Override
          public void onTextChanged(CharSequence c, int a, int b, int d) {}

          @Override
          public void afterTextChanged(android.text.Editable e) {
            String p = e.toString().trim();
            if (p.equals("587")) starttls.setChecked(true);
            else if (p.equals("465")) starttls.setChecked(false);
          }
        });
    showToggle(card, "Şifreyi göster", imapPassword);
    limited(ui.button(card, "E-postayı bağla", R.drawable.ic_save, Ui.Style.PRIMARY, this::connectImap));
    limited(
        ui.button(
            card,
            "E-posta bağlantısını kaldır",
            R.drawable.ic_delete,
            Ui.Style.DANGER_OUTLINE,
            () -> confirmRevoke("imap", "E-posta (IMAP)")));
  }

  private void buildCalendarCard(LinearLayout root) {
    LinearLayout card = managed(ui.card(root));
    ui.cardTitle(
        card,
        R.drawable.ic_file,
        "Takvim (CalDAV)",
        "Google dışındaki takvim için. Şifre yalnız sunucuya gider ve gönderince kutudan silinir.");
    caldavUrl = field(card, "Takvim adresi (https:// ile başlar)", Kind.URL);
    caldavUrl.setHint("https://takvim.ornek.org/dav");
    caldavUser = field(card, "Kullanıcı adı", Kind.EMAIL);
    caldavUser.setAutofillHints(View.AUTOFILL_HINT_EMAIL_ADDRESS, View.AUTOFILL_HINT_USERNAME);
    caldavPassword = field(card, "Şifre ya da uygulama şifresi", Kind.SECRET);
    showToggle(card, "Şifreyi göster", caldavPassword);
    limited(ui.button(card, "Takvimi bağla", R.drawable.ic_save, Ui.Style.PRIMARY, this::connectCaldav));
    limited(
        ui.button(
            card,
            "Takvim bağlantısını kaldır",
            R.drawable.ic_delete,
            Ui.Style.DANGER_OUTLINE,
            () -> confirmRevoke("caldav", "Takvim (CalDAV)")));
  }

  private void buildWeatherCard(LinearLayout root) {
    LinearLayout card = managed(ui.card(root));
    ui.cardTitle(
        card,
        R.drawable.ic_gps,
        "Hava durumu",
        "Hava durumu anahtarsız bir hizmetten alınır; yalnız bu yerin koordinatı gider.");
    weatherPlace = field(card, "Şehir ya da ilçe (örneğin Kadıköy, İstanbul)", Kind.NAME);
    limited(ui.button(card, "Yeri kaydet", R.drawable.ic_save, Ui.Style.PRIMARY, this::saveWeather));
    limited(
        ui.button(
            card,
            "Hava durumu ayarını kaldır",
            R.drawable.ic_delete,
            Ui.Style.DANGER_OUTLINE,
            () -> confirmRevoke("weather", "Hava durumu")));
  }

  private void buildMemoryCard(LinearLayout root) {
    LinearLayout card = managed(ui.card(root));
    ui.cardTitle(
        card,
        R.drawable.ic_info,
        "Hafıza",
        "Asistan yalnız senin “bunu hatırla” dediğin bilgileri saklar: en çok 200 madde, her biri en"
            + " çok 200 harf.");
    ui.note(
        card,
        "Kart numarası, IBAN, kimlik numarası ve parola hiçbir zaman hafızaya alınmaz; sunucu"
            + " bunları reddeder.",
        R.drawable.ic_warning,
        Ui.Tone.WARN);
    memoryList = ui.column();
    card.addView(memoryList, ui.matchWrap(8));
    memoryField = field(card, "Hatırlanacak bilgi (örneğin: Kızımın adı Elif)", Kind.TEXT);
    ui.button(card, "Hafızaya ekle", R.drawable.ic_save, Ui.Style.PRIMARY, this::addMemory);
    ui.button(card, "Hafızayı yenile", R.drawable.ic_replay, Ui.Style.OUTLINE, this::reloadMemory);
    ui.button(
        card, "Tüm hafızayı sil", R.drawable.ic_delete, Ui.Style.DANGER_OUTLINE, this::confirmClearMemory);
  }

  private void buildInstructionsCard(LinearLayout root) {
    LinearLayout card = managed(ui.card(root));
    ui.cardTitle(
        card,
        R.drawable.ic_info,
        "Talimatlar",
        "Asistanın cevap biçimi için kalıcı istekler: en çok 5 talimat, her biri en çok 160 harf."
            + " Örnek: Önce son kullanma tarihini söyle.");
    ui.note(
        card,
        "Güvenlik kuralları talimatla değişmez: kişileri tarif etmeme, “geçebilirsin” dememe ve"
            + " doğrulanmamış sayıyı söylememe gibi. Sunucu böyle bir talimatı kaydetmez.",
        R.drawable.ic_warning,
        Ui.Tone.WARN);
    instructionList = ui.column();
    card.addView(instructionList, ui.matchWrap(8));
    instructionField = field(card, "Yeni talimat", Kind.TEXT);
    ui.button(card, "Talimatı ekle", R.drawable.ic_save, Ui.Style.PRIMARY, this::addInstruction);
    ui.button(
        card, "Talimatları yenile", R.drawable.ic_replay, Ui.Style.OUTLINE, this::reloadInstructions);
    ui.button(
        card,
        "Tüm talimatları sil",
        R.drawable.ic_delete,
        Ui.Style.DANGER_OUTLINE,
        this::confirmClearInstructions);
  }

  private void buildPrivacyCard(LinearLayout root) {
    LinearLayout card = ui.card(root);
    ui.cardTitle(card, R.drawable.ic_warning, "Gizlilik", "Ne nerede saklanır:");
    for (String line :
        new String[] {
          "Hafıza ve talimatlar: sunucuda, cihaz belirtecine bağlı. Sunucu kalıcı kayıt için kendi"
              + " SQLite veritabanını kullanır.",
          "Konuşma geçmişi: yalnız sunucunun belleğinde, son 12 tur. 30 dakika sonra kendiliğinden"
              + " silinir.",
          "Hesap bağlantıları: Google belirteci, e-posta ve takvim şifreleri yalnız sunucuda saklanır;"
              + " telefona gelmez, hiçbir cevapta geri dönmez.",
          "Kamera: telefonun kamerasından hiçbir görüntü sunucuya gönderilmez. Telefondaki okuma"
              + " telefonda kalır.",
          "Konum: yol tarifinde bileklik isterse telefonun konumu Bluetooth ile bilekliğe gider; telefon"
              + " onu saklamaz. Bileklik yol ararken konumu sunucuna, sunucun da harita servisine yollar.",
          "Bu telefonda: yalnız sunucu adresi ve şifrelenmiş belirteç, “Bu telefondan yönet”"
              + " dediysen. Yedeklenmez."
        }) {
      TextView t = ui.text(line, 16, R.color.text);
      card.addView(t, ui.matchWrap(10));
    }
    managed(
        ui.button(
            card,
            "Konuşma geçmişini sil",
            R.drawable.ic_delete,
            Ui.Style.DANGER_OUTLINE,
            this::confirmForgetConversation));
    ui.button(
        card,
        "Bu telefondaki sunucu bilgisini sil",
        R.drawable.ic_delete,
        Ui.Style.DANGER_OUTLINE,
        this::confirmForgetVault);
  }

  // ---- Small view helpers ------------------------------------------------------------------

  private enum Kind { PLAIN, SECRET, URL, HOST, EMAIL, NUMBER, NAME, TEXT }

  private Button limited(Button b) {
    limitedButtons.add(b);
    return b;
  }

  /**
   * 429: one sentence says how long to wait, and every button in {@link #limitedButtons} stays disabled
   * for {@code retry_after} seconds (TalkBack reads them as unavailable meanwhile).
   */
  private void rateLimited(ManageApi.ApiException e) {
    int wait = Math.max(1, e.retryAfter);
    limitedUntil = Math.max(limitedUntil, android.os.SystemClock.elapsedRealtime() + wait * 1000L);
    for (Button b : limitedButtons) b.setEnabled(false);
    main.postDelayed(this::releaseLimited, wait * 1000L + 50);
    announce(ManageApi.tooOften(wait), Ui.Tone.WARN);
  }

  private void releaseLimited() {
    long left = limitedUntil - android.os.SystemClock.elapsedRealtime();
    if (left > 0) {
      main.postDelayed(this::releaseLimited, left + 50);
      return;
    }
    for (Button b : limitedButtons) b.setEnabled(true);
  }

  private <T extends View> T managed(T v) {
    managedCards.add(v);
    return v;
  }

  /** Cards that need a stored server are hidden until there is one. */
  private void setManaged(boolean on) {
    for (View v : managedCards) v.setVisibility(on ? View.VISIBLE : View.GONE);
  }

  private android.graphics.drawable.Drawable fieldBackground() {
    android.graphics.drawable.StateListDrawable s =
        new android.graphics.drawable.StateListDrawable();
    android.graphics.drawable.GradientDrawable focused =
        ui.rounded(ui.color(R.color.surface), 0, 16);
    focused.setStroke(ui.dp(2), ui.color(R.color.primary));
    s.addState(new int[] {android.R.attr.state_focused}, focused);
    s.addState(
        new int[] {}, ui.rounded(ui.color(R.color.surface), ui.color(R.color.outline_strong), 16));
    return s;
  }

  private EditText field(LinearLayout parent, String label, Kind kind) {
    TextView l = ui.text(label, 16, R.color.text_muted);
    l.setTypeface(ui.medium);
    parent.addView(l, ui.matchWrap(14));
    EditText e = new EditText(this);
    e.setId(View.generateViewId());
    l.setLabelFor(e.getId());
    e.setTextSize(20);
    e.setMinHeight(ui.dp(60));
    e.setTextColor(ui.color(R.color.text));
    e.setHintTextColor(ui.color(R.color.text_muted));
    e.setBackground(fieldBackground());
    e.setPadding(ui.dp(16), ui.dp(12), ui.dp(16), ui.dp(12));
    e.setImeOptions(e.getImeOptions() | EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
    switch (kind) {
      case SECRET:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        // Secrets never go to autofill services or the saved instance state.
        e.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        e.setSaveEnabled(false);
        break;
      case URL:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        break;
      case HOST:
        e.setSingleLine(true);
        e.setInputType(
            InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_VARIATION_URI
                | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        break;
      case EMAIL:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS);
        break;
      case NUMBER:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_NUMBER);
        break;
      case NAME:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_WORDS);
        break;
      case TEXT:
        e.setInputType(
            InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_FLAG_MULTI_LINE
                | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        e.setMinLines(2);
        e.setMaxLines(4);
        break;
      default:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        break;
    }
    parent.addView(e, ui.matchWrap(6));
    return e;
  }

  private CheckBox checkBox(LinearLayout parent, String label, boolean checked) {
    CheckBox c = new CheckBox(this);
    c.setText(label);
    c.setTextSize(18);
    c.setTextColor(ui.color(R.color.text));
    c.setButtonTintList(ColorStateList.valueOf(ui.color(R.color.primary)));
    ui.showFocus(c);
    c.setMinHeight(ui.dp(56));
    c.setPadding(ui.dp(8), ui.dp(8), ui.dp(8), ui.dp(8));
    c.setChecked(checked);
    parent.addView(c, ui.matchWrap(12));
    return c;
  }

  private void showToggle(LinearLayout parent, String label, EditText secret) {
    CheckBox show = checkBox(parent, label, false);
    show.setOnCheckedChangeListener(
        (b, on) -> {
          int at = secret.getSelectionEnd();
          secret.setTransformationMethod(
              on
                  ? HideReturnsTransformationMethod.getInstance()
                  : PasswordTransformationMethod.getInstance());
          if (at >= 0) secret.setSelection(Math.min(at, secret.length()));
        });
  }

  private void confirm(String title, String message, String yes, Runnable action) {
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle(title)
        .setMessage(message)
        .setPositiveButton(yes, (d, w) -> action.run())
        .setNegativeButton("Vazgeç", null));
  }

  /** Shows the reason on the field, moves focus there and says it once. */
  private void invalid(EditText f, String message) {
    f.setError(message);
    f.requestFocus();
    announce(message, Ui.Tone.BAD);
  }

  private static String text(EditText e) {
    return e.getText().toString();
  }

  // ---- Vault and connection ----------------------------------------------------------------

  private void loadVault() {
    io.execute(
        () -> {
          ManageApi loaded = null;
          String problem = null;
          try {
            ServerVault.Entry e = vault.load(); // null when nothing is stored
            if (e != null) loaded = connect(e.baseUrl, e.token, e.rootCaPem);
          } catch (ServerVault.Unreadable u) {
            problem = u.getMessage();
          } catch (GeneralSecurityException | RuntimeException e) {
            // Includes a keystore's ProviderException on some phones: never a crash, the screen
            // opens and "Bu telefondaki sunucu bilgisini sil" stays reachable.
            problem =
                "Bu telefondaki sunucu bilgisi kullanılamıyor. Bilgiyi silip yeniden bağlan.";
          }
          final ManageApi a = loaded;
          final String why = problem;
          main.post(
              () -> {
                if (isFinishing() || isDestroyed()) return;
                if (a != null) {
                  connected(a);
                  if (awaitingGoogle) {
                    awaitingGoogle = false;
                    refreshAfterGoogle();
                  } else {
                    refreshAll(true);
                  }
                } else {
                  disconnected();
                  if (why != null) {
                    connectedBox.setVisibility(View.VISIBLE); // keep "sil" reachable
                    connectedText.setText(why);
                    announce(why, Ui.Tone.WARN);
                  } else {
                    showResult(
                        "Sunucuya bağlı değil. Karekodu tara ya da adresi ve belirteci yaz.",
                        Ui.Tone.NEUTRAL);
                  }
                }
              });
        });
  }

  /** Builds the client; a stored self-signed root becomes the only trust for this server. */
  private static ManageApi connect(String url, String token, String rootCaPem)
      throws GeneralSecurityException {
    return new ManageApi(url, token, HttpsClient.forServer(rootCaPem));
  }

  private void connected(ManageApi a) {
    api = a;
    connectForm.setVisibility(View.GONE);
    connectedBox.setVisibility(View.VISIBLE);
    connectedText.setText(
        "Bağlı sunucu: "
            + ServerVault.hostOf(a.baseUrl())
            + ". Belirteç bu telefonda şifreli saklı.");
    setManaged(true);
  }

  private void disconnected() {
    api = null;
    generation++;
    connectForm.setVisibility(View.VISIBLE);
    connectedBox.setVisibility(View.GONE);
    setManaged(false);
    statusText.setText("Durum henüz alınmadı.");
    accountsText.setText("Hesap durumu henüz alınmadı.");
    googleNote.setVisibility(View.GONE);
    memoryList.removeAllViews();
    instructionList.removeAllViews();
  }

  private void onManageHere() {
    urlField.setError(null);
    tokenField.setError(null);
    final String url;
    try {
      url = ServerVault.checkBaseUrl(text(urlField));
    } catch (IllegalArgumentException e) {
      invalid(urlField, e.getMessage());
      return;
    }
    final String token = text(tokenField).trim();
    try {
      Arrays.fill(ServerVault.checkToken(token), (byte) 0);
    } catch (IllegalArgumentException e) {
      invalid(tokenField, e.getMessage());
      return;
    }
    if (busy) {
      announce("Önceki işlem sürüyor. Bitince yeniden dene.", Ui.Tone.INFO);
      return;
    }
    busy = true;
    announce("Sunucu deneniyor.", Ui.Tone.INFO);
    final int gen = generation;
    io.execute(
        () -> {
          ManageApi a = null;
          ManageApi.Status st = null;
          ManageApi.ApiException fail = null;
          boolean saved = false;
          try {
            a = connect(url, token, null);
            st = a.status();
            vault.save(url, token, null);
            saved = true;
          } catch (ManageApi.ApiException e) {
            fail = e;
          } catch (GeneralSecurityException | RuntimeException e) {
            saved = false;
          }
          final ManageApi client = a;
          final ManageApi.Status status = st;
          final ManageApi.ApiException error = fail;
          final boolean ok = saved;
          main.post(
              () -> {
                busy = false;
                if (isFinishing() || isDestroyed() || gen != generation) return;
                if (ok) {
                  tokenField.getText().clear();
                  connected(client);
                  showStatus(status);
                  announce("Bağlandı ve bu telefona şifreli kaydedildi. " + status.speech(), Ui.Tone.OK);
                  loadLists();
                } else if (status != null || error == null) {
                  announce(
                      "Bilgi bu telefona kaydedilemedi: telefonun anahtar deposu hata verdi. Yeniden dene.",
                      Ui.Tone.BAD);
                } else {
                  notConnected(client, url, token, error);
                }
              });
        });
  }

  private void notConnected(ManageApi client, String url, String token, ManageApi.ApiException error) {
    if (error.failure == ManageApi.Failure.NETWORK && client != null) {
      offerSaveOffline(client, url, token, error.getMessage());
    } else if (error.failure == ManageApi.Failure.RATE_LIMITED) {
      rateLimited(error);
    } else if (error.failure == ManageApi.Failure.TOKEN) {
      invalid(tokenField, error.getMessage());
    } else if (error.failure == ManageApi.Failure.CERTIFICATE) {
      announce(
          error.getMessage()
              + " Sunucu kendi imzalı sertifika kullanıyorsa bileklik kurulumunda kök"
              + " sertifikayla birlikte gönderip “Bu telefondan yönet” seçeneğini kullan.",
          Ui.Tone.BAD);
    } else {
      announce(error.getMessage(), Ui.Tone.BAD);
    }
  }

  /** The server could not be reached: store anyway only if the user says so. */
  private void offerSaveOffline(ManageApi client, String url, String token, String why) {
    announce(why, Ui.Tone.WARN);
    confirm(
        "Sunucuya ulaşılamadı",
        why + "\n\nBilgi yine de bu telefona şifreli kaydedilsin mi? Sunucuya ulaşınca “Bağlantıyı"
            + " dene” ile denersin.",
        "Yine de kaydet",
        () -> {
          if (busy) return;
          busy = true;
          final int gen = generation;
          io.execute(
              () -> {
                boolean ok;
                try {
                  vault.save(url, token, null);
                  ok = true;
                } catch (GeneralSecurityException | RuntimeException e) {
                  ok = false;
                }
                final boolean saved = ok;
                main.post(
                    () -> {
                      busy = false;
                      if (isFinishing() || isDestroyed() || gen != generation) return;
                      if (!saved) {
                        announce("Bilgi bu telefona kaydedilemedi. Yeniden dene.", Ui.Tone.BAD);
                        return;
                      }
                      tokenField.getText().clear();
                      connected(client);
                      announce(
                          "Bu telefona şifreli kaydedildi. Sunucuya ulaşınca “Bağlantıyı dene”ye bas.",
                          Ui.Tone.OK);
                    });
              });
        });
  }

  private void confirmForgetVault() {
    confirm(
        "Bu telefondaki sunucu bilgisi silinsin mi?",
        "Sunucu adresi, şifreli belirteç ve şifreleme anahtarı bu telefondan silinir. Sunucudaki"
            + " hafıza, talimatlar ve hesaplar değişmez; bileklik çalışmaya devam eder. Yeniden"
            + " yönetmek için tekrar bağlanman gerekir.",
        "Sil",
        () -> {
          generation++;
          api = null;
          io.execute(
              () -> {
                boolean had = true, ok;
                try {
                  had = vault.has();
                  ok = vault.clear(); // record first, then the key; a broken key cannot stop it
                } catch (RuntimeException e) {
                  ok = false;
                }
                final boolean cleared = ok, existed = had;
                main.post(
                    () -> {
                      if (isFinishing() || isDestroyed()) return;
                      disconnected();
                      announce(
                          !cleared
                              ? "Silme tamamlanamadı. Yeniden dene."
                              : existed
                                  ? "Bu telefondaki sunucu bilgisi silindi."
                                  : "Bu telefonda saklı sunucu bilgisi yoktu; anahtar da temizlendi.",
                          cleared ? Ui.Tone.OK : Ui.Tone.BAD);
                    });
              });
        });
  }

  // ---- Running requests --------------------------------------------------------------------

  private interface ApiCall<T> {
    T run(ManageApi a) throws ManageApi.ApiException;
  }

  private interface OnResult<T> {
    void done(T value);
  }

  /** Returns true when it handled the error itself. */
  private interface OnError {
    boolean handle(ManageApi.ApiException e);
  }

  private <T> void runApi(String working, ApiCall<T> call, OnResult<T> done) {
    runApi(working, call, done, null);
  }

  /** One request at a time, on the worker thread; the outcome is always announced. */
  /** False (and says why) when there is no server yet or a request is still running. */
  private boolean canRun() {
    if (api == null) {
      announce(
          "Önce sunucuya bağlan: Bağlantı bölümünde karekodu tara ya da adresi ve belirteci yaz.",
          Ui.Tone.WARN);
      return false;
    }
    if (busy) {
      announce("Önceki işlem sürüyor. Bitince yeniden dene.", Ui.Tone.INFO);
      return false;
    }
    return true;
  }

  private <T> void runApi(String working, ApiCall<T> call, OnResult<T> done, OnError onError) {
    if (!canRun()) return;
    final ManageApi a = api;
    busy = true;
    announce(working, Ui.Tone.INFO);
    final int gen = generation;
    io.execute(
        () -> {
          T value = null;
          ManageApi.ApiException error = null;
          try {
            value = call.run(a);
          } catch (ManageApi.ApiException e) {
            error = e;
          } catch (RuntimeException e) {
            error =
                new ManageApi.ApiException(
                    ManageApi.Failure.SERVER, 0, null, "Beklenmeyen bir hata oldu. Yeniden dene.");
          }
          final T v = value;
          final ManageApi.ApiException err = error;
          main.post(
              () -> {
                busy = false;
                if (isFinishing() || isDestroyed() || gen != generation) return;
                if (err == null) {
                  done.done(v);
                } else if (err.failure == ManageApi.Failure.RATE_LIMITED) {
                  rateLimited(err);
                } else if (onError == null || !onError.handle(err)) {
                  announce(err.getMessage(), Ui.Tone.BAD);
                }
              });
        });
  }

  /** Status, memory and instructions together. */
  private static final class Snapshot {
    ManageApi.Status status;
    ManageApi.Listing<ManageApi.MemoryItem> memory;
    ManageApi.Listing<ManageApi.Instruction> instructions;
  }

  private void refreshAll(boolean say) {
    runApi(
        "Sunucudan durum alınıyor.",
        a -> {
          Snapshot s = new Snapshot();
          s.status = a.status();
          s.memory = a.memoryList();
          s.instructions = a.instructionsList();
          return s;
        },
        s -> {
          showStatus(s.status);
          showMemory(s.memory.items);
          showInstructions(s.instructions.items);
          if (say) announce(s.status.speech(), Ui.Tone.OK);
          else showResult(s.status.speech(), Ui.Tone.OK);
        });
  }

  /** After a first connection: the lists only (the status is already on screen). */
  private void loadLists() {
    final ManageApi a = api;
    if (a == null || busy) return;
    busy = true;
    final int gen = generation;
    io.execute(
        () -> {
          List<ManageApi.MemoryItem> m = null;
          List<ManageApi.Instruction> ins = null;
          try {
            m = a.memoryList().items;
            ins = a.instructionsList().items;
          } catch (ManageApi.ApiException | RuntimeException e) {
            // Shown empty; "yenile" says the reason.
          }
          final List<ManageApi.MemoryItem> memory = m;
          final List<ManageApi.Instruction> instructions = ins;
          main.post(
              () -> {
                busy = false;
                if (isFinishing() || isDestroyed() || gen != generation) return;
                if (memory != null) showMemory(memory);
                if (instructions != null) showInstructions(instructions);
              });
        });
  }

  private void showStatus(ManageApi.Status s) {
    statusText.setText(String.join("\n", s.lines()));
    if (!s.connectors.isEmpty()) showConnectors(s.connectors);
  }

  private void showConnectors(ManageApi.Connectors c) {
    showConnectors(c.byService);
    if (Boolean.FALSE.equals(c.googleStart) && googleNote.getVisibility() != View.VISIBLE) {
      googleNote.setText(
          "Bu sunucuda Google'ı telefondan bağlama hazır değil. “Google hesabını bağla”ya basarsan"
              + " sunucu nedenini ve ne yapılacağını söyler.");
      googleNote.setVisibility(View.VISIBLE);
    }
  }

  private void showConnectors(Map<String, ManageApi.Connector> connectors) {
    List<String> lines = new ArrayList<>();
    boolean google = false;
    for (String name : ManageApi.SERVICES) {
      ManageApi.Connector c = connectors.get(name);
      lines.add(c != null ? c.describe() : ManageApi.serviceLabel(name) + ": durum bilinmiyor");
      google |= c != null && c.isGoogle();
    }
    lines.add(google ? "Google hesabı bağlı (e-posta adresi gösterilmez)." : "Google hesabı bağlı değil.");
    accountsText.setText(String.join("\n", lines));
  }

  private static boolean googleConnected(Map<String, ManageApi.Connector> connectors) {
    for (ManageApi.Connector c : connectors.values()) if (c.isGoogle()) return true;
    return false;
  }

  // ---- Accounts ----------------------------------------------------------------------------

  private void refreshConnectors() {
    runApi(
        "Hesap durumu alınıyor.",
        ManageApi::connectorStatus,
        c -> {
          showConnectors(c);
          announce("Hesap durumu yenilendi. " + accountsText.getText(), Ui.Tone.OK);
        });
  }

  private void connectGoogle() {
    runApi(
        "Google bağlantısı hazırlanıyor.",
        ManageApi::googleStart,
        url -> {
          googleNote.setVisibility(View.GONE);
          Intent view =
              new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE);
          try {
            announce(
                "Google onay sayfası tarayıcıda açılıyor. Onayladıktan sonra bu uygulamaya dön.",
                Ui.Tone.INFO);
            startActivity(view);
            awaitingGoogle = true;
          } catch (ActivityNotFoundException e) {
            announce(
                "Telefonda tarayıcı bulunamadı. Google hesabını sunucunun bilgisayarından bağla.",
                Ui.Tone.BAD);
          }
        },
        e -> {
          if (!"not_configured".equals(e.code)) return false;
          // The server's own explanation (speech), then how to fix it (hint), read aloud and shown;
          // the redirect address only on screen, for whoever registers it in Google's console.
          String said = e.getMessage();
          if (e.hint != null && !said.contains(e.hint)) said += " " + e.hint;
          googleNote.setText(
              e.redirectUri == null ? said : said + "\n\nYönlendirme adresi: " + e.redirectUri);
          googleNote.setVisibility(View.VISIBLE);
          announce(said, Ui.Tone.WARN);
          return true;
        });
  }

  @Override
  protected void onResume() {
    super.onResume();
    if (awaitingGoogle && api != null && !busy) {
      awaitingGoogle = false;
      refreshAfterGoogle();
    }
  }

  private void refreshAfterGoogle() {
    runApi(
        "Hesap durumu yenileniyor.",
        ManageApi::connectorStatus,
        c -> {
          showConnectors(c);
          announce(
              "Onay verdiyseniz durum yenilendi. "
                  + (googleConnected(c.byService)
                      ? "Google hesabı bağlı."
                      : "Google hesabı henüz bağlı görünmüyor; onayı bitirdiysen biraz sonra"
                          + " “Hesap durumunu yenile”ye bas."),
              Ui.Tone.OK);
        });
  }

  private void testConnector(String tool) {
    runApi(ManageApi.serviceLabel(tool) + " deneniyor.", a -> a.test(tool), say -> announce(say, Ui.Tone.OK));
  }

  /** A change, then the connector states (one more, not rate-limited, status request). */
  static final class Change {
    ManageApi.Done done;
    ManageApi.Connectors connectors;
    /** The write got no answer in time, but the server answered the status: it may have saved. */
    boolean uncertain;
    /** Service whose line is read after an uncertain write ("mail", "calendar" …), or null. */
    String service;
  }

  interface Write {
    ManageApi.Done run(ManageApi a) throws ManageApi.ApiException;
  }

  /**
   * Runs a connector change. The server logs in to the user's service and may still finish after
   * the phone stopped waiting; so after a network failure the state is asked once more, and if the
   * server answers that, the user hears the account may have been saved instead of "unreachable"
   * (and does not retype it and spend the 10-a-minute limit).
   */
  static Change write(ManageApi a, String service, Write w) throws ManageApi.ApiException {
    Change c = new Change();
    c.service = service;
    ManageApi.ApiException lost = null;
    try {
      c.done = w.run(a);
    } catch (ManageApi.ApiException e) {
      if (e.failure != ManageApi.Failure.NETWORK) throw e;
      lost = e;
      c.uncertain = true;
    }
    try {
      c.connectors = a.connectorStatus();
    } catch (ManageApi.ApiException e) {
      if (e.failure == ManageApi.Failure.RATE_LIMITED && lost != null) throw e; // it answered: wait
      if (lost != null) throw lost; // the server is really out of reach
      c.connectors = null; // the change itself worked; "Hesap durumunu yenile" shows it later
    }
    return c;
  }

  private void afterChange(Change c, String fallback) {
    if (c.connectors != null) showConnectors(c.connectors);
    if (!c.uncertain) {
      announce(c.done.sentence(fallback), Ui.Tone.OK);
      return;
    }
    ManageApi.Connector now = c.service == null ? null : c.connectors.byService.get(c.service);
    announce(
        "Sunucudan zamanında cevap gelmedi; bağlantı yine de kaydedilmiş olabilir. Yeniden yazmadan"
            + " önce duruma bak. "
            + (now != null ? "Şu anki durum: " + now.describe() + "." : "Hesap durumu yenilendi."),
        Ui.Tone.WARN);
  }

  /** 400 bad_field (or a phone-side check) names a field of this form: show it there. */
  private boolean focusField(ManageApi.ApiException e, Map<String, EditText> fields) {
    EditText f = e.field == null ? null : fields.get(e.field);
    if (f == null) return false;
    invalid(f, e.getMessage());
    return true;
  }

  private static Map<String, EditText> fields(Object... pairs) {
    Map<String, EditText> m = new java.util.HashMap<>();
    for (int i = 0; i + 1 < pairs.length; i += 2) m.put((String) pairs[i], (EditText) pairs[i + 1]);
    return m;
  }

  private void connectImap() {
    for (EditText e : new EditText[] {imapHost, imapPort, imapUser, imapPassword, smtpHost, smtpPort})
      e.setError(null);
    final String host, user, pass, smtp;
    final Integer port, imapPortValue;
    try {
      host = ManageApi.hostName(text(imapHost), "IMAP sunucusu");
    } catch (IllegalArgumentException e) {
      invalid(imapHost, e.getMessage());
      return;
    }
    String imapPortRaw = text(imapPort).trim();
    try {
      imapPortValue = imapPortRaw.isEmpty() ? null : ManageApi.port(Integer.valueOf(imapPortRaw));
    } catch (IllegalArgumentException e) {
      invalid(imapPort, "IMAP portu 1 ile 65535 arasında bir sayı olmalı.");
      return;
    }
    try {
      user = ManageApi.userName(text(imapUser));
    } catch (IllegalArgumentException e) {
      invalid(imapUser, e.getMessage());
      return;
    }
    try {
      pass = ManageApi.password(text(imapPassword));
    } catch (IllegalArgumentException e) {
      invalid(imapPassword, e.getMessage());
      return;
    }
    String smtpRaw = text(smtpHost).trim();
    try {
      smtp = smtpRaw.isEmpty() ? null : ManageApi.hostName(smtpRaw, "SMTP sunucusu");
    } catch (IllegalArgumentException e) {
      invalid(smtpHost, e.getMessage());
      return;
    }
    String portRaw = text(smtpPort).trim();
    try {
      port = portRaw.isEmpty() ? null : ManageApi.port(Integer.valueOf(portRaw));
    } catch (IllegalArgumentException e) {
      invalid(smtpPort, "SMTP portu 1 ile 65535 arasında bir sayı olmalı.");
      return;
    }
    // SMTP port and STARTTLS only go with an SMTP server; without one the server sends no mail.
    final Integer smtpPortValue = smtp == null ? null : port;
    final Boolean tls = smtp == null ? null : starttls.isChecked();
    if (!canRun()) return; // the password stays in the box for a retry
    imapPassword.getText().clear(); // sent once; never kept on the phone
    runApi(
        "E-posta hesabı bağlanıyor.",
        a -> write(a, "mail", x -> x.connectImap(host, user, pass, imapPortValue, smtp, smtpPortValue, tls)),
        c -> afterChange(c, "E-posta bağlandı."),
        e ->
            focusField(
                e,
                fields(
                    "host", imapHost, "port", imapPort, "user", imapUser, "password", imapPassword,
                    "smtp_host", smtpHost, "smtp_port", smtpPort)));
  }

  private void connectCaldav() {
    for (EditText e : new EditText[] {caldavUrl, caldavUser, caldavPassword}) e.setError(null);
    final String url, user, pass;
    try {
      url = ManageApi.caldavUrl(text(caldavUrl));
    } catch (IllegalArgumentException e) {
      invalid(caldavUrl, e.getMessage());
      return;
    }
    try {
      user = ManageApi.userName(text(caldavUser));
    } catch (IllegalArgumentException e) {
      invalid(caldavUser, e.getMessage());
      return;
    }
    try {
      pass = ManageApi.password(text(caldavPassword));
    } catch (IllegalArgumentException e) {
      invalid(caldavPassword, e.getMessage());
      return;
    }
    if (!canRun()) return;
    caldavPassword.getText().clear(); // sent once; never kept on the phone
    runApi(
        "Takvim bağlanıyor.",
        a -> write(a, "calendar", x -> x.connectCaldav(url, user, pass)),
        c -> afterChange(c, "Takvim bağlandı."),
        e -> focusField(e, fields("url", caldavUrl, "user", caldavUser, "password", caldavPassword)));
  }

  private void saveWeather() {
    weatherPlace.setError(null);
    final String place;
    try {
      place = ManageApi.place(text(weatherPlace));
    } catch (IllegalArgumentException e) {
      invalid(weatherPlace, e.getMessage());
      return;
    }
    runApi(
        "Hava durumu yeri kaydediliyor.",
        a -> write(a, "weather", x -> x.setWeather(place)),
        c -> afterChange(c, "Hava durumu yeri kaydedildi: " + place + "."),
        e -> {
          if (e.failure != ManageApi.Failure.REFUSED && !"place".equals(e.field)) return false;
          invalid(weatherPlace, e.getMessage());
          return true;
        });
  }

  /** The status line to read after an uncertain revoke; Google covers several, so none. */
  private static String revokedService(String name) {
    switch (name) {
      case "imap":
        return "mail";
      case "caldav":
        return "calendar";
      case "weather":
        return "weather";
      default:
        return null;
    }
  }

  private void confirmRevoke(String name, String label) {
    confirm(
        label + " bağlantısı kaldırılsın mı?",
        "Sunucu bu hesaba artık erişmez ve saklı bağlantı bilgisini siler. Sonra yeniden bağlayabilirsin.",
        "Kaldır",
        () ->
            runApi(
                label + " bağlantısı kaldırılıyor.",
                a -> write(a, revokedService(name), x -> x.revoke(name)),
                c -> afterChange(c, label + " bağlantısı kaldırıldı.")));
  }

  // ---- Memory ------------------------------------------------------------------------------

  /** A delete's new list; {@code gone} is set when the item was no longer there. */
  private static final class Deleted<T> {
    final ManageApi.Listing<T> listing;
    final String gone;

    Deleted(ManageApi.Listing<T> listing, String gone) {
      this.listing = listing;
      this.gone = gone;
    }
  }

  /** The server's {@code speech} about a change, else our own sentence. */
  private static String said(ManageApi.Listing<?> r, String fallback) {
    if (r.speech == null) return fallback;
    return r.speech.endsWith(".") || r.speech.endsWith("!") || r.speech.endsWith("?") ? r.speech : r.speech + ".";
  }

  private void showMemory(List<ManageApi.MemoryItem> items) {
    memoryList.removeAllViews();
    if (items.isEmpty()) {
      memoryList.addView(ui.text("Hafıza boş.", 17, R.color.text_muted), ui.matchWrap(8));
      return;
    }
    TextView count = ui.text("Hafızada " + items.size() + " madde var.", 16, R.color.text_muted);
    memoryList.addView(count, ui.matchWrap(8));
    for (int i = 0; i < items.size(); i++) {
      ManageApi.MemoryItem m = items.get(i);
      LinearLayout box = itemBox();
      String line = (i + 1) + ". " + m.text + (m.created.isEmpty() ? "" : "\nKaydedildi: " + m.created);
      box.addView(ui.text(line, 17, R.color.text));
      Button del =
          ui.button(
              box, "Sil", R.drawable.ic_delete, Ui.Style.DANGER_OUTLINE, () -> confirmDeleteMemory(m));
      oneItemWithDelete(box, del, line, () -> confirmDeleteMemory(m));
      memoryList.addView(box, ui.matchWrap(10));
    }
  }

  /**
   * TalkBack reads a list item and its delete as one stop: the double tap ("sil") and the "Sil"
   * custom action both open the confirmation; the visible button stays for touch.
   */
  private void oneItemWithDelete(LinearLayout box, Button del, String text, Runnable delete) {
    del.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    box.setContentDescription(text);
    box.setFocusable(true);
    ui.showFocus(box);
    Ui.rowActions(box, "sil", delete, new String[] {"Sil"}, new Runnable[] {delete});
  }

  private LinearLayout itemBox() {
    LinearLayout box = ui.column();
    box.setBackground(ui.rounded(ui.color(R.color.surface_variant), ui.color(R.color.outline), 18));
    box.setPadding(ui.dp(14), ui.dp(12), ui.dp(14), ui.dp(12));
    return box;
  }

  private void addMemory() {
    memoryField.setError(null);
    final String t;
    try {
      t = ManageApi.memoryText(text(memoryField));
    } catch (IllegalArgumentException e) {
      invalid(memoryField, e.getMessage());
      return;
    }
    runApi(
        "Hafızaya ekleniyor.",
        a -> a.memoryAdd(t),
        r -> {
          memoryField.getText().clear();
          showMemory(r.items);
          announce(said(r, "Hafızaya eklendi.") + " Hafızada " + r.items.size() + " madde var.", Ui.Tone.OK);
        },
        e -> {
          if (e.failure != ManageApi.Failure.REFUSED && !"text".equals(e.field)) return false;
          invalid(memoryField, e.getMessage());
          return true;
        });
  }

  private void reloadMemory() {
    runApi(
        "Hafıza alınıyor.",
        ManageApi::memoryList,
        r -> {
          showMemory(r.items);
          announce(
              r.items.isEmpty() ? "Hafıza boş." : "Hafızada " + r.items.size() + " madde var.",
              Ui.Tone.OK);
        });
  }

  private void confirmDeleteMemory(ManageApi.MemoryItem m) {
    confirm(
        "Bu madde silinsin mi?",
        "“" + m.text + "”\n\nBu madde asistanın hafızasından kalıcı olarak silinir.",
        "Sil",
        () ->
            runApi(
                "Madde siliniyor.",
                a -> {
                  try {
                    return new Deleted<>(a.memoryDelete(m.id), null);
                  } catch (ManageApi.ApiException e) {
                    // Already gone (deleted by voice, or another phone): show the list as it is now.
                    if (!"not_found".equals(e.code)) throw e;
                    return new Deleted<>(a.memoryList(), e.getMessage());
                  }
                },
                d -> {
                  showMemory(d.listing.items);
                  if (d.gone != null)
                    announce(d.gone + " Liste yenilendi; hafızada " + d.listing.items.size() + " madde var.", Ui.Tone.WARN);
                  else
                    announce(
                        said(d.listing, "Madde silindi.") + " Hafızada " + d.listing.items.size() + " madde kaldı.",
                        Ui.Tone.OK);
                }));
  }

  private void confirmClearMemory() {
    confirm(
        "Tüm hafıza silinsin mi?",
        "Asistanın senin için hatırladığı her şey sunucudan kalıcı olarak silinir. Talimatlar ve"
            + " hesaplar kalır. Bu işlem geri alınamaz.",
        "Tümünü sil",
        () ->
            runApi(
                "Hafıza siliniyor.",
                ManageApi::memoryClear,
                r -> {
                  showMemory(r.items);
                  announce(said(r, "Hafıza silindi."), Ui.Tone.OK);
                }));
  }

  // ---- Instructions ------------------------------------------------------------------------

  private void showInstructions(List<ManageApi.Instruction> items) {
    instructionList.removeAllViews();
    if (items.isEmpty()) {
      instructionList.addView(ui.text("Kayıtlı talimat yok.", 17, R.color.text_muted), ui.matchWrap(8));
      return;
    }
    for (int i = 0; i < items.size(); i++) {
      ManageApi.Instruction ins = items.get(i);
      LinearLayout box = itemBox();
      String line = (i + 1) + ". " + ins.text;
      box.addView(ui.text(line, 17, R.color.text));
      Button del =
          ui.button(
              box,
              "Sil",
              R.drawable.ic_delete,
              Ui.Style.DANGER_OUTLINE,
              () -> confirmDeleteInstruction(ins));
      oneItemWithDelete(box, del, line, () -> confirmDeleteInstruction(ins));
      instructionList.addView(box, ui.matchWrap(10));
    }
  }

  private void addInstruction() {
    instructionField.setError(null);
    final String t;
    try {
      t = ManageApi.instructionText(text(instructionField));
    } catch (IllegalArgumentException e) {
      invalid(instructionField, e.getMessage());
      return;
    }
    runApi(
        "Talimat ekleniyor.",
        a -> a.instructionAdd(t),
        r -> {
          instructionField.getText().clear();
          showInstructions(r.items);
          announce(said(r, "Talimat kaydedildi.") + " " + r.items.size() + " talimat var.", Ui.Tone.OK);
        },
        e -> {
          // The server's safety filter speaks for itself ("Bu talimatı kaydedemem: …").
          if (e.failure != ManageApi.Failure.REFUSED && !"text".equals(e.field)) return false;
          invalid(instructionField, e.getMessage());
          return true;
        });
  }

  private void reloadInstructions() {
    runApi(
        "Talimatlar alınıyor.",
        ManageApi::instructionsList,
        r -> {
          showInstructions(r.items);
          announce(
              r.items.isEmpty() ? "Kayıtlı talimat yok." : r.items.size() + " talimat kayıtlı.",
              Ui.Tone.OK);
        });
  }

  private void confirmDeleteInstruction(ManageApi.Instruction ins) {
    confirm(
        "Bu talimat silinsin mi?",
        "“" + ins.text + "”",
        "Sil",
        () ->
            runApi(
                "Talimat siliniyor.",
                a -> {
                  // Instructions are deleted by position: check the position still holds this text
                  // (the list may have changed by voice) so another instruction is never deleted.
                  ManageApi.Listing<ManageApi.Instruction> now = a.instructionsList();
                  int at = -1;
                  for (ManageApi.Instruction i : now.items) if (i.text.equals(ins.text)) at = i.index;
                  if (at < 0) return new Deleted<>(now, "Bu talimat artık kayıtlı değil.");
                  try {
                    return new Deleted<>(a.instructionDelete(at), null);
                  } catch (ManageApi.ApiException e) {
                    if (!"not_found".equals(e.code)) throw e;
                    return new Deleted<>(a.instructionsList(), e.getMessage());
                  }
                },
                d -> {
                  showInstructions(d.listing.items);
                  if (d.gone != null) announce(d.gone + " Liste yenilendi.", Ui.Tone.WARN);
                  else announce(said(d.listing, "Talimat silindi."), Ui.Tone.OK);
                }));
  }

  private void confirmClearInstructions() {
    confirm(
        "Tüm talimatlar silinsin mi?",
        "Kayıtlı bütün talimatlar sunucudan silinir. Hafıza ve hesaplar kalır.",
        "Tümünü sil",
        () ->
            runApi(
                "Talimatlar siliniyor.",
                ManageApi::instructionsClear,
                r -> {
                  showInstructions(r.items);
                  announce(said(r, "Talimatlar silindi."), Ui.Tone.OK);
                }));
  }

  // ---- Privacy -----------------------------------------------------------------------------

  private void confirmForgetConversation() {
    confirm(
        "Konuşma geçmişi silinsin mi?",
        "Asistanın son konuşmaları sunucudan silinir. Uzun süreli hafıza ve talimatlar silinmez.",
        "Sil",
        () ->
            runApi(
                "Konuşma geçmişi siliniyor.",
                ManageApi::forgetConversation,
                speech ->
                    announce(
                        speech != null ? speech : "Konuşma geçmişi silindi. Hafıza ve talimatlar duruyor.",
                        Ui.Tone.OK)));
  }

  // ---- Setup QR code -----------------------------------------------------------------------

  private void scanSetupQr() {
    if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
      SelfVoice.ask(this, new String[] {Manifest.permission.CAMERA}, CAMERA_PERM);
      return;
    }
    launchQrCamera();
  }

  private void launchQrCamera() {
    try {
      SetupQrPhoto.Shot shot = SetupQrPhoto.prepare(this);
      announce("Kamerayı sunucu ekranındaki karekoda tut ve fotoğraf çek.", Ui.Tone.INFO);
      startActivityForResult(shot.intent, QR_PHOTO);
      qrPending = true;
    } catch (IOException | ActivityNotFoundException | SecurityException | IllegalArgumentException e) {
      qrPending = false;
      SetupQrPhoto.deleteStale(this);
      qrResult("Kamera açılamadı. Sunucu adresini ve belirteci elle yaz.", Ui.Tone.BAD);
    }
  }

  private void qrResult(String message, Ui.Tone tone) {
    qrStatus.setText(message);
    qrStatus.setVisibility(View.VISIBLE);
    announce(message, tone);
  }

  @Override
  public void onRequestPermissionsResult(int request, String[] p, int[] grants) {
    super.onRequestPermissionsResult(request, p, grants);
    if (request != CAMERA_PERM) return;
    if (grants.length > 0 && grants[0] == PackageManager.PERMISSION_GRANTED) launchQrCamera();
    else
      qrResult(
          "Karekodu taramak için kamera izni gerekli. İzni telefon ayarlarından açabilirsin.",
          Ui.Tone.BAD);
  }

  @Override
  protected void onActivityResult(int request, int resultCode, Intent data) {
    super.onActivityResult(request, resultCode, data);
    if (request != QR_PHOTO) return;
    qrPending = false;
    // Rebuilt from the fixed name: this may be a new instance after the system ended the old one.
    SetupQrPhoto.read(
        this,
        SetupQrPhoto.photoFile(this),
        resultCode == RESULT_OK,
        new SetupQrPhoto.Callback() {
          @Override
          public void code(SetupQr q) {
            urlField.setText(q.baseUrl);
            tokenField.setText(q.token);
            urlField.setError(null);
            tokenField.setError(null);
            qrResult(
                "Karekoddan sunucu adresi ve belirteç alındı. Saklamak ve denemek için “Bu"
                    + " telefondan yönet” düğmesine bas.",
                Ui.Tone.OK);
          }

          @Override
          public void failed(String message) {
            qrResult(message, Ui.Tone.BAD);
          }
        });
  }

  // ---- Speech ------------------------------------------------------------------------------

  private boolean isTalkBackActive() {
    AccessibilityManager am = getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && am.isTouchExplorationEnabled();
  }

  private void showResult(String text, Ui.Tone tone) {
    if (result == null) return;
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
    result.setBackground(ui.rounded(ui.color(bg), 0, 18));
    result.setTextColor(ui.color(fg));
    Ui.tintDrawables(result, ui.color(fg));
    result.setText(text);
  }

  /** Shows {@code text} and speaks it: through TalkBack's live region, else through TTS. */
  private void announce(String text, Ui.Tone tone) {
    if (text == null || text.isEmpty()) return;
    if (isTalkBackActive() && result != null && text.contentEquals(result.getText())) {
      // A live region only speaks changes; clear first so a repeated result is heard again.
      result.setText("");
      result.post(() -> showResult(text, tone));
    } else {
      showResult(text, tone);
    }
    if (!isTalkBackActive()) speak(text);
  }

  private void speak(String text) {
    if (!ttsReady || tts == null || quietMode) return;
    tts.speak(TrSpeechNormalizer.forTts(text), TextToSpeech.QUEUE_FLUSH, null, "assistant");
  }

  /** The finger moved on (SelfVoice). */
  @Override
  public void quiet() {
    if (tts != null && tts.isSpeaking()) tts.stop();
  }

  @Override
  protected void onDestroy() {
    generation++;
    api = null;
    io.shutdown(); // a request already sent finishes in the background; its result is dropped
    main.removeCallbacksAndMessages(null);
    if (tts != null) {
      tts.stop();
      tts.shutdown();
      tts = null;
    }
    for (EditText e : new EditText[] {tokenField, imapPassword, caldavPassword})
      if (e != null) e.getText().clear();
    // While the camera app is in front the photo is still to come: the next instance reads it.
    if (!qrPending) SetupQrPhoto.deleteStale(this);
    super.onDestroy();
  }
}
