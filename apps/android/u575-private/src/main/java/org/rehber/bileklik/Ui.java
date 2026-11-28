package org.rehber.bileklik;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Code-only design kit shared by the activities. Framework views keep the prototype lightweight;
 * dimensions use dp/sp and every colour comes from the light or night resource palette.
 */
final class Ui {
  enum Style { PRIMARY, TONAL, OUTLINE, DANGER, DANGER_OUTLINE }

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
    v.setLineSpacing(dp(1), 1.12f);
    return v;
  }

  TextView body(String value) {
    return text(value, 17, R.color.text_muted);
  }

  /** Section title announced by TalkBack as a heading. */
  TextView heading(String value, float sp) {
    TextView v = text(value, sp, R.color.text);
    v.setTypeface(bold);
    v.setIncludeFontPadding(false);
    markHeading(v);
    return v;
  }

  /** Quiet, uppercase supporting label used above grouped content. */
  TextView label(String value) {
    TextView v = text(value, 13, R.color.text_muted);
    v.setTypeface(medium);
    v.setLetterSpacing(0.10f);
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

  /** Softly outlined surface with enough padding for large text and touch targets. */
  LinearLayout card(ViewGroup parent) {
    LinearLayout c = column();
    c.setBackground(rounded(color(R.color.surface), color(R.color.outline), 24));
    c.setPadding(dp(20), dp(20), dp(20), dp(20));
    parent.addView(c, matchWrap(12));
    return c;
  }

  /** Card header with a decorative icon badge, an accessible title and optional description. */
  void cardTitle(LinearLayout card, int icon, String title, String subtitle) {
    LinearLayout row = new LinearLayout(a);
    row.setOrientation(LinearLayout.HORIZONTAL);
    row.setGravity(Gravity.CENTER_VERTICAL);

    ImageView badge = new ImageView(a);
    badge.setImageResource(icon);
    badge.setImageTintList(ColorStateList.valueOf(color(R.color.on_primary_container)));
    badge.setBackground(rounded(color(R.color.primary_container), 0, 15));
    badge.setPadding(dp(11), dp(11), dp(11), dp(11));
    badge.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    row.addView(badge, new LinearLayout.LayoutParams(dp(46), dp(46)));

    TextView t = heading(title, 21);
    LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(0, -2, 1);
    tp.setMarginStart(dp(14));
    row.addView(t, tp);
    card.addView(row);

    if (subtitle != null) {
      TextView s = body(subtitle);
      s.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
      card.addView(s, matchWrap(12));
    }
  }

  /** Large button with a leading icon; its visible text remains the accessible label. */
  Button button(ViewGroup parent, String title, int icon, Style style, Runnable action) {
    Button b = new Button(a);
    b.setText(title);
    b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
    b.setAllCaps(false);
    b.setTypeface(medium);
    b.setMinWidth(0);
    b.setMinimumWidth(0);
    b.setMinHeight(dp(60));
    b.setMinimumHeight(dp(60));
    b.setStateListAnimator(null);
    b.setGravity(Gravity.CENTER_VERTICAL | Gravity.START);
    b.setTextAlignment(View.TEXT_ALIGNMENT_VIEW_START);
    b.setPadding(dp(20), dp(13), dp(20), dp(13));
    b.setCompoundDrawablePadding(dp(14));
    if (icon != 0) b.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
    style(b, style);
    b.setOnClickListener(v -> action.run());
    if (parent != null) parent.addView(b, matchWrap(10));
    return b;
  }

  /** Icon-only actions always receive an explicit accessibility description. */
  ImageButton iconButton(String description, int icon, Runnable action) {
    ImageButton b = new ImageButton(a);
    b.setImageResource(icon);
    b.setImageTintList(ColorStateList.valueOf(color(R.color.text)));
    b.setContentDescription(description);
    b.setPadding(dp(14), dp(14), dp(14), dp(14));
    b.setBackground(pressable(rounded(color(R.color.surface_variant), 0, 16), 16));
    b.setStateListAnimator(null);
    b.setOnClickListener(v -> action.run());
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
        stroke = color(R.color.outline_strong);
        break;
      case DANGER_OUTLINE:
        fill = color(R.color.surface);
        fg = color(R.color.danger_text);
        stroke = color(R.color.danger_outline);
        break;
      default:
        fill = color(R.color.primary_container);
        fg = color(R.color.on_primary_container);
        break;
    }
    b.setBackground(pressable(rounded(fill, stroke, 18), 18));
    b.setTextColor(fg);
    tintDrawables(b, fg);
  }

  static void tintDrawables(TextView v, int color) {
    androidx.core.widget.TextViewCompat.setCompoundDrawableTintList(
        v, ColorStateList.valueOf(color));
  }

  /** Pill-shaped live status badge. Text wraps instead of hiding important state information. */
  TextView chip() {
    TextView c = text("", 14, R.color.text);
    c.setTypeface(medium);
    c.setPadding(dp(12), dp(8), dp(14), dp(8));
    c.setCompoundDrawablePadding(dp(9));
    c.setGravity(Gravity.CENTER_VERTICAL);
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

  /** Supporting note with tone-specific surface, icon and readable foreground colours. */
  TextView note(ViewGroup parent, String value, int icon, Tone tone) {
    TextView n = text(value, 16, R.color.text);
    int bg, fg;
    switch (tone) {
      case WARN:
        bg = color(R.color.warn_container);
        fg = color(R.color.on_warn_container);
        break;
      case BAD:
        bg = color(R.color.danger_container);
        fg = color(R.color.on_danger_container);
        break;
      case OK:
        bg = color(R.color.ok_container);
        fg = color(R.color.on_ok_container);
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
    n.setTextColor(fg);
    n.setBackground(rounded(bg, 0, 18));
    n.setPadding(dp(16), dp(14), dp(16), dp(14));
    n.setCompoundDrawablePadding(dp(12));
    n.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
    tintDrawables(n, fg);
    parent.addView(n, matchWrap(12));
    return n;
  }
}
