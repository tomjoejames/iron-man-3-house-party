package com.redmemories.im3;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.TextView;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.FileWriter;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;

/** Prepares the chosen extras while the app opens. The app calls show() before the game starts. */
public final class ModMenu {
    static final String SPEED = "speed", WEAPONS = "weapons", MAPS = "maps", SHARP = "sharp", SMOOTH = "smooth", EFFECTS = "effects", INTRO = "intro", MUSIC = "music", SUITS = "suitcalls", VOICES = "voices", CAPTIONS = "captions";
    /** name, title, description, game functions that run from our changed copy, tab */
    static final String[][] MODS = {
        {"twohands", "Two-handed attacks", "Left side fires the left hand, right side the right hand", "4c2a10 4c2cb8 4c2e80 4c3044 4ae314 4bc704 4c54f8 82c9a4 82e5a0", "GAMEPLAY"},
        {SPEED, "Speed control", "+ and - in missions: fly up to 2.5 times as fast while enemies slow down", "9a5208 4c54f8 4dd4f0 62cb60 4a2548 82c9a4 82e5a0", "FLIGHT"},
        {WEAPONS, "All special weapons", "Choose rockets, unibeam, freeze or shield with any suit", "9a5208 4c54f8 6f06c0 407cd4 6153c8 6213a4 82c9a4 82e5a0", "GAMEPLAY"},
        {"specials", "Fast specials", "The special weapon recharges 10 times faster", "4a3164", "GAMEPLAY"},
        {MAPS, "World tour", "One flight through all six locations, at least a minute in each", "4c58ac 3af570 5e05d0 5d65a8 5fe5f8 6007c0 600fe4 601538 65074c 5d6114 6bacd0 82c9a4 82e5a0", "FLIGHT"},
        {MUSIC, "Flight soundtrack", "Your own songs, with a jukebox in the pause menu", "", "FLIGHT"},
        {SUITS, "Suit calls", "Change suits in flight. Mark 39 comes by itself for Space", "4c54f8 5d13a4", "FLIGHT"},
        {VOICES, "Tony and JARVIS", "They comment on the flight, on bosses and on damage", "", "FLIGHT"},
        {CAPTIONS, "Captions", "Everything they say also appears at the bottom of the screen", "", "FLIGHT"},
        {"god", "Invincible", "Enemies and obstacles do no damage", "4a1d34", "GAMEPLAY"},
        {"money", "Unlimited money", "Both currencies stay full and spending is free", "5a2240 5a2560 5a23dc 5a2708", "UNLOCKS"},
        {"armor", "All armors", "You own every armor, built and ready to wear", "5d1bc4 5d13fc 5f4acc", "UNLOCKS"},
        {"places", "All locations", "Every location is open", "5ce6f8", "UNLOCKS"},
        {"fast", "Instant building", "Building, upgrades and repairs take 1 second", "5d1818 5d15c4 5d1844", "UNLOCKS"},
        {EFFECTS, "Cinematic effects", "Rushing clouds, glowing light and speed blur", "", "PICTURE"},
        {SMOOTH, "Smooth edges", "Softens jagged edges and the colours of the sky", "", "PICTURE"},
        {SHARP, "Full sharpness", "The sharpest picture whenever nothing much is going on", "538688", "PICTURE"},
        {"steady", "Steady frame rate", "Big fights get a softer picture instead of stutter", "43e814", "PICTURE"},
        {"tutorial", "Skip the tutorial", "Start straight in the full game, with no tips", "5de0fc", "START"},
        {INTRO, "Short intro", "Only the Iron Man 3 picture when the game opens", "3d9da0 3e02dc 82c9a4 82e5a0", "START"},
        {"norate", "No rating pop-up", "The game no longer asks whether you enjoy it", "3ef3dc", "START"}};
    /** Always on: calls to Android methods the game never looked up, the dead Google+ button, and what tells GameButtons about missions. */
    private static final String FIXES = "5bbb2c 3b65bc 3c79a8 4ed688 467034 45f914 45f920 45f950 45fb6c 472e08 4d2810 87d930 87e280 822ddc 82372c 728eb0 cd88c4 55c730 a22fc0 d4a178 963238 dc5df4 dc625c a99070 a99bd8 77b9ac cd9d88 99cc18 a7cce0 c8ea5c e87f58 7a47a0 6281cc 6ef1f8 3ea5f8 3d0dc4 3d1924 3c2db0 3b7c04 47c314 3a4b50 3a4b84 3a4bb8 3a4bec 3a4c20 3a550c 3a5540 3a7298 3a72cc 9a6ea8 bdb60c 57e158 5350c0 5cdc08 601538 67dce8 5330b0 8242d8 4cb4dc 669df8 6694a4 66964c 4dd4f0 64c01c 64da58 661678 689900 82c9a4 82e5a0 5d5314";
    /** Off until somebody wants them. */
    private static final Set<String> UNFAIR = new java.util.HashSet<>(Arrays.asList("god", "specials", WEAPONS, "money", "armor", "places", "fast"));
    private static boolean started, restarting;

    private ModMenu() {
    }

    static SharedPreferences settings(Activity activity) {
        return activity.getSharedPreferences("mod", 0);
    }

    static boolean isOn(Activity activity, String name) {
        return settings(activity).getBoolean(name, !UNFAIR.contains(name));
    }

    static void save(Activity activity, Map<String, Boolean> values) {
        SharedPreferences.Editor e = settings(activity).edit();
        for (Map.Entry<String, Boolean> v : values.entrySet()) {
            e.putBoolean(v.getKey(), v.getValue());
        }
        e.commit();
    }

    /** Returns true if this screen is ours for now, false to go on to the game. */
    public static boolean show(final Activity activity) {
        if (restarting) {
            reopen(activity);
            return true;
        }
        if (started) {
            return false;
        }
        if (!settings(activity).getBoolean("fair", false)) {      // versions before this one had them on: off once, then as chosen
            SharedPreferences.Editor e = settings(activity).edit().putBoolean("fair", true);
            for (String name : UNFAIR) {
                e.remove(name);
            }
            e.commit();
        }
        int failed = settings(activity).getInt("unfinished", 0);
        if (failed >= 3) {          // never got as far as the main menu, so offer the switches here
            wholeScreen(activity);
            activity.getWindow().getDecorView().post(() -> Extras.show(activity, true, "The game did not open properly the last few times. Try turning something off.", () -> {
                settings(activity).edit().putInt("unfinished", 0).commit();
                activity.recreate();
            }));
            return true;
        }
        settings(activity).edit().putInt("unfinished", failed + 1).commit();
        try {
            long t = System.currentTimeMillis();
            prepare(activity);
            Log.i("IM3", "extras ready in " + (System.currentTimeMillis() - t) + " ms");
        } catch (IOException e) {
            Log.e("IM3", "extras: cannot save", e);
        }
        installButtons(activity);
        started = true;
        return false;
    }

    /** Does nothing if they are there already. */
    static void installButtons(Activity activity) {
        GameButtons.install(activity.getApplication(), isOn(activity, SPEED), isOn(activity, WEAPONS), isOn(activity, INTRO), isOn(activity, MUSIC), isOn(activity, SUITS));
    }

    static void reachedMainMenu(Activity activity) {
        if (settings(activity).getInt("unfinished", 0) != 0) {
            settings(activity).edit().putInt("unfinished", 0).apply();
        }
    }

    private static void prepare(Activity activity) throws IOException {
        File folder = activity.getExternalFilesDir(null);
        if (folder == null) {
            throw new IOException("storage unavailable");
        }
        Set<String> changed = new LinkedHashSet<>(Arrays.asList(FIXES.split(" ")));
        for (String[] m : MODS) {
            if (isOn(activity, m[0]) && !m[3].isEmpty()) {
                changed.addAll(Arrays.asList(m[3].split(" ")));
            }
        }
        if (isOn(activity, MAPS)) {
            copyMaps(activity);
        }
        MySuits.writePak(activity, isOn(activity, SMOOTH), isOn(activity, SHARP), isOn(activity, EFFECTS));
        StringBuilder list = new StringBuilder();
        for (String address : changed) {
            list.append(address).append('\n');
        }
        try (FileWriter out = new FileWriter(new File(folder, "aot_skip.txt"))) {
            out.write(list.toString());
        }
    }

    /** The game reads the extras only when it starts. Pause it first, so that it saves, then open the app again. */
    static void restart(Activity game) {
        restarting = true;
        settings(game).edit().putInt("unfinished", 0).commit();
        game.startActivity(new Intent().setClassName(game, "com.redmemories.im3.SetupActivity"));
    }

    /** The setup window comes without what the game's own window does about the system bars and the camera's corner. */
    private static void wholeScreen(Activity activity) {
        activity.getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams window = activity.getWindow().getAttributes();
            window.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            activity.getWindow().setAttributes(window);
        }
    }

    private static void reopen(final Activity activity) {
        FrameLayout screen = new FrameLayout(activity);
        ImageView back = new ImageView(activity);
        back.setImageBitmap(Extras.picture(activity, "back.jpg"));
        back.setScaleType(ImageView.ScaleType.CENTER_CROP);
        screen.addView(back, new FrameLayout.LayoutParams(-1, -1));
        TextView words = Extras.text(activity, "GETTING READY...", 28, Color.WHITE);
        screen.addView(words, new FrameLayout.LayoutParams(-2, -2, Gravity.CENTER));
        wholeScreen(activity);
        activity.setContentView(screen);
        new Handler(Looper.getMainLooper()).postDelayed(() -> {
            Intent again = activity.getPackageManager().getLaunchIntentForPackage(activity.getPackageName());
            activity.startActivity(Intent.makeRestartActivityTask(again.getComponent()));
            Runtime.getRuntime().exit(0);
        }, 1500);
    }

    /** The game opens the maps as plain files, so put them next to its settings. */
    private static void copyMaps(Activity activity) throws IOException {
        File folder = activity.getExternalFilesDir("maps");
        if (folder == null) {
            throw new IOException("storage unavailable");
        }
        byte[] buffer = new byte[1 << 16];
        for (int i = 0; i < 6; i++) {
            try (InputStream in = activity.getAssets().open("maps/map" + i + ".lvc");
                 OutputStream out = new FileOutputStream(new File(folder, "map" + i + ".lvc"))) {
                for (int n; (n = in.read(buffer)) > 0; ) {
                    out.write(buffer, 0, n);
                }
            }
        }
    }
}
