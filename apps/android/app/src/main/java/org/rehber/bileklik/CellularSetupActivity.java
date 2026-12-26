package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.app.*;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.graphics.Color;
import android.hardware.usb.UsbDevice;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

/** Local USB commissioning; credentials are never saved by the Android app. */
@SuppressLint("SetTextI18n")
public final class CellularSetupActivity extends Activity {
  private static final int CERTIFICATE = 30;
  private UsbRouteLink link;
  private EditText apn,host,token;
  private TextView status,certStatus;
  private String pem;
  private final ExecutorService certificateReader=Executors.newSingleThreadExecutor();
  private CancellationSignal certificateSignal;
  private Future<?> certificateJob;
  private int certificateGeneration;
  private Ui ui;
  private TextView text(LinearLayout root, String value, int size) {
    TextView v = ui.text(value, size, R.color.text);
    root.addView(v, ui.matchWrap(10));
    return v;
  }

  private android.graphics.drawable.Drawable fieldBackground() {
    android.graphics.drawable.StateListDrawable s =
        new android.graphics.drawable.StateListDrawable();
    android.graphics.drawable.GradientDrawable focused =
        ui.rounded(ui.color(R.color.surface), 0, 16);
    focused.setStroke(ui.dp(2), ui.color(R.color.primary));
    s.addState(new int[] {android.R.attr.state_focused}, focused);
    s.addState(
        new int[] {},
        ui.rounded(ui.color(R.color.surface), ui.color(R.color.outline_strong), 16));
    return s;
  }

  private EditText field(LinearLayout root, String label, boolean secret) {
    TextView l = text(root, label, 16);
    l.setTypeface(ui.medium);
    l.setTextColor(ui.color(R.color.text_muted));
    EditText e = new EditText(this);
    e.setId(View.generateViewId());
    l.setLabelFor(e.getId());
    e.setSingleLine(true);
    e.setTextSize(20);
    e.setMinHeight(ui.dp(60));
    e.setSaveEnabled(false);
    e.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
    e.setInputType(
        InputType.TYPE_CLASS_TEXT
            | (secret
                ? InputType.TYPE_TEXT_VARIATION_PASSWORD
                : InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD));
    e.setImeOptions(
        e.getImeOptions()
            | android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
    e.setTextColor(ui.color(R.color.text));
    e.setHintTextColor(ui.color(R.color.text_muted));
    e.setBackground(fieldBackground());
    e.setPadding(ui.dp(16), ui.dp(12), ui.dp(16), ui.dp(12));
    root.addView(e, ui.matchWrap(6));
    return e;
  }

  private Button button(
      LinearLayout root, String title, int icon, Ui.Style style, Runnable action) {
    return ui.button(root, title, icon, style, action);
  }

  @Override
  public void onCreate(Bundle state) {
    super.onCreate(state);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
    // TalkBack names the screen by its window title; the profile's large UI and tremor guard apply.
    setTitle("Telefonsuz yazı okuma");
    UserProfile profile =
        UserProfile.fromName(
            getSharedPreferences("rehber_prefs", MODE_PRIVATE).getString("user_profile", UserProfile.STANDARD.name()));
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);

    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.hero_start));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));

    LinearLayout header = ui.screenHeader(screen, ui.backButton(this::finish), "Telefonsuz yazı okuma");
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.setClipToPadding(false);
    scroll.setVerticalScrollBarEnabled(false);
    LinearLayout page = ui.column();
    scroll.addView(page);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));


    LinearLayout root = ui.column();
    root.setClipChildren(false);
    root.setClipToPadding(false);
    page.addView(root, new LinearLayout.LayoutParams(-1, -2));
    root.addView(ui.text("Bilekliğin eSIM ile yazıyı kendisi okutabilsin diye hizmet bilgilerini USB ile"
                + " aktar.", 16, R.color.text_muted), ui.matchWrap(12));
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

    UserProfile activeProfile =
        UserProfile.fromName(
            getSharedPreferences("rehber_prefs", MODE_PRIVATE)
                .getString("user_profile", UserProfile.STANDARD.name()));
    ui.note(
        root,
        "Operatörden APN adını, okuma hizmetinin sağlayıcısından adres, erişim anahtarı ve CA"
            + " sertifikasını al. Bu işlem eSIM hattını etkinleştirmez. Hizmet uçları: "
            + OcrServiceContract.ENDPOINT_ASK_STREAM
            + " ve "
            + OcrServiceContract.ENDPOINT_PREFLIGHT
            + " (profil: "
            + activeProfile.apiCode
            + "). Kullanıcı adı/parola isteyen APN henüz desteklenmiyor.",
        R.drawable.ic_info,
        Ui.Tone.NEUTRAL);

    LinearLayout service = ui.card(root);
    ui.cardTitle(
        service,
        R.drawable.ic_cellular,
        "1. Hizmet bilgileri",
        "Operatör ve okuma hizmetine ait bağlantı bilgilerini gir.");
    apn = field(service, "Operatör APN adı", false);
    host = field(service, "Okuma hizmetinin alan adı", false);
    token = field(service, "Hizmet erişim anahtarı", true);
    certStatus = text(service, "CA sertifikası seçilmedi.", 16);
    certStatus.setTextColor(ui.color(R.color.text_muted));
    certStatus.setBackground(ui.rounded(ui.color(R.color.surface_variant), 0, 14));
    certStatus.setPadding(ui.dp(14), ui.dp(12), ui.dp(14), ui.dp(12));
    // The chosen certificate's result (or why it was refused) is read out when it changes.
    certStatus.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    button(
        service,
        "CA sertifikası dosyası seç",
        R.drawable.ic_file,
        Ui.Style.OUTLINE,
        () -> {
          Intent i =
              new Intent(Intent.ACTION_OPEN_DOCUMENT)
                  .setType("*/*")
                  .addCategory(Intent.CATEGORY_OPENABLE);
          try {
            startActivityForResult(i, CERTIFICATE);
          } catch (android.content.ActivityNotFoundException e) {
            certStatus.setText("Dosya seçici bulunamadı. Telefonda dosya yöneticisi olmalı.");
          }
        });

    LinearLayout transfer = ui.card(root);
    ui.cardTitle(
        transfer,
        R.drawable.ic_usb,
        "2. Bilekliğe aktar",
        "Bilgileri yalnızca USB ile bağladığın bilekliğe gönder.");
    ui.note(
        transfer,
        "Bilekliği USB veri bağlantısıyla bağla. Bileklikteki işlemleri STOP ile durdur, ardından"
            + " STOP'u bırakıp READ'i aktarım bitene kadar basılı tut. Başarı mesajından sonra"
            + " READ'i bırak.",
        R.drawable.ic_warning,
        Ui.Tone.WARN);
    status =
        ui.note(
            transfer,
            "Bilgiler bu telefonda kalıcı kaydedilmez.",
            R.drawable.ic_info,
            Ui.Tone.NEUTRAL);
    status.addTextChangedListener(
        new android.text.TextWatcher() {
          @Override public void beforeTextChanged(CharSequence t, int a, int b, int c) {}
          @Override public void onTextChanged(CharSequence t, int a, int b, int c) {}

          @Override
          public void afterTextChanged(android.text.Editable t) {
            SelfVoice.tell(CellularSetupActivity.this, t); // this screen has no voice of its own
          }
        });
    status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
    button(
        transfer,
        "Ayarları bilekliğe kaydet",
        R.drawable.ic_save,
        Ui.Style.PRIMARY,
        () -> send(false));
    button(
        transfer,
        "Aktarımı iptal et",
        R.drawable.ic_close,
        Ui.Style.OUTLINE,
        () -> {
          link.cancel();
          status.setText("İptal istendi. READ'i bırak; kayıt sonucu doğrulanmadı.");
        });
    button(
        transfer,
        "Bileklikteki hizmet ayarlarını sil",
        R.drawable.ic_delete,
        Ui.Style.DANGER_OUTLINE,
        () ->
            SelfVoice.show(new AlertDialog.Builder(this)
                .setTitle("Hizmet ayarları silinsin mi?")
                .setMessage(
                    "Telefonsuz yazı okuma yeniden kurulum gerektirir. Kaydedilmiş rota korunur."
                        + " READ basılı olmalı.")
                .setPositiveButton("Sil", (d, w) -> send(true))
                .setNegativeButton("Vazgeç", null)));

    setContentView(screen);
    link = new UsbRouteLink(this, status::setText);
  }
  private void send(boolean clear){
    List<UsbDevice> attached=link.devices();
    if(attached.isEmpty()){status.setText("Uyumlu USB bileklik bulunamadı. Veri kablosunu ve telefonun USB host desteğini kontrol et.");return;}
    // Select the device before constructing a credential-bearing byte buffer.
    if(attached.size()>1){String[] names=new String[attached.size()];for(int i=0;i<names.length;i++)names[i]="Bileklik USB "+(i+1)+" • "+attached.get(i).getDeviceName();
      SelfVoice.show(new AlertDialog.Builder(this).setTitle("Bilekliği seç").setItems(names,(d,n)->sendTo(attached.get(n),clear)).setNegativeButton("Vazgeç",null));
    }else sendTo(attached.get(0),clear);
  }
  private void sendTo(UsbDevice device,boolean clear){
    byte[] bytes=null;
    for(EditText e:new EditText[]{apn,host,token})e.setError(null);
    try{bytes=clear?CellularSettingsBinary.clear():CellularSettingsBinary.encode(apn.getText().toString(),host.getText().toString(),token.getText().toString(),pem);
      link.sendSettings(device,bytes);
    }catch(IllegalArgumentException e){refused(clear?null:wrongField(),e.getMessage());}
    finally{if(bytes!=null)Arrays.fill(bytes,(byte)0);}
  }
  /** The field the reason is about; null when it is the certificate or the packet itself. */
  private EditText wrongField(){
    if(!CellularSettingsBinary.apnOk(apn.getText().toString()))return apn;
    if(!CellularSettingsBinary.hostOk(host.getText().toString()))return host;
    return CellularSettingsBinary.tokenOk(token.getText().toString())?null:token;
  }
  private void refused(EditText field,String reason){
    if(field!=null){field.setError(reason);field.requestFocus();}
    status.setText(reason);
  }
  @Override protected void onActivityResult(int request,int result,Intent data){
    super.onActivityResult(request,result,data);if(request!=CERTIFICATE||result!=RESULT_OK||data==null||data.getData()==null)return;
    cancelCertificate();pem=null;certStatus.setText("CA sertifikası okunuyor…");
    final int generation=certificateGeneration;
    final android.net.Uri uri=data.getData();
    final CancellationSignal signal=new CancellationSignal();certificateSignal=signal;
    certificateJob=certificateReader.submit(()->{
      byte[] bytes=new byte[8193];int n=0;String selected=null,error=null;
      try(AssetFileDescriptor file=getContentResolver().openAssetFileDescriptor(uri,"r",signal)){
        if(file==null)throw new IOException();
        try(InputStream in=file.createInputStream()){
          int take;
          while(n<bytes.length&&(take=in.read(bytes,n,bytes.length-n))!=-1){signal.throwIfCanceled();if(take==0)throw new IOException();n+=take;}
          if(n==bytes.length)throw new IOException();
          selected=CellularSettingsBinary.certificate(Arrays.copyOf(bytes,n));
        }
      }catch(IOException|SecurityException|IllegalArgumentException e){error=e instanceof IllegalArgumentException?e.getMessage():"Dosya okunamadı veya 8 KB sınırını aşıyor.";}
      catch(android.os.OperationCanceledException e){return;}
      finally{Arrays.fill(bytes,(byte)0);}
      final String loaded=selected,failure=error;
      runOnUiThread(()->{
        if(isFinishing()||isDestroyed()||generation!=certificateGeneration)return;
        pem=loaded;certStatus.setText(loaded!=null?"CA sertifikası seçildi. Bilekliğe henüz kaydedilmedi.":"CA sertifikası seçilemedi.");
        if(failure!=null)status.setText(failure);
      });
    });
  }
  private void cancelCertificate(){++certificateGeneration;if(certificateSignal!=null)certificateSignal.cancel();if(certificateJob!=null)certificateJob.cancel(true);}
  @Override protected void onStop(){if(link!=null)link.cancel();super.onStop();}
  @Override protected void onDestroy(){cancelCertificate();certificateReader.shutdownNow();if(link!=null)link.close();if(token!=null)token.getText().clear();pem=null;super.onDestroy();}
}
