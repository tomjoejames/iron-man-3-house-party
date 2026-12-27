package com.redmemories.im3;

import android.app.Activity;
import android.content.res.AssetFileDescriptor;
import android.graphics.Color;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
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
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

/**
 * The player's own songs in flight. Every flight opens with one from "start with", the others follow and blend into each other.
 * The pause menu shows what is playing, with buttons to skip and repeat. Songs and their levels: make_music.py.
 */
final class Jukebox {
    private static final int BLEND = 5000, SKIP = 900, LEAVE = 1200, STEP = 50;

    private static final class Song {
        String file, title;
        boolean opener;
        int start, end;
        float level;
    }

    /** One of the songs that can be heard at the same time while they blend. */
    private final class Deck {
        final Song song;
        final MediaPlayer player = new MediaPlayer();
        boolean ready, broken;
        float loud, change;         // 0..1, and how much it changes with each step

        Deck(Song song, int fadeIn) {
            this.song = song;
            change = STEP / (float) fadeIn;
            try (AssetFileDescriptor f = activity.getAssets().openFd("music/" + song.file)) {
                player.setDataSource(f.getFileDescriptor(), f.getStartOffset(), f.getLength());
                player.setVolume(0, 0);
                player.setOnPreparedListener(p -> {
                    ready = true;
                    if (song.start > 0) {
                        p.seekTo(song.start);
                    }
                    if (!asleep) {
                        p.start();
                    }
                });
                player.setOnErrorListener((p, what, extra) -> {
                    Log.w("IM3", "song " + song.title + ": " + what + " " + extra);
                    broken = true;
                    return true;
                });
                player.prepareAsync();
            } catch (IOException | IllegalStateException e) {
                Log.e("IM3", "song " + song.title, e);
                broken = true;
            }
        }

        void fadeOut(int time) {
            change = -STEP / (float) time;
        }
    }

    private final Activity activity;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final List<Song> songs = new ArrayList<>();
    private final List<Song> queue = new ArrayList<>();
    private final List<Deck> fading = new ArrayList<>();
    private final Random random = new Random();
    private Deck now;
    private Song lastOpener;
    private boolean playing, asleep, repeat, speaking, paused;
    private float volume = 1, quiet = 1;
    private int flight = -1, failures;
    private LinearLayout box;
    private TextView title, again;

    /** Without music it stays silent. */
    Jukebox(Activity activity, boolean withMusic) {
        this.activity = activity;
        if (!withMusic) {
            return;
        }
        try (BufferedReader in = new BufferedReader(new InputStreamReader(activity.getAssets().open("music/list.txt"), "UTF-8"))) {
            for (String line; (line = in.readLine()) != null; ) {
                String[] p = line.split("\t");
                if (p.length < 6) {
                    continue;
                }
                Song s = new Song();
                s.file = p[0];
                s.opener = p[1].equals("1");
                s.start = Integer.parseInt(p[2]);
                s.end = Integer.parseInt(p[3]);
                s.level = Float.parseFloat(p[4]);
                s.title = p[5];
                songs.add(s);
            }
        } catch (IOException e) {
            Log.w("IM3", "no songs", e);
        }
    }

    /** True while the game's own music has to be silent. */
    boolean isPlaying() {
        return playing;
    }

    /** What the game is doing, several times a second. screen: 0 no mission, 1 flying, 2 pause menu, 3 or 4 something else in a mission. */
    void game(int screen, int flightNumber, int volumePercent) {
        volume = volumePercent / 100f;
        paused = screen == 2;
        if (screen == 0) {
            flight = -1;
            stop();
        } else if (screen == 1 && flightNumber != flight && !songs.isEmpty()) {
            flight = flightNumber;
            begin();
        }
        if (playing && screen == 2 && box == null) {
            box = panel();
        }
        GameButtons.show(box, playing && screen == 2);
    }

    private void begin() {
        List<Song> openers = new ArrayList<>();
        for (Song s : songs) {
            if (s.opener && s != lastOpener) {
                openers.add(s);
            }
        }
        queue.clear();
        fillQueue(false);
        failures = 0;
        Song first = !openers.isEmpty() ? openers.get(random.nextInt(openers.size())) : lastOpener != null ? lastOpener : queue.remove(0);
        lastOpener = first;
        playing = true;
        play(first, 700, LEAVE);
        handler.removeCallbacks(step);
        handler.post(step);
    }

    private void fillQueue(boolean all) {
        for (Song s : songs) {
            if (all || !s.opener) {
                queue.add(s);
            }
        }
        if (queue.isEmpty()) {
            queue.addAll(songs);
        }
        Collections.shuffle(queue, random);
        if (now != null && queue.size() > 1 && queue.get(0) == now.song) {
            Collections.swap(queue, 0, queue.size() - 1);
        }
    }

    private Song next() {
        if (queue.isEmpty()) {
            fillQueue(true);
        }
        return queue.remove(0);
    }

    private void play(Song song, int fadeIn, int fadeOut) {
        if (now != null) {
            now.fadeOut(fadeOut);
            fading.add(now);
        }
        now = new Deck(song, fadeIn);
        Log.i("IM3", "song: " + song.title);
        showTitle();
    }

    private void stop() {
        if (playing) {
            playing = false;
            if (now != null) {
                now.fadeOut(LEAVE);
                fading.add(now);
                now = null;
            }
        }
    }

    void skip() {
        if (playing) {
            repeat = false;
            play(next(), SKIP, SKIP);
        }
    }

    /** A voice is speaking: turn the music down for a moment. */
    void speaking(boolean on) {
        speaking = on;
    }

    private final Runnable step = new Runnable() {
        @Override
        public void run() {
            float goal = (paused ? .7f : 1) * (speaking ? .22f : 1);
            quiet += Math.max(-.06f, Math.min(.04f, goal - quiet));
            if (now != null) {
                advance(now);
                if (now.broken) {
                    if (++failures > songs.size()) {
                        stop();
                    } else {
                        play(next(), SKIP, SKIP);
                    }
                } else if (now.ready && !asleep && now.player.getCurrentPosition() > now.song.end - BLEND) {
                    failures = 0;
                    play(repeat ? now.song : next(), BLEND, BLEND);
                }
            }
            for (int i = fading.size() - 1; i >= 0; i--) {
                Deck d = fading.get(i);
                advance(d);
                if (d.loud <= 0 || d.broken) {
                    d.player.release();
                    fading.remove(i);
                }
            }
            if (!asleep && (playing || !fading.isEmpty())) {
                handler.postDelayed(this, STEP);
            }
        }
    };

    private void advance(Deck d) {
        if (d.broken) {
            return;
        }
        if (d.ready || d.change < 0) {
            d.loud = Math.max(0, Math.min(1, d.loud + d.change));
        }
        if (d.ready) {
            float v = (float) Math.sin(d.loud * Math.PI / 2) * d.song.level * volume * quiet;      // two blending songs stay equally loud
            d.player.setVolume(v, v);
        }
    }

    /** The app is left or comes back. */
    void sleep(boolean on) {
        if (asleep == on) {
            return;
        }
        asleep = on;
        List<Deck> all = new ArrayList<>(fading);
        if (now != null) {
            all.add(now);
        }
        for (Deck d : all) {
            if (d.ready && !d.broken) {
                if (on) {
                    d.player.pause();
                } else {
                    d.player.start();
                }
            }
        }
        handler.removeCallbacks(step);
        if (!on) {
            handler.post(step);
        }
    }

    void close() {
        handler.removeCallbacks(step);
        for (Deck d : fading) {
            d.player.release();
        }
        fading.clear();
        if (now != null) {
            now.player.release();
            now = null;
        }
        playing = false;
        box = null;
    }

    // ---- in the pause menu

    private void showTitle() {
        if (box != null && now != null) {
            title.setText(now.song.title.toUpperCase(java.util.Locale.ROOT));
            again.setBackground(back(repeat));
        }
    }

    private Extras.Stretch back(boolean on) {
        return new Extras.Stretch(Extras.picture(activity, on ? "button_orange.png" : "button_dark.png"), 16, Extras.unit(activity) * .55f);
    }

    private LinearLayout panel() {
        float u = Extras.unit(activity);
        LinearLayout all = new LinearLayout(activity);
        all.setGravity(Gravity.CENTER_VERTICAL);
        all.setPadding(Math.round(20 * u), 0, Math.round(10 * u), 0);
        all.setBackground(new Extras.Stretch(Extras.picture(activity, "row.png"), 40, u * .62f));
        all.setClickable(true);
        LinearLayout words = new LinearLayout(activity);
        words.setOrientation(LinearLayout.VERTICAL);
        words.addView(Extras.text(activity, "JUKEBOX", 14, Color.rgb(176, 232, 250)));
        title = Extras.text(activity, "", 20, Color.WHITE);
        title.setSingleLine();
        title.setEllipsize(TextUtils.TruncateAt.END);
        title.setPadding(0, Math.round(4 * u), 0, 0);
        words.addView(title);
        all.addView(words, new LinearLayout.LayoutParams(0, -2, 1));
        again = button("REPEAT", () -> {
            repeat = !repeat;
            showTitle();
        });
        all.addView(again, size(u));
        all.addView(button("SKIP", this::skip), size(u));
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(Math.round(700 * u), Math.round(66 * u), Gravity.CENTER_HORIZONTAL | Gravity.BOTTOM);
        p.bottomMargin = Math.round(12 * u);       // the pause menu leaves this strip free
        all.setAlpha(0);
        all.setVisibility(View.GONE);
        ((ViewGroup) activity.getWindow().getDecorView()).addView(all, p);
        box = all;
        showTitle();
        return all;
    }

    private TextView button(String label, Runnable action) {
        TextView t = Extras.text(activity, label, 17, Color.WHITE);
        t.setGravity(Gravity.CENTER);
        t.setBackground(back(false));
        Extras.press(t, action);
        return t;
    }

    private static LinearLayout.LayoutParams size(float u) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(Math.round(104 * u), Math.round(48 * u));
        p.leftMargin = Math.round(8 * u);
        return p;
    }
}
