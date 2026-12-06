package org.rehber.bileklik;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.Button;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.function.IntConsumer;

/**
 * Code-only design kit shared by the activities. Framework views keep the prototype lightweight;
 * dimensions use dp/sp and every colour comes from the light or night resource palette.
 */
final class Ui {
  enum Style { PRIMARY, TONAL, OUTLINE, DANGER, DANGER_OUTLINE }

  enum Tone { NEUTRAL, INFO, OK, WARN, BAD }

  private final Activity a;
  private final boolean highContrastLarge;
  private long tremorGuardMs = 0L;
  final Typeface medium = Typeface.create("sans-serif-medium", Typeface.NORMAL);
  final Typeface bold = Typeface.create("sans-serif", Typeface.BOLD);
  final Typeface black = Typeface.create("sans-serif-black", Typeface.NORMAL);

  Ui(Activity activity) {
    this(activity, false);
  }

  Ui(Activity activity, boolean highContrastLarge) {
    this.a = activity;
    this.highContrastLarge = highContrastLarge;
  }

  void setTremorGuardMs(long ms) {
    this.tremorGuardMs = Math.max(0L, ms);
  }

  private float scaledSp(float sp) {
    return highContrastLarge ? sp + 3f : sp;
  }

  private float borderWidth() {
    return highContrastLarge ? 2.2f : OUTLINE;
  }

  private int borderColor(boolean strong) {
    if (highContrastLarge) return color(strong ? R.color.text : R.color.outline_strong);
    return color(strong ? R.color.stroke_strong : R.color.stroke);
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

  /** Shared corner radii: slightly squarer shapes read as buttons more clearly than pills. */
  static final float R_CARD = 24, R_BUTTON = 100, R_SMALL = 16;
  /** Hairline / outline widths for the flat style. */
  static final float HAIRLINE = 1, OUTLINE = 1;

  GradientDrawable outlined(int fill, int stroke, float widthDp, float radiusDp) {
    GradientDrawable d = rounded(fill, 0, radiusDp);
    d.setStroke(Math.max(1, Math.round(widthDp * a.getResources().getDisplayMetrics().density)), stroke);
    return d;
  }

  /** Vector icon at an explicit size, for compound drawables larger than their 24dp default. */
  Drawable icon(int res, int sizeDp, int tint) {
    Drawable d = androidx.core.content.ContextCompat.getDrawable(a, res).mutate();
    d.setBounds(0, 0, dp(sizeDp), dp(sizeDp));
    d.setTint(tint);
    return d;
  }

  /** Every action confirms the touch with a short vibration as well as the ripple. */
  static void onTap(View v, Runnable action) {
    v.setOnClickListener(
        x -> {
          x.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
          action.run();
        });
  }

  /** Tremor-guarded tap: suppresses accidental rapid double-taps within {@code guardMs}. */
  void onTapGuarded(View v, Runnable action) {
    final long[] lastTap = {0L};
    v.setOnClickListener(
        x -> {
          long now = android.os.SystemClock.elapsedRealtime();
          if (tremorGuardMs > 0 && now - lastTap[0] < tremorGuardMs) return;
          lastTap[0] = now;
          x.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
          action.run();
        });
  }

  GradientDrawable gradient(int start, int end, float radiusDp) {
    // Flat style: solid fill in the start colour; the end colour is kept for API compatibility.
    return rounded(start, 0, radiusDp);
  }

  GradientDrawable oval(int fill) {
    GradientDrawable d = new GradientDrawable();
    d.setShape(GradientDrawable.OVAL);
    d.setColor(fill);
    return d;
  }

  /** Header surface: one flat tone with rounded bottom corners. */
  Drawable heroBackground(float bottomRadiusDp) {
    float r = dp(bottomRadiusDp);
    GradientDrawable base = new GradientDrawable();
    base.setColor(color(R.color.hero_start));
    base.setCornerRadii(new float[] {0, 0, 0, 0, r, r, r, r});
    return base;
  }

  /** Reading panel: soft surface with a short accent bar on the leading edge. */
  Drawable readerBackground() {
    GradientDrawable base = rounded(color(R.color.surface_variant), 0, 20);
    GradientDrawable bar = rounded(color(R.color.accent), 0, 2);
    LayerDrawable layers = new LayerDrawable(new Drawable[] {base, bar});
    layers.setLayerGravity(1, Gravity.START | Gravity.FILL_VERTICAL);
    layers.setLayerWidth(1, dp(3));
    layers.setLayerInsetStart(1, dp(10));
    layers.setLayerInsetTop(1, dp(18));
    layers.setLayerInsetBottom(1, dp(18));
    return layers;
  }

  Drawable pressable(Drawable content, float radiusDp) {
    GradientDrawable mask = rounded(0xFFFFFFFF, 0, radiusDp);
    return new RippleDrawable(ColorStateList.valueOf(color(R.color.ripple)), content, mask);
  }

  Drawable pressableLight(Drawable content, float radiusDp) {
    GradientDrawable mask = rounded(0xFFFFFFFF, 0, radiusDp);
    return new RippleDrawable(ColorStateList.valueOf(0x33FFFFFF), content, mask);
  }

  TextView text(String value, float sp, int colorRes) {
    TextView v = new TextView(a);
    v.setText(value);
    v.setTextSize(TypedValue.COMPLEX_UNIT_SP, scaledSp(sp));
    v.setTextColor(color(colorRes));
    v.setLineSpacing(0, 1.2f);
    return v;
  }

  TextView body(String value) {
    return text(value, 16, R.color.text_muted);
  }

  /** Section title announced by TalkBack as a heading. */
  TextView heading(String value, float sp) {
    TextView v = text(value, sp, R.color.text);
    v.setTypeface(bold);
    v.setIncludeFontPadding(false);
    v.setLetterSpacing(0f);
    markHeading(v);
    return v;
  }

  /** Quiet, uppercase supporting label used above grouped content. */
  TextView label(String value) {
    TextView v = text(value, 12, R.color.text_muted);
    v.setTypeface(bold);
    v.setLetterSpacing(0.08f);
    return v;
  }

  /** Section label shown between cards on the main screen. */
  TextView section(ViewGroup parent, String value) {
    TextView v = label(value);
    v.setPadding(dp(6), 0, dp(6), 0);
    markHeading(v);
    parent.addView(v, matchWrap(26));
    return v;
  }

  static void markHeading(View v) {
    if (Build.VERSION.SDK_INT >= 28) v.setAccessibilityHeading(true);
  }

  /** Lets TalkBack announce custom clickable containers as buttons. */
  static void announceAsButton(View v) {
    v.setAccessibilityDelegate(
        new View.AccessibilityDelegate() {
          @Override
          public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
            super.onInitializeAccessibilityNodeInfo(host, info);
            info.setClassName(Button.class.getName());
          }
        });
  }

  LinearLayout.LayoutParams matchWrap(int topDp) {
    LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
    p.topMargin = dp(topDp);
    return p;
  }

  LinearLayout.LayoutParams wrap(int topDp) {
    LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2);
    p.topMargin = dp(topDp);
    return p;
  }

  LinearLayout column() {
    LinearLayout l = new LinearLayout(a);
    l.setOrientation(LinearLayout.VERTICAL);
    return l;
  }

  LinearLayout row() {
    LinearLayout l = new LinearLayout(a);
    l.setOrientation(LinearLayout.HORIZONTAL);
    l.setGravity(Gravity.CENTER_VERTICAL);
    return l;
  }

  /** Elevated surface with soft tinted shadow and generous padding for large text. */
  LinearLayout card(ViewGroup parent) {
    LinearLayout c = column();
    c.setBackground(rounded(color(R.color.surface), color(R.color.outline), R_CARD));
    c.setPadding(dp(18), dp(20), dp(18), dp(20));
    c.setElevation(0);
    if (Build.VERSION.SDK_INT >= 28) {
      c.setOutlineSpotShadowColor(color(R.color.shadow));
      c.setOutlineAmbientShadowColor(color(R.color.shadow));
    }
    parent.addView(c, matchWrap(12));
    return c;
  }

  /** Rounded icon badge used in card headers and list rows. */
  ImageView badge(int icon, int fill, int tint, int sizeDp, float radiusDp) {
    ImageView badge = new ImageView(a);
    badge.setImageResource(icon);
    badge.setImageTintList(ColorStateList.valueOf(tint));
    badge.setBackground(rounded(fill, 0, radiusDp));
    int pad = Math.round(sizeDp * 0.24f);
    badge.setPadding(dp(pad), dp(pad), dp(pad), dp(pad));
    badge.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    badge.setLayoutParams(new LinearLayout.LayoutParams(dp(sizeDp), dp(sizeDp)));
    return badge;
  }

  /** Card header with a decorative icon badge, an accessible title and optional description. */
  void cardTitle(LinearLayout card, int icon, String title, String subtitle) {
    LinearLayout row = row();
    // Top-aligned so the badge stays beside the title when the description wraps.
    row.setGravity(Gravity.TOP);
    row.addView(
        badge(
            icon,
            color(R.color.primary_container),
            color(R.color.on_primary_container),
            48,
            16));

    LinearLayout texts = column();
    TextView t = heading(title, 20);
    texts.addView(t);
    if (subtitle != null) {
      TextView s = body(subtitle);
      s.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
      texts.addView(s, matchWrap(4));
    }
    LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(0, -2, 1);
    tp.setMarginStart(dp(14));
    row.addView(texts, tp);
    card.addView(row);
  }

  /** Large button with a leading icon; its visible text remains the accessible label. */
  Button button(ViewGroup parent, String title, int icon, Style style, Runnable action) {
    Button b = new Button(a);
    b.setText(title);
    b.setTextSize(TypedValue.COMPLEX_UNIT_SP, scaledSp(18));
    b.setAllCaps(false);
    b.setTypeface(medium);
    b.setLetterSpacing(0.01f);
    b.setMinWidth(0);
    b.setMinimumWidth(0);
    int minH = dp(highContrastLarge ? 74 : 64);
    b.setMinHeight(minH);
    b.setMinimumHeight(minH);
    b.setStateListAnimator(null);
    b.setGravity(Gravity.CENTER);
    b.setPadding(dp(20), dp(14), dp(20), dp(14));
    b.setCompoundDrawablePadding(dp(12));
    if (icon != 0) b.setCompoundDrawablesRelative(icon(icon, highContrastLarge ? 30 : 26, 0xFF000000), null, null, null);
    style(b, style);
    if (style == Style.DANGER) onTap(b, action);
    else onTapGuarded(b, action);
    if (parent != null) parent.addView(b, matchWrap(12));
    return b;
  }

  /** Icon-only actions always receive an explicit accessibility description. */
  ImageButton iconButton(String description, int icon, Runnable action) {
    ImageButton b = new ImageButton(a);
    b.setImageResource(icon);
    b.setImageTintList(ColorStateList.valueOf(color(R.color.text)));
    b.setContentDescription(description);
    b.setPadding(dp(14), dp(14), dp(14), dp(14));
    b.setBackground(pressable(rounded(color(R.color.surface_variant), 0, 18), 18));
    b.setStateListAnimator(null);
    onTap(b, action);
    return b;
  }

  /** Icon button for dark hero headers. */
  ImageButton glassIconButton(String description, int icon, Runnable action) {
    ImageButton b = iconButton(description, icon, action);
    b.setImageTintList(ColorStateList.valueOf(color(R.color.on_hero)));
    b.setBackground(
        pressableLight(rounded(color(R.color.glass), color(R.color.glass_stroke), 18), 18));
    return b;
  }

  void style(Button b, Style style) {
    int fg;
    Drawable fill;
    switch (style) {
      case PRIMARY:
        // Same tone as the page (white / black); a slightly darker hairline and bold text mark
        // the main action without a heavy frame.
        fill = outlined(color(R.color.surface), borderColor(true), borderWidth(), R_BUTTON);
        fg = color(R.color.text);
        b.setTypeface(bold);
        break;
      case DANGER:
        // STOP follows the page tone with the same soft hairline as other buttons; its red text
        // and icon keep it recognisable.
        fill = outlined(color(R.color.surface), borderColor(highContrastLarge), borderWidth(), R_BUTTON);
        fg = color(R.color.stop_text);
        b.setTypeface(bold);
        break;
      case OUTLINE:
        fill = outlined(color(R.color.surface), borderColor(false), borderWidth(), R_BUTTON);
        fg = color(R.color.text);
        break;
      case DANGER_OUTLINE:
        fill = outlined(color(R.color.surface), borderColor(false), borderWidth(), R_BUTTON);
        fg = color(R.color.danger_text);
        break;
      default:
        fill = outlined(color(R.color.surface), borderColor(false), highContrastLarge ? borderWidth() : HAIRLINE, R_BUTTON);
        fg = color(R.color.text);
        break;
    }
    b.setBackground(pressable(fill, R_BUTTON));
    b.setTextColor(fg);
    tintDrawables(b, fg);
  }

  /**
   * List-style action: icon badge, title, optional supporting line and a trailing chevron. The
   * whole row is one touch target announced as a button.
   */
  LinearLayout listAction(
      ViewGroup parent, String title, String subtitle, int icon, Tone tone, Runnable action) {
    LinearLayout r = row();
    r.setMinimumHeight(dp(72));
    r.setPadding(dp(12), dp(12), dp(14), dp(12));
    int fill, fg;
    switch (tone) {
      case BAD:
        fill = color(R.color.danger_container);
        fg = color(R.color.on_danger_container);
        break;
      case WARN:
        fill = color(R.color.warn_container);
        fg = color(R.color.on_warn_container);
        break;
      default:
        fill = color(R.color.primary_container);
        fg = color(R.color.on_primary_container);
        break;
    }
    r.setBackground(
        pressable(rounded(color(R.color.surface), color(R.color.stroke), R_CARD), R_CARD));
    r.addView(badge(icon, color(R.color.surface_variant), color(R.color.text), 44, 22));

    LinearLayout texts = column();
    TextView t = text(title, 18, R.color.text);
    t.setTypeface(bold);
    texts.addView(t);
    if (subtitle != null) {
      TextView s = text(subtitle, 15, R.color.text_muted);
      texts.addView(s, matchWrap(2));
    }
    LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(0, -2, 1);
    tp.setMarginStart(dp(14));
    tp.setMarginEnd(dp(8));
    r.addView(texts, tp);

    ImageView chevron = new ImageView(a);
    chevron.setImageResource(R.drawable.ic_chevron);
    chevron.setImageTintList(ColorStateList.valueOf(color(R.color.text_muted)));
    chevron.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    r.addView(chevron, new LinearLayout.LayoutParams(dp(22), dp(22)));

    r.setClickable(true);
    r.setFocusable(true);
    announceAsButton(r);
    onTapGuarded(r, action);
    if (parent != null) parent.addView(r, matchWrap(10));
    return r;
  }

  /** Large square-ish tile used for the most important actions. */
  LinearLayout tile(String title, String subtitle, int icon, Style style, Runnable action) {
    LinearLayout t = column();
    t.setPadding(dp(16), dp(16), dp(16), dp(18));
    t.setMinimumHeight(dp(144));
    int fg, badgeFill, sub;
    Drawable bg;
    if (style == Style.PRIMARY) {
      bg = pressableLight(gradient(color(R.color.primary), color(R.color.primary_dark), 24), 24);
      fg = color(R.color.on_primary);
      sub = fg;
      badgeFill = 0x29FFFFFF;
      t.setElevation(dp(4));
      if (Build.VERSION.SDK_INT >= 28) {
        t.setOutlineSpotShadowColor(color(R.color.shadow));
        t.setOutlineAmbientShadowColor(color(R.color.shadow));
      }
    } else {
      bg = pressable(rounded(color(R.color.primary_container), 0, 24), 24);
      fg = color(R.color.on_primary_container);
      sub = fg;
      badgeFill = color(R.color.surface);
    }
    t.setBackground(bg);
    ImageView b = badge(icon, badgeFill, style == Style.PRIMARY ? fg : color(R.color.primary), 46, 23);
    t.addView(b);

    View spacer = new View(a);
    t.addView(spacer, new LinearLayout.LayoutParams(0, 0, 1));

    TextView title1 = text(title, 17, R.color.text);
    title1.setTextColor(fg);
    title1.setTypeface(bold);
    t.addView(title1, matchWrap(16));
    if (subtitle != null) {
      TextView s = text(subtitle, 13, R.color.text);
      s.setTextColor(sub);
      s.setAlpha(0.82f);
      t.addView(s, matchWrap(3));
    }
    t.setClickable(true);
    t.setFocusable(true);
    announceAsButton(t);
    onTap(t, action);
    return t;
  }

  /** Two equal-width tiles side by side. */
  LinearLayout tileRow(ViewGroup parent, View first, View second) {
    LinearLayout r = new LinearLayout(a);
    r.setOrientation(LinearLayout.HORIZONTAL);
    r.setClipChildren(false);
    r.setClipToPadding(false);
    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -1, 1);
    LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(0, -1, 1);
    rp.setMarginStart(dp(12));
    r.addView(first, lp);
    r.addView(second, rp);
    parent.addView(r, matchWrap(16));
    return r;
  }

  static void tintDrawables(TextView v, int color) {
    androidx.core.widget.TextViewCompat.setCompoundDrawableTintList(
        v, ColorStateList.valueOf(color));
  }

  /** Pill-shaped live status badge. Text wraps instead of hiding important state information. */
  TextView chip() {
    TextView c = text("", 14, R.color.text);
    c.setTypeface(medium);
    c.setPadding(dp(12), dp(7), dp(14), dp(7));
    c.setCompoundDrawablePadding(dp(8));
    c.setGravity(Gravity.CENTER_VERTICAL);
    return c;
  }

  void chip(TextView c, String value, Tone tone) {
    int bg, fg, dotColor;
    switch (tone) {
      case OK:
        bg = color(R.color.ok_container);
        fg = color(R.color.on_ok_container);
        dotColor = color(R.color.dot_ok);
        break;
      case WARN:
        bg = color(R.color.warn_container);
        fg = color(R.color.on_warn_container);
        dotColor = color(R.color.dot_warn);
        break;
      case BAD:
        bg = color(R.color.danger_container);
        fg = color(R.color.on_danger_container);
        dotColor = color(R.color.dot_bad);
        break;
      case INFO:
        bg = color(R.color.primary_container);
        fg = color(R.color.on_primary_container);
        dotColor = color(R.color.accent);
        break;
      default:
        bg = color(R.color.surface_variant);
        fg = color(R.color.text);
        dotColor = color(R.color.outline_strong);
        break;
    }
    c.setText(value);
    c.setTextColor(fg);
    c.setBackground(rounded(bg, 0, 100));
    GradientDrawable dot = oval(dotColor);
    dot.setSize(dp(9), dp(9));
    c.setCompoundDrawablesRelativeWithIntrinsicBounds(dot, null, null, null);
  }

  /**
   * The main call to action of a page: a tall row with a large round icon, a bold title and a short
   * explanation. PRIMARY is filled, everything else is a surface with a 2dp primary outline.
   */
  LinearLayout bigAction(
      ViewGroup parent, String title, String subtitle, int icon, Style style, Runnable action) {
    LinearLayout r = row();
    boolean filled = style == Style.PRIMARY;
    r.setMinimumHeight(dp(filled ? 112 : 92));
    r.setPadding(dp(18), dp(16), dp(18), dp(16));
    int fg = color(R.color.text);
    Drawable bg =
        pressable(
            outlined(
                color(R.color.surface),
                color(filled ? R.color.stroke_strong : R.color.stroke),
                OUTLINE,
                R_CARD),
            R_CARD);
    r.setBackground(bg);
    ImageView badge = new ImageView(a);
    badge.setImageResource(icon);
    badge.setImageTintList(ColorStateList.valueOf(fg));
    GradientDrawable ring = oval(color(R.color.surface_variant));
    badge.setBackground(ring);
    int size = filled ? 60 : 52;
    int pad = Math.round(size * 0.25f);
    badge.setPadding(dp(pad), dp(pad), dp(pad), dp(pad));
    badge.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    r.addView(badge, new LinearLayout.LayoutParams(dp(size), dp(size)));

    LinearLayout texts = column();
    TextView t = text(title, filled ? 23 : 20, R.color.text);
    t.setTextColor(fg);
    t.setTypeface(filled ? bold : medium);
    t.setLetterSpacing(0f);
    texts.addView(t);
    if (subtitle != null) {
      TextView s = text(subtitle, 15, R.color.text_muted);
      texts.addView(s, matchWrap(3));
    }
    LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(0, -2, 1);
    tp.setMarginStart(dp(16));
    r.addView(texts, tp);
    r.setClickable(true);
    r.setFocusable(true);
    announceAsButton(r);
    onTap(r, action);
    if (parent != null) parent.addView(r, matchWrap(12));
    return r;
  }

  /**
   * Camera-first hero action (as in Seeing AI, Be My Eyes and Lookout): one very large target
   * with a centred icon, so the page's main task is found without aiming.
   */
  LinearLayout heroAction(
      ViewGroup parent, String title, String subtitle, int icon, Runnable action) {
    LinearLayout b = column();
    b.setGravity(Gravity.CENTER);
    b.setMinimumHeight(dp(224));
    b.setPadding(dp(20), dp(24), dp(20), dp(24));
    b.setBackground(
        pressable(
            outlined(color(R.color.surface), color(R.color.stroke_strong), OUTLINE, R_CARD),
            R_CARD));
    ImageView i = new ImageView(a);
    i.setImageResource(icon);
    i.setImageTintList(ColorStateList.valueOf(color(R.color.text)));
    i.setBackground(oval(color(R.color.surface_variant)));
    i.setPadding(dp(24), dp(24), dp(24), dp(24));
    i.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    b.addView(i, new LinearLayout.LayoutParams(dp(96), dp(96)));
    TextView t = text(title, 26, R.color.text);
    t.setTypeface(bold);
    t.setGravity(Gravity.CENTER);
    b.addView(t, wrap(16));
    if (subtitle != null) {
      TextView s = text(subtitle, 16, R.color.text_muted);
      s.setGravity(Gravity.CENTER);
      b.addView(s, wrap(4));
    }
    b.setClickable(true);
    b.setFocusable(true);
    announceAsButton(b);
    onTapGuarded(b, action);
    if (parent != null) parent.addView(b, matchWrap(4));
    return b;
  }

  /** Square outlined button with a large centred icon, used in pairs (left / right). */
  LinearLayout squareButton(String title, int icon, Runnable action) {
    return squareButton(title, icon, 128, 48, action);
  }

  /** Compact variant for quick actions in a row (Soundscape-style "tap to hear"). */
  LinearLayout squareButton(String title, int icon, int heightDp, int iconDp, Runnable action) {
    LinearLayout b = column();
    b.setGravity(Gravity.CENTER);
    b.setMinimumHeight(dp(highContrastLarge ? heightDp + 16 : heightDp));
    b.setPadding(dp(12), dp(16), dp(12), dp(16));
    b.setBackground(
        pressable(
            outlined(color(R.color.surface), borderColor(false), borderWidth(), R_CARD),
            R_CARD));
    ImageView i = new ImageView(a);
    i.setImageResource(icon);
    i.setImageTintList(ColorStateList.valueOf(color(R.color.on_primary_container)));
    i.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
    b.addView(i, new LinearLayout.LayoutParams(dp(iconDp), dp(iconDp)));
    TextView t = text(title, iconDp >= 48 ? 21 : 18, R.color.on_primary_container);
    t.setTypeface(bold);
    t.setGravity(Gravity.CENTER);
    b.addView(t, wrap(8));
    b.setClickable(true);
    b.setFocusable(true);
    announceAsButton(b);
    onTapGuarded(b, action);
    return b;
  }

  /**
   * Bottom navigation with large icon + label tabs. TalkBack announces each as a tab and reads the
   * selected state; selection styling is applied with {@link #selectTab}.
   */
  LinearLayout tabBar(String[] titles, int[] icons, IntConsumer onSelect) {
    LinearLayout bar = new LinearLayout(a);
    bar.setOrientation(LinearLayout.HORIZONTAL);
    final int count = titles.length;
    bar.setAccessibilityDelegate(
        new View.AccessibilityDelegate() {
          @Override
          public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
            super.onInitializeAccessibilityNodeInfo(host, info);
            info.setCollectionInfo(AccessibilityNodeInfo.CollectionInfo.obtain(1, count, false));
          }
        });
    for (int i = 0; i < titles.length; i++) {
      final int index = i;
      LinearLayout tab = column();
      tab.setGravity(Gravity.CENTER);
      tab.setMinimumHeight(dp(72));
      tab.setPadding(dp(4), dp(8), dp(4), dp(8));
      tab.setBackground(pressable(new GradientDrawable(), R_BUTTON));
      ImageView pillIcon = new ImageView(a);
      pillIcon.setImageResource(icons[i]);
      pillIcon.setPadding(dp(20), dp(5), dp(20), dp(5));
      pillIcon.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
      tab.addView(pillIcon, new LinearLayout.LayoutParams(dp(68), dp(36)));
      TextView label = text(titles[i], 15, R.color.text_muted);
      label.setGravity(Gravity.CENTER);
      tab.addView(label, wrap(4));
      tab.setClickable(true);
      tab.setFocusable(true);
      tab.setContentDescription(titles[i]);
      tab.setAccessibilityDelegate(
          new View.AccessibilityDelegate() {
            @Override
            public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
              super.onInitializeAccessibilityNodeInfo(host, info);
              info.setClassName("android.app.ActionBar$Tab");
              info.setCollectionItemInfo(
                  AccessibilityNodeInfo.CollectionItemInfo.obtain(0, 1, index, 1, false,
                      host.isSelected()));
            }
          });
      onTap(tab, () -> onSelect.accept(index));
      bar.addView(tab, new LinearLayout.LayoutParams(0, -2, 1));
    }
    return bar;
  }

  void selectTab(LinearLayout bar, int selected) {
    for (int i = 0; i < bar.getChildCount(); i++) {
      LinearLayout tab = (LinearLayout) bar.getChildAt(i);
      boolean on = i == selected;
      tab.setSelected(on);
      ImageView pillIcon = (ImageView) tab.getChildAt(0);
      TextView label = (TextView) tab.getChildAt(1);
      pillIcon.setBackground(
          on ? rounded(color(R.color.surface_variant), 0, 100) : null);
      pillIcon.setImageTintList(
          ColorStateList.valueOf(color(on ? R.color.text : R.color.text_muted)));
      label.setTextColor(color(on ? R.color.text : R.color.text_muted));
      label.setTypeface(on ? bold : medium);
    }
  }

  /**
   * Grid of status tiles, two per row. Each tile shows a quiet label above its value and is read by
   * TalkBack as one item ("Pil, 3,92 V"). Returns the value views in label order.
   */
  TextView[] statGrid(ViewGroup parent, String... labels) {
    TextView[] values = new TextView[labels.length];
    LinearLayout grid = column();
    for (int i = 0; i < labels.length; i += 2) {
      LinearLayout r = new LinearLayout(a);
      r.setOrientation(LinearLayout.HORIZONTAL);
      for (int j = i; j < Math.min(i + 2, labels.length); j++) {
        LinearLayout tile = column();
        tile.setPadding(dp(14), dp(12), dp(14), dp(14));
        tile.setFocusable(true);
        if (Build.VERSION.SDK_INT >= 28) tile.setScreenReaderFocusable(true);
        TextView l = label(labels[j]);
        l.setLetterSpacing(0.06f);
        tile.addView(l);
        TextView v = text("—", 16, R.color.text);
        v.setTypeface(medium);
        v.setCompoundDrawablePadding(dp(8));
        tile.addView(v, matchWrap(6));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -1, 1);
        if (j > i) p.setMarginStart(dp(10));
        r.addView(tile, p);
        values[j] = v;
        stat(v, "Bekleniyor", Tone.NEUTRAL);
      }
      if (labels.length - i == 1) r.addView(new View(a), new LinearLayout.LayoutParams(0, 0, 1));
      grid.addView(r, matchWrap(i == 0 ? 0 : 10));
    }
    parent.addView(grid, matchWrap(16));
    return values;
  }

  /** Updates a status tile's value; the tile surface follows the tone. */
  void stat(TextView value, String text, Tone tone) {
    int bg, fg, dotColor;
    switch (tone) {
      case OK:
        bg = color(R.color.ok_container);
        fg = color(R.color.on_ok_container);
        dotColor = color(R.color.dot_ok);
        break;
      case WARN:
        bg = color(R.color.warn_container);
        fg = color(R.color.on_warn_container);
        dotColor = color(R.color.dot_warn);
        break;
      case BAD:
        bg = color(R.color.danger_container);
        fg = color(R.color.on_danger_container);
        dotColor = color(R.color.dot_bad);
        break;
      case INFO:
        bg = color(R.color.primary_container);
        fg = color(R.color.on_primary_container);
        dotColor = color(R.color.accent);
        break;
      default:
        bg = color(R.color.surface_variant);
        fg = color(R.color.text_muted);
        dotColor = color(R.color.outline_strong);
        break;
    }
    value.setText(text);
    value.setTextColor(fg);
    GradientDrawable dot = oval(dotColor);
    dot.setSize(dp(9), dp(9));
    value.setCompoundDrawablesRelativeWithIntrinsicBounds(dot, null, null, null);
    View tile = (View) value.getParent();
    tile.setBackground(rounded(bg, 0, 18));
    TextView l = (TextView) ((ViewGroup) tile).getChildAt(0);
    l.setTextColor(fg);
    l.setAlpha(0.8f);
  }

  /**
   * Numbered instructions. Each step is one TalkBack item; the number badge is decorative because
   * the description already starts with the step number.
   */
  LinearLayout steps(ViewGroup parent, String... items) {
    LinearLayout list = column();
    for (int i = 0; i < items.length; i++) {
      LinearLayout r = row();
      r.setGravity(Gravity.TOP);
      TextView n = text(String.valueOf(i + 1), 15, R.color.on_primary_container);
      n.setTypeface(bold);
      n.setGravity(Gravity.CENTER);
      n.setIncludeFontPadding(false);
      n.setBackground(oval(color(R.color.primary_container)));
      n.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
      r.addView(n, new LinearLayout.LayoutParams(dp(30), dp(30)));
      TextView t = text(items[i], 16, R.color.text);
      t.setPadding(0, dp(4), 0, 0);
      t.setContentDescription((i + 1) + ". " + items[i]);
      LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(0, -2, 1);
      tp.setMarginStart(dp(14));
      r.addView(t, tp);
      list.addView(r, matchWrap(i == 0 ? 0 : 14));
    }
    parent.addView(list, matchWrap(18));
    return list;
  }

  /** Supporting note with tone-specific surface, icon and readable foreground colours. */
  TextView note(ViewGroup parent, String value, int icon, Tone tone) {
    TextView n = text(value, 15, R.color.text);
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
    // Neutral notes get a hairline so they stay visible on the page background as well as in cards.
    n.setBackground(rounded(bg, tone == Tone.NEUTRAL ? color(R.color.outline) : 0, 18));
    n.setPadding(dp(16), dp(14), dp(16), dp(14));
    n.setCompoundDrawablePadding(dp(12));
    n.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
    tintDrawables(n, fg);
    parent.addView(n, matchWrap(14));
    return n;
  }
}
