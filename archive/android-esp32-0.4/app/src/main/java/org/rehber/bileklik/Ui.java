package org.rehber.bileklik;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Small code-only design kit shared by the activities: cards, buttons, chips and headings built
 * from framework views, with colours taken from res/values(-night)/colors.xml so dark theme works
 * automatically. Sizes use sp/dp so the system font size setting is respected.
 */
final class Ui {
  enum Style { PRIMARY, TONAL, OUTLINE, DANGER }

  enum Tone { NEUTRAL, INFO, OK, WARN, BAD }

  private final Activity a;
  final Typeface medium = Typeface.create("sans-serif-medium", Typeface.NORMAL);
  final Typeface bold = Typeface.create("sans-serif", Typeface.BOLD);

  Ui(Activity activity) {
    a = activity;
  }

  int dp(float n) {
    return Math.round(n * a.getResources().getDisplayMetrics().density);
  }

  int color(int res) {
    return a.getColor(res);
  }

  GradientDrawable rounded(int fill, int stroke, float radiusDp) {
    GradientDrawable d = new GradientDrawable();
    d.setColor(fill);
    d.setCornerRadius(dp(radiusDp));
    if (stroke != 0) d.setStroke(dp(1), stroke);
    return d;
  }

  private Drawable pressable(Drawable content, float radiusDp) {
    GradientDrawable mask = rounded(0xFFFFFFFF, 0, radiusDp);
    return new RippleDrawable(ColorStateList.valueOf(color(R.color.ripple)), content, mask);
  }

  TextView text(String value, float sp, int colorRes) {
    TextView v = new TextView(a);
    v.setText(value);
    v.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
    v.setTextColor(color(colorRes));
    v.setLineSpacing(0, 1.15f);
    return v;
  }

  TextView body(String value) {
    return text(value, 17, R.color.text_muted);
  }

  /** Section title announced by TalkBack as a heading, so users can jump between sections. */
  TextView heading(String value, float sp) {
    TextView v = text(value, sp, R.color.text);
    v.setTypeface(bold);
    markHeading(v);
    return v;
  }

  static void markHeading(View v) {
    if (Build.VERSION.SDK_INT >= 28) v.setAccessibilityHeading(true);
  }

  LinearLayout.LayoutParams matchWrap(int topDp) {
    LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
    p.topMargin = dp(topDp);
    return p;
  }

  LinearLayout column() {
    LinearLayout l = new LinearLayout(a);
    l.setOrientation(LinearLayout.VERTICAL);
    return l;
  }

  /** Rounded surface card with a hairline outline. */
  LinearLayout card(ViewGroup parent) {
    LinearLayout c = column();
    c.setBackground(rounded(color(R.color.surface), color(R.color.outline), 24));
    c.setPadding(dp(18), dp(18), dp(18), dp(18));
    parent.addView(c, matchWrap(14));
    return c;
  }

  /** Card header: tinted icon badge + bold title, read as one heading. */
  void cardTitle(LinearLayout card, int icon, String title, String subtitle) {
    LinearLayout row = new LinearLayout(a);
    row.setOrientation(LinearLayout.HORIZONTAL);
    row.setGravity(Gravity.CENTER_VERTICAL);
    ImageView badge = new ImageView(a);
    badge.setImageResource(icon);
    badge.setImageTintList(ColorStateList.valueOf(color(R.color.on_primary_container)));
    badge.setBackground(rounded(color(R.color.primary_container), 0, 14));
    badge.setPadding(dp(9), dp(9), dp(9), dp(9));
    badge.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    row.addView(badge, new LinearLayout.LayoutParams(dp(42), dp(42)));
    TextView t = heading(title, 21);
    LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(0, -2, 1);
    tp.leftMargin = dp(14);
    row.addView(t, tp);
    card.addView(row);
    if (subtitle != null) {
      TextView s = body(subtitle);
      s.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
      card.addView(s, matchWrap(10));
    }
  }

  /** Large (min 64dp) button with a leading icon. Text stays the accessible label. */
  Button button(ViewGroup parent, String title, int icon, Style style, Runnable action) {
    Button b = new Button(a);
    b.setText(title);
    b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
    b.setAllCaps(false);
    b.setTypeface(medium);
    b.setMinHeight(dp(64));
    b.setMinimumHeight(dp(64));
    b.setStateListAnimator(null);
    b.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
    b.setTextAlignment(View.TEXT_ALIGNMENT_VIEW_START);
    b.setPadding(dp(20), dp(14), dp(20), dp(14));
    b.setCompoundDrawablePadding(dp(16));
    style(b, style);
    if (icon != 0) b.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
    b.setOnClickListener(v -> action.run());
    if (parent != null) parent.addView(b, matchWrap(10));
    return b;
  }

  void style(Button b, Style style) {
    int fill, fg, stroke = 0;
    switch (style) {
      case PRIMARY:
        fill = color(R.color.primary);
        fg = color(R.color.on_primary);
        break;
      case DANGER:
        fill = color(R.color.danger);
        fg = color(R.color.on_danger);
        break;
      case OUTLINE:
        fill = color(R.color.surface);
        fg = color(R.color.text);
        stroke = color(R.color.outline);
        break;
      default:
        fill = color(R.color.primary_container);
        fg = color(R.color.on_primary_container);
        break;
    }
    b.setBackground(pressable(rounded(fill, stroke, 20), 20));
    b.setTextColor(fg);
    tintDrawables(b, fg);
  }

  static void tintDrawables(TextView v, int color) {
    androidx.core.widget.TextViewCompat.setCompoundDrawableTintList(
        v, ColorStateList.valueOf(color));
  }

  /** Pill-shaped status chip; text is set through {@link #chip(TextView, String, Tone)}. */
  TextView chip() {
    TextView c = text("", 15, R.color.text);
    c.setTypeface(medium);
    c.setPadding(dp(12), dp(7), dp(14), dp(7));
    c.setCompoundDrawablePadding(dp(8));
    c.setGravity(Gravity.CENTER_VERTICAL);
    c.setMaxLines(3);
    c.setEllipsize(TextUtils.TruncateAt.END);
    return c;
  }

  void chip(TextView c, String value, Tone tone) {
    int bg, fg;
    switch (tone) {
      case OK:
        bg = color(R.color.ok_container);
        fg = color(R.color.on_ok_container);
        break;
      case WARN:
        bg = color(R.color.warn_container);
        fg = color(R.color.on_warn_container);
        break;
      case BAD:
        bg = color(R.color.danger_container);
        fg = color(R.color.on_danger_container);
        break;
      case INFO:
        bg = color(R.color.primary_container);
        fg = color(R.color.on_primary_container);
        break;
      default:
        bg = color(R.color.surface_variant);
        fg = color(R.color.text);
        break;
    }
    c.setText(value);
    c.setTextColor(fg);
    c.setBackground(rounded(bg, 0, 100));
    GradientDrawable dot = new GradientDrawable();
    dot.setShape(GradientDrawable.OVAL);
    dot.setColor(fg);
    dot.setSize(dp(8), dp(8));
    c.setCompoundDrawablesRelativeWithIntrinsicBounds(dot, null, null, null);
  }

  /** Muted note with an info/warning icon, used for safety and how-to text. */
  TextView note(ViewGroup parent, String value, int icon, Tone tone) {
    TextView n = text(value, 16, R.color.text);
    int bg = tone == Tone.WARN ? color(R.color.warn_container) : color(R.color.surface_variant);
    int fg = tone == Tone.WARN ? color(R.color.on_warn_container) : color(R.color.text);
    n.setTextColor(fg);
    n.setBackground(rounded(bg, 0, 16));
    n.setPadding(dp(14), dp(12), dp(14), dp(12));
    n.setCompoundDrawablePadding(dp(12));
    n.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
    tintDrawables(n, fg);
    parent.addView(n, matchWrap(12));
    return n;
  }

}
