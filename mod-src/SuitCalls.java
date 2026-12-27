package com.redmemories.im3;

import android.app.Activity;
import android.graphics.Color;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * Another suit in the middle of a flight. Tony calls it, JARVIS answers, it leaves its hangar and flies next to him until the
 * two change places (companion.c). The white Mark 39 comes by itself before Space, and the suit from before returns
 * afterwards, both without the hangar. Suits: armors.txt, spoken lines: make_voice.py.
 */
final class SuitCalls {
    private static final int SPACE = 6, WHITE = 10, OPEN_FOR = 6000;        // the map after next + 1, armors
    private static final int GIVE_UP = 25000, HANGAR = 5;     // ms, a screen

    private static final Set<Integer> CALLED = new HashSet<>();             // since the app was started

    private final Activity activity;
    private final Voices voices;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final List<String[]> suits = new ArrayList<>();                 // number, picture, name, as it is spoken
    private Runnable after;                 // what the game does once the line has begun
    private HorizontalScrollView list;
    private LinearLayout cards;
    private int worn = -1, wanted = -1, before = -1, nextMap, count, shown;
    private long wantedSince;
    private boolean asleep, whiteByItself, quick, close;

    SuitCalls(Activity activity, Voices voices) {
        this.activity = activity;
        this.voices = voices;
        try (BufferedReader in = new BufferedReader(new InputStreamReader(activity.getAssets().open("suits/armors.txt"), "UTF-8"))) {
            for (String line; (line = in.readLine()) != null; ) {
                String[] p = line.split("\t");
                if (p.length == 4) {
                    suits.add(p);
                }
            }
        } catch (IOException e) {
            Log.e("IM3", "suits", e);
        }
    }

    List<String[]> names() {
        return suits;
    }

    /** The two suits are closing in on each other: no buttons over it. */
    boolean closing() {
        return close;
    }

    /** The suit the game should put on: its number + 1, + 64 without the hangar, and above it a counter so that every call is a new one. 0 if none. */
    int request() {
        return wanted < 0 ? 0 : wanted + 1 | (quick ? 0x40 : 0) | (count & 0x3f) << 7;
    }

    /** What the game is doing, several times a second. next: the map that comes next + 1, only while it changes. closing: the energy gathers. */
    void game(int screen, int next, int armor, boolean closing) {
        if (closing && !close && screen == 1) {
            voices.sound("suitup");
        }
        close = closing;
        if (screen == 1 && shown == HANGAR && wanted >= 0) {
            voices.sound("swoop");
        }
        shown = screen;
        if (screen == 0 || screen == 4) {
            wanted = before = -1;
            nextMap = 0;
            whiteByItself = false;
            after = null;
            handler.removeCallbacksAndMessages(null);
        }
        if (screen != 1) {
            hideList();
            wantedSince = System.currentTimeMillis();       // no patience is lost in the pause menu
        }
        if (armor >= 0 && armor != worn) {
            boolean called = armor == wanted;
            worn = armor;
            if (called && screen != 0) {
                wanted = -1;
                handler.postDelayed(() -> {             // the armor has closed
                    if (!voices.talk("arrive_" + armor)) {
                        voices.talk("arrive");
                    }
                }, 900);
            }
        } else if (wanted >= 0 && System.currentTimeMillis() - wantedSince > GIVE_UP) {
            wanted = -1;
        }
        if (screen == 1 && next != nextMap) {
            nextMap = next;
            if (next == SPACE && worn != WHITE) {
                before = wanted >= 0 ? wanted : worn;       // one that is still on its way counts
                whiteByItself = true;
                voices.talk("space");
                handler.postDelayed(() -> order(WHITE, true), 2000);
            } else if (next != 0 && next != SPACE && whiteByItself) {
                whiteByItself = false;
                if (worn == WHITE && before >= 0) {
                    final int back = before;
                    voices.talk("back");
                    handler.postDelayed(() -> order(back, true), 1500);
                }
            }
        }
    }

    private void call(String[] suit) {
        hideList();
        final int number = Integer.parseInt(suit[0]);
        if (number == worn || wanted >= 0 || after != null) {
            return;
        }
        whiteByItself = false;
        after = () -> order(number, false);
        if (CALLED.add(number)) {                   // Tony says it once, later JARVIS knows what he wants
            voices.say("call" + number, null);
        }
        voices.say("in" + number, this::go);
        handler.postDelayed(this::go, 4000);        // even if there is no sound
    }

    private void go() {
        Runnable now = after;
        after = null;
        if (now != null) {
            now.run();
        }
    }

    private void order(int number, boolean withoutHangar) {
        if (number == worn) {
            return;
        }
        quick = withoutHangar;
        wanted = number;
        wantedSince = System.currentTimeMillis();
        count++;
        if (!withoutHangar) {
            handler.postDelayed(() -> {
                if (wanted == number) {
                    voices.sound("launch");
                }
            }, 350);
        } else {
            handler.postDelayed(() -> {
                if (wanted == number && !close) {
                    voices.sound("swoop");
                }
            }, 300);
        }
    }

    void sleep(boolean on) {
        if (asleep != on) {
            asleep = on;
            if (on) {
                go();
                hideList();
            }
        }
    }

    void close() {
        sleep(true);
        handler.removeCallbacksAndMessages(null);
        list = null;
    }

    // ---- the row of suits to choose from

    private final Runnable hide = this::hideList;

    private void hideList() {
        handler.removeCallbacks(hide);
        GameButtons.show(list, false);
        voices.raise(false);
    }

    void toggleList() {
        if (list != null && list.getTag() != null) {
            hideList();
            return;
        }
        if (list == null) {
            list = build();
        }
        int at = 0;
        for (int i = 0; i < suits.size(); i++) {
            boolean on = Integer.parseInt(suits.get(i)[0]) == worn;
            cards.getChildAt(i).setBackground(new Extras.Stretch(Extras.picture(activity, on ? "button_orange.png" : "button_dark.png"), 16, Extras.unit(activity) * .6f));
            if (on) {
                at = i;
            }
        }
        final int first = Math.max(0, at - 2);
        list.post(() -> list.smoothScrollTo(cards.getChildAt(first).getLeft(), 0));
        GameButtons.show(list, true);
        voices.raise(true);
        handler.removeCallbacks(hide);
        handler.postDelayed(hide, OPEN_FOR);
    }

    private HorizontalScrollView build() {
        float u = Extras.unit(activity);
        HorizontalScrollView scroll = new HorizontalScrollView(activity);
        scroll.setHorizontalScrollBarEnabled(false);
        scroll.setHorizontalFadingEdgeEnabled(true);
        scroll.setFadingEdgeLength(Math.round(40 * u));
        scroll.setOnTouchListener((v, e) -> {
            handler.removeCallbacks(hide);
            if (e.getActionMasked() == MotionEvent.ACTION_UP || e.getActionMasked() == MotionEvent.ACTION_CANCEL) {
                handler.postDelayed(hide, OPEN_FOR);
            }
            return false;
        });
        cards = new LinearLayout(activity);
        for (final String[] s : suits) {
            int dash = s[2].indexOf(" - ");
            LinearLayout card = new LinearLayout(activity);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setGravity(Gravity.CENTER);
            TextView name = Extras.text(activity, (dash < 0 ? s[2] : s[2].substring(0, dash)).toUpperCase(Locale.ROOT), s[2].length() > 12 && dash < 0 ? 15 : 20, Color.WHITE);
            name.setGravity(Gravity.CENTER);
            card.addView(name);
            if (dash >= 0) {
                TextView nick = Extras.text(activity, s[2].substring(dash + 3), 13, Color.rgb(176, 232, 250));
                nick.setGravity(Gravity.CENTER);
                nick.setPadding(0, Math.round(5 * u), 0, 0);
                card.addView(nick);
            }
            Extras.press(card, () -> call(s));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(Math.round(146 * u), Math.round(72 * u));
            p.rightMargin = Math.round(8 * u);
            cards.addView(card, p);
        }
        scroll.addView(cards);
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(-1, Math.round(72 * u), Gravity.BOTTOM);
        p.leftMargin = Math.round(40 * u);
        p.rightMargin = Math.round(150 * u);
        p.bottomMargin = Math.round(16 * u);
        scroll.setAlpha(0);
        scroll.setVisibility(View.GONE);
        ((ViewGroup) activity.getWindow().getDecorView()).addView(scroll, p);
        return scroll;
    }
}
