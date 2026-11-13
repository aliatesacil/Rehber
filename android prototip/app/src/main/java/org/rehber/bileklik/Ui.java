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
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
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
  final Typeface black = Typeface.create("sans-serif-black", Typeface.NORMAL);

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

  GradientDrawable gradient(int start, int end, float radiusDp) {
    GradientDrawable d =
        new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[] {start, end});
    d.setCornerRadius(dp(radiusDp));
    return d;
  }

  GradientDrawable oval(int fill) {
    GradientDrawable d = new GradientDrawable();
    d.setShape(GradientDrawable.OVAL);
    d.setColor(fill);
    return d;
  }

  /**
   * Hero surface: diagonal gradient with two soft decorative circles. Only the bottom corners are
   * rounded so the header blends into the status bar scrim above it.
   */
  Drawable heroBackground(float bottomRadiusDp) {
    float r = dp(bottomRadiusDp);
    float[] radii = {0, 0, 0, 0, r, r, r, r};
    GradientDrawable base =
        new GradientDrawable(
            GradientDrawable.Orientation.TL_BR,
            new int[] {color(R.color.hero_start), color(R.color.hero_end)});
    base.setCornerRadii(radii);
    GradientDrawable glowA = oval(0x14FFFFFF);
    GradientDrawable glowB = oval(0x0FFFFFFF);
    LayerDrawable layers = new LayerDrawable(new Drawable[] {base, glowA, glowB});
    layers.setLayerGravity(1, Gravity.TOP | Gravity.END);
    layers.setLayerSize(1, dp(240), dp(240));
    layers.setLayerInsetEnd(1, -dp(90));
    layers.setLayerInsetTop(1, -dp(110));
    layers.setLayerGravity(2, Gravity.BOTTOM | Gravity.START);
    layers.setLayerSize(2, dp(170), dp(170));
    layers.setLayerInsetStart(2, -dp(70));
    layers.setLayerInsetBottom(2, -dp(80));
    return new ClippedDrawable(layers, radii);
  }

  /** Clips decorative layers to the rounded hero outline. */
  private static final class ClippedDrawable extends android.graphics.drawable.DrawableWrapper {
    private final float[] radii;
    private final android.graphics.Path path = new android.graphics.Path();

    ClippedDrawable(Drawable d, float[] radii) {
      super(d);
      this.radii = radii;
    }

    @Override
    public void draw(android.graphics.Canvas c) {
      path.reset();
      path.addRoundRect(
          new android.graphics.RectF(getBounds()), radii, android.graphics.Path.Direction.CW);
      int save = c.save();
      c.clipPath(path);
      super.draw(c);
      c.restoreToCount(save);
    }

    @Override
    public void getOutline(android.graphics.Outline outline) {
      outline.setRoundRect(getBounds(), radii[4]);
    }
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
    v.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
    v.setTextColor(color(colorRes));
    v.setLineSpacing(dp(1), 1.12f);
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
    v.setLetterSpacing(-0.01f);
    markHeading(v);
    return v;
  }

  /** Quiet, uppercase supporting label used above grouped content. */
  TextView label(String value) {
    TextView v = text(value, 12, R.color.text_muted);
    v.setTypeface(bold);
    v.setLetterSpacing(0.12f);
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
    c.setBackground(rounded(color(R.color.surface), color(R.color.card_stroke), 28));
    c.setPadding(dp(20), dp(20), dp(20), dp(20));
    c.setElevation(dp(3));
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
    b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 17);
    b.setAllCaps(false);
    b.setTypeface(medium);
    b.setLetterSpacing(0f);
    b.setMinWidth(0);
    b.setMinimumWidth(0);
    b.setMinHeight(dp(58));
    b.setMinimumHeight(dp(58));
    b.setStateListAnimator(null);
    b.setGravity(Gravity.CENTER);
    b.setPadding(dp(20), dp(13), dp(20), dp(13));
    b.setCompoundDrawablePadding(dp(12));
    if (icon != 0) b.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
    style(b, style);
    b.setOnClickListener(v -> action.run());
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
    b.setOnClickListener(v -> action.run());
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
        fill = gradient(color(R.color.primary), color(R.color.primary_dark), 20);
        fg = color(R.color.on_primary);
        break;
      case DANGER:
        fill = gradient(color(R.color.danger), color(R.color.danger_dark), 20);
        fg = color(R.color.on_danger);
        break;
      case OUTLINE:
        fill = rounded(color(R.color.surface), color(R.color.outline_strong), 20);
        fg = color(R.color.text);
        break;
      case DANGER_OUTLINE:
        fill = rounded(color(R.color.surface), color(R.color.danger_outline), 20);
        fg = color(R.color.danger_text);
        break;
      default:
        fill = rounded(color(R.color.primary_container), 0, 20);
        fg = color(R.color.on_primary_container);
        break;
    }
    b.setBackground(pressable(fill, 20));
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
    r.setMinimumHeight(dp(68));
    r.setPadding(dp(12), dp(10), dp(14), dp(10));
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
    r.setBackground(pressable(rounded(color(R.color.surface_variant), 0, 20), 20));
    r.addView(badge(icon, fill, fg, 44, 14));

    LinearLayout texts = column();
    TextView t = text(title, 17, R.color.text);
    t.setTypeface(medium);
    texts.addView(t);
    if (subtitle != null) {
      TextView s = text(subtitle, 14, R.color.text_muted);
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
    r.setOnClickListener(v -> action.run());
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
    t.setOnClickListener(v -> action.run());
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
        dotColor = 0xFF22A55B;
        break;
      case WARN:
        bg = color(R.color.warn_container);
        fg = color(R.color.on_warn_container);
        dotColor = 0xFFE0A100;
        break;
      case BAD:
        bg = color(R.color.danger_container);
        fg = color(R.color.on_danger_container);
        dotColor = 0xFFD93025;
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
    n.setBackground(rounded(bg, 0, 18));
    n.setPadding(dp(16), dp(14), dp(16), dp(14));
    n.setCompoundDrawablePadding(dp(12));
    n.setCompoundDrawablesRelativeWithIntrinsicBounds(icon, 0, 0, 0);
    tintDrawables(n, fg);
    parent.addView(n, matchWrap(14));
    return n;
  }
}
