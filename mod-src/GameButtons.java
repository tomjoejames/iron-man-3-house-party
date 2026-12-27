package com.redmemories.im3;

import android.app.Activity;
import android.app.Application;
import android.graphics.Color;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;

/**
 * What is laid over the game's own screens: the two SPEED dials and the special weapon dial in missions, and EXTRAS in the main menu.
 * The dials reach the game as touchEvent(3, speed 0 to 4, weapon + 1, own music on | suit that is called << 8), and it answers
 * with one number in the file "state", see tell_state in patch_lib.py.
 */
final class GameButtons implements Application.ActivityLifecycleCallbacks {
    /** The first keeps the weapon the suit comes with; the others are the game's weapon types + 1. */
    private static final String[] WEAPONS = {"suit", "rockets", "unibeam", "freeze", "shield"};
    private static final String[] NAMES = {"SUIT'S OWN SPECIAL", "ROCKETS", "UNIBEAM", "FREEZE", "SHIELD"};
    private static boolean installed;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final boolean withSpeed, withWeapons, withoutLogos, withMusic, withSuits;
    private Activity shownOn;
    private Method touch;
    private Field menuSignature;
    private File flying, state;
    private final int[] news = new int[4];          // see news() in companion.c
    private Voices voices;
    private Commentary commentary;
    private Dial speed, slower, special, call, protocol;
    private HouseParty party;
    private String partyLook;
    private Jukebox jukebox;
    private SuitCalls suits;
    private int told;
    private View extras;
    private LinearLayout mode;
    private TextView credit;
    private Runnable modeLook;
    private WaveCounter waves;
    private static final int CLASSIC = 0, BATTLE = 1, FREE_PLAY = 2;
    private int playing;                     // one of these
    private int pace;                        // 0 normal to 4: two and a half times as fast
    private boolean asked;                   // the game asks whether to leave it, on top of the main menu
    private int weapon;
    private int still = 2;
    private boolean takingOff;
    private boolean left, pausedItself;      // the app was left in flight; the game opened its pause menu because of that
    private long back;

    /** Tells the game which switches are on, and asks whether a mission is running. */
    private void tell() {
        try {
            touch.invoke(null, 3, pace, weapon, (jukebox != null && jukebox.isPlaying() ? 1 : 0) | (voices != null && voices.speaking() ? 2 : 0)
                    | (playing == FREE_PLAY ? 4 : playing == BATTLE ? 8 : 0) | (party != null ? party.order() << 4 : 0) | (suits != null ? suits.request() << 8 : 0));
        } catch (Exception e) {
            Log.e("IM3", "buttons", e);
        }
    }

    /** The game's answer. It may be in the middle of writing it: then the last one still counts. */
    private void listen() {
        try (java.io.FileInputStream in = new java.io.FileInputStream(state)) {
            byte[] b = new byte[64];
            int n = in.read(b);
            if (n < 8 || b[n - 1] != '.') {
                return;
            }
            String[] p = new String(b, 0, n - 1, "US-ASCII").split(" ");
            told = Integer.parseInt(p[0]);
            for (int i = 0; i < news.length; i++) {
                news[i] = Integer.parseInt(p[i + 1]);
            }
        } catch (java.io.IOException | NumberFormatException e) {
            return;
        }
        int screen = told & 15;
        takingOff = screen == 5;
        if (takingOff) {
            screen = 1;
        }
        if (left && still >= 4) {                // the game does not tell about this pause menu
            pausedItself = true;
        }
        if (left && (pausedItself ? still == 0 || screen != 1 : System.currentTimeMillis() - back > 3000)) {
            left = pausedItself = false;
        }
        if (pausedItself) {
            screen = 2;
        }
        if (jukebox != null) {
            jukebox.game(screen, told >> 4 & 255, told >> 12 & 127);
        }
        if (waves != null && waves.game(playing == BATTLE && !takingOff && (suits == null || !suits.closing()) ? screen : 0, news[1])) {
            modeLook.run();
        }
        if (commentary != null) {
            commentary.game(screen, takingOff, told >> 4 & 255, told >> 20 & 15, pace, news[0], news[1]);
        }
        if (party != null) {
            party.game(screen, playing == BATTLE && screen == 1 && !takingOff && (suits == null || !suits.closing()), news[0], news[2], news[3], (told >> 24 & 63) - 1);
            if (!party.look().equals(partyLook)) {
                partyLook = party.look();
                protocol.set(partyLook, null);
            }
        }
        if (suits != null) {
            suits.game(takingOff ? 5 : screen, told >> 20 & 15, (told >> 24 & 63) - 1, (told >> 30 & 1) == 1);
        }
    }

    private GameButtons(boolean withSpeed, boolean withWeapons, boolean withoutLogos, boolean withMusic, boolean withSuits) {
        this.withMusic = withMusic;
        this.withSuits = withSuits;
        this.withoutLogos = withoutLogos;
        this.withSpeed = withSpeed;
        this.withWeapons = withWeapons;
    }

    static void install(Application application, boolean withSpeed, boolean withWeapons, boolean withoutLogos, boolean withMusic, boolean withSuits) {
        if (!installed) {
            installed = true;
            application.registerActivityLifecycleCallbacks(new GameButtons(withSpeed, withWeapons, withoutLogos, withMusic, withSuits));
        }
    }

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            if (shownOn == null) {
                return;
            }
            boolean onMainMenu = false;
            try {
                onMainMenu = menuSignature.get(null) != null;
            } catch (Exception e) {
                Log.w("IM3", "buttons", e);
            }
            if (onMainMenu) {
                ModMenu.reachedMainMenu(shownOn);
                if (extras == null) {
                    extras = extrasButton(shownOn);
                    mode = modeButton(shownOn);
                    credit = credit(shownOn);
                    waves = new WaveCounter(shownOn);
                    watchBack(shownOn);
                }
            }
            tell();
            listen();
            still = !onMainMenu && flying.exists() ? 0 : still + 1;      // the game keeps this file while Iron Man moves
            boolean mission = !onMainMenu && still < 2 && !takingOff && (suits == null || !suits.closing());
            asked &= onMainMenu;
            boolean message = (told >> 19 & 1) == 1;       // the game asks something in front of its page
            show(extras, onMainMenu && !asked && !message);
            show(mode, onMainMenu && !asked && !message);
            show(credit, onMainMenu && !asked && !message);
            if (speed != null) {
                show(slower.box, mission);
                show(speed.box, mission);
            }
            if (special != null) {
                show(special.box, mission);
            }
            if (call != null) {
                show(call.box, mission);
            }
            if (protocol != null) {
                show(protocol.box, mission && playing == BATTLE);
            }
            handler.postDelayed(this, 150);
        }
    };

    /** The logo is a picture on top of the game that only the Marvel video used to take away. */
    private static void hideGameloftLogo(Activity activity) {
        try {
            Field logo = activity.getClass().getDeclaredField("c");
            logo.setAccessible(true);
            ((View) logo.get(null)).setVisibility(View.GONE);
        } catch (Exception e) {
            Log.e("IM3", "logo", e);
        }
    }

    static void show(final View v, boolean visible) {
        if (v == null || visible == (v.getTag() != null)) {
            return;
        }
        v.setTag(visible ? "shown" : null);
        v.animate().cancel();
        if (visible) {
            v.setVisibility(View.VISIBLE);
            v.animate().alpha(1).setDuration(250).withEndAction(null);
        } else {
            v.animate().alpha(0).setDuration(150).withEndAction(() -> v.setVisibility(View.GONE));
        }
    }

    @Override
    public void onActivityResumed(Activity activity) {
        if (!activity.getClass().getName().endsWith(".GameActivity")) {
            return;
        }
        if (shownOn != activity) {
            // an even 60 frames per second instead of chasing a 90-144 Hz screen
            WindowManager.LayoutParams window = activity.getWindow().getAttributes();
            window.preferredRefreshRate = 60f;
            activity.getWindow().setAttributes(window);
            if (withoutLogos) {
                hideGameloftLogo(activity);
            }
            try {
                touch = Class.forName("com.gameloft.glf.GL2JNILib")
                        .getMethod("touchEvent", int.class, int.class, int.class, int.class);
                menuSignature = Revived.class.getDeclaredField("signature");
                menuSignature.setAccessible(true);
            } catch (Exception e) {
                Log.e("IM3", "buttons", e);
                return;
            }
            flying = new File(activity.getExternalFilesDir(null), "flying");
            flying.delete();
            state = new File(activity.getExternalFilesDir(null), "state");
            state.delete();
            told = 0;
            left = pausedItself = false;
            boolean chatty = ModMenu.isOn(activity, ModMenu.VOICES);
            jukebox = withMusic || withSuits || chatty ? new Jukebox(activity, withMusic) : null;
            voices = withSuits || chatty ? new Voices(activity, jukebox, chatty, ModMenu.isOn(activity, ModMenu.CAPTIONS)) : null;
            commentary = chatty ? new Commentary(voices) : null;
            suits = withSuits ? new SuitCalls(activity, voices) : null;
            call = withSuits ? new Dial(activity, 2, 0, () -> suits.toggleList()) : null;
            party = withSuits ? new HouseParty(activity, voices, suits.names()) : null;
            protocol = withSuits ? new Dial(activity, 2, 1, () -> protocol.set(party.look(), party.press())) : null;
            partyLook = null;
            shownOn = activity;
            extras = null;
            mode = null;
            credit = null;
            slower = withSpeed ? new Dial(activity, 0, 1, () -> changePace(-1)) : null;
            speed = withSpeed ? new Dial(activity, 0, 0, () -> changePace(1)) : null;
            special = withWeapons ? new Dial(activity, 1, 0, () -> {
                weapon = (weapon + 1) % WEAPONS.length;
                special.set(WEAPONS[weapon], NAMES[weapon]);
            }) : null;
            if (speed != null) {
                showPace(null);
            }
            if (special != null) {
                special.set(WEAPONS[weapon], null);
            }
            if (call != null) {
                call.set("call", null);
            }
        }
        sleep(false);
        back = System.currentTimeMillis();
        handler.removeCallbacks(tick);
        handler.post(tick);
    }

    /** The back button on the main menu makes the game ask "Do you want to exit?": our two buttons step aside until YES or NO is tapped. */
    private void watchBack(final Activity activity) {
        final android.view.Window window = activity.getWindow();
        final android.view.Window.Callback game = window.getCallback();
        window.setCallback((android.view.Window.Callback) java.lang.reflect.Proxy.newProxyInstance(GameButtons.class.getClassLoader(),
                new Class<?>[] {android.view.Window.Callback.class}, (proxy, method, a) -> {
            if (a != null && a.length == 1 && a[0] instanceof android.view.KeyEvent && method.getName().equals("dispatchKeyEvent")) {
                android.view.KeyEvent key = (android.view.KeyEvent) a[0];
                if (key.getKeyCode() == android.view.KeyEvent.KEYCODE_BACK && key.getAction() == android.view.KeyEvent.ACTION_UP && extras.getTag() != null | asked) {
                    asked = !asked;
                }
            } else if (asked && a != null && a.length == 1 && a[0] instanceof android.view.MotionEvent) {
                android.view.MotionEvent touch = (android.view.MotionEvent) a[0];
                float y = touch.getY() / window.getDecorView().getHeight();
                if (touch.getActionMasked() == android.view.MotionEvent.ACTION_UP && y > .62f && y < .8f) {
                    asked = false;
                }
            }
            try {
                return method.invoke(game, a);
            } catch (java.lang.reflect.InvocationTargetException e) {
                throw e.getCause();
            }
        }));
    }

    private static final String[] PACES = {"NORMAL SPEED", "SPEED  x1.4", "SPEED  x1.8", "SPEED  x2.1", "SPEED  x2.5"};

    private void changePace(int by) {
        pace = Math.max(0, Math.min(PACES.length - 1, pace + by));
        showPace(PACES[pace]);
    }

    private void showPace(String says) {
        speed.set("faster_" + pace, null);
        slower.set(pace == 0 ? "slower_off" : "slower_on", says);
    }

    /** Looks like the DAILY BONUS button, and sits above it. */
    private static View extrasButton(final Activity activity) {
        boolean wide = MySuits.wide(activity);          // then the menus are not stretched: same size and column as DAILY BONUS
        float u = Extras.unit(activity) * (wide ? 580 / 640f : 1);
        LinearLayout button = new LinearLayout(activity);
        button.setOrientation(LinearLayout.VERTICAL);
        button.setGravity(Gravity.CENTER);
        button.setBackground(new Extras.Stretch(Extras.picture(activity, "button_dark.png"), 16, u * .75f));
        ImageView icon = new ImageView(activity);
        icon.setImageBitmap(Extras.picture(activity, "suit.png"));
        button.addView(icon, new LinearLayout.LayoutParams(Math.round(50 * u), Math.round(42 * u)));
        TextView label = Extras.text(activity, "EXTRAS", 17, Color.WHITE);
        label.setGravity(Gravity.CENTER);
        button.addView(label);
        Extras.press(button, () -> Extras.show(activity, false, "", () -> ModMenu.restart(activity)));
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(Math.round((wide ? 160 : 181) * u), Math.round((wide ? 100 : 91) * u), Gravity.RIGHT | Gravity.TOP);
        p.rightMargin = Math.round((wide ? 28 : 8) * u);
        p.topMargin = Math.round((wide ? 186 : 176) * u);
        button.setAlpha(0);
        ((ViewGroup) activity.getWindow().getDecorView()).addView(button, p);
        return button;
    }

    /** Whose version this is, at the bottom of the home page between OPTIONS and PLAY. */
    private static TextView credit(Activity activity) {
        float u = Extras.unit(activity);
        TextView t = Extras.text(activity, "Game Updated by Tom Joe James", 17, Color.rgb(176, 232, 250));
        t.setGravity(Gravity.CENTER);
        t.setBackground(new Extras.Stretch(Extras.picture(activity, "caption.png"), 16, u * .5f));
        t.setPadding(Math.round(20 * u), Math.round(9 * u), Math.round(20 * u), Math.round(9 * u));
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        p.bottomMargin = Math.round(24 * u);
        t.setAlpha(0);
        t.setVisibility(View.GONE);
        ((ViewGroup) activity.getWindow().getDecorView()).addView(t, p);
        return t;
    }

    /** CLASSIC, BATTLE or FREE PLAY, beside TROPHIES. PLAY starts the one it shows. */
    private LinearLayout modeButton(final Activity activity) {
        boolean wide = MySuits.wide(activity);
        final float u = Extras.unit(activity) * (wide ? 580 / 640f : 1);
        final LinearLayout button = new LinearLayout(activity);
        button.setOrientation(LinearLayout.VERTICAL);
        button.setGravity(Gravity.CENTER);
        final TextView head = Extras.text(activity, "MODE", 14, Color.rgb(214, 244, 255));
        final TextView name = Extras.text(activity, "", 24, Color.WHITE);
        final TextView note = Extras.text(activity, "", 13, Color.rgb(214, 244, 255));
        for (TextView t : new TextView[] {head, name, note}) {
            t.setGravity(Gravity.CENTER);
            t.setPadding(0, Math.round(2.5f * u), 0, Math.round(2.5f * u));
            button.addView(t);
        }
        final Runnable look = () -> {
            name.setText(new String[] {"CLASSIC", "BATTLE", "FREE PLAY"}[playing]);
            int best = ModMenu.settings(activity).getInt("bestwave", 0);
            note.setText(playing == BATTLE ? best > 0 ? "Best: wave " + best : "Waves and bosses" : playing == FREE_PLAY ? "No enemies" : "Fly and fight");
            button.setBackground(new Extras.Stretch(Extras.picture(activity, "button_dark.png"), 16, u * .75f));
        };
        playing = ModMenu.settings(activity).getInt("mode", ModMenu.settings(activity).getBoolean("freeplay", false) ? FREE_PLAY : CLASSIC);
        modeLook = look;
        look.run();
        Extras.press(button, () -> {
            playing = (playing + 1) % 3;
            ModMenu.settings(activity).edit().putInt("mode", playing).apply();
            look.run();
            tell();
        });
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(Math.round((wide ? 180 : 181) * u), Math.round((wide ? 100 : 91) * u), Gravity.RIGHT | Gravity.TOP);
        p.rightMargin = Math.round((wide ? 200 : 197) * u);
        p.topMargin = Math.round((wide ? 410 : 176) * u);
        button.setAlpha(0);
        ((ViewGroup) activity.getWindow().getDecorView()).addView(button, p);
        return button;
    }

    /** A round button like the game's special weapon dial. Its name appears beside it for a moment when it changes. */
    private final class Dial {
        private static final float SIZE = 128, REACH = .40f;
        final FrameLayout box;
        private final ImageView picture;
        private final TextView name;
        private final Runnable hideName;

        Dial(final Activity activity, int place, int column, final Runnable change) {
            float u = Extras.unit(activity);
            int size = Math.round(SIZE * u);
            box = new FrameLayout(activity);
            name = Extras.text(activity, "", 19, Color.WHITE);
            name.setGravity(Gravity.CENTER_VERTICAL | Gravity.RIGHT);
            name.setAlpha(0);
            FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(Math.round(260 * u), -1, Gravity.LEFT);
            box.addView(name, p);
            hideName = () -> name.animate().alpha(0).setDuration(400);
            picture = new ImageView(activity);
            picture.setOnTouchListener((view, event) -> {
                int a = event.getActionMasked();
                if (a == MotionEvent.ACTION_DOWN) {
                    if (Math.hypot(event.getX() - size / 2f, event.getY() - size / 2f) > size * REACH) {
                        return false;               // outside the ring: this touch is for the game
                    }
                    view.animate().scaleX(.9f).scaleY(.9f).setDuration(60);
                    change.run();
                    tell();
                } else if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) {
                    view.animate().scaleX(1).scaleY(1).setDuration(120);
                }
                return true;
            });
            box.addView(picture, new FrameLayout.LayoutParams(size, size, Gravity.RIGHT));
            p = new FrameLayout.LayoutParams(Math.round(260 * u) + size, size, Gravity.RIGHT | Gravity.TOP);
            p.rightMargin = Math.round((8 + column * 112) * u);
            p.topMargin = Math.round((218 + place * 112) * u);
            box.setAlpha(0);
            box.setVisibility(View.GONE);
            ((ViewGroup) activity.getWindow().getDecorView()).addView(box, p);
        }

        void set(String look, String says) {
            picture.setImageBitmap(Extras.picture(box.getContext(), "dial_" + look + ".png"));
            if (says != null) {
                name.setText(says);
                name.animate().cancel();
                name.setAlpha(1);
                name.removeCallbacks(hideName);
                name.postDelayed(hideName, 1100);
            }
        }
    }

    @Override
    public void onActivityPaused(Activity activity) {
        if (shownOn == activity) {
            handler.removeCallbacks(tick);
            sleep(true);
            left |= (told & 15) == 1;
        }
    }

    private void sleep(boolean on) {
        if (jukebox != null) {
            jukebox.sleep(on);
        }
        if (suits != null) {
            suits.sleep(on);
        }
        if (voices != null) {
            voices.sleep(on);
        }
    }

    @Override
    public void onActivityDestroyed(Activity activity) {
        Extras.forget(activity);
        if (shownOn == activity) {
            shownOn = null;
            speed = slower = special = call = protocol = null;
            party = null;
            if (suits != null) {
                suits.close();
            }
            if (voices != null) {
                voices.close();
            }
            voices = null;
            commentary = null;
            if (jukebox != null) {
                jukebox.close();
            }
            suits = null;
            jukebox = null;
            extras = null;
            mode = null;
        }
    }

    @Override
    public void onActivityCreated(Activity activity, Bundle state) {
    }

    @Override
    public void onActivityStarted(Activity activity) {
    }

    @Override
    public void onActivityStopped(Activity activity) {
    }

    @Override
    public void onActivitySaveInstanceState(Activity activity, Bundle state) {
    }
}
