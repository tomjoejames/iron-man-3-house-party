package com.redmemories.im3;

import android.app.Activity;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.List;
import java.util.Locale;
import java.util.Random;

/**
 * The House Party Protocol in the battle mode: five armors fight beside him, each with its name and its health on the left edge
 * of the screen. Tapping one changes into it. What they do is in party.c, which also tells who is there and how they are.
 */
final class HouseParty {
    private static final int TEAM = 5, CALL = 6;
    private static final int CYAN = Color.rgb(96, 226, 255), GOLD = Color.rgb(255, 196, 84), RED = Color.rgb(255, 92, 80);

    private final Activity activity;
    private final Voices voices;            // or null
    private final List<String[]> names;     // of the suits: number, picture, name, as it is spoken
    private final LinearLayout list;
    private final Card[] cards = new Card[TEAM];
    private final TextView more;
    private int order, count, left, worn = -1;
    private boolean on, there;

    // what JARVIS and Tony talk about
    private static final int HANGAR = 1, FAREWELL = 3;                  // SHOW in party.c
    private static final int WEAK = 12;                                 // of 31: it smokes
    private final boolean[] replaced = new boolean[TEAM];               // the next suit in this place was sent for one that fell
    private final Random random = new Random();
    private int scene, strikes, reserve;
    private boolean sentHome, farewell, covered;
    private long began, chatted, struck, shielded, hurt;

    HouseParty(Activity activity, Voices voices, List<String[]> names) {
        this.activity = activity;
        this.voices = voices;
        this.names = names;
        float u = Extras.unit(activity);
        list = new LinearLayout(activity);
        list.setOrientation(LinearLayout.VERTICAL);
        for (int i = 0; i < TEAM; i++) {
            final int number = i + 1;
            cards[i] = new Card(u);
            Extras.press(cards[i], () -> order(number));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(Math.round(128 * u), Math.round(50 * u));
            p.bottomMargin = Math.round(6 * u);
            list.addView(cards[i], p);
        }
        more = Extras.text(activity, "", 12, Color.rgb(176, 232, 250));
        more.setPadding(Math.round(8 * u), Math.round(2 * u), 0, 0);
        list.addView(more);
        list.setAlpha(0);
        list.setVisibility(View.GONE);
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(-2, -2, Gravity.LEFT | Gravity.TOP);
        p.leftMargin = Math.round(16 * u);
        p.topMargin = Math.round(196 * u);           /* under the score */
        ((ViewGroup) activity.getWindow().getDecorView()).addView(list, p);
    }

    /** What was asked for last: a number, and a bit that makes every order a new one. 0 to 15 */
    int order() {
        return order;
    }

    private void order(int what) {
        count ^= 8;
        order = what | count;
    }

    /** The button. Says what happens, or null. */
    String press() {
        if (on || left == 0) {
            order(CALL);
            sentHome = on;
            return on ? "ARMORS, GO HOME" : "HOUSE PARTY PROTOCOL";
        }
        return "READY IN " + left * 2 + " s";
    }

    String look() {
        return on ? "party_on" : left == 0 ? "party" : "party_off";
    }

    /** Several times a second. who: six bits for each of the five, the suit's number + 1. health: five bits for each, and how many can still come. */
    void game(int screen, boolean shown, int news, int who, int health, int armor) {
        boolean was = on;
        on = (who >> 30 & 1) == 1;
        left = health >> 25 & 31;
        if (screen == 0 || screen == 4) {
            for (Card c : cards) {
                c.armor = 0;
            }
            on = there = covered = sentHome = farewell = false;
            java.util.Arrays.fill(replaced, false);
            worn = -1;
            scene = reserve = 0;
            strikes = news >> 20 & 7;
        } else if (screen == 1) {
            there = false;
            for (int i = 0; i < TEAM; i++) {
                int suit = who >> 6 * i & 63, now = health >> 5 * i & 31;
                there |= suit != 0;
                if (voices != null && suit != 0) {
                    watch(i, suit, now);
                }
                cards[i].set(suit, now);
            }
            if (voices != null) {
                talk(news, was, armor);
            }
            worn = armor;
            more.setText(on && left > 0 ? "+" + left + " STANDING BY" : "");
        }
        GameButtons.show(list, shown && there);
    }

    /** One of the places, before its card shows it: an armor falls, the next one comes. */
    private void watch(int place, int suit, int now) {
        Card card = cards[place];
        if (card.armor == suit && card.health > 0 && now == 0) {
            replaced[place] = true;
            voices.sound("fall");
            voices.report("down" + (suit - 1));
        } else if (card.armor != suit && now > 0 && replaced[place]) {
            replaced[place] = false;
            voices.report("send" + (suit - 1));
            if (random.nextInt(5) < 2) {
                voices.remark("lost", true);
            }
        } else if (card.armor == suit && card.health > WEAK && now > 0 && now <= WEAK && System.currentTimeMillis() - hurt > 25000 && voices.remark("hurt", false)) {
            hurt = System.currentTimeMillis();
        }
    }

    private void talk(int news, boolean was, int armor) {
        long time = System.currentTimeMillis();
        int now = news >> 24 & 3, fired = news >> 20 & 7;
        boolean cover = (news >> 23 & 1) == 1;
        if (now != scene) {
            voices.outdated();
            if (now == HANGAR) {
                voices.sound("party");
            } else if (now == FAREWELL) {
                voices.sound("fireworks");
                voices.remark("fireworks", true);
                sentHome = farewell = true;
            } else if (now != 0 && scene == 0) {
                voices.sound("swoop");
            }
            scene = now;
        }
        if (on && !was) {
            began = chatted = time;
            sentHome = farewell = false;
            voices.remark("party", true);
        } else if (!on && was) {
            java.util.Arrays.fill(replaced, false);
            if (!farewell) {
                voices.remark(sentHome ? "home" : "alone", true);
            }
        } else if (on && worn >= 0 && armor >= 0 && armor != worn) {
            voices.remark("swap", false);
        } else if (cover && !covered && time - shielded > 30000 && voices.remark("cover", !voices.speaking())) {
            shielded = time;
        } else if (on && fired != strikes && time - struck > 35000 && voices.remark("strike", !voices.speaking())) {
            struck = time;
        } else if (on && time - began > 25000 && time - chatted > 45000 && voices.remark("chat", false)) {
            chatted = time;
        } else if (!on && reserve > 0 && left == 0) {
            voices.remark("ready", false);
        }
        covered = cover;
        strikes = fired;
        reserve = on ? 0 : left;
    }

    private String name(int armor) {
        for (String[] s : names) {
            if (Integer.parseInt(s[0]) == armor) {
                return s[2].split(" - ")[0].replace("War Machine", "War Mach.").toUpperCase(Locale.ROOT);
            }
        }
        return "";
    }

    /** One of them. */
    private final class Card extends LinearLayout {
        int armor, health;                  // the suit's number + 1, 0 to 31
        private float drawn = 31;
        private final float u;
        private final TextView name;
        private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

        Card(float u) {
            super(activity);
            this.u = u;
            setBackground(new Extras.Stretch(Extras.picture(activity, "caption.png"), 16, u * .5f));
            setPadding(Math.round(12 * u), Math.round(8 * u), 0, 0);
            name = Extras.text(activity, "", 15, Color.WHITE);
            addView(name);
            setVisibility(INVISIBLE);
        }

        void set(int suit, int now) {
            if (suit != armor) {
                if (suit != 0) {
                    name.setText(name(suit - 1));
                    drawn = now;
                }
                armor = suit;
                setVisibility(suit != 0 ? VISIBLE : INVISIBLE);
                invalidate();
            } else if (now != health) {
                invalidate();
            }
            health = now;
        }

        @Override
        protected void dispatchDraw(Canvas c) {
            super.dispatchDraw(c);
            float l = 12 * u, r = getWidth() - 12 * u, t = getHeight() - 17 * u, b = t + 6 * u;
            paint.setColor(Color.argb(150, 8, 30, 46));
            c.drawRect(l, t, r, b, paint);
            if (Math.abs(drawn - health) > .2f) {
                drawn += (health - drawn) * .25f;
                postInvalidateOnAnimation();
            } else {
                drawn = health;
            }
            paint.setColor(health > 15 ? CYAN : health > 7 ? GOLD : RED);
            c.drawRect(l, t, l + (r - l) * drawn / 31, b, paint);
        }
    }
}
