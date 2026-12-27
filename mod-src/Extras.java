package com.redmemories.im3;

import android.app.Activity;
import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.text.TextUtils;
import android.util.Log;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** The EXTRAS screen, opened from the game's main menu. It is made of the game's own buttons, panels and lettering. */
final class Extras extends FrameLayout {
    private static final String[] TABS = {"GAMEPLAY", "FLIGHT", "UNLOCKS", "PICTURE", "START", "MY SUITS"};
    private static final int PALE = Color.rgb(176, 232, 250);
    private static Extras open;
    private static Typeface lettering;
    private static final Map<String, Bitmap> PICTURES = new HashMap<>();

    private final Activity activity;
    private final Runnable whenDone;
    private final boolean beforeGame;
    private final Map<String, Boolean> before = new LinkedHashMap<>();
    private final Map<String, Boolean> now = new LinkedHashMap<>();
    private int laidOutFor;
    private final FrameLayout page;
    private final LinearLayout tabs;
    private final TextView message, done;
    private boolean suitsChanged;
    private int tab;
    private String[] suit;
    private View focused;       // the game's own view; without it a hidden text box of the game would open the keyboard

    /** whenDone runs after a change was saved; if nothing changed the screen just closes. */
    static void show(Activity activity, boolean beforeGame, String message, Runnable whenDone) {
        if (open != null && open.activity == activity) {
            return;
        }
        open = new Extras(activity, beforeGame, whenDone);
        open.focused = activity.getCurrentFocus();
        open.message.setText(message);
        ((ViewGroup) activity.getWindow().getDecorView()).addView(open, new LayoutParams(-1, -1));
        open.setAlpha(0);
        open.animate().alpha(1).setDuration(180);
        open.requestFocus();
    }

    static boolean isOpen() {
        return open != null;
    }

    static void forget(Activity activity) {
        if (open != null && open.activity == activity) {
            open = null;
        }
    }

    /** Shows a line at the bottom of this screen. */
    static void say(Activity activity, String text) {
        if (open != null) {
            open.message.setText(text);
        } else {
            Toast.makeText(activity, text, Toast.LENGTH_LONG).show();
        }
    }

    /** A suit got other artwork. */
    static void suitChanged() {
        if (open != null) {
            open.suitsChanged = true;
            open.refresh();
        }
    }

    // ---- pieces shared with the buttons on the game's own screens

    static Bitmap picture(Context context, String name) {
        Bitmap b = PICTURES.get(name);
        if (b == null) {
            try (InputStream in = context.getAssets().open("ui/" + name)) {
                b = BitmapFactory.decodeStream(in);
            } catch (IOException e) {
                Log.e("IM3", "picture " + name, e);
                b = Bitmap.createBitmap(1, 1, Bitmap.Config.ARGB_8888);
            }
            PICTURES.put(name, b);
        }
        return b;
    }

    /** One 580th of the screen's height; the game's menus are laid out in the same way. */
    static float unit(Activity activity) {
        View window = activity.getWindow().getDecorView();
        int h = Math.min(window.getWidth(), window.getHeight());
        if (h <= 0) {
            android.graphics.Point p = new android.graphics.Point();
            activity.getWindowManager().getDefaultDisplay().getRealSize(p);
            h = Math.min(p.x, p.y);
        }
        return h / 580f;
    }

    static TextView text(Activity activity, String s, float size, int colour) {
        TextView t = new TextView(activity);
        if (lettering == null) {
            try {
                lettering = Typeface.createFromAsset(activity.getAssets(), "fonts/hud.ttf");      // the game's own
            } catch (RuntimeException e) {
                lettering = Typeface.DEFAULT_BOLD;
            }
        }
        float u = unit(activity);
        t.setTypeface(lettering);
        t.setText(s);
        t.setTextSize(TypedValue.COMPLEX_UNIT_PX, size * u);
        t.setTextColor(colour);
        t.setIncludeFontPadding(false);
        t.setShadowLayer(2 * u, u, 1.5f * u, Color.argb(200, 0, 10, 20));
        return t;
    }

    /** A picture whose corners keep their shape when it is stretched. */
    static final class Stretch extends Drawable {
        private final Bitmap picture;
        private final int corner;
        private final float scale;
        private final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);

        Stretch(Bitmap picture, int corner, float scale) {
            this.picture = picture;
            this.corner = corner;
            this.scale = scale;
        }

        @Override
        public void draw(Canvas canvas) {
            Rect b = getBounds();
            int c = Math.min(Math.round(corner * scale), Math.min(b.width(), b.height()) / 2);
            int[] sx = {0, corner, picture.getWidth() - corner, picture.getWidth()}, sy = {0, corner, picture.getHeight() - corner, picture.getHeight()};
            int[] dx = {b.left, b.left + c, b.right - c, b.right}, dy = {b.top, b.top + c, b.bottom - c, b.bottom};
            for (int y = 0; y < 3; y++) {
                for (int x = 0; x < 3; x++) {
                    canvas.drawBitmap(picture, new Rect(sx[x], sy[y], sx[x + 1], sy[y + 1]), new Rect(dx[x], dy[y], dx[x + 1], dy[y + 1]), paint);
                }
            }
        }

        @Override
        public void setAlpha(int alpha) {
            paint.setAlpha(alpha);
        }

        @Override
        public void setColorFilter(ColorFilter filter) {
            paint.setColorFilter(filter);
        }

        @Override
        public int getOpacity() {
            return PixelFormat.TRANSLUCENT;
        }
    }

    /** Buttons shrink a little under the finger, as the game's do. */
    static void press(View v, final Runnable action) {
        v.setOnTouchListener((view, event) -> {
            int a = event.getActionMasked();
            if (a == MotionEvent.ACTION_DOWN) {
                view.animate().scaleX(.95f).scaleY(.95f).setDuration(60);
            } else if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) {
                view.animate().scaleX(1).scaleY(1).setDuration(90);
            }
            return false;
        });
        v.setOnClickListener(view -> action.run());
    }

    // ---- the screen

    private Extras(final Activity activity, boolean beforeGame, Runnable whenDone) {
        super(activity);
        this.activity = activity;
        this.beforeGame = beforeGame;
        this.whenDone = whenDone;
        for (String[] m : ModMenu.MODS) {
            boolean on = ModMenu.isOn(activity, m[0]);
            before.put(m[0], on);
            now.put(m[0], on);
        }
        setClickable(true);
        setFocusable(true);
        setFocusableInTouchMode(true);
        ImageView back = new ImageView(activity);
        back.setImageBitmap(picture(activity, "back.jpg"));
        back.setScaleType(ImageView.ScaleType.CENTER_CROP);
        back.setColorFilter(Color.rgb(150, 160, 175), android.graphics.PorterDuff.Mode.MULTIPLY);
        addView(back, new LayoutParams(-1, -1));

        TextView title = text(activity, "EXTRAS", 38, Color.WHITE);
        addView(title, at(60, 24, -2, -2, Gravity.LEFT));
        View line = new View(activity);
        line.setBackgroundColor(Color.argb(150, 90, 215, 250));
        addView(line, at(60, 70, 330, 1.5f, Gravity.LEFT));
        ImageView close = new ImageView(activity);
        close.setImageBitmap(picture(activity, "close.png"));
        press(close, this::finish);
        addView(close, at(56, 18, 56, 56, Gravity.RIGHT));

        tabs = new LinearLayout(activity);
        addView(tabs, at(54, 84, -1, 60, Gravity.LEFT));
        page = new FrameLayout(activity);
        LayoutParams p = at(54, 152, -1, 322, Gravity.LEFT);
        p.rightMargin = px(54);
        addView(page, p);

        message = text(activity, "", 17, PALE);
        message.setGravity(Gravity.CENTER_VERTICAL);
        p = at(60, 484, -1, 80, Gravity.LEFT);
        p.rightMargin = px(400);
        addView(message, p);
        done = text(activity, "", 27, Color.WHITE);
        done.setGravity(Gravity.CENTER);
        press(done, this::finish);
        addView(done, at(56, 484, 320, 78, Gravity.RIGHT));
        refresh();
    }

    private int px(float units) {
        return Math.round(units * unit(activity));
    }

    private LayoutParams at(float side, float top, float w, float h, int gravity) {
        LayoutParams p = new LayoutParams(w < 0 ? (int) w : px(w), h < 0 ? (int) h : Math.max(1, px(h)), gravity | Gravity.TOP);
        p.topMargin = px(top);
        if (gravity == Gravity.RIGHT) {
            p.rightMargin = px(side);
        } else {
            p.leftMargin = px(side);
        }
        return p;
    }

    private boolean changed() {
        return suitsChanged || !now.equals(before);
    }

    private void refresh() {
        tabs.removeAllViews();
        for (int i = 0; i < TABS.length; i++) {
            final int n = i;
            TextView t = text(activity, TABS[i], 19, i == tab ? Color.WHITE : PALE);
            t.setGravity(Gravity.CENTER);
            t.setBackground(new Stretch(picture(activity, i == tab ? "button.png" : "button_dark.png"), 16, unit(activity) * .62f));
            press(t, () -> {
                tab = n;
                suit = null;
                message.setText("");
                refresh();
            });
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(px(168), px(58));
            p.rightMargin = px(8);
            tabs.addView(t, p);
        }
        page.removeAllViews();
        if (tab == TABS.length - 1) {
            suits();
        } else {
            switches();
        }
        boolean play = beforeGame || changed();
        done.setText(beforeGame ? "PLAY" : changed() ? "APPLY" : "BACK");
        done.setBackground(new Stretch(picture(activity, play ? "button_orange.png" : "button.png"), 16, unit(activity) * .75f));
    }

    private LinearLayout row(String title, String description, float height) {
        LinearLayout row = new LinearLayout(activity);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setPadding(px(18), 0, px(20), 0);
        row.setBackground(new Stretch(picture(activity, "row.png"), 24, unit(activity) * .75f));
        LinearLayout words = new LinearLayout(activity);
        words.setOrientation(LinearLayout.VERTICAL);
        TextView t = text(activity, title, height > 70 ? 21 : 17, Color.WHITE);
        t.setSingleLine();
        t.setEllipsize(TextUtils.TruncateAt.END);
        words.addView(t);
        if (description != null) {
            TextView d = text(activity, description, 14.5f, PALE);
            d.setPadding(0, px(6), 0, 0);
            words.addView(d);
        }
        row.addView(words, new LinearLayout.LayoutParams(0, -2, 1));
        return row;
    }

    private void switches() {
        int n = 0;
        for (final String[] m : ModMenu.MODS) {
            if (!m[4].equals(TABS[tab])) {
                continue;
            }
            LinearLayout row = row(m[1], m[2], 98);
            final ImageView mark = new ImageView(activity);
            mark.setImageBitmap(picture(activity, now.get(m[0]) ? "on.png" : "off.png"));
            row.addView(mark, new LinearLayout.LayoutParams(px(now.get(m[0]) ? 58 : 58), px(58)));
            row.getBackground().setAlpha(now.get(m[0]) ? 255 : 120);
            press(row, () -> {
                now.put(m[0], !now.get(m[0]));
                message.setText(changed() && !beforeGame ? "Changes start after a quick restart of the game" : "");
                refresh();
            });
            place(row, n++, 2, 98, 10);
        }
    }

    private int widthNow() {
        return page.getWidth() > 0 ? page.getWidth() : activity.getWindow().getDecorView().getWidth() - px(108);
    }

    /** Before the game the page can open while the screen is still turning. */
    @Override
    protected void onSizeChanged(int w, int h, int oldW, int oldH) {
        super.onSizeChanged(w, h, oldW, oldH);
        post(() -> {
            if (laidOutFor != widthNow()) {
                refresh();
            }
        });
    }

    private void place(View v, int n, int columns, float height, float gap) {
        int width = widthNow();
        laidOutFor = width;
        int w = (width - px(gap) * (columns - 1)) / columns;
        LayoutParams p = new LayoutParams(w, px(height));
        p.leftMargin = n % columns * (w + px(gap));
        p.topMargin = n / columns * px(height + gap);
        page.addView(v, p);
    }

    private void suits() {
        try {
            if (suit != null) {
                boolean mine = MySuits.hasArtwork(activity, suit[0]);
                String[][] choices = {{"1. Save the artwork", "Puts this suit's paint sheet in Downloads, ready to paint on"},
                    {"2. Use my picture", "Pick your painted sheet, or a see-through picture with only a decal"},
                    {"Show the squares", "Prints square names on the suit, to find where things go"},
                    {"Original look", mine ? "Removes your artwork from this suit" : "This suit already looks as it came"}};
                for (int i = 0; i < choices.length; i++) {
                    final int n = i;
                    LinearLayout row = row(choices[i][0], choices[i][1], 98);
                    if (i == 3 && !mine) {
                        row.getBackground().setAlpha(120);
                    }
                    press(row, () -> MySuits.act(activity, suit[0], suit[1], n));
                    place(row, i, 2, 98, 10);
                }
                TextView name = text(activity, suit[1] + (mine ? "  -  YOUR ARTWORK" : ""), 24, Color.WHITE);
                name.setGravity(Gravity.CENTER_VERTICAL);
                name.setPadding(px(6), 0, 0, 0);
                place(name, 4, 2, 98, 10);
                LinearLayout all = row("ALL SUITS", null, 58);
                press(all, () -> {
                    suit = null;
                    message.setText("");
                    refresh();
                });
                LayoutParams p = new LayoutParams(px(200), px(58), Gravity.RIGHT | Gravity.TOP);
                p.topMargin = px(2 * 108 + 20);
                page.addView(all, p);
                return;
            }
            FrameLayout outer = new FrameLayout(activity);
            LinearLayout list = new LinearLayout(activity);
            list.setOrientation(LinearLayout.VERTICAL);
            List<String[]> suits = MySuits.suits(activity);
            LinearLayout line = null;
            for (int i = 0; i < suits.size(); i++) {
                final String[] s = suits.get(i);
                if (i % 3 == 0) {
                    line = new LinearLayout(activity);
                    list.addView(line, new LinearLayout.LayoutParams(-1, px(66)));
                }
                LinearLayout row = row(s[1], null, 58);
                if (MySuits.hasArtwork(activity, s[0])) {
                    ImageView mark = new ImageView(activity);
                    mark.setImageBitmap(picture(activity, "on.png"));
                    row.addView(mark, new LinearLayout.LayoutParams(px(38), px(38)));
                }
                press(row, () -> {
                    suit = s;
                    message.setText("");
                    refresh();
                });
                LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, px(58), 1);
                p.rightMargin = i % 3 < 2 ? px(8) : 0;
                line.addView(row, p);
            }
            for (int i = suits.size(); i % 3 != 0; i++) {
                line.addView(new View(activity), new LinearLayout.LayoutParams(0, 1, 1));
            }
            ScrollView scroll = new ScrollView(activity);
            scroll.addView(list);
            outer.addView(scroll);
            page.addView(outer, new LayoutParams(-1, -1));
            if (message.length() == 0) {
                message.setText("Choose a suit to give it your own colours or decals");
            }
        } catch (IOException e) {
            Log.e("IM3", "suits", e);
            message.setText("Could not read the suits: " + e.getMessage());
        }
    }

    private void finish() {
        boolean run = beforeGame || changed();
        if (run) {
            ModMenu.save(activity, now);
        }
        final ViewGroup parent = (ViewGroup) getParent();
        open = null;
        if (run) {
            whenDone.run();
        } else {
            if (focused != null) {
                focused.requestFocus();
            }
            setFocusable(false);
            animate().alpha(0).setDuration(150).withEndAction(() -> parent.removeView(this));
        }
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        if (event.getKeyCode() == KeyEvent.KEYCODE_BACK) {
            if (event.getAction() == KeyEvent.ACTION_UP) {
                if (suit != null) {
                    suit = null;
                    refresh();
                } else if (!beforeGame) {
                    finish();
                } else {
                    activity.finish();
                }
            }
            return true;
        }
        return super.dispatchKeyEvent(event);
    }
}
