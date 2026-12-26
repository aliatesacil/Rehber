package org.rehber.bileklik;

import android.text.InputType;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.EditText;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.List;

/**
 * What a screen reader stops at, in reading order, and how each stop is spoken. The app's own voice
 * (SelfVoice) walks this list when TalkBack is off, and the device test counts it: a control is one
 * stop together with the words inside it; loose words are stops of their own; decoration is none.
 */
final class ScreenStops {
  private ScreenStops() {}

  /** Every stop below {@code root}, scrolled out of view or not. */
  static List<View> of(View root) {
    List<View> out = new ArrayList<>();
    walk(root, out);
    return out;
  }

  private static void walk(View v, List<View> out) {
    if (v == null || v.getVisibility() != View.VISIBLE) return;
    int important = v.getImportantForAccessibility();
    if (important == View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS) return;
    boolean silent = important == View.IMPORTANT_FOR_ACCESSIBILITY_NO;
    // A list is no control of its own; its rows are.
    if (!silent && !(v instanceof android.widget.AdapterView) && acts(v) && !name(v).isEmpty()) {
      out.add(v);
      return;
    }
    if (!silent && !(v instanceof ViewGroup) && !ownName(v).isEmpty()) {
      out.add(v);
      return;
    }
    if (v instanceof ViewGroup) {
      ViewGroup g = (ViewGroup) v;
      for (int i = 0; i < g.getChildCount(); i++) walk(g.getChildAt(i), out);
    }
  }

  private static boolean acts(View v) {
    return v.isClickable()
        || v.isLongClickable()
        || (android.os.Build.VERSION.SDK_INT >= 28 && v.isScreenReaderFocusable());
  }

  /** The words of one view alone. */
  private static String ownName(View v) {
    CharSequence d = v.getContentDescription();
    if (d != null && d.toString().trim().length() > 0) return d.toString().trim();
    if (v instanceof EditText) {
      EditText e = (EditText) v;
      if (isPassword(e)) return hint(e) + (e.length() == 0 ? ", boş" : ", dolu");
      return e.length() > 0 ? hint(e) + ", " + e.getText() : hint(e);
    }
    if (v instanceof TextView) return ((TextView) v).getText().toString().trim();
    return "";
  }

  private static String hint(EditText e) {
    CharSequence h = e.getHint();
    String hint = h == null ? "" : h.toString().trim(), label = label(e.getRootView(), e.getId());
    return !label.isEmpty() ? label : hint.isEmpty() ? "Yazı alanı" : hint;
  }

  /** The words standing above a field (setLabelFor), which name it for TalkBack too. */
  private static String label(View v, int id) {
    if (id == View.NO_ID) return "";
    if (v.getLabelFor() == id && v instanceof TextView) return ((TextView) v).getText().toString().trim();
    if (v instanceof ViewGroup)
      for (int i = 0; i < ((ViewGroup) v).getChildCount(); i++) {
        String s = label(((ViewGroup) v).getChildAt(i), id);
        if (!s.isEmpty()) return s;
      }
    return "";
  }

  static boolean isPassword(EditText e) {
    int t = e.getInputType();
    int cls = t & InputType.TYPE_MASK_CLASS, var = t & InputType.TYPE_MASK_VARIATION;
    return e.getTransformationMethod() instanceof android.text.method.PasswordTransformationMethod
        || (cls == InputType.TYPE_CLASS_TEXT
            && (var == InputType.TYPE_TEXT_VARIATION_PASSWORD
                || var == InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD
                || var == InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD))
        || (cls == InputType.TYPE_CLASS_NUMBER && var == InputType.TYPE_NUMBER_VARIATION_PASSWORD);
  }

  /** The name of a stop: its own words, else the words inside it. */
  static String name(View v) {
    String own = ownName(v);
    if (!own.isEmpty() || !(v instanceof ViewGroup)) return own;
    StringBuilder b = new StringBuilder();
    collect((ViewGroup) v, b);
    return b.toString();
  }

  private static void collect(ViewGroup g, StringBuilder b) {
    for (int i = 0; i < g.getChildCount(); i++) {
      View c = g.getChildAt(i);
      if (c.getVisibility() != View.VISIBLE
          || c.getImportantForAccessibility() == View.IMPORTANT_FOR_ACCESSIBILITY_NO) continue;
      String own = ownName(c);
      if (!own.isEmpty()) {
        if (b.length() > 0) b.append(", ");
        b.append(own);
      } else if (c instanceof ViewGroup) collect((ViewGroup) c, b);
    }
  }

  static boolean isHeading(View v) {
    return android.os.Build.VERSION.SDK_INT >= 28 && v.isAccessibilityHeading();
  }

  /** Name, kind and state the way TalkBack orders them: "Sessiz mod, kapalı, anahtar". */
  static String speech(View v) {
    AccessibilityNodeInfo n = v.createAccessibilityNodeInfo();
    CharSequence cls = n == null ? null : n.getClassName();
    boolean checkable = n != null && n.isCheckable();
    boolean checked = n != null && n.isChecked();
    boolean selected = v.isSelected();
    return TouchReader.speech(
        name(v), cls == null ? "" : cls.toString(), isHeading(v), v.isClickable(), v.isEnabled(),
        checkable, checked, selected);
  }
}
