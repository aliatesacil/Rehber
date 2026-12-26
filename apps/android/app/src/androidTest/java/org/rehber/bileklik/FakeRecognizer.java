package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.os.Bundle;
import android.os.RemoteException;
import android.speech.RecognitionService;
import android.speech.SpeechRecognizer;
import android.util.Log;
import java.util.ArrayList;
import java.util.Collections;

/**
 * Stands in for the phone's speech recogniser, in the process of the test APK. It hears nothing: every
 * callback is a broadcast from {@link SpeechTurnTest}, so a test decides what is recognised and when.
 */
public class FakeRecognizer extends RecognitionService {
  static final String SAY = "org.rehber.bileklik.test.SAY";
  private Callback app;

  private final BroadcastReceiver orders =
      new BroadcastReceiver() {
        @Override
        public void onReceive(Context c, Intent i) {
          String what = i.getStringExtra("what");
          Log.i("FAKESTT", what + " " + i.getStringExtra("text") + (app == null ? " (nobody listens)" : ""));
          if (app == null) return;
          Bundle words = new Bundle();
          words.putStringArrayList(
              SpeechRecognizer.RESULTS_RECOGNITION,
              new ArrayList<>(Collections.singletonList(String.valueOf(i.getStringExtra("text")))));
          try {
            switch (what) {
              case "ready": app.readyForSpeech(new Bundle()); break;
              case "begin": app.beginningOfSpeech(); break;
              case "partial": app.partialResults(words); break;
              case "end": app.endOfSpeech(); break;
              case "result": app.results(words); break;
              case "error": app.error(i.getIntExtra("code", 0)); break;
              default: throw new IllegalArgumentException(what);
            }
          } catch (RemoteException e) {
            Log.w("FAKESTT", "the app is gone", e);
          }
        }
      };

  /** Open to other apps on purpose: the orders come from the app under test, another uid. */
  @SuppressLint("UnspecifiedRegisterReceiverFlag") // the flag exists since Android 13
  @Override
  public void onCreate() {
    super.onCreate();
    IntentFilter f = new IntentFilter(SAY);
    if (Build.VERSION.SDK_INT >= 33) registerReceiver(orders, f, Context.RECEIVER_EXPORTED);
    else registerReceiver(orders, f);
  }

  @Override
  public void onDestroy() {
    unregisterReceiver(orders);
    super.onDestroy();
  }

  @Override
  protected void onStartListening(Intent intent, Callback callback) {
    Log.i("FAKESTT", "listens");
    app = callback;
  }

  @Override
  protected void onStopListening(Callback callback) {
    Log.i("FAKESTT", "asked to finish"); // the test says when it does
  }

  @Override
  protected void onCancel(Callback callback) {
    Log.i("FAKESTT", "cancelled");
    app = null;
  }
}
