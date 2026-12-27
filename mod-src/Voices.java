package com.redmemories.im3;

import android.app.Activity;
import android.content.SharedPreferences;
import android.content.res.AssetFileDescriptor;
import android.graphics.Color;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Tony and JARVIS: one line after the other, each with its caption for exactly as long as it is heard. What they say is in
 * dialogue.txt, by occasion. A conversation with Tony in it is heard once while the app runs, then not again until it is started anew, and
 * even then those heard longest ago come first; what JARVIS reports alone may come again when nothing else is left. Clips: make_voice.py.
 */
final class Voices {
    private static final int HUSH = 280, REST = 5000, LINGER = 450;     // ms: the game goes quiet, between two remarks, a caption after its line

    private final Activity activity;
    private final Jukebox music;
    private final boolean chatty, withCaptions;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Map<String, String[]> captions = new HashMap<>();                 // clip: who, words
    private final Map<String, List<String[]>> talks = new HashMap<>();              // occasion: conversations, each a row of clips
    private static final Set<String> SAID = new HashSet<>();                        // since the app was started
    private final SharedPreferences heard;                                          // conversation: when it was heard last, as a running number
    private final ArrayDeque<String> lines = new ArrayDeque<>();
    private final Map<String, Runnable> cues = new HashMap<>();                     // what happens when a clip begins
    private MediaPlayer voice, sound;
    private boolean waiting, asleep, held;                 // a line is about to start; the app is away; the game's own characters speak
    private long quietSince;
    private LinearLayout caption;
    private TextView name, words;
    private boolean raised;

    Voices(Activity activity, Jukebox music, boolean chatty, boolean withCaptions) {
        this.activity = activity;
        this.music = music;
        this.chatty = chatty;
        this.withCaptions = withCaptions;
        heard = activity.getSharedPreferences("heard", 0);
        for (String[] p : table("voice/captions.txt")) {
            if (p.length == 3) {
                captions.put(p[0], new String[] {p[1], p[2]});
            }
        }
        for (String[] p : table("voice/dialogue.txt")) {
            if (!talks.containsKey(p[0])) {
                talks.put(p[0], new ArrayList<>());
            }
            talks.get(p[0]).add(java.util.Arrays.copyOfRange(p, 1, p.length));
        }
    }

    private List<String[]> table(String file) {
        List<String[]> rows = new ArrayList<>();
        try (BufferedReader in = new BufferedReader(new InputStreamReader(activity.getAssets().open(file), "UTF-8"))) {
            for (String line; (line = in.readLine()) != null; ) {
                rows.add(line.split("\t"));
            }
        } catch (IOException e) {
            Log.e("IM3", file, e);
        }
        return rows;
    }

    /** The game turns its own sounds down meanwhile. */
    boolean speaking() {
        return voice != null || waiting;
    }

    /** One clip after whatever is being said. begins: runs when it is heard. Without a sound it runs all the same. */
    void say(String clip, Runnable begins) {
        if (asleep) {
            if (begins != null) {
                begins.run();
            }
            return;
        }
        if (begins != null) {
            cues.put(clip, begins);
        }
        lines.add(clip);
        start();
    }

    /** A remark about what is happening. If they are talking already or just have, only an important one is made. */
    boolean remark(String occasion, boolean important) {
        if (!chatty || asleep || !talks.containsKey(occasion) || !important && (speaking() || held || System.currentTimeMillis() - quietSince < REST)) {
            return false;
        }
        return talk(occasion);
    }

    /** Reports what just happened, if they are not far behind already. */
    boolean report(String clip) {
        if (!chatty || asleep || lines.size() > 1) {
            return false;
        }
        say(clip, null);
        return true;
    }

    /** Reports that are not heard yet are no longer news. */
    void outdated() {
        for (java.util.Iterator<String> i = lines.iterator(); i.hasNext(); ) {
            String clip = i.next();
            if (clip.startsWith("down") || clip.startsWith("send")) {
                i.remove();
            }
        }
    }

    /** The same even if remarks are switched off. False if there is nothing left to say. */
    boolean talk(String occasion) {
        String[] next = next(occasion);
        if (next == null) {
            return false;
        }
        String id = String.join("+", next);
        SAID.add(id);
        int now = heard.getInt("count", 0) + 1;
        heard.edit().putInt("count", now).putInt(id, now).apply();
        Collections.addAll(lines, next);
        start();
        return true;
    }

    private String[] next(String occasion) {
        if (!talks.containsKey(occasion)) {
            return null;
        }
        List<String[]> all = new ArrayList<>(talks.get(occasion));
        Collections.shuffle(all);
        String[] best = null;
        int longest = Integer.MAX_VALUE;
        for (int round = 0; round < 2 && best == null; round++) {
            for (String[] talk : all) {
                String id = String.join("+", talk);
                int when = heard.getInt(id, 0);
                if (when < longest && (!SAID.contains(id) || round == 1 && !withTony(talk))) {
                    longest = when;
                    best = talk;
                }
            }
        }
        return best;
    }

    private boolean withTony(String[] talk) {
        for (String clip : talk) {
            String[] c = captions.get(clip);
            if (c != null && c[0].equals("T")) {
                return true;
            }
        }
        return false;
    }

    /** A boss is talking: they wait until he is done. */
    void hold(boolean on) {
        if (held != on) {
            held = on;
            if (!on) {
                start();
            }
        }
    }

    private void start() {
        if (!speaking() && !held && !lines.isEmpty()) {
            waiting = true;
            music.speaking(true);
            handler.postDelayed(this::speak, HUSH);
        }
    }

    private void speak() {
        waiting = false;
        String line = held ? null : lines.poll();
        music.speaking(line != null);
        if (line == null) {
            quietSince = System.currentTimeMillis();
            return;
        }
        Runnable begins = cues.remove(line);
        if (begins != null) {
            begins.run();
        }
        voice = open(line, () -> {
            release(voice);
            voice = null;
            handler.postDelayed(hideCaption, LINGER);
            speak();
        });
        if (voice == null) {
            speak();
        } else {
            android.util.Log.i("IM3", "says " + line);
            showCaption(captions.get(line));
        }
    }

    /** A sound beside the voices, instead of the last one. */
    void sound(String clip) {
        release(sound);
        sound = asleep ? null : open(clip, null);
        if (sound != null) {
            android.util.Log.i("IM3", "sound " + clip);
        }
    }

    private MediaPlayer open(String clip, Runnable whenDone) {
        MediaPlayer p = new MediaPlayer();
        try (AssetFileDescriptor f = activity.getAssets().openFd("voice/" + clip + ".m4a")) {
            p.setDataSource(f.getFileDescriptor(), f.getStartOffset(), f.getLength());
            p.prepare();
            if (whenDone != null) {
                p.setOnCompletionListener(x -> whenDone.run());
            }
            p.start();
            return p;
        } catch (IOException | IllegalStateException e) {
            Log.w("IM3", "voice " + clip, e);
            p.release();
            return null;
        }
    }

    private static void release(MediaPlayer p) {
        if (p != null) {
            p.release();
        }
    }

    /** The flight is over: nothing more is said, but the line that is being spoken ends. */
    void forget() {
        lines.clear();
        cues.clear();
        held = false;
        if (waiting) {
            waiting = false;
            handler.removeCallbacksAndMessages(null);
            handler.postDelayed(hideCaption, LINGER);
            music.speaking(false);
        }
    }

    void sleep(boolean on) {
        if (asleep != on) {
            asleep = on;
            if (on) {
                List<Runnable> left = new ArrayList<>(cues.values());
                forget();
                for (Runnable r : left) {
                    r.run();
                }
                release(voice);
                release(sound);
                voice = sound = null;
                music.speaking(false);
                handler.removeCallbacksAndMessages(null);
                hideCaption.run();
            }
        }
    }

    void close() {
        sleep(true);
        caption = null;
    }

    // ---- the caption, at the bottom in the middle, between the buttons

    private final Runnable hideCaption = () -> GameButtons.show(caption, false);

    /** Something else is at the bottom now. */
    void raise(boolean on) {
        if (raised != on) {
            raised = on;
            if (caption != null) {
                caption.animate().translationY(on ? -88 * Extras.unit(activity) : 0).setDuration(180);
            }
        }
    }

    private void showCaption(String[] c) {
        handler.removeCallbacks(hideCaption);
        if (!withCaptions || c == null) {
            return;
        }
        if (caption == null) {
            float u = Extras.unit(activity);
            caption = new LinearLayout(activity);
            caption.setOrientation(LinearLayout.HORIZONTAL);
            caption.setGravity(Gravity.CENTER_VERTICAL);
            caption.setBackground(new Extras.Stretch(Extras.picture(activity, "caption.png"), 16, u * .6f));
            caption.setPadding(Math.round(16 * u), Math.round(9 * u), Math.round(18 * u), Math.round(9 * u));
            name = Extras.text(activity, "", 14, Color.WHITE);
            name.setPadding(0, 0, Math.round(12 * u), 0);
            words = Extras.text(activity, "", 20, Color.WHITE);
            words.setMaxWidth(Math.round(560 * u));
            words.setLineSpacing(4 * u, 1);
            caption.addView(name);
            caption.addView(words);
            FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
            p.bottomMargin = Math.round(20 * u);
            caption.setAlpha(0);
            caption.setVisibility(View.GONE);
            caption.setTranslationY(raised ? -88 * u : 0);
            ((ViewGroup) activity.getWindow().getDecorView()).addView(caption, p);
        }
        boolean tony = c[0].equals("T");
        name.setText(tony ? "TONY" : "JARVIS");
        name.setTextColor(tony ? Color.rgb(255, 196, 84) : Color.rgb(96, 226, 255));
        words.setText(c[1]);
        GameButtons.show(caption, true);
    }
}
