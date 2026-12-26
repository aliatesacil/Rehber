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
  private LinearLayout devices, chips;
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
    buildUi();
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
    LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
    p.topMargin = ui.dp(8);
    parent.addView(c, p);
    return c;
  }

  private View hero() {
    LinearLayout hero = ui.column();
    GradientDrawable g =
        new GradientDrawable(
            GradientDrawable.Orientation.TL_BR,
            new int[] {ui.color(R.color.hero_start), ui.color(R.color.hero_end)});
    g.setCornerRadius(ui.dp(28));
    hero.setBackground(g);
    hero.setPadding(ui.dp(22), ui.dp(22), ui.dp(22), ui.dp(22));

    LinearLayout brand = new LinearLayout(this);
    brand.setGravity(Gravity.CENTER_VERTICAL);
    ImageView mark = new ImageView(this);
    mark.setImageResource(R.drawable.ic_watch);
    mark.setImageTintList(ColorStateList.valueOf(ui.color(R.color.on_hero)));
    mark.setBackground(ui.rounded(0x24FFFFFF, 0, 17));
    mark.setPadding(ui.dp(13), ui.dp(13), ui.dp(13), ui.dp(13));
    mark.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    brand.addView(mark, new LinearLayout.LayoutParams(ui.dp(52), ui.dp(52)));

    LinearLayout identity = ui.column();
    TextView name = ui.text("REHBER", 13, R.color.on_hero_muted);
    name.setTypeface(ui.medium);
    name.setLetterSpacing(0.20f);
    identity.addView(name);
    TextView title = ui.heading("Bileğinde yön,\nsesinde bilgi.", 26);
    title.setTextColor(ui.color(R.color.on_hero));
    title.setLineSpacing(ui.dp(2), 1.02f);
    identity.addView(title, ui.matchWrap(6));
    LinearLayout.LayoutParams ip = new LinearLayout.LayoutParams(0, -2, 1);
    ip.setMarginStart(ui.dp(16));
    brand.addView(identity, ip);
    hero.addView(brand);

    TextView safety =
        ui.text(
            "Deneysel yardımcı • Bastonunu kullanmaya devam et. Bu cihaz engel veya güvenli geçiş"
                + " algılamaz.",
            16,
            R.color.on_hero);
    safety.setBackground(ui.rounded(0x24FFFFFF, 0, 16));
    safety.setPadding(ui.dp(14), ui.dp(12), ui.dp(14), ui.dp(12));
    safety.setCompoundDrawablePadding(ui.dp(12));
    safety.setCompoundDrawablesRelativeWithIntrinsicBounds(R.drawable.ic_warning, 0, 0, 0);
    Ui.tintDrawables(safety, ui.color(R.color.on_hero));
    hero.addView(safety, ui.matchWrap(18));
    return hero;
  }

  private void buildUi() {
    ui = new Ui(this);
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.setClipToPadding(false);
    LinearLayout root = ui.column();
    root.setPadding(ui.dp(18), ui.dp(12), ui.dp(18), ui.dp(24));
    scroll.addView(root);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

    root.addView(hero());

    // Bracelet connection and live status.
    LinearLayout bracelet = ui.card(root);
    ui.cardTitle(bracelet, R.drawable.ic_bluetooth, "Bileklik", null);
    link = ui.chip();
    ui.chip(link, "Bağlı değil", Ui.Tone.NEUTRAL);
    LinearLayout.LayoutParams linkParams = new LinearLayout.LayoutParams(-2, -2);
    linkParams.topMargin = ui.dp(14);
    bracelet.addView(link, linkParams);
    status = ui.text("Bilekliğine bağlanarak başla.", 18, R.color.text);
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    bracelet.addView(status, ui.matchWrap(12));
    chips = ui.column();
    if (Build.VERSION.SDK_INT >= 28) chips.setScreenReaderFocusable(true);
    bracelet.addView(chips, ui.matchWrap(4));
    batteryChip = chipView(chips);
    ui.chip(batteryChip, "Pil bilgisi bekleniyor", Ui.Tone.NEUTRAL);
    batteryChip.setVisibility(View.VISIBLE);
    modeChip = chipView(chips);
    gpsChip = chipView(chips);
    memoryChip = chipView(chips);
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

    // Text reading.
    LinearLayout read = ui.card(root);
    ui.cardTitle(
        read,
        R.drawable.ic_volume,
        "Yazıyı dinle",
        "Kamerayı kullan veya bir fotoğraf seç; bulunan metni sesli dinle.");
    ui.button(read, "Kamerayla yazı oku", R.drawable.ic_camera, Ui.Style.PRIMARY, this::capture);
    ui.button(
        read,
        "Fotoğraftan yazı oku",
        R.drawable.ic_image,
        Ui.Style.TONAL,
        () -> openDocument("image/*", IMAGE));
    ui.button(
        read,
        "Son söyleneni tekrar et",
        R.drawable.ic_replay,
        Ui.Style.TONAL,
        () -> speak(lastSpeech));
    TextView resultLabel = ui.label("OKUNAN METİN");
    read.addView(resultLabel, ui.matchWrap(18));
    ocrProgress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
    ocrProgress.setIndeterminate(true);
    ocrProgress.setIndeterminateTintList(ColorStateList.valueOf(ui.color(R.color.primary)));
    ocrProgress.setVisibility(View.GONE);
    ocrProgress.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    read.addView(ocrProgress, ui.matchWrap(10));
    readText = ui.text("Okunan metin burada görünecek.", 20, R.color.text);
    readText.setTextIsSelectable(true);
    readText.setBackground(
        ui.rounded(ui.color(R.color.surface_variant), ui.color(R.color.outline), 18));
    readText.setPadding(ui.dp(18), ui.dp(16), ui.dp(18), ui.dp(16));
    readText.setMinHeight(ui.dp(88));
    read.addView(readText, ui.matchWrap(8));

    // Standalone GPS on the camera bracelet.
    LinearLayout standalone = ui.card(root);
    ui.cardTitle(
        standalone,
        R.drawable.ic_gps,
        "Bilekliğin bağımsız GPS’i",
        "Kameralı bağımsız modelde rotayı USB veri bağlantısıyla kaydet. Kabloyu çıkardıktan"
            + " sonra READ düğmesini en az 3 saniye tutarak başlat; STOP durdurur."
            + " İki kısa sol titreşim başlatma isteğinin kabulüdür; yön göstermez."
            + " Konum ve hareket yönü hazır olmadan yön işareti verilmez."
            + " Bluetooth düğmeleri telefon destekli önceki modele aittir.");

    // Phone GPS route following.
    LinearLayout routeCard = ui.card(root);
    ui.cardTitle(
        routeCard,
        R.drawable.ic_navigation,
        "Telefon GPS’iyle rota takibi",
        "Kontrol ettiğin rotayı seç, bilekliğe kaydet veya telefonla takip et.");
    routeInfo =
        ui.note(
            routeCard,
            "Önceden yürünerek kontrol edilmiş bir rota dosyası yükle. GPS hassas yön veya güvenli"
                + " yol garantisi vermez.",
            R.drawable.ic_file,
            Ui.Tone.NEUTRAL);
    navChip = chipView(routeCard);
    ui.chip(navChip, "Rota takibi açık • ekran açık kalmalı", Ui.Tone.OK);
    ui.button(
        routeCard,
        "Rota dosyası seç",
        R.drawable.ic_folder,
        Ui.Style.OUTLINE,
        () -> openDocument("*/*", ROUTE));
    ui.button(
        routeCard, "Rotayı kabloyla kaydet", R.drawable.ic_usb, Ui.Style.TONAL, this::uploadUsbRoute);
    ui.button(
        routeCard,
        "USB aktarımını iptal et",
        R.drawable.ic_close,
        Ui.Style.OUTLINE,
        () -> {
          usbRoute.cancel();
          say("Aktarım iptal istendi. READ düğmesini bırak; kayıt sonucu doğrulanmadan kullanma.");
        });
    ui.button(
        routeCard,
        "Rota takibini başlat",
        R.drawable.ic_navigation,
        Ui.Style.PRIMARY,
        () -> withPermissions(this::startNavigation));

    // Vibration tests.
    LinearLayout cues = ui.card(root);
    ui.cardTitle(cues, R.drawable.ic_vibration, "Titreşimi dene", null);
    LinearLayout sides = new LinearLayout(this);
    Button left =
        ui.button(
            null,
            "Sol titreşimi dene",
            R.drawable.ic_left,
            Ui.Style.TONAL,
            () -> testCue(Protocol.LEFT));
    Button right =
        ui.button(
            null,
            "Sağ titreşimi dene",
            R.drawable.ic_right,
            Ui.Style.TONAL,
            () -> testCue(Protocol.RIGHT));
    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -1, 1);
    LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(0, -1, 1);
    rp.setMarginStart(ui.dp(10));
    sides.addView(left, lp);
    sides.addView(right, rp);
    cues.addView(sides, ui.matchWrap(10));
    ui.button(
        cues,
        "Bilekliğimi titreştir",
        R.drawable.ic_vibration,
        Ui.Style.OUTLINE,
        () -> testCue(Protocol.FIND));

    ui.note(
        root,
        "Telefon GPS’iyle takip, ekrandan ayrılınca veya kamera açılınca durur. Bileklikteki"
            + " GPS ile takip telefon kapalıyken de sürer. Fotoğraflar geçici olarak telefonda"
            + " işlenir.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);

    // STOP stays pinned under the scrolling content so it is reachable at any time.
    LinearLayout bar = ui.column();
    bar.setBackgroundColor(ui.color(R.color.surface));
    View divider = new View(this);
    divider.setBackgroundColor(ui.color(R.color.outline));
    bar.addView(divider, new LinearLayout.LayoutParams(-1, ui.dp(1)));
    LinearLayout barInner = ui.column();
    bar.addView(barInner);
    Button stop =
        ui.button(
            barInner,
            "DURDUR • Sesi ve rotayı durdur",
            R.drawable.ic_stop,
            Ui.Style.DANGER,
            () -> {
              stopNavigation("Durduruldu.", false);
              usbRoute.cancel();
              if (tts != null) tts.stop();
              ble.send(Protocol.STOP_ALL);
            });
    stop.setGravity(Gravity.CENTER);
    stop.setTypeface(ui.bold);
    ((LinearLayout.LayoutParams) stop.getLayoutParams()).topMargin = 0;
    screen.addView(bar, new LinearLayout.LayoutParams(-1, -2));

    screen.setOnApplyWindowInsetsListener(
        (v, in) -> {
          int l = in.getSystemWindowInsetLeft(), r = in.getSystemWindowInsetRight();
          root.setPadding(
              ui.dp(18) + l, ui.dp(12) + in.getSystemWindowInsetTop(), ui.dp(18) + r, ui.dp(24));
          barInner.setPadding(
              ui.dp(16) + l, ui.dp(12), ui.dp(16) + r, ui.dp(12) + in.getSystemWindowInsetBottom());
          return in;
        });
    setContentView(screen);
  }

  /** Connection badge in the bracelet card, derived from link state and the last status text. */
  private void refreshLink(String message) {
    if (link == null) return;
    if (ble != null && ble.isReady()) {
      if (armed && !usb && !low) ui.chip(link, "Hazır", Ui.Tone.OK);
      else ui.chip(link, "Bağlı", Ui.Tone.INFO);
    } else if (message != null && message.startsWith("Bileklik aranıyor")) {
      ui.chip(link, "Aranıyor…", Ui.Tone.WARN);
    } else if (message != null && message.startsWith("Bağlanıyor")) {
      ui.chip(link, "Bağlanıyor…", Ui.Tone.WARN);
    } else {
      ui.chip(link, "Bağlı değil", Ui.Tone.NEUTRAL);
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
    ui.chip(
        batteryChip,
        String.format(Locale.forLanguageTag("tr-TR"), "Pil %.2f V", mv / 1000.0),
        low ? Ui.Tone.BAD : usb ? Ui.Tone.INFO : Ui.Tone.OK);
    if (usb) ui.chip(modeChip, "USB bağlı; titreşim kapalı", Ui.Tone.WARN);
    else if (low) ui.chip(modeChip, "Pil düşük; titreşim kapalı", Ui.Tone.BAD);
    else if (standalone) ui.chip(modeChip, "Bağımsız mod açık", Ui.Tone.INFO);
    else if (armed) ui.chip(modeChip, "Titreşim hazır", Ui.Tone.OK);
    else ui.chip(modeChip, "Telefonlu mod için iki düğmeyi birlikte tut", Ui.Tone.WARN);
    if (!standalone) ui.chip(gpsChip, "Bileklik GPS’i kapalı", Ui.Tone.NEUTRAL);
    else if ((flags & 128) != 0)
      ui.chip(gpsChip, "Bağımsız GPS: konum / rota bekleniyor", Ui.Tone.WARN);
    else ui.chip(gpsChip, "Bağımsız GPS: rota takibi açık", Ui.Tone.OK);
    if ((flags & 64) != 0) ui.chip(memoryChip, "Hafızada rota var", Ui.Tone.OK);
    else ui.chip(memoryChip, "Hafızaya rota yükle", Ui.Tone.NEUTRAL);
    modeChip.setVisibility(View.VISIBLE);
    gpsChip.setVisibility(View.VISIBLE);
    memoryChip.setVisibility(View.VISIBLE);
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

  private void stopNavigation(String reason, boolean announce) {
    boolean was = navigating;
    navigating = false;
    showNavigating();
    hold = false;
    if (locations != null) locations.removeUpdates(this);
    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    // Not when only the screen goes dark: STOP would also end the wristband's own fall countdown.
    if (ble != null && (was || announce)) ble.send(Protocol.STOP);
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
    if (!r.hold) lastGps = fix;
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
    if (usbRoute != null) usbRoute.pause();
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
