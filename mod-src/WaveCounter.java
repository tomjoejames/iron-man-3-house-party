package com.redmemories.im3;

import android.app.Activity;
import android.graphics.Color;
import android.view.Gravity;
import android.view.ViewGroup;
import android.view.animation.DecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/** The battle mode: which wave it is, beside the pause button, and a big line when one begins or is over. See battle_news() in battle.c. */
final class WaveCounter {
    private static final int RESTING = 1, FIGHTING = 2, AGAINST_BOSS = 3, CYAN = Color.rgb(96, 226, 255), GOLD = Color.rgb(255, 196, 84);

    private final Activity activity;
    private final LinearLayout box;
    private final TextView number, left, line;
    private int phase, wave;

    WaveCounter(Activity activity) {
        this.activity = activity;
        float u = Extras.unit(activity);
        ViewGroup all = (ViewGroup) activity.getWindow().getDecorView();
        box = new LinearLayout(activity);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER_HORIZONTAL);
        box.setBackground(new Extras.Stretch(Extras.picture(activity, "caption.png"), 16, u * .6f));
        box.setPadding(Math.round(22 * u), Math.round(9 * u), Math.round(22 * u), Math.round(9 * u));
        number = Extras.text(activity, "", 21, Color.WHITE);
        left = Extras.text(activity, "", 12, CYAN);
        left.setPadding(0, Math.round(4 * u), 0, 0);
        box.addView(number);
        box.addView(left);
        box.setAlpha(0);
        box.setVisibility(LinearLayout.GONE);
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.LEFT);
        p.topMargin = Math.round(14 * u);
        p.leftMargin = Math.round(168 * u);          /* beside the pause button; trophies are announced in the middle */
        all.addView(box, p);
        line = Extras.text(activity, "", 46, Color.WHITE);
        line.setAlpha(0);
        FrameLayout.LayoutParams q = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.CENTER_HORIZONTAL);
        q.topMargin = Math.round(120 * u);
        all.addView(line, q);
    }

    /** Several times a second. true: a new record. */
    boolean game(int screen, int news) {
        int before = phase, now = news >> 8 & 3, foes = news >> 14 & 31, toCome = news >> 10 & 15;
        boolean record = false;
        phase = now;
        if ((news & 255) > 0) {
            wave = news & 255;
        }
        if (now != before && screen == 1) {
            if (now == FIGHTING) {
                say("WAVE " + wave, Color.WHITE);
            } else if (now == AGAINST_BOSS) {
                say("BOSS BATTLE", GOLD);
            } else if (now == RESTING && before > RESTING) {
                say(before == AGAINST_BOSS ? "BOSS DEFEATED" : "WAVE CLEARED", CYAN);
                if (wave > ModMenu.settings(activity).getInt("bestwave", 0)) {
                    ModMenu.settings(activity).edit().putInt("bestwave", wave).apply();
                    record = true;
                }
            }
        }
        /* a boss has his own bar there */
        GameButtons.show(box, screen == 1 && wave > 0 && now != AGAINST_BOSS && now != 0);
        number.setText("WAVE " + wave);
        left.setText(now == RESTING ? "Get ready" : toCome > 0 ? "More incoming" : foes == 1 ? "1 enemy left" : foes > 1 ? foes + " enemies left" : "Area clear");
        return record;
    }

    private void say(String words, int colour) {
        line.setText(words);
        line.setTextColor(colour);
        line.animate().cancel();
        line.setAlpha(0);
        line.setScaleX(1.35f);
        line.setScaleY(1.35f);
        line.animate().alpha(1).scaleX(1).scaleY(1).setStartDelay(0).setDuration(260).setInterpolator(new DecelerateInterpolator())
                .withEndAction(() -> line.animate().alpha(0).setStartDelay(1300).setDuration(350).withEndAction(null));
    }
}
