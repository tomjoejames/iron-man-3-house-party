package com.redmemories.im3;

/** What Tony and JARVIS remark on during a flight. The game tells it with NEWS, see news() in companion.c. */
final class Commentary {
    private static final int TOP_SPEED = 4, LOW = 30, CRITICAL = 12;

    private final Voices voices;
    private int flight = -1, health = 100, beaten = -1, nextMap;
    private long tookOff, sped, visited;
    private int phase;                      // of the battle mode, see battle.c
    private boolean started, low, critical, boss, half;

    Commentary(Voices voices) {
        this.voices = voices;
    }

    /** Several times a second. next: the map that comes next + 1, only while it changes. */
    void game(int screen, boolean takingOff, int number, int next, int pace, int news, int battle) {
        long now = System.currentTimeMillis();
        if (screen == 0 || screen == 4 || number != flight) {
            if (screen == 0 || screen == 4) {
                voices.forget();
            }
            flight = number;
            started = low = critical = boss = half = false;
            health = 100;
            nextMap = 0;
            tookOff = 0;
        }
        beaten = beaten < 0 || screen == 0 ? news >> 16 & 15 : beaten;
        voices.hold(screen == 1 && (news >> 15 & 1) == 1);
        if (screen != 1 || takingOff) {
            return;
        }
        if (tookOff == 0) {
            tookOff = now;
        }
        if (!started && now - tookOff > 1200) {
            started = true;
            voices.remark("start", true);
        }

        health = news & 127;
        if (health > LOW + 15) {
            low = critical = false;
        }
        if (health > 0 && health <= CRITICAL && !critical) {
            critical = low = true;
            voices.remark("critical", true);
        } else if (health > 0 && health <= LOW && !low) {
            low = voices.remark("low", !voices.speaking());
        }

        boolean here = (news >> 7 & 1) == 1;
        if ((news >> 16 & 15) != beaten) {
            beaten = news >> 16 & 15;
            boss = half = false;
            voices.remark("win", true);
        } else if (here && !boss) {
            boss = true;
            voices.remark("boss", true);
        } else if (here && !half && (news >> 8 & 127) < 50) {
            half = true;
            voices.remark("half", false);
        }

        int was = phase;
        phase = battle >> 8 & 3;
        if (phase == 2 && was == 1) {
            voices.remark("wave", false);
        } else if (phase == 1 && was == 2) {
            voices.remark("clear", false);
        }

        if (pace == TOP_SPEED && now - sped > 90000 && voices.remark("fast", false)) {
            sped = now;
        }
        if (next != 0) {
            nextMap = next;
            visited = now;
        } else if (nextMap != 0 && now - visited > 2500) {
            voices.remark("map_" + (nextMap - 1), false);
            nextMap = 0;
        }
    }
}
