package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.LayerDrawable;
import android.graphics.drawable.RippleDrawable;
import android.graphics.drawable.StateListDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.function.IntConsumer;

/**
 * Code-only design kit shared by the activities. Framework views keep the prototype lightweight;
 * dimensions use dp/sp and every colour comes from the light or night resource palette.
 */
@SuppressLint("SetTextI18n")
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

  /** The letters are so large for this phone that two things side by side would break a word in two. */
  private boolean stacked() {
    android.content.res.Configuration c = a.getResources().getConfiguration();
    return c.smallestScreenWidthDp / c.fontScale < 340;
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
    return pressable(content, radiusDp, color(R.color.ripple), color(R.color.text));
  }

  /** On the dark header. */
  Drawable pressableLight(Drawable content, float radiusDp) {
    return pressable(content, radiusDp, 0x33FFFFFF, color(R.color.on_hero));
  }

  private Drawable pressable(Drawable content, float radiusDp, int ripple, int ring) {
    GradientDrawable mask = rounded(0xFFFFFFFF, 0, radiusDp);
    LayerDrawable face = new LayerDrawable(new Drawable[] {content, focusRing(ring, radiusDp)});
    return new RippleDrawable(ColorStateList.valueOf(ripple), face, mask);
  }

  /**
   * A thick line around what a keyboard or a switch is on (WCAG 2.2 SC 2.4.7, 1.4.11): the ripple's
   * own focus tint is too faint to find. A finger never sees it: touch gives no input focus.
   */
  private Drawable focusRing(int colour, float radiusDp) {
    StateListDrawable ring = new StateListDrawable();
    ring.addState(new int[] {android.R.attr.state_focused}, outlined(0, colour, 4, radiusDp));
    ring.addState(new int[] {}, new ColorDrawable(0));
    return ring;
  }

  /** The same ring on something without a background of ours: a heading, a tick box, a tile. */
  void showFocus(View v) {
    showFocus(v, color(R.color.text));
  }

  private void showFocus(View v, int colour) {
    v.setForeground(focusRing(colour, 12));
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

  /**
   * "Remove animations" (Settings › Accessibility) sets the animator scale to 0: scrolling and
   * other movement then jump instead of gliding.
   */
  static boolean reducedMotion(android.content.Context c) {
    try {
      return android.provider.Settings.Global.getFloat(
              c.getContentResolver(), android.provider.Settings.Global.ANIMATOR_DURATION_SCALE, 1f)
          == 0f;
    } catch (RuntimeException e) {
      return false;
    }
  }

  /** Scrolls {@code child} (anywhere inside {@code scroll}) into view; no glide with reduced motion. */
  static void scrollIntoView(android.widget.ScrollView scroll, View child) {
    if (scroll == null || child == null) return;
    int top = 0;
    View v = child;
    while (v != null && v != scroll) {
      top += v.getTop();
      if (!(v.getParent() instanceof View)) return;
      v = (View) v.getParent();
    }
    int y = Math.max(0, top + child.getHeight() - scroll.getHeight() + scroll.getPaddingBottom());
    if (y <= scroll.getScrollY() && top >= scroll.getScrollY()) return; // already fully visible
    if (top < scroll.getScrollY()) y = top;
    if (reducedMotion(scroll.getContext())) scroll.scrollTo(0, y);
    else scroll.smoothScrollTo(0, y);
  }

  /**
   * One TalkBack item for a row with several actions: the double tap runs {@code onClick} and is
   * read as {@code clickLabel} ("sil", "işlemleri aç"); each other action is a TalkBack custom
   * action (actions menu). A list is then one swipe per row instead of one per button. {@code
   * onClick} is offered to accessibility only; a touch on the row does nothing by itself.
   */
  static void rowActions(
      View row, String clickLabel, Runnable onClick, String[] labels, Runnable[] actions) {
    final int[] ids = new int[labels.length];
    for (int i = 0; i < ids.length; i++) ids[i] = View.generateViewId();
    row.setAccessibilityDelegate(
        new View.AccessibilityDelegate() {
          @Override
          public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
            super.onInitializeAccessibilityNodeInfo(host, info);
            if (onClick != null) {
              info.setClickable(true);
              info.addAction(
                  new AccessibilityNodeInfo.AccessibilityAction(AccessibilityNodeInfo.ACTION_CLICK, clickLabel));
            }
            for (int i = 0; i < ids.length; i++)
              info.addAction(new AccessibilityNodeInfo.AccessibilityAction(ids[i], labels[i]));
          }

          @Override
          public boolean performAccessibilityAction(View host, int action, android.os.Bundle args) {
            if (action == AccessibilityNodeInfo.ACTION_CLICK && onClick != null) {
              onClick.run();
              return true;
            }
            for (int i = 0; i < ids.length; i++) {
              if (action == ids[i]) {
                actions[i].run();
                return true;
              }
            }
            return super.performAccessibilityAction(host, action, args);
          }
        });
  }

  /** A region whose content changes as a whole: TalkBack names it when it appears (API 28+). */
  static void paneTitle(View v, String title) {
    if (Build.VERSION.SDK_INT >= 28) v.setAccessibilityPaneTitle(title);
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
      ViewGroup parent, String title, String subtitle, int icon, Runnable action) {
    LinearLayout r = row();
    r.setMinimumHeight(dp(72));
    r.setPadding(dp(12), dp(12), dp(14), dp(12));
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

  /**
   * One choice of a page (AppMap.Item): the whole width is the target, so a finger sliding down
   * anywhere meets every row; the title comes first and is all one has to hear. A switch is
   * announced with its state, a value row with its value.
   */
  final class Row {
    final AppMap.Item item;
    final LinearLayout view = row();
    private final TextView value;
    private boolean on;

    Row(AppMap.Item item, Runnable action) {
      this.item = item;
      view.setMinimumHeight(dp(highContrastLarge ? 76 : 62));
      android.content.res.Configuration c = a.getResources().getConfiguration();
      // The home page of a short phone: all eight rows must stand above the two fixed buttons.
      boolean tight = item.page == AppMap.Page.HOME && Math.max(c.screenHeightDp, c.screenWidthDp) < 800;
      int edge = dp(tight ? 5 : 8);
      view.setPadding(dp(12), edge, dp(14), edge);
      view.setBackground(
          pressable(outlined(color(R.color.surface), borderColor(false), borderWidth(), R_CARD), R_CARD));
      view.addView(badge(item.icon, color(R.color.surface_variant), color(R.color.text), 40, 20));
      LinearLayout texts = column();
      TextView t = text(item.title, 19, R.color.text);
      t.setTypeface(bold);
      texts.addView(t);
      // With large letters the rows would run off the screen: the hint is then only spoken.
      boolean large = highContrastLarge || tight || c.fontScale >= 1.2f;
      if (!item.hint.isEmpty() && !large) texts.addView(text(item.hint, 14, R.color.text_muted));
      else if (!item.hint.isEmpty()) view.setContentDescription(item.title + ", " + item.hint);
      LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(0, -2, 1);
      tp.setMarginStart(dp(14));
      tp.setMarginEnd(dp(8));
      view.addView(texts, tp);
      value = text("", 16, R.color.text);
      value.setTypeface(bold);
      value.setVisibility(item.kind == AppMap.Kind.ACTION ? View.GONE : View.VISIBLE);
      // A switch says its state itself; the word is for the eye.
      if (item.kind == AppMap.Kind.SWITCH) value.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
      if (stacked()) texts.addView(value);
      else view.addView(value, new LinearLayout.LayoutParams(-2, -2));
      if (item.opens != null) {
        ImageView chevron = new ImageView(a);
        chevron.setImageResource(R.drawable.ic_chevron);
        chevron.setImageTintList(ColorStateList.valueOf(color(R.color.text_muted)));
        chevron.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        view.addView(chevron, new LinearLayout.LayoutParams(dp(22), dp(22)));
      }
      view.setClickable(true);
      view.setFocusable(true);
      view.setAccessibilityDelegate(
          new View.AccessibilityDelegate() {
            @Override
            public void onInitializeAccessibilityNodeInfo(View host, AccessibilityNodeInfo info) {
              super.onInitializeAccessibilityNodeInfo(host, info);
              switch (item.kind) {
                case SWITCH:
                  info.setClassName("android.widget.Switch");
                  info.setCheckable(true);
                  info.setChecked(on);
                  break;
                case VALUE:
                  info.setClassName("android.widget.Spinner");
                  break;
                default:
                  info.setClassName(Button.class.getName());
                  break;
              }
            }
          });
      onTapGuarded(view, action);
    }

    void set(boolean isOn) {
      on = isOn;
      value.setText(isOn ? "Açık" : "Kapalı");
    }

    void set(String v) {
      value.setText(v);
    }
  }

  /** "Geri": the same words, size and corner on every screen. */
  Button backButton(Runnable action) {
    Button b = new Button(a);
    b.setText("Geri");
    b.setAllCaps(false);
    b.setTextSize(18);
    b.setTypeface(bold);
    b.setTextColor(color(R.color.on_hero));
    b.setCompoundDrawablesRelative(icon(R.drawable.ic_back, 24, color(R.color.on_hero)), null, null, null);
    b.setCompoundDrawablePadding(dp(6));
    b.setPadding(dp(12), 0, dp(16), 0);
    b.setMinHeight(dp(56));
    b.setMinimumHeight(dp(56));
    b.setMinimumWidth(dp(96));
    b.setStateListAnimator(null);
    b.setBackground(pressableLight(rounded(color(R.color.glass), color(R.color.glass_stroke), R_SMALL), R_SMALL));
    onTap(b, action);
    LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2);
    p.setMarginEnd(dp(10));
    b.setLayoutParams(p);
    return b;
  }

  /** The fixed top of a screen of its own: "Geri", then the screen's name. Pad with headerEdges. */
  LinearLayout screenHeader(LinearLayout screen, Button back, String title) {
    LinearLayout h = row();
    h.setBaselineAligned(false);
    h.setGravity(Gravity.TOP); // a long name may wrap; "Geri" does not move for it
    h.setBackground(heroBackground(20));
    h.addView(back);
    TextView t = heading(title, 23);
    t.setTypeface(black);
    t.setTextColor(color(R.color.on_hero));
    t.setMinHeight(dp(56));
    t.setGravity(Gravity.CENTER_VERTICAL);
    h.addView(t, new LinearLayout.LayoutParams(0, -2, 1));
    screen.addView(h, new LinearLayout.LayoutParams(-1, -2));
    return h;
  }

  void headerEdges(View header, Edges e) {
    header.setPadding(dp(16) + e.left, dp(6), dp(16) + e.right, dp(12));
  }

  /** The fixed bottom of a screen: "Konuş" on the left, "Durdur" on the right, under each thumb. */
  LinearLayout dock(LinearLayout screen) {
    LinearLayout dock = row();
    GradientDrawable fill = new GradientDrawable(), line = new GradientDrawable();
    fill.setColor(color(R.color.surface));
    line.setColor(color(R.color.outline));
    android.graphics.drawable.LayerDrawable bg =
        new android.graphics.drawable.LayerDrawable(new android.graphics.drawable.Drawable[] {fill, line});
    bg.setLayerGravity(1, Gravity.TOP | Gravity.FILL_HORIZONTAL);
    bg.setLayerHeight(1, Math.max(1, dp(1)));
    dock.setBackground(bg);
    screen.addView(dock, new LinearLayout.LayoutParams(-1, -2));
    return dock;
  }

  void dockEdges(View dock, Edges e) {
    dock.setPadding(dp(16) + e.left, dp(10), dp(16) + e.right, dp(10) + e.bottom);
  }

  /** Rarely needed controls behind one named row: closed, they are one stop instead of twenty. */
  LinearLayout fold(LinearLayout parent, String title, String subtitle) {
    LinearLayout inside = column();
    Button head = button(parent, title, R.drawable.ic_chevron, Style.OUTLINE, null);
    onTapGuarded(head, () -> setFold(inside, inside.getVisibility() != View.VISIBLE));
    inside.setTag(R.id.fold_head, head);
    head.setTag(R.id.fold_head, title + (subtitle == null ? "" : ". " + subtitle));
    parent.addView(inside, matchWrap(0));
    setFold(inside, false);
    return inside;
  }

  private static void setFold(View inside, boolean open) {
    View head = (View) inside.getTag(R.id.fold_head);
    inside.setVisibility(open ? View.VISIBLE : View.GONE);
    head.setContentDescription(head.getTag(R.id.fold_head) + (open ? ". Açık, kapatmak için dokun." : ". Kapalı, açmak için dokun."));
  }

  /** Opens every closed fold around a control that needs attention. */
  static void reveal(View v) {
    for (Object p = v; p instanceof View; p = ((View) p).getParent())
      if (((View) p).getTag(R.id.fold_head) instanceof View && ((View) p).getVisibility() != View.VISIBLE) setFold((View) p, true);
  }

  /** One of the two buttons that stay at the bottom of every page: a corner found without looking. */
  Button dockButton(LinearLayout dock, String title, String spoken, int icon, Style style, Runnable action) {
    Button b = button(null, title, icon, style, action);
    b.setContentDescription(spoken);
    b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 22);
    b.setTypeface(bold);
    int minH = dp(highContrastLarge ? 92 : 80);
    b.setMinHeight(minH);
    b.setMinimumHeight(minH);
    if (stacked()) {
      // The icon goes above the word: beside it "Durdur" broke in two.
      b.setCompoundDrawablesRelative(null, b.getCompoundDrawablesRelative()[0], null, null);
      tintDrawables(b, b.getCurrentTextColor());
      b.setCompoundDrawablePadding(dp(2));
      b.setPadding(dp(6), dp(8), dp(6), dp(8));
    }
    LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -1, 1);
    if (dock.getChildCount() > 0) p.setMarginStart(dp(10));
    dock.addView(b, p);
    return b;
  }

  /**
   * Scrolls inside itself once its text is taller than {@code maxDp}, or than a quarter of a low
   * window (the phone turned sideways): a long message stays whole and leaves room for the page.
   */
  android.widget.ScrollView limitedHeight(View child, int maxDp) {
    android.widget.ScrollView s =
        new android.widget.ScrollView(a) {
          @Override
          protected void onMeasure(int w, int h) {
            int max = Math.min(dp(maxDp), dp(getResources().getConfiguration().screenHeightDp / 4f));
            super.onMeasure(w, android.view.View.MeasureSpec.makeMeasureSpec(max, android.view.View.MeasureSpec.AT_MOST));
          }
        };
    s.addView(child);
    return s;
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
   * Grid of status tiles, two per row (one with large letters). Each tile shows a quiet label above its value and is read by
   * TalkBack as one item ("Pil, 3,92 V"). Returns the value views in label order.
   */
  TextView[] statGrid(ViewGroup parent, String... labels) {
    TextView[] values = new TextView[labels.length];
    LinearLayout grid = column();
    int across = stacked() ? 1 : 2;
    for (int i = 0; i < labels.length; i += across) {
      LinearLayout r = new LinearLayout(a);
      r.setOrientation(LinearLayout.HORIZONTAL);
      for (int j = i; j < Math.min(i + across, labels.length); j++) {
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
      if (labels.length - i < across) r.addView(new View(a), new LinearLayout.LayoutParams(0, 0, 1));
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
    showFocus(tile, fg);
    TextView l = (TextView) ((ViewGroup) tile).getChildAt(0);
    l.setTextColor(fg);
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

  // ---- Edge to edge and back ------------------------------------------------------------------

  /** Widest content column on a large window (tablet, foldable, landscape): lines stay readable. */
  static final int MAX_CONTENT_DP = 720;

  /**
   * What a screen keeps clear, in pixels: the status and navigation bars and the display cutout,
   * the keyboard at the bottom where the window resizes for it, and on a wide window side gutters
   * that keep the content column at most {@link #MAX_CONTENT_DP} wide. Pure Java, unit-tested.
   */
  static final class Edges {
    final int left, top, right, bottom;

    Edges(int left, int top, int right, int bottom) {
      this.left = Math.max(0, left);
      this.top = Math.max(0, top);
      this.right = Math.max(0, right);
      this.bottom = Math.max(0, bottom);
    }

    /** Per side the larger: bars and cutout overlap (a notch inside the status bar), never add up. */
    Edges union(Edges o) {
      return new Edges(
          Math.max(left, o.left), Math.max(top, o.top), Math.max(right, o.right), Math.max(bottom, o.bottom));
    }

    /** The keyboard is measured from the screen edge, navigation bar included: the larger counts. */
    Edges withKeyboard(int imeBottom) {
      return new Edges(left, top, right, Math.max(bottom, imeBottom));
    }

    /**
     * Side gutters that centre a column at most {@code maxContent} wide in a window {@code
     * windowWidth} wide; a larger inset (landscape navigation bar, cutout) still wins on its side.
     */
    Edges readable(int windowWidth, int maxContent) {
      if (windowWidth <= 0 || maxContent <= 0 || windowWidth <= maxContent) return this;
      int gutter = (windowWidth - maxContent) / 2;
      return new Edges(Math.max(left, gutter), top, Math.max(right, gutter), bottom);
    }

    @Override
    public boolean equals(Object o) {
      if (!(o instanceof Edges)) return false;
      Edges e = (Edges) o;
      return left == e.left && top == e.top && right == e.right && bottom == e.bottom;
    }

    @Override
    public int hashCode() {
      return ((left * 31 + top) * 31 + right) * 31 + bottom;
    }

    @Override
    public String toString() {
      return "Edges(" + left + ", " + top + ", " + right + ", " + bottom + ")";
    }
  }

  interface EdgesListener {
    void apply(Edges edges);
  }

  /**
   * The one place a full-screen window learns its edges; {@code listener} pads the first row (the
   * status bar scrim), the last row and both sides with them. Targeting Android 15+ every window
   * draws behind the bars and the cutout, and Android 16 (target 36) no longer honours
   * {@code windowOptOutEdgeToEdgeEnforcement}; before Android 15 the decor view keeps the content
   * off the bars and the edges arrive as 0 (only gutters remain). Called again when the insets or
   * the root's width change: rotation and split screen on large screens, the keyboard.
   */
  void onEdges(View root, EdgesListener listener) {
    root.setOnApplyWindowInsetsListener(
        (v, in) -> {
          int width = v.getWidth() > 0 ? v.getWidth() : a.getResources().getDisplayMetrics().widthPixels;
          listener.apply(edges(in).readable(width, dp(MAX_CONTENT_DP)));
          return in;
        });
    root.addOnLayoutChangeListener(
        (v, l, t, r, b, oldL, oldT, oldR, oldB) -> {
          if (r - l != oldR - oldL) v.requestApplyInsets();
        });
  }

  @SuppressWarnings("deprecation") // API 26–29 path: the system window insets of that time
  private Edges edges(android.view.WindowInsets in) {
    if (Build.VERSION.SDK_INT >= 30) {
      android.graphics.Insets s =
          in.getInsets(android.view.WindowInsets.Type.systemBars() | android.view.WindowInsets.Type.displayCutout());
      Edges e = new Edges(s.left, s.top, s.right, s.bottom);
      int adjust = a.getWindow().getAttributes().softInputMode & android.view.WindowManager.LayoutParams.SOFT_INPUT_MASK_ADJUST;
      return adjust == android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
          ? e.withKeyboard(in.getInsets(android.view.WindowInsets.Type.ime()).bottom)
          : e;
    }
    // Here the keyboard of an adjustResize window is already part of the system window insets.
    Edges e =
        new Edges(
            in.getSystemWindowInsetLeft(),
            in.getSystemWindowInsetTop(),
            in.getSystemWindowInsetRight(),
            in.getSystemWindowInsetBottom());
    if (Build.VERSION.SDK_INT >= 28 && in.getDisplayCutout() != null) {
      android.view.DisplayCutout c = in.getDisplayCutout();
      e = e.union(new Edges(c.getSafeInsetLeft(), c.getSafeInsetTop(), c.getSafeInsetRight(), c.getSafeInsetBottom()));
    }
    return e;
  }

  /**
   * Back that must not close a window by accident (the emergency countdown): {@code onBack} runs
   * instead. Targeting Android 16 on Android 16+ back arrives only as an OnBackInvokedCallback
   * (predictive back: onBackPressed and KEYCODE_BACK no longer reach the app); on older dispatch
   * the caller's onBackPressed / key listener covers it. Returns the handle for {@link
   * #releaseBack}; null below API 33.
   */
  static Object holdBack(android.view.Window window, Runnable onBack) {
    if (Build.VERSION.SDK_INT < 33 || window == null) return null;
    android.window.OnBackInvokedCallback callback = onBack::run;
    window
        .getOnBackInvokedDispatcher()
        .registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, callback);
    return callback;
  }

  static void releaseBack(android.view.Window window, Object handle) {
    if (Build.VERSION.SDK_INT < 33 || window == null || handle == null) return;
    window.getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback((android.window.OnBackInvokedCallback) handle);
  }
}
