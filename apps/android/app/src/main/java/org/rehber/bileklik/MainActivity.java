package org.rehber.bileklik;

import android.Manifest;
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
import android.speech.tts.TextToSpeech;
import android.view.*;
import android.widget.*;
import androidx.core.content.FileProvider;
import androidx.exifinterface.media.ExifInterface;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.*;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import java.io.*;
import java.util.*;
import org.json.*;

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
      readText;
  private LinearLayout devices, recentList;
  private TextView deviceState;
  private final ArrayList<String> recent = new ArrayList<>();
  private String lastRead = "";
  private double fixLat = Double.NaN, fixLon = Double.NaN;
  private ProgressBar ocrProgress;
  private boolean visible = false,
      ttsReady = false,
      armed = false,
      usb = false,
      low = true,
      navigating = false,
      ocrBusy = false,
      hold = false;
  private String lastSpeech = "Henüz okunmuş metin yok.", lastHold = "";
  private long lastGps = 0, lastHoldTime = 0;
  private List<Navigation.Point> route;
  private Navigation navigation;
  private final Set<String> found = new HashSet<>();
  private File photo;
  private Uri photoUri;
  private Bitmap ocrBitmap;
  private static final int PERMS = 10, CAPTURE = 11, IMAGE = 12, ROUTE = 13;

  @Override
  public void onCreate(Bundle saved) {
    super.onCreate(saved);
    buildUi(saved);
    ble = new BleLink(this, this);
    usbRoute = new UsbRouteLink(this, text -> { if (visible) say(text); else status.setText(text); });
    locations = getSystemService(LocationManager.class);
    recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
    tts =
        new TextToSpeech(
            this,
            result -> {
              if (result == TextToSpeech.SUCCESS) {
                int lang = tts.setLanguage(new Locale("tr", "TR"));
                ttsReady =
                    lang != TextToSpeech.LANG_MISSING_DATA
                        && lang != TextToSpeech.LANG_NOT_SUPPORTED;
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
    Ui.onTap(statusPanel, () -> speak(status.getText().toString()));
    TextView hint = ui.text("Dokun, yeniden dinle", 13, R.color.on_hero_muted);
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

  /** Read tab: one dominant camera action, then the result and how to hear it again. */
  private void buildReadPage(LinearLayout root) {
    ui.heroAction(
        root,
        "Kamerayla oku",
        "Fotoğraf çek, yazıyı sesli dinle",
        R.drawable.ic_camera,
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
                lastRead = text;
                readText.setText(text);
                readText.setTextColor(ui.color(R.color.text));
                speak(text);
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
    ui.button(
        bracelet,
        "Bilekliği bul ve bağlan",
        R.drawable.ic_bluetooth,
        Ui.Style.PRIMARY,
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
        cues, R.drawable.ic_vibration, "Titreşimi dene", "Yön işaretlerini bileğinde hisset.");
    ui.tileRow(
        cues,
        ui.squareButton("Sol", R.drawable.ic_left, () -> testCue(Protocol.LEFT)),
        ui.squareButton("Sağ", R.drawable.ic_right, () -> testCue(Protocol.RIGHT)));
    ui.button(
        cues,
        "Bilekliğimi titreştir",
        R.drawable.ic_vibration,
        Ui.Style.OUTLINE,
        () -> testCue(Protocol.FIND));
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
  }

  private void buildUi(Bundle saved) {
    ui = new Ui(this);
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
              stopNavigation("Durduruldu.", false);
              usbRoute.cancel();
              if (tts != null) tts.stop();
              ble.send(Protocol.STOP_ALL);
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
    if (visible && message.contains("kesildi")) speak(message);
  }

  @Override
  public void ready(boolean ready) {
    if (!ready) {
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
    int flags = p[5] & 255;
    armed = (flags & 4) != 0;
    usb = (flags & 1) != 0;
    low = (flags & 2) != 0;
    int mv = (p[3] & 255) | ((p[4] & 255) << 8);
    boolean standalone = (flags & 32) != 0;
    ui.stat(
        batteryChip,
        String.format(Locale.forLanguageTag("tr-TR"), "%.2f V", mv / 1000.0)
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
    if (armed && !wasArmed && visible) say("Bileklik etkinleştirildi.");
    if (!visible) return;
    switch (p[1] & 255) {
      case 1:
        if (p[6] != 0)
          status.setText(
              "Titreşim komutu reddedildi. Etkinleştirme, pil ve USB durumunu kontrol et; iki"
                  + " saniye arayla dene.");
        break;
      case 2:
        capture();
        break;
      case 3:
        speak(lastSpeech);
        break;
      case 4:
        stopNavigation("Bileklikten durduruldu. Devam etmek için iki düğmeyi birlikte tut.", false);
        tts.stop();
        break;
      case 5:
        stopNavigation("Telefon iletişimi durdu. Bilekliği yeniden etkinleştir.", true);
        break;
      default:
        break;
    }
  }

  private void say(String s) {
    status.setText(s);
    speak(s);
  }

  private void speak(String s) {
    if (s == null || s.trim().isEmpty()) return;
    lastSpeech = s;
    if (!ttsReady) return;
    int max = Math.min(3000, TextToSpeech.getMaxSpeechInputLength());
    for (int start = 0; start < s.length(); start += max)
      tts.speak(
          s.substring(start, Math.min(s.length(), start + max)),
          start == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD,
          null,
          "speech-" + start);
  }

  private boolean braceletReady() {
    if (!ble.isReady() || !armed || usb || low) {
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

  private void capture() {
    if (!visible || ocrBusy) return;
    selectTab(TAB_READ);
    stopNavigation("Yazı okumak için telefon GPS’iyle takip durduruldu.", false);
    try {
      File folder = new File(getCacheDir(), "ocr");
      if (!folder.exists() && !folder.mkdirs()) throw new IOException("Klasör açılamadı");
      photo = new File(folder, "capture.jpg");
      photoUri = FileProvider.getUriForFile(this, getPackageName() + ".files", photo);
      Intent i = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
      i.putExtra(MediaStore.EXTRA_OUTPUT, photoUri);
      i.setClipData(ClipData.newRawUri("photo", photoUri));
      i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
      startActivityForResult(i, CAPTURE);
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
    if (result != RESULT_OK) {
      if (request == CAPTURE) deletePhoto();
      return;
    }
    Uri uri = request == CAPTURE ? photoUri : data == null ? null : data.getData();
    if (uri == null) return;
    if (request == ROUTE) loadRoute(uri);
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
    try {
      recognizer
          .process(InputImage.fromBitmap(ocrBitmap, rotation))
          .addOnSuccessListener(
              result -> {
                String text = result.getText().trim();
                readText.setText(text.isEmpty() ? "Yazı bulunamadı." : text);
                readText.setTextColor(
                    ui.color(text.isEmpty() ? R.color.text_muted : R.color.text));
                if (!text.isEmpty()) {
                  lastRead = text;
                  addRecent(text);
                }
                if (visible)
                  say(
                      text.isEmpty()
                          ? "Yazı bulunamadı. Kamerayı sabit tut, ışığı ve mesafeyi değiştir."
                          : text);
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
    if (!locations.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
      say("Telefonun konum özelliğini aç.");
      return;
    }
    stopNavigation("", false);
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

  @Override
  public void onLocationChanged(Location l) {
    if (!navigating || !visible) return;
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
  }

  @Override
  protected void onPause() {
    visible = false;
    handler.removeCallbacks(pulse);
    if (ble != null) ble.stopScan();
    if (usbRoute != null) usbRoute.cancel();
    stopNavigation("Uygulama arka planda. Telefon GPS’iyle takip durdu.", false);
    if (tts != null) tts.stop();
    super.onPause();
  }

  @Override
  protected void onDestroy() {
    handler.removeCallbacksAndMessages(null);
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
