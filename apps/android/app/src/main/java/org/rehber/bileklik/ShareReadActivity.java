package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Matrix;
import android.graphics.pdf.PdfRenderer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.view.View;
import android.view.accessibility.AccessibilityManager;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import androidx.exifinterface.media.ExifInterface;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.Text;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/**
 * "REHBER ile oku": text shared from any app (share sheet, {@code ACTION_SEND} text/plain) or
 * selected in any app ({@code ACTION_PROCESS_TEXT}) is read aloud at once with the Turkish
 * normaliser; a shared image or PDF ({@code PdfRenderer}, at most {@link SharedText#MAX_PDF_PAGES}
 * pages) is read with ML Kit ON THE PHONE first. Then: "Baştan", "Asistana sor" (only a short
 * excerpt of the TEXT goes to the user's own server with the question — never the image) and
 * "Kopyala".
 *
 * <p>The intent is untrusted: only {@code content://} addresses of other apps are opened (no {@code
 * file://}, not this app's own provider), sizes are capped, nothing is saved, and the selected text
 * is never changed (no result is returned to {@code PROCESS_TEXT}).
 */
@SuppressLint("SetTextI18n")
public final class ShareReadActivity extends Activity implements SelfVoice.Speaks {
  private static final float[] SPEECH_RATES = {0.85f, 1.0f, 1.35f, 1.75f};
  private static final int MAX_IMAGE_SIDE = 2048, MAX_PDF_SIDE = 2000;

  private Ui ui;
  private UserProfile profile = UserProfile.STANDARD;
  private boolean quietMode, smartMode;
  private TextToSpeech tts;
  private boolean ttsReady;
  /** Why nothing can be spoken (no engine, no Turkish voice); null while speech works or is starting. */
  private String ttsProblem;
  private final Handler main = new Handler(Looper.getMainLooper());
  private final ExecutorService io = Executors.newSingleThreadExecutor();
  /** Created on the main thread in onCreate, closed in onDestroy; the worker only uses it. */
  private volatile TextRecognizer recognizer;

  private TextView status, sourceLine, body;
  private ProgressBar progress;
  private LinearLayout actions;
  /** The text on screen; {@link #spoken} its spoken form. */
  private String text = "", spoken = "", sourceLabel = "Paylaşılan yazı";
  /** Said once TTS is ready: a status line (pendingStatus) and the text itself (pendingSpeech). */
  private String pendingSpeech, pendingStatus;
  /** The delayed start of a reading (after TalkBack named the screen); cancelled by "Durdur". */
  private Runnable pendingRead;
  private Ui.Tone statusTone = Ui.Tone.NEUTRAL;
  private volatile boolean destroyed;

  @Override
  protected void onCreate(Bundle state) {
    super.onCreate(state);
    setTitle("REHBER ile oku");
    if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(false);
    SharedPreferences prefs = getSharedPreferences("rehber_prefs", MODE_PRIVATE);
    profile = UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
    quietMode = prefs.getBoolean("quiet_mode", false);
    smartMode = prefs.getBoolean("smart_read_mode", true);
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);
    buildUi();
    final int rateIndex = prefs.getInt("speech_rate_idx", profile.speechRateIndex);
    tts =
        new TextToSpeech(
            this,
            s -> {
              if (s != TextToSpeech.SUCCESS) {
                // No speech engine (or it failed to start; without one Android calls this from inside
                // the constructor): never claim "Okunuyor" while nothing can be heard.
                ttsProblem =
                    "Telefonda metin okuma motoru açılamadı; metin ekranda. Telefonun metin okuma"
                        + " ayarlarından bir ses motoru seç.";
                if (status != null && !text.isEmpty()) showStatus(ttsProblem, Ui.Tone.WARN);
                return;
              }
              if (tts == null) return;
              int lang = tts.setLanguage(new Locale("tr", "TR"));
              ttsReady = lang != TextToSpeech.LANG_MISSING_DATA && lang != TextToSpeech.LANG_NOT_SUPPORTED;
              if (!ttsReady) {
                ttsProblem = "Türkçe ses paketi bulunamadı; metin ekranda. Telefonun metin okuma ayarlarından yükle.";
                showStatus(ttsProblem, Ui.Tone.WARN);
                return;
              }
              tts.setSpeechRate(SPEECH_RATES[Math.max(0, Math.min(3, rateIndex))]);
              tts.setOnUtteranceProgressListener(
                  new UtteranceProgressListener() {
                    @Override
                    public void onStart(String id) {}

                    @Override
                    public void onDone(String id) {
                      if (id != null && id.endsWith("-last"))
                        main.post(() -> {
                          if (!destroyed) showStatus("Okuma bitti. Tekrar okuyabilir, asistana sorabilir ya da kopyalayabilirsin.", Ui.Tone.OK);
                        });
                    }

                    @Override
                    public void onError(String id) {}
                  });
              if (pendingStatus != null) {
                String p = pendingStatus;
                pendingStatus = null;
                speak(p, false);
              }
              if (pendingSpeech != null) {
                String p = pendingSpeech;
                pendingSpeech = null;
                speakDelayed(p);
              }
            });
    if (state == null) handle(getIntent());
    else restore(state);
  }

  // ---- Layout ------------------------------------------------------------------------------

  private void buildUi() {
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    LinearLayout header = ui.screenHeader(screen, ui.backButton(this::finish), "Paylaşılan yazı");
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    LinearLayout page = ui.column();
    scroll.addView(page);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

    LinearLayout root = ui.column();
    page.addView(root, new LinearLayout.LayoutParams(-1, -2));

    sourceLine = ui.text("", 16, R.color.text_muted);
    root.addView(sourceLine, ui.matchWrap(10));
    status = ui.text("Hazırlanıyor…", 16, R.color.text);
    status.setPadding(ui.dp(16), ui.dp(12), ui.dp(16), ui.dp(12));
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    root.addView(status, ui.matchWrap(6));
    showStatus("Hazırlanıyor…", Ui.Tone.NEUTRAL);
    progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
    progress.setIndeterminate(true);
    progress.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO); // the status says it
    progress.setVisibility(View.GONE);
    root.addView(progress, ui.matchWrap(8));

    actions = ui.column();
    Ui.paneTitle(actions, "Metin işlemleri");
    root.addView(actions, ui.matchWrap(0));
    ui.button(actions, "Asistana sor", R.drawable.ic_mic, Ui.Style.OUTLINE, this::askAssistant)
        .setContentDescription(
            "Asistana sor. Yalnız yazının sorunla ilgili kısa bir bölümü kendi sunucuna gider; resim gitmez.");
    ui.button(actions, "Kopyala", R.drawable.ic_copy, Ui.Style.OUTLINE, this::copy)
        .setContentDescription("Kopyala. Metni panoya koyar.");
    actions.setVisibility(View.GONE);

    LinearLayout reader = ui.column();
    reader.setBackground(ui.readerBackground());
    reader.setPadding(ui.dp(24), ui.dp(16), ui.dp(18), ui.dp(18));
    TextView readerLabel = ui.label("OKUNAN METİN");
    Ui.markHeading(readerLabel);
    reader.addView(readerLabel);
    body = ui.text("", 21, R.color.text);
    body.setTextIsSelectable(true);
    body.setMinHeight(ui.dp(64));
    reader.addView(body, ui.matchWrap(10));
    root.addView(reader, ui.matchWrap(18));

    ui.note(
        root,
        "Resim ve PDF bu telefonda okunur; hiçbir yere gönderilmez ve kaydedilmez. “Asistana sor”"
            + " yalnız sen sorunca, yazının sorunla ilgili kısa bir bölümünü kendi REHBER sunucuna"
            + " gönderir.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);

    LinearLayout dock = ui.dock(screen);
    ui.dockButton(dock, "Baştan", "Baştan dinle", R.drawable.ic_replay, Ui.Style.PRIMARY, this::readAgain);
    ui.dockButton(dock, "Durdur", "Durdur", R.drawable.ic_stop, Ui.Style.DANGER, this::stopSpeech);

    ui.onEdges(
        screen,
        e -> {
          int l = e.left, r = e.right;
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
                ui.headerEdges(header, e);
          ui.dockEdges(dock, e);
          root.setPadding(ui.dp(16) + l, ui.dp(4), ui.dp(16) + r, ui.dp(16));
        });
    setContentView(screen);
  }

  // ---- Intake ------------------------------------------------------------------------------

  @Override
  protected void onNewIntent(Intent intent) {
    super.onNewIntent(intent);
    setIntent(intent);
    stopSpeech();
    handle(intent);
  }

  private void handle(Intent intent) {
    String action = intent == null ? null : intent.getAction();
    if (Intent.ACTION_PROCESS_TEXT.equals(action)) {
      // The selection is only read; returning no result leaves it unchanged in the other app.
      setResult(RESULT_CANCELED);
      showText(intent.getCharSequenceExtra(Intent.EXTRA_PROCESS_TEXT), "Seçilen yazı", false);
      return;
    }
    if (!Intent.ACTION_SEND.equals(action)) {
      fail("Paylaşılan bir şey bulunamadı.");
      return;
    }
    String kind = SharedText.kindOf(intent.getType());
    CharSequence extraText = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
    Uri stream = streamOf(intent);
    if ("text".equals(kind) || (kind == null && extraText != null)) {
      if (extraText != null && extraText.toString().trim().length() > 0) {
        showText(extraText, "Paylaşılan yazı", false);
      } else if (stream != null) {
        readTextFile(stream);
      } else {
        fail("Paylaşılan yazı boş.");
      }
      return;
    }
    if (stream == null) {
      fail("Paylaşılan dosyaya ulaşılamadı.");
      return;
    }
    if (!allowed(stream)) {
      fail("Bu dosya açılamaz. Paylaşırken bir uygulamanın paylaş düğmesini kullan.");
      return;
    }
    if ("image".equals(kind)) readImage(stream);
    else if ("pdf".equals(kind)) readPdf(stream);
    else fail("Bu dosya türü okunamıyor. Yazı, resim ya da PDF paylaş.");
  }

  /** Another app's content:// only (host compared, no user part); never this app's provider. */
  private boolean allowed(Uri uri) {
    return SharedText.allowedUri(uri.getScheme(), uri.getAuthority(), uri.getHost(), getPackageName() + ".files");
  }

  @SuppressWarnings("deprecation")
  private static Uri streamOf(Intent intent) {
    Uri u;
    if (Build.VERSION.SDK_INT >= 33) u = intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri.class);
    else u = intent.getParcelableExtra(Intent.EXTRA_STREAM);
    if (u == null && intent.getClipData() != null && intent.getClipData().getItemCount() > 0)
      u = intent.getClipData().getItemAt(0).getUri();
    return u;
  }

  private void readTextFile(Uri uri) {
    if (!allowed(uri)) {
      fail("Bu dosya açılamaz.");
      return;
    }
    working("Yazı dosyası okunuyor…");
    io.execute(
        () -> {
          String out = null;
          boolean cut = false;
          try (InputStream in = getContentResolver().openInputStream(uri)) {
            if (in == null) throw new IOException("open");
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) != -1) {
              int take = Math.min(n, SharedText.MAX_TEXT_FILE_BYTES - b.size());
              b.write(buf, 0, take);
              if (b.size() >= SharedText.MAX_TEXT_FILE_BYTES) {
                cut = true;
                break;
              }
            }
            out = new String(b.toByteArray(), StandardCharsets.UTF_8);
          } catch (IOException | RuntimeException e) {
            out = null;
          }
          final String t = out;
          final boolean truncated = cut;
          main.post(
              () -> {
                if (destroyed) return;
                if (t == null) fail("Yazı dosyası açılamadı.");
                else showText(t, "Paylaşılan yazı dosyası", truncated);
              });
        });
  }

  /** Worker thread: one bitmap through ML Kit (on the phone); null when it fails or is closed. */
  private String ocr(Bitmap bitmap, int rotation) {
    TextRecognizer r = recognizer;
    if (r == null || destroyed) return null;
    try {
      Text first = await(r, bitmap, rotation);
      String text = first.getText().trim();
      LocalDate today = LocalDate.now();
      if (!CriticalValueLock.needsSecondReading(text, today)) return text;
      // A date, dose or price read once is not enough to say it; see MainActivity.readPhoto.
      Bitmap other = MainActivity.rescaled(bitmap);
      String again = "";
      if (other != null)
        try {
          again = await(r, other, rotation).getText().trim();
        } finally {
          other.recycle();
        }
      return CriticalValueLock.ofTwoReadings(
              text, again, InstantReadActivity.unsureWords(first, bitmap, rotation), today)
          .text;
    } catch (Exception e) {
      return null;
    }
  }

  private static Text await(TextRecognizer r, Bitmap bitmap, int rotation) throws Exception {
    return Tasks.await(r.process(InputImage.fromBitmap(bitmap, rotation)), 30, TimeUnit.SECONDS);
  }

  private void readImage(Uri uri) {
    working("Resimdeki yazı telefonda okunuyor…");
    io.execute(
        () -> {
          String found = null;
          Bitmap image = null;
          try {
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inJustDecodeBounds = true;
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              BitmapFactory.decodeStream(in, null, o);
            }
            if (o.outWidth <= 0 || o.outHeight <= 0) throw new IOException("bounds");
            int sample = 1;
            while (Math.max(o.outWidth, o.outHeight) / sample > MAX_IMAGE_SIDE) sample *= 2;
            o.inSampleSize = sample;
            o.inJustDecodeBounds = false;
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              image = BitmapFactory.decodeStream(in, null, o);
            }
            if (image == null) throw new IOException("decode");
            int rotation = 0;
            try (InputStream in = getContentResolver().openInputStream(uri)) {
              if (in != null) {
                int v = new ExifInterface(in).getAttributeInt(ExifInterface.TAG_ORIENTATION, 1);
                rotation = v == 6 ? 90 : v == 3 ? 180 : v == 8 ? 270 : 0;
              }
            } catch (IOException | RuntimeException ignored) {
              // no EXIF: upright
            }
            found = ocr(image, rotation);
          } catch (IOException | RuntimeException | OutOfMemoryError e) {
            found = null;
          } finally {
            if (image != null) image.recycle();
          }
          final String t = found;
          main.post(
              () -> {
                if (destroyed) return;
                if (t == null) fail("Resim açılamadı ya da okunamadı.");
                else if (t.isEmpty()) fail("Resimde yazı bulunamadı.");
                else showText(t, "Paylaşılan resim, yazısı telefonda okundu", false);
              });
        });
  }

  private void readPdf(Uri uri) {
    working("PDF telefonda okunuyor…");
    io.execute(
        () -> {
          StringBuilder all = new StringBuilder();
          String problem = null;
          int total = 0;
          try (ParcelFileDescriptor fd = getContentResolver().openFileDescriptor(uri, "r")) {
            if (fd == null) throw new IOException("open");
            try (PdfRenderer pdf = new PdfRenderer(fd)) {
              total = pdf.getPageCount();
              int pages = Math.min(total, SharedText.MAX_PDF_PAGES);
              for (int i = 0; i < pages && !destroyed; i++) {
                final int n = i + 1, of = pages;
                main.post(() -> {
                  if (!destroyed) showStatus("PDF telefonda okunuyor: sayfa " + n + " / " + of + ".", Ui.Tone.INFO);
                });
                String pageText;
                try (PdfRenderer.Page page = pdf.openPage(i)) {
                  float scale =
                      Math.min(200f / 72f, MAX_PDF_SIDE / (float) Math.max(1, Math.max(page.getWidth(), page.getHeight())));
                  int w = Math.max(1, Math.round(page.getWidth() * scale));
                  int h = Math.max(1, Math.round(page.getHeight() * scale));
                  Bitmap bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                  try {
                    bmp.eraseColor(Color.WHITE); // pages are transparent; OCR wants paper
                    Matrix m = new Matrix();
                    m.setScale(scale, scale);
                    page.render(bmp, null, m, PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY);
                    pageText = ocr(bmp, 0);
                  } finally {
                    bmp.recycle();
                  }
                }
                if (pageText != null && !pageText.isEmpty()) {
                  if (all.length() > 0) all.append("\n\n");
                  all.append(SharedText.pageMarker(n, pages)).append('\n').append(pageText);
                }
              }
            }
          } catch (SecurityException e) {
            problem = "Bu PDF parolalı; telefonda açılamadı.";
          } catch (IOException | RuntimeException | OutOfMemoryError e) {
            problem = "PDF açılamadı ya da bozuk.";
          }
          final String t = all.toString(), why = problem;
          final int pageCount = total;
          main.post(
              () -> {
                if (destroyed) return;
                if (why != null) fail(why);
                else if (t.trim().isEmpty())
                  fail("PDF'te okunacak yazı bulunamadı" + (pageCount > 0 ? " (" + SharedText.pdfLabel(pageCount) + ")." : "."));
                else showText(t, SharedText.pdfLabel(pageCount) + ", yazısı telefonda okundu", false);
              });
        });
  }

  // ---- Result ------------------------------------------------------------------------------

  private void working(String message) {
    progress.setVisibility(View.VISIBLE);
    showStatus(message, Ui.Tone.INFO);
    if (!isTalkBackActive()) speak(message, false);
  }

  private void fail(String message) {
    progress.setVisibility(View.GONE);
    sourceLine.setText("");
    showStatus(message, Ui.Tone.BAD);
    if (!isTalkBackActive()) speak(message, false);
  }

  private void showText(CharSequence raw, String source, boolean alreadyCut) {
    progress.setVisibility(View.GONE);
    SharedText.Cleaned c = SharedText.clean(raw);
    if (c.text.isEmpty()) {
      fail("Okunacak yazı yok.");
      return;
    }
    text = c.text;
    sourceLabel = source;
    boolean cut = c.truncated || alreadyCut;
    boolean ocr = !source.startsWith("Paylaşılan yazı") && !source.equals("Seçilen yazı");
    String forSpeech = ocr ? SmartTextAnalyzer.formatForSpeech(text, smartMode) : text;
    spoken = SharedText.forSpeech(forSpeech.isEmpty() ? text : forSpeech);
    if (ocr && BanknoteRecognizer.looksLikeBanknote(text))
      spoken = "Bu bir banknota benziyor; değerini kameradaki para tanıma ile kontrol et. " + spoken;
    sourceLine.setText(source + (cut ? ". Metin uzun; ilk " + SharedText.MAX_CHARS / 1000 + " bin harfi gösteriliyor." : "."));
    body.setText(text);
    actions.setVisibility(View.VISIBLE);
    // The text itself is about to be read: TalkBack should not talk over it with the status line.
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
    if (ttsProblem != null) showStatus(ttsProblem, Ui.Tone.WARN);
    else showStatus("Okunuyor: " + source + ". Durdurmak için Durdur düğmesine bas.", Ui.Tone.INFO);
    status.post(() -> status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE));
    if (ttsReady) speakDelayed(spoken);
    else pendingSpeech = spoken;
  }

  /** With TalkBack on, after it has named the screen; otherwise at once. */
  private void speakDelayed(String s) {
    if (pendingRead != null) main.removeCallbacks(pendingRead);
    pendingRead = null;
    if (isTalkBackActive()) {
      pendingRead = () -> {
        pendingRead = null;
        speak(s, true);
      };
      main.postDelayed(pendingRead, 900);
    } else {
      speak(s, true);
    }
  }

  private void readAgain() {
    if (spoken.isEmpty()) {
      if (recreatedEmpty) {
        // After the system ended the process: read the shared item again only when asked.
        recreatedEmpty = false;
        handle(getIntent());
        return;
      }
      showStatus("Okunacak yazı yok.", Ui.Tone.WARN);
      return;
    }
    if (ttsProblem != null) {
      showStatus(ttsProblem, Ui.Tone.WARN);
      return;
    }
    showStatus("Yeniden okunuyor.", Ui.Tone.INFO);
    speak(spoken, true);
  }

  private void stopSpeech() {
    // Only the delayed reading is cancelled; results the worker posted still arrive.
    if (pendingRead != null) main.removeCallbacks(pendingRead);
    pendingRead = null;
    pendingSpeech = null;
    if (tts != null) tts.stop();
    if (status != null) showStatus("Durduruldu.", Ui.Tone.NEUTRAL);
  }

  private void askAssistant() {
    if (text.isEmpty()) return;
    stopSpeech();
    try {
      startActivity(
          new Intent(this, PhoneAssistantActivity.class)
              .putExtra(PhoneAssistantActivity.EXTRA_ENTRY, PhoneAssistantActivity.ENTRY_READ)
              .putExtra(PhoneAssistantActivity.EXTRA_CONTEXT_TEXT, text)
              .putExtra(PhoneAssistantActivity.EXTRA_CONTEXT_LABEL, sourceLabel));
    } catch (ActivityNotFoundException e) {
      showStatus("Asistan ekranı açılamadı.", Ui.Tone.BAD);
    }
  }

  private void copy() {
    ClipboardManager cm = getSystemService(ClipboardManager.class);
    if (cm == null || text.isEmpty()) return;
    cm.setPrimaryClip(ClipData.newPlainText("REHBER", text));
    String m = "Metin panoya kopyalandı.";
    showStatus(m, Ui.Tone.OK);
    if (!isTalkBackActive()) speak(m, false);
  }

  /** {@code reading}: the text itself (chunked); otherwise a short status line. */
  private void speak(String s, boolean reading) {
    if (s == null || s.trim().isEmpty()) return;
    if (quietMode && !reading) return;
    if (!ttsReady || tts == null) {
      // Early failures ("Bu dosya açılamaz") are said once the voice is ready, not dropped.
      if (reading) pendingSpeech = s;
      else pendingStatus = s;
      return;
    }
    Bundle params = new Bundle();
    params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, profile.ttsVolumeFraction());
    int max = Math.min(3000, TextToSpeech.getMaxSpeechInputLength());
    List<String> chunks = SpeechChunker.splitForLowLatency(TrSpeechNormalizer.forTts(s), max);
    for (int i = 0; i < chunks.size(); i++) {
      String id = (reading ? "read-" : "status-") + i + (i == chunks.size() - 1 && reading ? "-last" : "");
      tts.speak(chunks.get(i), i == 0 ? TextToSpeech.QUEUE_FLUSH : TextToSpeech.QUEUE_ADD, params, id);
    }
  }

  private boolean isTalkBackActive() {
    AccessibilityManager am = getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && am.isTouchExplorationEnabled();
  }

  private void showStatus(String message, Ui.Tone tone) {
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
    status.setText(message);
    statusTone = tone;
  }

  // ---- Lifecycle ---------------------------------------------------------------------------

  /** Kept in memory across a configuration change only if small; never the image. */
  @Override
  protected void onSaveInstanceState(Bundle out) {
    super.onSaveInstanceState(out);
    // The saved state can be written to disk by the system: only a marker, never the text.
    out.putBoolean("seen", true);
  }

  @Override
  public Object onRetainNonConfigurationInstance() {
    return new String[] {text, spoken, sourceLabel};
  }

  private void restore(Bundle state) {
    Object kept = getLastNonConfigurationInstance();
    if (kept instanceof String[] && !((String[]) kept)[0].isEmpty()) {
      String[] k = (String[]) kept;
      text = k[0];
      spoken = k[1];
      sourceLabel = k[2];
      sourceLine.setText(sourceLabel + ".");
      body.setText(text);
      actions.setVisibility(View.VISIBLE);
      showStatus("Metin hazır. Dinlemek için sol alttaki Baştan düğmesine bas.", Ui.Tone.NEUTRAL);
    } else {
      // The process was ended meanwhile: nothing is read (no OCR) until the user asks.
      recreatedEmpty = true;
      sourceLine.setText("");
      actions.setVisibility(View.VISIBLE);
      showStatus("Ekran yeniden açıldı. Paylaşılanı okumak için sol alttaki Baştan düğmesine bas.", Ui.Tone.NEUTRAL);
    }
  }

  /** Recreated without the text (process ended): "Baştan" reads the shared item again. */
  private boolean recreatedEmpty;

  /**
   * Font size, dark mode, locale …: kept alive by configChanges, so an OCR in progress is not
   * started again; only the views are rebuilt with the new sizes and colours.
   */
  @Override
  public void onConfigurationChanged(android.content.res.Configuration config) {
    super.onConfigurationChanged(config);
    CharSequence statusText = status.getText(), source = sourceLine.getText();
    Ui.Tone tone = statusTone;
    boolean working = progress.getVisibility() == View.VISIBLE;
    boolean hasActions = actions.getVisibility() == View.VISIBLE;
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    buildUi();
    sourceLine.setText(source);
    body.setText(text);
    progress.setVisibility(working ? View.VISIBLE : View.GONE);
    actions.setVisibility(hasActions ? View.VISIBLE : View.GONE);
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_NONE);
    showStatus(statusText.toString(), tone);
    status.post(() -> status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE));
  }

  /** The finger moved on (SelfVoice). */
  @Override
  public void quiet() {
    if (tts != null && tts.isSpeaking()) tts.stop();
  }

  @Override
  protected void onDestroy() {
    destroyed = true;
    main.removeCallbacksAndMessages(null);
    io.shutdownNow();
    TextRecognizer r = recognizer;
    recognizer = null;
    if (r != null) r.close();
    if (tts != null) {
      tts.stop();
      tts.shutdown();
      tts = null;
    }
    super.onDestroy();
  }
}
