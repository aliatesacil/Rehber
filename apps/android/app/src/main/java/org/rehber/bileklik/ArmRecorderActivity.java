package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityManager;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import androidx.core.content.FileProvider;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Calendar;
import java.util.List;
import java.util.Locale;

/**
 * "Kol hareketi kaydı": the phone, strapped to the forearm where the watch will sit, records how the arm really moves
 * ({@link ArmRecording}). A voice leads through it, because the phone cannot be read or tapped there. Motion numbers
 * only; the files stay in the app until the user shares or deletes them. Leaving the screen ends and keeps a recording.
 */
@SuppressLint("SetTextI18n")
public final class ArmRecorderActivity extends Activity implements SensorEventListener, SelfVoice.Speaks {
  private static final int PERIOD_US = 10_000;   // 100 Hz asked for; the watch works at 50
  private static final int LEAD_IN_MS = 5000;
  private static final String TONE = "kol-adim";

  private final Handler main = new Handler(Looper.getMainLooper());
  private Ui ui;
  private UserProfile profile;
  private SensorManager sensors;
  private AudioCuePlayer cue;
  private TextToSpeech tts;
  private boolean ttsReady;
  private TextView status;
  private Button armButton, sideButton, stopButton;
  private LinearLayout choices, startCard, files;
  private Button back;
  private boolean leftArm = true, outerSide = true;

  // One recording. The sensor thread owns out, block and quality; the main thread posts to it.
  private HandlerThread thread;
  private Handler worker;
  private Writer out;
  private File file;
  private final StringBuilder block = new StringBuilder();
  private ArmRecording.Quality quality;
  private volatile long clockOffsetNs;
  private volatile boolean clockKnown;
  private boolean failed;
  private List<ArmRecording.Step> plan;
  private int step;
  private boolean running;

  @Override
  public void onCreate(Bundle state) {
    super.onCreate(state);
    setTitle("Kol hareketi kaydı");
    profile =
        UserProfile.fromName(
            getSharedPreferences("rehber_prefs", MODE_PRIVATE).getString("user_profile", UserProfile.STANDARD.name()));
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    sensors = getSystemService(SensorManager.class);
    cue = new AudioCuePlayer(this);
    buildUi();
    tts =
        new TextToSpeech(
            this,
            s -> {
              if (s != TextToSpeech.SUCCESS || tts == null) return;
              int lang = tts.setLanguage(new Locale("tr", "TR"));
              ttsReady = lang != TextToSpeech.LANG_MISSING_DATA && lang != TextToSpeech.LANG_NOT_SUPPORTED;
              tts.setOnUtteranceProgressListener(
                  new UtteranceProgressListener() {
                    @Override
                    public void onStart(String id) {}

                    @Override
                    public void onDone(String id) {
                      if (TONE.equals(id)) main.post(ArmRecorderActivity.this::toneSoon);
                    }

                    @Override
                    @SuppressWarnings("deprecation") // the abstract one; the overload with a code calls it
                    public void onError(String id) {
                      onDone(id);
                    }
                  });
            });
  }

  private void buildUi() {
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    back = ui.backButton(this::finish);
    LinearLayout header = ui.screenHeader(screen, back, "Kol hareketi kaydı");
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.setClipToPadding(false);
    LinearLayout page = ui.column();
    scroll.addView(page);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));


    LinearLayout root = ui.column();
    page.addView(root, new LinearLayout.LayoutParams(-1, -2));
    root.addView(ui.text("Saatin kol komutları gerçek hareketle ayarlansın diye telefon kolunun hareketini kaydeder.", 16, R.color.text_muted), ui.matchWrap(12));
    ui.onEdges(
        screen,
        e -> {
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
          ui.headerEdges(header, e);
          root.setPadding(ui.dp(16) + e.left, ui.dp(4), ui.dp(16) + e.right, ui.dp(28) + e.bottom);
        });

    status = ui.note(root, "Önce telefonu koluna bağla, sonra bir kayıt seç.", R.drawable.ic_info, Ui.Tone.NEUTRAL);
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    // Under a sleeve or a strap the screen is touched by accident: a tap ends only through an accessibility service.
    stopButton =
        ui.button(root, "Bitirmek için basılı tut", R.drawable.ic_stop, Ui.Style.DANGER,
            () -> { if (accessibilityOn(false)) stop("Kayıt bitti. "); });
    stopButton.setContentDescription("Bitirmek için basılı tut. Ekran okuyucuyla iki kez dokunman yeter.");
    stopButton.setOnLongClickListener(v -> { stop("Kayıt bitti. "); return true; });
    stopButton.setVisibility(View.GONE);

    choices = ui.card(root);
    ui.cardTitle(
        choices,
        R.drawable.ic_watch,
        "1. Telefonu bağla",
        "Telefonu bileğinin hemen gerisine, önkoluna esnek bir bantla bağla. Üst kenarı eline, ekranı dışarı baksın."
            + " Bileğini bükerken eline değmesin; kaymasın ama sıkmasın.");
    armButton = ui.button(choices, "", R.drawable.ic_watch, Ui.Style.OUTLINE, () -> { leftArm = !leftArm; showChoices(); });
    sideButton = ui.button(choices, "", R.drawable.ic_watch, Ui.Style.OUTLINE, () -> { outerSide = !outerSide; showChoices(); });
    showChoices();

    startCard = ui.card(root);
    ui.cardTitle(
        startCard,
        R.drawable.ic_replay,
        "2. Kaydet",
        "Dokunduktan 5 saniye sonra başlar. Telefon ne yapacağını söyler, sonra bip der. Hareketi bipten sonra yap."
            + " Önce telefonun sesini aç.");
    ui.button(startCard, "Dururken dene, 3 dakika", R.drawable.ic_replay, Ui.Style.PRIMARY,
        () -> start(ArmRecording.Kind.STANDING));
    ui.button(startCard, "Yürürken dene, 1 dakika", R.drawable.ic_navigation, Ui.Style.TONAL,
        () -> start(ArmRecording.Kind.WALKING));
    ui.button(startCard, "Günlük kayıt, en çok 30 dakika", R.drawable.ic_watch, Ui.Style.TONAL,
        () -> start(ArmRecording.Kind.DAILY));
    ui.note(startCard, "Yürürken yalnız bildiğin, boş bir yerde yürü ve bastonunu bırakma. Merdiven ve yol kenarı olmasın.",
        R.drawable.ic_warning, Ui.Tone.WARN);

    files = ui.column();
    root.addView(files, ui.matchWrap(0));
    ui.note(
        root,
        "Yalnız hareket sayıları kaydedilir: ses, görüntü, konum ve ad yok. Sen paylaşmadıkça bu telefonda kalır."
            + " Başka birinin kolunda kayıt yapacaksan önce izin al; 18 yaşından küçükse velisi izin vermeli.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);
    setContentView(screen);
    showFiles();
  }

  private void showChoices() {
    armButton.setText(leftArm ? "Kol: sol" : "Kol: sağ");
    armButton.setContentDescription(armButton.getText() + ". Değiştirmek için dokun.");
    sideButton.setText(outerSide ? "Yer: bileğin üstü" : "Yer: bileğin iç yüzü");
    sideButton.setContentDescription(sideButton.getText() + ". Değiştirmek için dokun.");
  }

  // ---- recording ----

  private void start(ArmRecording.Kind kind) {
    if (running) return;
    Sensor acc = sensors == null ? null : sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
    Sensor gyro = sensors == null ? null : sensors.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
    if (acc == null || gyro == null) {
      say("Bu telefonda dönme sensörü yok; kol hareketi kaydedilemez.", null);
      return;
    }
    Calendar c = Calendar.getInstance();
    file =
        new File(
            folder(),
            ArmRecording.fileName(kind, c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1, c.get(Calendar.DAY_OF_MONTH),
                c.get(Calendar.HOUR_OF_DAY), c.get(Calendar.MINUTE), c.get(Calendar.SECOND)));
    try {
      if (!folder().isDirectory() && !folder().mkdirs()) throw new IOException();
      out = new OutputStreamWriter(new FileOutputStream(file), StandardCharsets.UTF_8);
      out.write(ArmRecording.header(kind, leftArm, outerSide));
    } catch (IOException e) {
      closeQuietly();
      say("Kayıt dosyası açılamadı. Telefonda yer kalmamış olabilir.", null);
      return;
    }
    running = true;
    failed = clockKnown = false;
    clockOffsetNs = 0;
    block.setLength(0);
    quality = new ArmRecording.Quality();
    plan = ArmRecording.plan(kind);
    step = 0;
    thread = new HandlerThread("rehber-kol");
    thread.start();
    worker = new Handler(thread.getLooper());
    sensors.registerListener(this, acc, PERIOD_US, worker);
    sensors.registerListener(this, gyro, PERIOD_US, worker);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    showRunning(true);
    if (kind == ArmRecording.Kind.DAILY) {
      say("Günlük kayıt başlıyor. Her zamanki işini yap; bileğini bilerek iki kez çevirme.", null);
      main.postDelayed(() -> mark(ArmRecording.Motion.FREE, 1), LEAD_IN_MS);
      main.postDelayed(() -> stop("30 dakika doldu. "), LEAD_IN_MS + ArmRecording.DAILY_MAX_MS);
    } else {
      say("Kayıt birazdan başlıyor.", null);
      main.postDelayed(this::nextStep, LEAD_IN_MS);
    }
  }

  private void nextStep() {
    if (!running) return;
    if (step >= plan.size()) {
      stop("Deneme bitti. ");
      return;
    }
    say(plan.get(step).say, TONE);
  }

  /** The request has been spoken: a moment, the tone, then the time for the movement. */
  private void toneSoon() {
    if (!running || plan.isEmpty()) return;
    main.postDelayed(
        () -> {
          if (!running) return;
          ArmRecording.Step s = plan.get(step++);
          cue.playEarcon(AudioCuePlayer.Earcon.WARN, profile, false);
          mark(s.motion, step);
          main.postDelayed(this::nextStep, s.windowMs);
        },
        400);
  }

  private void mark(ArmRecording.Motion motion, int n) {
    if (!running) return;
    final long now = SystemClock.elapsedRealtimeNanos();
    worker.post(() -> { ArmRecording.mark(block, now - clockOffsetNs, motion, n); flush(); });
  }

  @Override
  public void onSensorChanged(SensorEvent e) {   // sensor thread
    if (!clockKnown) {
      clockOffsetNs = ArmRecording.clockOffsetNs(SystemClock.elapsedRealtimeNanos(), e.timestamp);
      clockKnown = true;
    }
    if (e.sensor.getType() == Sensor.TYPE_GYROSCOPE) {
      ArmRecording.rotation(block, e.timestamp, e.values[0], e.values[1], e.values[2]);
      quality.rotation(e.timestamp);
    } else {
      ArmRecording.acceleration(block, e.timestamp, e.values[0], e.values[1], e.values[2]);
      quality.acceleration(e.timestamp);
    }
    if (block.length() > 8192) flush();
  }

  @Override
  public void onAccuracyChanged(Sensor sensor, int accuracy) {}

  private void flush() {   // sensor thread
    if (failed) return;
    try {
      out.append(block);
      out.flush();   // a phone that dies keeps the recording so far
    } catch (IOException e) {
      failed = true;
    }
    block.setLength(0);
  }

  /** Ends and keeps the recording; the result is said when the last block is on disk. */
  private void stop(String why) {
    if (!running) return;
    running = false;
    main.removeCallbacksAndMessages(null);
    sensors.unregisterListener(this);
    getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    showRunning(false);
    final long now = SystemClock.elapsedRealtimeNanos();
    worker.post(
        () -> {
          ArmRecording.end(block, now - clockOffsetNs);
          flush();
          final ArmRecording.Quality q = quality;
          final boolean ok = closeQuietly() && !failed;
          main.post(
              () -> {
                if (isDestroyed()) return;
                showFiles();
                say(why + (ok ? q.sentence() : "Dosya tam yazılamadı; telefonda yer kalmamış olabilir."), null);
              });
        });
    thread.quitSafely();
    try {
      thread.join(2000);   // the next recording uses the same buffers
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
    }
  }

  private boolean closeQuietly() {
    try {
      if (out != null) out.close();
      return true;
    } catch (IOException e) {
      return false;
    }
  }

  private void showRunning(boolean on) {
    stopButton.setVisibility(on ? View.VISIBLE : View.GONE);
    back.setVisibility(on ? View.INVISIBLE : View.VISIBLE);   // nothing a sleeve can press by accident
    choices.setVisibility(on ? View.GONE : View.VISIBLE);
    startCard.setVisibility(on ? View.GONE : View.VISIBLE);
    files.setVisibility(on ? View.GONE : View.VISIBLE);
  }

  // ---- files ----

  private File folder() {
    return new File(getFilesDir(), "kol");
  }

  private void showFiles() {
    files.removeAllViews();
    ui.section(files, "KAYITLAR");
    String[] names = folder().list((d, n) -> ArmRecording.title(n) != null);
    if (names == null || names.length == 0) {
      files.addView(ui.body("Henüz kayıt yok."), ui.matchWrap(8));
      return;
    }
    Arrays.sort(names, (a, b) -> b.substring(b.length() - 19).compareTo(a.substring(a.length() - 19)));
    for (String n : names) {
      File f = new File(folder(), n);
      String title = ArmRecording.title(n);
      View row =
          ui.listAction(files, title, Math.max(1, f.length() / 1024) + " KB. Paylaş ya da sil", R.drawable.ic_file, () -> choose(f, title));
      Ui.rowActions(row, "Seç", () -> choose(f, title), new String[] {"Paylaş", "Sil"},
          new Runnable[] {() -> share(f), () -> askDelete(f, title)});
    }
  }

  private void choose(File f, String title) {
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle(title)
        .setItems(new String[] {"Paylaş", "Sil"}, (d, which) -> { if (which == 0) share(f); else askDelete(f, title); })
        .setNegativeButton("Vazgeç", null));
  }

  private void share(File f) {
    Uri uri = FileProvider.getUriForFile(this, getPackageName() + ".files", f);
    Intent send = new Intent(Intent.ACTION_SEND).setType("text/csv");
    send.putExtra(Intent.EXTRA_STREAM, uri);
    send.setClipData(ClipData.newRawUri(f.getName(), uri));
    send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
    try {
      startActivity(ShareChooser.create(this, send, "Hareket kaydını paylaş"));
    } catch (ActivityNotFoundException e) {
      say("Paylaşacak uygulama bulunamadı.", null);
    }
  }

  private void askDelete(File f, String title) {
    SelfVoice.show(new AlertDialog.Builder(this)
        .setTitle("Kayıt silinsin mi?")
        .setMessage(title + ". Geri alınamaz.")
        .setPositiveButton(
            "Sil",
            (d, w) -> {
              boolean gone = f.delete();
              showFiles();
              say(gone ? "Kayıt silindi." : "Kayıt silinemedi.", null);
            })
        .setNegativeButton("Vazgeç", null));
  }

  // ---- speech ----

  /**
   * Shows and speaks {@code text}. During a recording the phone's own voice speaks even with TalkBack, because the tone
   * must follow the last word; without a Turkish voice the step waits as long as the sentence would take.
   */
  private void say(String text, String id) {
    status.setAccessibilityLiveRegion(
        running ? View.ACCESSIBILITY_LIVE_REGION_NONE : View.ACCESSIBILITY_LIVE_REGION_POLITE);
    status.setText(text);
    boolean spoken =
        ttsReady && tts != null && (running || !accessibilityOn(true))
            && tts.speak(TrSpeechNormalizer.forTts(text), TextToSpeech.QUEUE_FLUSH, null, id == null ? "kol" : id)
                == TextToSpeech.SUCCESS;
    if (!spoken && id != null) main.postDelayed(this::toneSoon, 1200 + 60L * text.length());
  }

  private boolean accessibilityOn(boolean talkBack) {
    AccessibilityManager am = getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && (!talkBack || am.isTouchExplorationEnabled());
  }

  @Override
  protected void onPause() {
    stop("Ekrandan çıkıldı, kayıt orada bitti. ");
    if (tts != null) tts.stop();
    super.onPause();
  }

  /** The finger moved on (SelfVoice). */
  @Override
  public void quiet() {
    if (tts != null && tts.isSpeaking()) tts.stop();
  }

  @Override
  protected void onDestroy() {
    main.removeCallbacksAndMessages(null);
    cue.close();
    if (tts != null) {
      tts.stop();
      tts.shutdown();
      tts = null;
    }
    super.onDestroy();
  }
}
