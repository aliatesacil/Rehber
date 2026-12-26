package org.rehber.bileklik;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.bluetooth.BluetoothDevice;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.AssetFileDescriptor;
import android.content.res.ColorStateList;
import android.net.Uri;
import android.net.wifi.WifiInfo;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.OperationCanceledException;
import android.speech.tts.TextToSpeech;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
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
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

/**
 * First setup over BLE (docs/architecture/TELEFONSUZ_AJAN.md §3): Wi-Fi networks, server, token,
 * root CA, personal settings and emergency contacts go to the bracelet once; afterwards it runs
 * without the phone. Wi-Fi passwords and the token are never logged or stored on the phone; only
 * non-secret fields are remembered after a successful save.
 */
@SuppressLint("SetTextI18n")
public final class WristbandSetupActivity extends Activity
    implements BleLink.Listener, BleLink.SetupListener, SelfVoice.Speaks {
  /** Bracelet MAC to connect to; defaults to the last one the app connected to. */
  static final String EXTRA_ADDRESS = "org.rehber.bileklik.extra.SETUP_ADDRESS";
  /** Opened by a voice command: speak a short orientation when TalkBack is off. */
  static final String EXTRA_BY_VOICE = "org.rehber.bileklik.extra.SETUP_BY_VOICE";

  private static final int CERTIFICATE = 40, PERMS = 41, QR_PHOTO = 42, CAMERA_PERM = 43, WIFI_PERM = 44,
      COMPANION = 45;
  private static final String PREFS = "rehber_prefs";
  // Non-secret values remembered after a successful save. Passwords and the token never are.
  private static final String K_URL = "setup_base_url", K_SSID = "setup_ssid_",
      K_NAME = "setup_user_name", K_WRIST = "setup_wrist", K_FALL = "setup_fall_mode",
      K_CLOUD = "setup_cloud_consent";
  private static final UserProfile[] PROFILES = {
    UserProfile.CHILD, UserProfile.STANDARD, UserProfile.SENIOR, UserProfile.EXPERT
  };
  private static final String[] PROFILE_LABELS = {"Çocuk", "Standart", "Kıdemli", "Uzman"};
  private static final String[] FALL_LABELS = {
    "Profile göre (kıdemli profilde açık)", "Her zaman açık", "Kapalı"
  };
  private static final String[] WRIST_LABELS = {"Sol bilek", "Sağ bilek"};

  private Ui ui;
  private BleLink link;
  private TextToSpeech tts;
  private boolean ttsReady, quietMode, sendWhenReady, transferring, speakIntro;
  private String address = "";
  /** Optional system pairing (CompanionDeviceManager); never needed for setup. */
  private CompanionGateway companion;
  private TextView companionState;
  private Button companionForget;
  private boolean companionBusy;
  private final EditText[] ssid = new EditText[SetupBlob.MAX_WIFI],
      password = new EditText[SetupBlob.MAX_WIFI],
      contact = new EditText[SetupBlob.MAX_CONTACTS];
  private EditText baseUrl, token, rootCa, speechRate, userName;
  private RadioGroup profileGroup, fallGroup, wristGroup;
  private final int[] profileIds = new int[PROFILES.length],
      fallIds = new int[FALL_LABELS.length],
      wristIds = new int[WRIST_LABELS.length];
  private CheckBox cloud, quiet, clearContacts, factoryReset;
  private TextView connection, caStatus, result;
  private LinearLayout devices;
  private Button sendButton, cancelButton, savedButton;
  private final ExecutorService certificateReader = Executors.newSingleThreadExecutor();
  /** Keystore work of the opt-in "Bu telefondan yönet" offer, off the main thread. */
  private final ExecutorService vaultWriter = Executors.newSingleThreadExecutor();
  private CancellationSignal certificateSignal;
  private Future<?> certificateJob;
  private int certificateGeneration;

  // ---- Layout ------------------------------------------------------------------------------

  @Override
  public void onCreate(Bundle state) {
    super.onCreate(state);
    // Passwords and the token are on screen: keep them out of screenshots and the task switcher.
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
    setTitle("Bileklik kurulumu");
    SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
    UserProfile phoneProfile =
        UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
    quietMode = prefs.getBoolean("quiet_mode", false);
    String extra = getIntent().getStringExtra(EXTRA_ADDRESS);
    address = extra != null && !extra.isEmpty() ? extra : prefs.getString("last_ble_address", "");
    speakIntro = state == null && getIntent().getBooleanExtra(EXTRA_BY_VOICE, false);
    qrPending = state != null && state.getBoolean(STATE_QR_PENDING, false);
    if (!qrPending) SetupQrPhoto.deleteStale(this); // a photo left by an earlier, killed scan
    ui = new Ui(this, phoneProfile.highContrastLargeUi);
    ui.setTremorGuardMs(phoneProfile.tremorGuardMs);

    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    LinearLayout header = ui.screenHeader(screen, ui.backButton(this::finish), "Bileklik kurulumu");
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.setClipToPadding(false);
    LinearLayout page = ui.column();
    scroll.addView(page);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));


    LinearLayout root = ui.column();
    page.addView(root, new LinearLayout.LayoutParams(-1, -2));
    root.addView(ui.text("Telefon yalnız bu ilk kurulumda gerekir. Ayarları bir kez gönder; sonra bileklik"
                + " tuşları ve kendi sesli asistanıyla telefonsuz çalışır.", 16, R.color.text_muted), ui.matchWrap(12));
    ui.onEdges(
        screen,
        e -> {
          int l = e.left, r = e.right;
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
          ui.headerEdges(header, e);
          root.setPadding(
              ui.dp(16) + l, ui.dp(4), ui.dp(16) + r, ui.dp(28) + e.bottom);
        });

    companion = new AndroidCompanionGateway(this);
    buildWindowCard(root);
    buildConnectionCard(root);
    buildCompanionCard(root);
    buildWifiCard(root, prefs);
    buildServerCard(root, prefs);
    buildPersonalCard(root, prefs, phoneProfile);
    buildContactsCard(root);
    buildSendCard(root);

    setContentView(screen);
    // The connection MainActivity already has is reused (LinkHub), not opened a second time.
    link = LinkHub.get(this).attach(this);
    if (link != null && link.isReady()) ready(true);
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
                    "Bileklik kurulumu açıldı. Bu ekran dokunarak doldurulur; ekran okuyucuyu açman"
                        + " ya da bir yakınından yardım alman kolaylaştırır.");
              }
            });
  }

  private void buildWindowCard(LinearLayout root) {
    LinearLayout card = ui.card(root);
    ui.cardTitle(
        card,
        R.drawable.ic_warning,
        "1. Kurulum penceresini aç",
        "Bileklik ayarları yalnız kurulum penceresi açıkken kaydeder.");
    ui.steps(
        card,
        "Yeni bileklikte pencere her zaman açıktır.",
        "Kurulu bileklikte: bilekliği STOP düğmesi basılıyken aç. Pencere 5 dakika açık kalır.",
        "Ya da okuma tuşunu basılı tutup bilekliğe “kurulum kipini aç” de. Pencere 5 dakika"
            + " açık kalır.");
  }

  private void buildConnectionCard(LinearLayout root) {
    LinearLayout card = ui.card(root);
    ui.cardTitle(
        card,
        R.drawable.ic_bluetooth,
        "2. Bilekliğe bağlan",
        "Gönder düğmesi kayıtlı bilekliğe kendisi bağlanır. Yeni bileklik için önce bul.");
    connection =
        ui.note(
            card,
            address.isEmpty()
                ? "Kayıtlı bileklik yok. “Bilekliği bul” ile seç."
                : "Kayıtlı bileklik: " + shortName(address) + ". Henüz bağlı değil.",
            R.drawable.ic_info,
            Ui.Tone.NEUTRAL);
    connection.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    savedButton =
        ui.button(
            card,
            "Kayıtlı bilekliğe bağlan",
            R.drawable.ic_watch,
            Ui.Style.OUTLINE,
            () -> withPermissions(() -> link.connectAddress(address)));
    savedButton.setVisibility(address.isEmpty() ? View.GONE : View.VISIBLE);
    ui.button(
        card,
        "Bilekliği bul",
        R.drawable.ic_bluetooth,
        Ui.Style.OUTLINE,
        () ->
            withPermissions(
                () -> {
                  devices.removeAllViews();
                  link.scan();
                }));
    devices = ui.column();
    card.addView(devices);
  }

  /**
   * Opt-in: introduce the band to Android's companion-device manager (steadier background link,
   * presence-based reconnects on Android 12+). Hidden where the phone has no such feature; the
   * ordinary pairing above stays the way to connect.
   */
  private void buildCompanionCard(LinearLayout root) {
    if (!companion.available()) return;
    LinearLayout card = ui.card(root);
    ui.cardTitle(
        card,
        R.drawable.ic_watch,
        "Bilekliği sisteme tanıt (isteğe bağlı)",
        "Önerilir: daha kararlı bağlantı, daha az pil; Arka planda çalış açıksa uygulama"
            + " kapatılsa da bileklik yaklaşınca yeniden bağlanır. Kurulum için gerekmez.");
    companionState = ui.text("", 17, R.color.text);
    companionState.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    card.addView(companionState, ui.matchWrap(12));
    ui.button(card, "Bilekliği sisteme tanıt", R.drawable.ic_watch, Ui.Style.PRIMARY, this::explainCompanion);
    companionForget =
        ui.button(card, "Bilekliği unut", R.drawable.ic_delete, Ui.Style.DANGER_OUTLINE, this::confirmForgetBand);
    refreshCompanion();
  }

  /** The stored association if the system still has it (the user may have removed it in Settings). */
  private String companionAddress() {
    SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
    String stored = CompanionPairing.normalize(prefs.getString(CompanionPairing.PREF_ADDRESS, ""));
    java.util.List<String> live = companion.associations();
    if (stored != null && live.contains(stored)) return stored;
    String any = live.isEmpty() ? null : live.get(0);
    prefs.edit().putString(CompanionPairing.PREF_ADDRESS, any == null ? "" : any).apply();
    return any;
  }

  private void refreshCompanion() {
    if (companionState == null) return;
    String a = companionAddress();
    companionState.setText(
        a == null
            ? "Sisteme tanıtılmış bileklik yok."
            : "Sisteme tanıtılmış bileklik: " + CompanionPairing.shortName(a) + ".");
    companionForget.setVisibility(a == null ? View.GONE : View.VISIBLE);
  }

  private void explainCompanion() {
    if (companionBusy) {
      announce("Tanıtma sürüyor. Sistem penceresini bitir.", Ui.Tone.INFO);
      return;
    }
    String why = CompanionPairing.explanation(Build.VERSION.SDK_INT);
    if (!isTalkBackActive()) speak(why); // TalkBack reads the dialog itself
    SelfVoice.shown(new AlertDialog.Builder(this)
        .setTitle("Bilekliği sisteme tanıt")
        .setMessage(why)
        .setPositiveButton("Devam", (d, w) -> startCompanion())
        .setNegativeButton("Atla", (d, w) -> announce("Atlandı. Kurulum ve bağlantı yine çalışır.", Ui.Tone.NEUTRAL)).show(), false);
  }

  private void startCompanion() {
    companionBusy = true;
    announce("Sistem penceresi açılıyor; bilekliğini seçip onayla.", Ui.Tone.INFO);
    companion.associate(
        CompanionPairing.plan(Build.VERSION.SDK_INT, address),
        new CompanionGateway.Result() {
          @Override
          public void pending(android.content.IntentSender sender) {
            if (isFinishing() || isDestroyed()) return;
            try {
              startIntentSenderForResult(sender, COMPANION, null, 0, 0, 0);
            } catch (android.content.IntentSender.SendIntentException | RuntimeException e) {
              companionBusy = false;
              announce("Sistem penceresi açılamadı. Kurulum yine çalışır.", Ui.Tone.BAD);
            }
          }

          @Override
          public void created(String a) {
            companionAssociated(a);
          }

          @Override
          public void failed(String reason) {
            companionBusy = false;
            if (!isFinishing() && !isDestroyed()) announce(reason, Ui.Tone.WARN);
          }
        });
  }

  /** Stores the band, starts presence observation (Android 12+) and offers it for the connection. */
  private void companionAssociated(String a) {
    if (!companionBusy) return; // Android 13+ reports twice (callback and dialog result)
    companionBusy = false;
    String mac = CompanionPairing.normalize(a);
    if (mac == null || isFinishing() || isDestroyed()) return;
    SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
    // The user picked this band in the system dialog: it is also the one to connect to.
    prefs.edit().putString(CompanionPairing.PREF_ADDRESS, mac).putString("last_ble_address", mac).apply();
    if (!CompanionPairing.sameBand(address, mac)) {
      address = mac;
      connection.setText("Kayıtlı bileklik: " + shortName(mac) + ". Henüz bağlı değil.");
    }
    savedButton.setVisibility(View.VISIBLE);
    companion.observePresence(mac);
    refreshCompanion();
    announce(CompanionPairing.associatedSpeech(mac, Build.VERSION.SDK_INT), Ui.Tone.OK);
  }

  private void confirmForgetBand() {
    String a = companionAddress();
    if (a == null) {
      refreshCompanion();
      announce("Sisteme tanıtılmış bileklik yok.", Ui.Tone.NEUTRAL);
      return;
    }
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle("Bileklik sistemden kaldırılsın mı?")
        .setMessage(
            CompanionPairing.shortName(a)
                + " için sistem tanıtımı kaldırılır; bileklik yaklaşınca haber gelmez. Bileklikteki"
                + " ayarlar ve telefonun normal bağlantısı değişmez.")
        .setPositiveButton(
            "Bilekliği unut",
            (d, w) -> {
              boolean ok = companion.disassociate(a);
              if (ok) {
                BandPresence.forget(a);
                getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString(CompanionPairing.PREF_ADDRESS, "").apply();
              }
              refreshCompanion();
              announce(
                  ok ? CompanionPairing.forgottenSpeech(a) : "Kaldırılamadı. Telefon ayarlarındaki Bağlı cihazlar bölümünden kaldırabilirsin.",
                  ok ? Ui.Tone.OK : Ui.Tone.BAD);
            })
        .setNegativeButton("Vazgeç", null));
  }

  private void buildWifiCard(LinearLayout root, SharedPreferences prefs) {
    LinearLayout card = ui.card(root);
    ui.cardTitle(
        card,
        R.drawable.ic_cellular,
        "3. Wi-Fi ağları",
        "En çok 3 ağ. Bir ağ yazarsan bileklikteki ağ listesinin tamamı değişir. Hepsini boş"
            + " bırakırsan bileklikteki ağlar aynen kalır.");
    // The phone knows the network it is on: its name, and whether the bracelet (2.4 GHz only) can join it.
    ui.button(
        card,
        "Telefonun bağlı olduğu ağı kullan",
        R.drawable.ic_cellular,
        Ui.Style.TONAL,
        this::usePhoneWifi);
    LinearLayout more = null;
    for (int i = 0; i < SetupBlob.MAX_WIFI; i++) {
      if (i == 1) more = ui.fold(card, "İkinci ve üçüncü ağ", "İş ya da telefon modemi için");
      LinearLayout to = i == 0 ? card : more;
      ssid[i] = field(to, (i + 1) + ". ağın adı (SSID)", Kind.PLAIN);
      ssid[i].setText(prefs.getString(K_SSID + i, ""));
      password[i] = field(to, (i + 1) + ". ağın parolası (açık ağsa boş bırak)", Kind.SECRET);
    }
    CheckBox show = checkBox(card, "Parolaları ve belirteci göster", false);
    show.setOnCheckedChangeListener((b, on) -> showSecrets(on));
  }

  private void buildServerCard(LinearLayout root, SharedPreferences prefs) {
    LinearLayout card = ui.card(root);
    ui.cardTitle(
        card,
        R.drawable.ic_info,
        "4. Sunucu",
        "Hizmet sağlayıcısından al. Boş bırakılan alan bileklikte değişmez.");
    // Typing a 32+ character token is the hardest part of the setup: the server shows a QR code
    // with the address and the token (services/ocr/setup_qr.py), the phone reads it here.
    ui.button(
        card,
        "Sunucu karekodunu tara (adres ve belirteç)",
        R.drawable.ic_camera,
        Ui.Style.PRIMARY,
        this::scanSetupQr);
    // The result of a scan right under the button: the page-bottom result line is far from here.
    qrStatus = ui.text("", 16, R.color.text_muted);
    qrStatus.setVisibility(View.GONE);
    qrStatus.setPadding(ui.dp(14), ui.dp(8), ui.dp(14), ui.dp(8));
    card.addView(qrStatus, ui.matchWrap(6));
    baseUrl = field(card, "Sunucu adresi (https:// ile başlar)", Kind.URL);
    baseUrl.setHint("https://sunucu.ornek.org");
    baseUrl.setText(prefs.getString(K_URL, ""));
    token = field(card, "Cihaz belirteci (32–128 karakter)", Kind.SECRET);
    // Rarely needed: the QR code or a public address does without.
    LinearLayout ca = ui.fold(card, "Kök sertifika", "Çoğu sunucuda gerekmez");
    rootCa = field(ca, "Kök sertifika (PEM metni)", Kind.MULTILINE);
    rootCa.setHint(SetupBlob.PEM_BEGIN + " …");
    rootCa.addTextChangedListener(
        new TextWatcher() {
          @Override
          public void beforeTextChanged(CharSequence s, int a, int b, int c) {}

          @Override
          public void onTextChanged(CharSequence s, int a, int b, int c) {}

          @Override
          public void afterTextChanged(Editable e) {
            updateCaStatus(null);
          }
        });
    caStatus = ui.text("Kök sertifika seçilmedi; bileklikteki aynen kalır.", 16, R.color.text_muted);
    caStatus.setBackground(ui.rounded(ui.color(R.color.surface_variant), 0, 14));
    caStatus.setPadding(ui.dp(14), ui.dp(12), ui.dp(14), ui.dp(12));
    caStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    ca.addView(caStatus, ui.matchWrap(10));
    ui.button(
        ca,
        "Sertifika dosyası seç (.pem, .crt)",
        R.drawable.ic_file,
        Ui.Style.OUTLINE,
        () -> {
          Intent i =
              new Intent(Intent.ACTION_OPEN_DOCUMENT)
                  .setType("*/*")
                  .addCategory(Intent.CATEGORY_OPENABLE);
          try {
            startActivityForResult(i, CERTIFICATE);
          } catch (ActivityNotFoundException e) {
            announce("Dosya seçici bulunamadı. Sertifika metnini kutuya yapıştır.", Ui.Tone.BAD);
          }
        });
    ui.button(
        ca,
        "Let's Encrypt kökünü kullan (REHBER sunucusu)",
        R.drawable.ic_file,
        Ui.Style.OUTLINE,
        () -> {
          rootCa.setText(RootCerts.ISRG_ROOT_X1);
          updateCaStatus("Let's Encrypt kök sertifikası (ISRG Root X1) eklendi.");
        });
  }

  private void buildPersonalCard(
      LinearLayout root, SharedPreferences prefs, UserProfile phoneProfile) {
    LinearLayout outer = ui.card(root);
    ui.cardTitle(outer, R.drawable.ic_watch, "5. Kişisel ayarlar", "Değiştirmezsen telefondaki ayarların gider.");
    LinearLayout card = ui.fold(outer, "Kişisel ayarları göster", "Profil, konuşma hızı, düşme algılama, bilek, ad");

    profileGroup = radioGroup(card, "Kullanım profili", PROFILE_LABELS, profileIds);
    profileGroup.check(profileIds[profileCode(phoneProfile)]);
    speechRate = field(card, "Konuşma hızı (dakikada kelime, 100–300)", Kind.NUMBER);
    speechRate.setText(String.valueOf(phoneProfile.speechRateWpm));
    profileGroup.setOnCheckedChangeListener(
        (g, id) -> {
          int code = indexOf(profileIds, id);
          if (code >= 0) speechRate.setText(String.valueOf(PROFILES[code].speechRateWpm));
        });

    fallGroup = radioGroup(card, "Düşme algılama", FALL_LABELS, fallIds);
    fallGroup.check(fallIds[clamp(prefs.getInt(K_FALL, SetupBlob.FALL_BY_PROFILE), 0, 2)]);
    wristGroup = radioGroup(card, "Bilekliği taktığın bilek", WRIST_LABELS, wristIds);
    wristGroup.check(wristIds[clamp(prefs.getInt(K_WRIST, SetupBlob.WRIST_LEFT), 0, 1)]);

    quiet = checkBox(card, "Sessiz kip (konuşma yerine titreşim)", prefs.getBoolean("quiet_mode", false));
    cloud = checkBox(card, "Sunucundaki yapay zekâya izin ver", prefs.getBoolean(K_CLOUD, false));
    TextView why =
        ui.text(
            "İzin verirsen bileklik, sorduğun sorunun metnini ve kameranın çektiği görüntüyü"
                + " cevap için kendi REHBER sunucundaki yapay zekâya gönderebilir; görüntü internetteki"
                + " bir yapay zekâ hizmetine gitmez. Güncel sunucu modeli kendi içinde çalıştırdığı"
                + " için bu izni aramaz: izin kapalıyken de görüntüye bakabilir.",
            15,
            R.color.text_muted);
    card.addView(why, ui.matchWrap(4));

    userName = field(card, "Adın (acil durum mesajında yazılır, isteğe bağlı)", Kind.NAME);
    userName.setAutofillHints(View.AUTOFILL_HINT_NAME);
    userName.setText(prefs.getString(K_NAME, ""));
  }

  private void buildContactsCard(LinearLayout root) {
    LinearLayout outer = ui.card(root);
    ui.cardTitle(
        outer,
        R.drawable.ic_warning,
        "6. Acil kişiler",
        "Telefondaki kayıtlı kişilerle dolduruldu. Burada değiştirmek yalnız bilekliği etkiler."
            + " Hepsini boş bırakırsan bileklikteki kişiler aynen kalır.");
    LinearLayout card = ui.fold(outer, "Acil kişileri göster", "Cep numaraları");
    List<String> stored = new EmergencyContactStore(this).load();
    for (int i = 0; i < SetupBlob.MAX_CONTACTS; i++) {
      contact[i] = field(card, (i + 1) + ". acil kişinin cep numarası", Kind.PHONE);
      contact[i].setHint("0532 123 45 67");
      if (i < stored.size()) contact[i].setText(EmergencyPlan.display(stored.get(i)));
    }
    clearContacts =
        checkBox(card, "Numaralar boşsa bileklikteki acil kişileri sil", false);
  }

  private void buildSendCard(LinearLayout root) {
    LinearLayout card = ui.card(root);
    ui.cardTitle(
        card,
        R.drawable.ic_save,
        "7. Bilekliğe gönder",
        "Bileklik yakında ve kurulum penceresi açık olmalı. Ayarlar şifreli Bluetooth ile gider.");
    factoryReset =
        checkBox(card, "Önce fabrika ayarına dön (bileklikteki her şeyi siler)", false);
    factoryReset.setTextColor(ui.color(R.color.danger_text));
    sendButton =
        ui.button(
            card, "Ayarları bilekliğe gönder", R.drawable.ic_save, Ui.Style.PRIMARY, this::onSend);
    cancelButton =
        ui.button(
            card,
            "Gönderimi iptal et",
            R.drawable.ic_close,
            Ui.Style.DANGER_OUTLINE,
            () -> {
              sendWhenReady = false;
              if (link != null) link.abortSetup();
              setTransferring(false);
              announce("Gönderim iptal edildi. Bileklikteki ayarlar değişmedi.", Ui.Tone.WARN);
            });
    cancelButton.setVisibility(View.GONE);
    result =
        ui.note(
            card,
            "Henüz gönderilmedi. Wi-Fi parolası ve belirteç bu telefonda saklanmaz.",
            R.drawable.ic_info,
            Ui.Tone.NEUTRAL);
    result.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
  }

  // ---- Small view helpers ------------------------------------------------------------------

  private enum Kind { PLAIN, SECRET, URL, MULTILINE, NUMBER, NAME, PHONE }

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
      case MULTILINE:
        e.setInputType(
            InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_FLAG_MULTI_LINE
                | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        e.setTextSize(14);
        e.setMinLines(3);
        e.setMaxLines(6);
        e.setTypeface(android.graphics.Typeface.MONOSPACE);
        break;
      case NUMBER:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_NUMBER);
        break;
      case NAME:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_WORDS);
        break;
      case PHONE:
        e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_PHONE);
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

  private RadioGroup radioGroup(LinearLayout parent, String label, String[] options, int[] ids) {
    TextView l = ui.text(label, 16, R.color.text_muted);
    l.setTypeface(ui.medium);
    Ui.markHeading(l);
    parent.addView(l, ui.matchWrap(16));
    RadioGroup g = new RadioGroup(this);
    g.setOrientation(RadioGroup.VERTICAL);
    g.setContentDescription(label);
    for (int i = 0; i < options.length; i++) {
      RadioButton r = new RadioButton(this);
      r.setId(View.generateViewId());
      ids[i] = r.getId();
      r.setText(options[i]);
      r.setTextSize(18);
      r.setTextColor(ui.color(R.color.text));
      r.setButtonTintList(ColorStateList.valueOf(ui.color(R.color.primary)));
      ui.showFocus(r);
      r.setMinHeight(ui.dp(56));
      r.setPadding(ui.dp(8), 0, ui.dp(8), 0);
      g.addView(r, new RadioGroup.LayoutParams(-1, -2));
    }
    parent.addView(g, ui.matchWrap(4));
    return g;
  }

  private void showSecrets(boolean on) {
    List<EditText> secrets = new ArrayList<>(Arrays.asList(password));
    secrets.add(token);
    for (EditText e : secrets) {
      int at = e.getSelectionEnd();
      e.setTransformationMethod(
          on
              ? HideReturnsTransformationMethod.getInstance()
              : PasswordTransformationMethod.getInstance());
      if (at >= 0) e.setSelection(Math.min(at, e.length()));
    }
  }

  private static int indexOf(int[] ids, int id) {
    for (int i = 0; i < ids.length; i++) if (ids[i] == id) return i;
    return -1;
  }

  private static int clamp(int v, int min, int max) {
    return Math.max(min, Math.min(max, v));
  }

  private static int profileCode(UserProfile p) {
    for (int i = 0; i < PROFILES.length; i++) if (PROFILES[i] == p) return i;
    return SetupBlob.PROFILE_STANDARD;
  }

  private static String shortName(String mac) {
    return "Rehber • " + (mac == null ? "" : mac.substring(Math.max(0, mac.length() - 5)));
  }

  // ---- Collect and send ----------------------------------------------------------------------

  /** Form row of each Wi-Fi network / contact in the last collected settings (rows may be blank). */
  private final List<Integer> wifiRows = new ArrayList<>(), contactRows = new ArrayList<>();

  /** Reads and encodes the form; any {@link SetupBlob.Invalid} names the form row, not the list. */
  private byte[] buildBlob() {
    SetupBlob.Settings s = collect();
    try {
      return SetupBlob.build(s);
    } catch (SetupBlob.Invalid e) {
      List<Integer> rows =
          e.field == SetupBlob.Field.WIFI_SSID || e.field == SetupBlob.Field.WIFI_PASSWORD
              ? wifiRows
              : e.field == SetupBlob.Field.CONTACT ? contactRows : null;
      if (rows == null || e.index < 0 || e.index >= rows.size() || rows.get(e.index) == e.index)
        throw e;
      int row = rows.get(e.index);
      String m = e.getMessage(), from = (e.index + 1) + ".";
      throw new SetupBlob.Invalid(
          e.field, row, m.startsWith(from) ? (row + 1) + "." + m.substring(from.length()) : m);
    }
  }

  /** Reads the form. Throws {@link SetupBlob.Invalid} for input the blob cannot express. */
  private SetupBlob.Settings collect() {
    SetupBlob.Settings s = new SetupBlob.Settings();
    s.factoryReset = factoryReset.isChecked();
    wifiRows.clear();
    contactRows.clear();
    for (int i = 0; i < SetupBlob.MAX_WIFI; i++) {
      // SSID: stray spaces from voice typing are dropped. The password is sent exactly as typed.
      String name = ssid[i].getText().toString().trim();
      String pass = password[i].getText().toString();
      if (name.isEmpty()) {
        if (!pass.isEmpty())
          throw new SetupBlob.Invalid(
              SetupBlob.Field.WIFI_SSID, i,
              (i + 1) + ". ağın adını yaz ya da parolasını sil.");
        continue;
      }
      s.wifi.add(new SetupBlob.WifiNetwork(name, pass));
      wifiRows.add(i);
    }
    String url = baseUrl.getText().toString().trim();
    while (url.endsWith("/")) url = url.substring(0, url.length() - 1);
    s.baseUrl = url.isEmpty() ? null : url;
    String t = token.getText().toString().trim();
    s.token = t.isEmpty() ? null : t;
    String pem = SetupBlob.normalizePem(rootCa.getText().toString());
    s.rootCaPem = pem == null || pem.isEmpty() ? null : pem;

    s.profile = Math.max(0, indexOf(profileIds, profileGroup.getCheckedRadioButtonId()));
    s.fallMode = Math.max(0, indexOf(fallIds, fallGroup.getCheckedRadioButtonId()));
    s.wrist = Math.max(0, indexOf(wristIds, wristGroup.getCheckedRadioButtonId()));
    s.cloudConsent = cloud.isChecked() ? 1 : 0;
    s.quiet = quiet.isChecked() ? 1 : 0;
    try {
      s.speechRateWpm = Integer.parseInt(speechRate.getText().toString().trim());
    } catch (NumberFormatException e) {
      throw new SetupBlob.Invalid(
          SetupBlob.Field.SPEECH_RATE, -1, "Konuşma hızını 100 ile 300 arasında bir sayı olarak yaz.");
    }
    String name = userName.getText().toString().trim();
    s.userName = name.isEmpty() ? null : name;

    List<String> numbers = new ArrayList<>();
    for (int i = 0; i < SetupBlob.MAX_CONTACTS; i++) {
      String raw = contact[i].getText().toString().trim();
      if (raw.isEmpty()) continue;
      String e164 = EmergencyPlan.normalize(raw);
      if (e164 == null) {
        String why = EmergencyPlan.problem(raw);
        throw new SetupBlob.Invalid(
            SetupBlob.Field.CONTACT, i,
            (i + 1) + ". acil kişi: " + (why != null ? why : "Numara geçersiz."));
      }
      if (!numbers.contains(e164)) {
        numbers.add(e164);
        contactRows.add(i);
      }
    }
    s.contacts = !numbers.isEmpty() ? numbers : clearContacts.isChecked() ? numbers : null;
    return s;
  }

  /** What setup type 0x7F deletes (firmware/poc/README.md), and what it cannot reach. */
  static final String FACTORY_RESET =
      "Fabrika ayarı seçili. Bileklikten önce şunlar silinecek: bütün ayarlar, Wi-Fi parolaları, acil"
          + " kişiler, alarmlar, hatırlatıcılar, son cevap ve sana göre ayarlanan titreşim gücü."
          + " Sunucudaki kayıtlar silinmez.";

  private void onSend() {
    if (transferring) {
      announce("Ayarlar zaten gönderiliyor. Bitmesini bekle.", Ui.Tone.INFO);
      return;
    }
    clearErrors();
    try {
      // Validate now, build again after the confirmation: no secret bytes wait behind a dialog.
      wipe(buildBlob());
    } catch (SetupBlob.Invalid e) {
      showInvalid(e);
      return;
    }
    StringBuilder m =
        new StringBuilder(
            "Bilekliğin kurulum penceresi açık olmalı:\n\n"
                + "• Yeni bileklikte her zaman açıktır.\n"
                + "• Kurulu bileklikte, bilekliği STOP basılıyken aç (5 dakika).\n"
                + "• Ya da bilekliğe “kurulum kipini aç” de (5 dakika).");
    if (factoryReset.isChecked())
      m.append("\n\n").append(FACTORY_RESET);
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle("Kurulum penceresi açık mı?")
        .setMessage(m.toString())
        .setPositiveButton("Gönder", (d, w) -> startTransfer())
        .setNegativeButton("Vazgeç", null));
  }

  private void startTransfer() {
    if (link == null || isFinishing()) return;
    if (!link.isReady()) {
      if (address.isEmpty()) {
        announce("Önce “Bilekliği bul” ile bilekliğini seç, sonra yeniden gönder.", Ui.Tone.WARN);
        return;
      }
      withPermissions(
          () -> {
            // connectAddress() first: it reports ready(false) while dropping any old link.
            if (link.connectAddress(address)) {
              sendWhenReady = true;
              setTransferring(true);
              announce("Bilekliğe bağlanılıyor. Sistem eşleştirme isterse onayla.", Ui.Tone.INFO);
            }
          });
      return;
    }
    byte[] blob;
    try {
      blob = buildBlob();
    } catch (SetupBlob.Invalid e) {
      setTransferring(false);
      showInvalid(e);
      return;
    }
    String error;
    try {
      error = link.sendSetup(blob, this);
    } finally {
      wipe(blob);
    }
    if (error != null) {
      setTransferring(false);
      announce(error, Ui.Tone.BAD);
      return;
    }
    setTransferring(true);
    announce("Ayarlar gönderiliyor. Bileklik yakında kalsın.", Ui.Tone.INFO);
  }

  private void setTransferring(boolean on) {
    transferring = on;
    if (sendButton != null) sendButton.setEnabled(!on);
    if (cancelButton != null) cancelButton.setVisibility(on ? View.VISIBLE : View.GONE);
  }

  private static void wipe(byte[] b) {
    if (b != null) Arrays.fill(b, (byte) 0);
  }

  // ---- Validation feedback -----------------------------------------------------------------

  private void clearErrors() {
    for (EditText e : ssid) e.setError(null);
    for (EditText e : password) e.setError(null);
    for (EditText e : contact) e.setError(null);
    for (EditText e : new EditText[] {baseUrl, token, rootCa, speechRate, userName})
      e.setError(null);
  }

  /**
   * The message names the field ("2. ağın parolası …"); it is spoken once, the field shows it as
   * its error and takes input focus, so the screen scrolls there for a sighted helper too.
   */
  private void showInvalid(SetupBlob.Invalid e) {
    View target = fieldFor(e);
    String message = e.getMessage();
    if (target instanceof EditText) ((EditText) target).setError(message);
    if (target != null) {
      Ui.reveal(target);
      target.requestFocus();
    }
    announce(message, Ui.Tone.BAD);
  }

  private View fieldFor(SetupBlob.Invalid e) {
    int i = Math.max(0, e.index);
    switch (e.field) {
      case WIFI_SSID:
      case WIFI_COUNT:
        return ssid[Math.min(i, ssid.length - 1)];
      case WIFI_PASSWORD:
        return password[Math.min(i, password.length - 1)];
      case BASE_URL:
        return baseUrl;
      case TOKEN:
        return token;
      case ROOT_CA:
        return rootCa;
      case SPEECH_RATE:
        return speechRate;
      case USER_NAME:
        return userName;
      case CONTACT:
      case CONTACT_COUNT:
        return contact[Math.min(i, contact.length - 1)];
      case PROFILE:
        return profileGroup;
      case FALL:
        return fallGroup;
      case WRIST:
        return wristGroup;
      case CLOUD:
        return cloud;
      case QUIET:
        return quiet;
      default:
        return null;
    }
  }

  // ---- Speech --------------------------------------------------------------------------------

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
    tts.speak(TrSpeechNormalizer.forTts(text), TextToSpeech.QUEUE_FLUSH, null, "setup");
  }

  // ---- BleLink.Listener ----------------------------------------------------------------------

  @Override
  public void status(String s) {
    // While connected BleLink's hints are about navigation cues; the setup screen has its own.
    if (link != null && link.isReady()) return;
    connection.setText(s);
  }

  @Override
  public void ready(boolean r) {
    if (r) {
      String a = link.connectedAddress();
      if (a != null && !a.isEmpty()) {
        address = a;
        // Same key MainActivity uses, so its quick-connect button finds this bracelet too.
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString("last_ble_address", a).apply();
        savedButton.setVisibility(View.VISIBLE);
      }
      devices.removeAllViews();
      boolean ok = link.supportsSetup();
      connection.setText(
          "Bağlandı: "
              + shortName(address)
              + "."
              + (ok ? "" : " Bu bileklik yazılımı telefonla kurulumu desteklemiyor; güncelle."));
      if (sendWhenReady) {
        sendWhenReady = false;
        startTransfer();
      } else if (!ok) {
        announce("Bu bileklik yazılımı telefonla kurulumu desteklemiyor.", Ui.Tone.WARN);
      }
    } else if (sendWhenReady) {
      // Connection attempt failed; BleLink's status() carries the reason right after this.
      sendWhenReady = false;
      setTransferring(false);
      announce("Bilekliğe bağlanılamadı. Bileklik yakında ve açık mı? Yeniden dene.", Ui.Tone.BAD);
    }
  }

  @Override
  public void found(BluetoothDevice d) {
    String a = d.getAddress();
    for (int i = 0; i < devices.getChildCount(); i++)
      if (a.equals(devices.getChildAt(i).getTag())) return;
    Button b =
        ui.button(
            devices,
            shortName(a),
            R.drawable.ic_watch,
            Ui.Style.OUTLINE,
            () -> {
              devices.removeAllViews();
              address = a;
              link.connect(d);
            });
    b.setTag(a);
    b.setContentDescription("Bileklik " + shortName(a) + ". Bağlanmak için dokun.");
  }

  @Override
  public void event(byte[] p) {
    // Telemetry is not needed here; SETUP_RESULT arrives through setupResult().
  }

  // ---- BleLink.SetupListener -----------------------------------------------------------------

  @Override
  public void setupProgress(int sentBytes, int totalBytes) {
    int percent = totalBytes <= 0 ? 0 : sentBytes * 100 / totalBytes;
    // Text only: a progress announcement every frame would drown TalkBack.
    showResult("Gönderiliyor: yüzde " + percent + ".", Ui.Tone.INFO);
  }

  @Override
  public void setupResult(int code) {
    setTransferring(false);
    if (SetupBlob.isLinkResult(code)) {   // the bracelet's link check, about a minute after "saved"
      announce(SetupBlob.resultMessage(code), code == SetupBlob.RESULT_LINK_OK ? Ui.Tone.OK : Ui.Tone.BAD);
      return;
    }
    boolean saved = code == SetupBlob.RESULT_SAVED;
    announce(
        SetupBlob.resultMessage(code),
        saved ? Ui.Tone.OK : code == SetupBlob.RESULT_WINDOW_CLOSED ? Ui.Tone.WARN : Ui.Tone.BAD);
    if (!saved) return;
    rememberNonSecretFields();
    // Read before the wipe below: the opt-in offer may keep them, encrypted, for the assistant screen.
    String sentUrl = trimmedBaseUrl(), sentToken = token.getText().toString().trim();
    String sentCa = SetupBlob.normalizePem(rootCa.getText().toString());
    // The bracelet has them now; nothing secret needs to stay on this screen.
    for (EditText e : password) e.getText().clear();
    token.getText().clear();
    setResult(RESULT_OK);
    offerAssistantVault(sentUrl, sentToken, sentCa);
  }

  // ---- Opt-in: manage the assistant from this phone (TELEFONSUZ_AJAN.md §4.15) ---------------

  /** The address and token of the last saved setup while the offer is open; null otherwise. */
  private String[] pendingVault;

  private String trimmedBaseUrl() {
    String url = baseUrl.getText().toString().trim();
    while (url.endsWith("/")) url = url.substring(0, url.length() - 1);
    return url;
  }

  /**
   * Asks once whether the address and token just sent should also be kept on this phone, encrypted
   * with a key in Android Keystore, for the "Asistan ve hesaplar" screen. Nothing is kept on "Hayır".
   */
  private void offerAssistantVault(String url, String sentToken, String pem) {
    if (url.isEmpty() || sentToken.isEmpty() || isFinishing()) return;
    try {
      ServerVault.checkBaseUrl(url);
      java.util.Arrays.fill(ServerVault.checkToken(sentToken), (byte) 0);
    } catch (IllegalArgumentException e) {
      return; // the bracelet's rules passed, the stricter management rule did not: no offer
    }
    pendingVault = new String[] {url, sentToken, pem};
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle("Asistanı bu telefondan da yönet?")
        .setMessage(
            "Ayarlar bilekliğe kaydedildi.\n\nBu telefondan asistanı da yönetmek ister misiniz?"
                + " Evet derseniz sunucu adresi ve cihaz belirteci bu telefonda, telefonun güvenli"
                + " anahtar deposundaki (Android Keystore) bir anahtarla şifrelenerek saklanır;"
                + " yedeklenmez. Hafızayı, talimatları ve hesapları “Asistan ve hesaplar” ekranından"
                + " yönetirsiniz ve bu bilgiyi orada istediğiniz an silebilirsiniz. Günlük kullanım"
                + " için gerekmez.")
        .setPositiveButton(
            "Evet, bu telefondan yönet",
            (d, w) -> {
              String[] v = pendingVault;
              pendingVault = null;
              if (v != null) storeAssistantVault(v[0], v[1], v[2]);
            })
        .setNegativeButton("Hayır", (d, w) -> pendingVault = null)
        .setOnDismissListener(d -> pendingVault = null));
  }

  private void storeAssistantVault(String url, String sentToken, String pem) {
    final android.content.Context app = getApplicationContext();
    vaultWriter.execute(
        () -> {
          boolean ok;
          try {
            String ca = null;
            if (PinnedTrust.needsPin(pem)) {
              try {
                PinnedTrust.certificates(pem);
                ca = pem; // a self-signed or private root: the assistant screen pins it
              } catch (IllegalArgumentException unreadable) {
                ca = null;
              }
            }
            DeviceVault.open(app).save(url, sentToken, ca);
            ok = true;
          } catch (java.security.GeneralSecurityException | RuntimeException e) {
            ok = false;
          }
          final boolean saved = ok;
          runOnUiThread(
              () -> {
                if (isFinishing() || isDestroyed()) return;
                announce(
                    saved
                        ? "Sunucu bilgisi bu telefonda şifreli saklandı. Asistanı ana ekrandaki"
                            + " “Asistan ve hesaplar” bölümünden yönetebilirsin."
                        : "Sunucu bilgisi bu telefona kaydedilemedi. “Asistan ve hesaplar” ekranından"
                            + " karekodla bağlanabilirsin.",
                    saved ? Ui.Tone.OK : Ui.Tone.WARN);
              });
        });
  }

  @Override
  public void setupFailed(String reason) {
    setTransferring(false);
    announce(reason, Ui.Tone.BAD);
  }

  private void rememberNonSecretFields() {
    SharedPreferences.Editor e = getSharedPreferences(PREFS, MODE_PRIVATE).edit();
    for (int i = 0; i < SetupBlob.MAX_WIFI; i++)
      e.putString(K_SSID + i, ssid[i].getText().toString().trim());
    String url = baseUrl.getText().toString().trim();
    while (url.endsWith("/")) url = url.substring(0, url.length() - 1);
    e.putString(K_URL, url)
        .putString(K_NAME, userName.getText().toString().trim())
        .putInt(K_WRIST, Math.max(0, indexOf(wristIds, wristGroup.getCheckedRadioButtonId())))
        .putInt(K_FALL, Math.max(0, indexOf(fallIds, fallGroup.getCheckedRadioButtonId())))
        .putBoolean(K_CLOUD, cloud.isChecked())
        .apply();
  }

  // ---- Permissions -------------------------------------------------------------------------

  private Runnable afterPermission;

  private void withPermissions(Runnable work) {
    ArrayList<String> missing = new ArrayList<>();
    if (Build.VERSION.SDK_INT >= 31) {
      for (String p :
          new String[] {Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT})
        if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) missing.add(p);
    } else if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)
        != PackageManager.PERMISSION_GRANTED) {
      // Android 11 and older need location permission for Bluetooth scanning.
      missing.add(Manifest.permission.ACCESS_FINE_LOCATION);
      missing.add(Manifest.permission.ACCESS_COARSE_LOCATION);
    }
    if (missing.isEmpty()) {
      work.run();
      return;
    }
    afterPermission = work;
    SelfVoice.ask(this, missing.toArray(new String[0]), PERMS);
  }

  @Override
  public void onRequestPermissionsResult(int request, String[] p, int[] grants) {
    super.onRequestPermissionsResult(request, p, grants);
    if (request == WIFI_PERM) {
      if (grants.length > 0 && grants[0] == PackageManager.PERMISSION_GRANTED) readPhoneWifi();
      else announce("Telefon ağın adını konum izni olmadan vermiyor. Ağın adını elle yaz.", Ui.Tone.WARN);
      return;
    }
    if (request == CAMERA_PERM) {
      if (grants.length > 0 && grants[0] == PackageManager.PERMISSION_GRANTED) launchQrCamera();
      else qrResult("Karekodu taramak için kamera izni gerekli. İzni telefon ayarlarından açabilirsin.", Ui.Tone.BAD);
      return;
    }
    if (request != PERMS) return;
    boolean ok = grants.length > 0;
    for (int g : grants) ok &= g == PackageManager.PERMISSION_GRANTED;
    Runnable work = afterPermission;
    afterPermission = null;
    if (ok && work != null) work.run();
    else
      announce(
          "Yakındaki cihazlar izni gerekli. İzni telefon ayarlarından açabilirsin.", Ui.Tone.BAD);
  }

  // ---- The phone's own Wi-Fi (WifiHint) --------------------------------------------------

  private void usePhoneWifi() {
    // Android 8.1+ hides the network name without location permission (and with location off).
    if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
      SelfVoice.ask(this, new String[] {Manifest.permission.ACCESS_FINE_LOCATION}, WIFI_PERM);
      return;
    }
    readPhoneWifi();
  }

  @SuppressWarnings("deprecation")   // getConnectionInfo: the one call that still gives the SSID without a callback
  private void readPhoneWifi() {
    WifiManager wifi = (WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE);
    WifiInfo info = wifi == null ? null : wifi.getConnectionInfo();
    String name = info == null ? null : WifiHint.ssid(info.getSSID());
    if (name == null) {
      announce(
          "Telefon şu an bir Wi-Fi ağına bağlı değil ya da adını vermedi (konum kapalı olabilir). Ağın"
              + " adını elle yaz.",
          Ui.Tone.WARN);
      return;
    }
    int slot = -1;
    for (int i = 0; i < SetupBlob.MAX_WIFI && slot < 0; i++)
      if (name.equals(ssid[i].getText().toString().trim())) slot = i;
    for (int i = 0; i < SetupBlob.MAX_WIFI && slot < 0; i++)
      if (ssid[i].getText().toString().trim().isEmpty()) slot = i;
    if (slot < 0) {
      announce("Üç ağ alanı da dolu. Birini silip yeniden dene.", Ui.Tone.WARN);
      return;
    }
    ssid[slot].setText(name);
    Ui.reveal(password[slot]);
    password[slot].requestFocus();
    String advice = WifiHint.advice(name, info.getFrequency());
    WifiHint.Band band = WifiHint.band(info.getFrequency());
    announce(advice, band == WifiHint.Band.GHZ_5 || band == WifiHint.Band.GHZ_6 ? Ui.Tone.WARN : Ui.Tone.OK);
  }

  // ---- Server QR code (services/ocr/setup_qr.py) -----------------------------------------

  /** The camera app is taking the setup-QR photo; kept in the saved state (see SetupQrPhoto). */
  private boolean qrPending;
  private static final String STATE_QR_PENDING = "qr_pending";
  private TextView qrStatus;

  /** Shown under the scan button and said like every other result. */
  private void qrResult(String text, Ui.Tone tone) {
    if (qrStatus != null) {
      qrStatus.setText(text);
      qrStatus.setVisibility(View.VISIBLE);
    }
    announce(text, tone);
  }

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

  /** Decodes the photo on the device (ML Kit, offline) and deletes it: it shows the token. */
  private void readSetupQr(boolean taken) {
    qrPending = false;
    // Rebuilt from the fixed name: this may be a new instance after the system ended the old one.
    SetupQrPhoto.read(
        this,
        SetupQrPhoto.photoFile(this),
        taken,
        new SetupQrPhoto.Callback() {
          @Override
          public void code(SetupQr q) {
            baseUrl.setText(q.baseUrl);
            token.setText(q.token);
            String said = "Karekoddan sunucu adresi ve belirteç alındı.";
            if (q.letsEncryptRoot) {
              rootCa.setText(RootCerts.ISRG_ROOT_X1);
              updateCaStatus("Let's Encrypt kök sertifikası (ISRG Root X1) eklendi.");
              said += " Kök sertifika da eklendi.";
            }
            qrResult(said, Ui.Tone.OK);
          }

          @Override
          public void failed(String message) {
            qrResult(message, Ui.Tone.BAD);
          }
        });
  }

  // ---- Root certificate file ---------------------------------------------------------------

  @Override
  protected void onActivityResult(int request, int resultCode, Intent data) {
    super.onActivityResult(request, resultCode, data);
    if (request == COMPANION) {
      if (resultCode != RESULT_OK) {
        companionBusy = false;
        announce("Tanıtma yapılmadı. Kurulum ve bağlantı yine çalışır.", Ui.Tone.NEUTRAL);
        return;
      }
      // Android 13+ also reports through onAssociationCreated; handling both is harmless.
      String a = companion.addressFromResult(data);
      if (a == null) {
        // No address in the result: the newest association, if the system has one by now.
        java.util.List<String> all = companion.associations();
        if (!all.isEmpty()) a = all.get(all.size() - 1);
      }
      if (a != null) {
        companionAssociated(a);
      } else {
        // Give a late onAssociationCreated a moment; then never stay "busy".
        companionState.postDelayed(
            () -> {
              if (!companionBusy || isFinishing() || isDestroyed()) return;
              java.util.List<String> later = companion.associations();
              if (!later.isEmpty()) {
                companionAssociated(later.get(later.size() - 1));
              } else {
                companionBusy = false;
                refreshCompanion();
                announce(
                    "Tanıtma doğrulanamadı. Yeniden deneyebilirsin; kurulum ve bağlantı yine çalışır.",
                    Ui.Tone.WARN);
              }
            },
            1500);
      }
      return;
    }
    if (request == QR_PHOTO) {
      readSetupQr(resultCode == RESULT_OK);
      return;
    }
    if (request != CERTIFICATE
        || resultCode != RESULT_OK
        || data == null
        || data.getData() == null) return;
    cancelCertificate();
    caStatus.setText("Sertifika dosyası okunuyor…");
    final int generation = certificateGeneration;
    final Uri uri = data.getData();
    final CancellationSignal signal = new CancellationSignal();
    certificateSignal = signal;
    certificateJob =
        certificateReader.submit(
            () -> {
              String pem = null, error = null;
              byte[] bytes = new byte[8193];
              int n = 0;
              try (AssetFileDescriptor file =
                  getContentResolver().openAssetFileDescriptor(uri, "r", signal)) {
                if (file == null) throw new IOException();
                try (InputStream in = file.createInputStream()) {
                  int take;
                  while (n < bytes.length && (take = in.read(bytes, n, bytes.length - n)) != -1) {
                    signal.throwIfCanceled();
                    n += take;
                  }
                }
                if (n == bytes.length) throw new IOException();
                pem = certificateText(Arrays.copyOf(bytes, n));
                if (pem == null) error = "Dosya PEM ya da DER biçiminde bir sertifika değil.";
              } catch (IOException | SecurityException e) {
                error = "Dosya okunamadı veya 8 KB sınırını aşıyor.";
              } catch (OperationCanceledException e) {
                return;
              }
              final String loaded = pem, failure = error;
              runOnUiThread(
                  () -> {
                    if (isFinishing() || isDestroyed() || generation != certificateGeneration)
                      return;
                    if (loaded != null) {
                      rootCa.setText(loaded);
                      updateCaStatus("Sertifika dosyası yüklendi.");
                    } else {
                      caStatus.setText(failure);
                      announce(failure, Ui.Tone.BAD);
                    }
                  });
            });
  }

  /**
   * A single CA certificate (PEM or DER) is re-encoded as clean PEM; anything else that already
   * looks like PEM text (a chain, a self-signed server certificate) is kept as typed.
   */
  private static String certificateText(byte[] bytes) {
    try {
      return CellularSettingsBinary.certificate(bytes);
    } catch (IllegalArgumentException notASingleCa) {
      String text = new String(bytes, StandardCharsets.UTF_8);
      return text.contains(SetupBlob.PEM_BEGIN) ? SetupBlob.normalizePem(text) : null;
    }
  }

  private void updateCaStatus(String prefix) {
    if (caStatus == null) return;
    String pem = SetupBlob.normalizePem(rootCa.getText().toString());
    int size = pem == null ? 0 : pem.getBytes(StandardCharsets.UTF_8).length;
    String state;
    if (size == 0) state = "Kök sertifika seçilmedi; bileklikteki aynen kalır.";
    else if (size > SetupBlob.MAX_CA)
      state = "Kök sertifika " + size + " bayt; en çok " + SetupBlob.MAX_CA + " olabilir.";
    else if (size < SetupBlob.MIN_CA || !pem.contains(SetupBlob.PEM_BEGIN))
      state = "Kök sertifika eksik görünüyor (" + size + " bayt).";
    else state = "Kök sertifika hazır: " + size + " bayt.";
    caStatus.setText(prefix == null ? state : prefix + " " + state);
  }

  private void cancelCertificate() {
    ++certificateGeneration;
    if (certificateSignal != null) certificateSignal.cancel();
    if (certificateJob != null) certificateJob.cancel(true);
  }

  @Override
  protected void onSaveInstanceState(Bundle out) {
    super.onSaveInstanceState(out);
    out.putBoolean(STATE_QR_PENDING, qrPending);
  }

  /** The finger moved on (SelfVoice). */
  @Override
  public void quiet() {
    if (tts != null && tts.isSpeaking()) tts.stop();
  }

  @Override
  protected void onDestroy() {
    // While the camera app is in front the photo is still to come: the next instance reads it.
    if (!qrPending) SetupQrPhoto.deleteStale(this);
    cancelCertificate();
    certificateReader.shutdownNow();
    pendingVault = null;
    vaultWriter.shutdown(); // a save already started finishes; nothing new is queued
    sendWhenReady = false;
    if (link != null) {
      link.releaseSetupListener(this);
      LinkHub.get(this).detach(this, false);
      link = null;
    }
    if (tts != null) {
      tts.stop();
      tts.shutdown();
      tts = null;
    }
    for (EditText e : password) if (e != null) e.getText().clear();
    if (token != null) token.getText().clear();
    super.onDestroy();
  }
}
