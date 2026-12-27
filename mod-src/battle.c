/* The battle mode: waves of enemies that get harder, and a boss at the end of every third one. The squads are the game's own (its
 * table of fights in the air, by difficulty); who comes when is decided here instead of by the length of the flight.
 * Part of companion.c. */
HID unsigned g_990d60(void);                            /* glf::GetMilliseconds */
HID void *p_110bc24[];                                  /* SimpleEnemyBuildMgr */
HID void g_4d1c20(void *, void *);                      /* TranslateStringToIdAndDelay: calls the squads in that text */
HID int g_4c9234(void);                                 /* g_isRecordEnemyDied: nobody of the squads is left */
HID void *g_5d56c8(void *);                             /* getNextBlock */
HID void *g_5d56b0(void *);                             /* getCurrentBlock */
HID int g_39c39c(void);                                 /* rand */

#define BATTLE (STATE[CALL] & 8)                        /* the app says so, see tell() in GameButtons.java */
enum { FIRST_REST = 2500, REST = 4500, FOES = 24, TOP_LEVEL = 13, BOSSES = 6, BOSS_BLOCK = 3 };
enum { BEFORE_IT, RESTING, FIGHTING, AGAINST_BOSS };
struct battle {
    int wave, phase, squads, time, last, boss, met, quiet;      /* squads: still to come */
    int kills, called, fled, again;                             /* fled: got away since the last squad that came for it, again: how many did */
    int seen, foes, ids[FOES];                          /* everybody who can be shot at: counted since his last frame, and who they are */
    void *foe[FOES];
    int before[FOES], many;                             /* who was there a frame ago */
};
#define THE(name) (((struct battle *) STATE[FIGHT])->name)

static int any(int n) { return n < 2 ? 0 : (g_39c39c() & 0x7fff) * n >> 15; }

/* The flash of a drone's explosion fills a quarter of the picture. Made for one at a time; in the waves of the battle mode whole groups
   go at once and everything turned white. So there is one of these every fifth of a second, the others get the small one. For patch_lib.py */
const char *calmer(const char *name) {
    static const char BIG[] = "bombskyblack003";
    if (!name || !STATE[FIGHT] || !BATTLE) return name;
    for (int i = 0; i < 16; i++) if (name[i] != BIG[i]) return name;
    int now = g_990d60();
    if ((u32) (now - STATE[BLAST]) < 200) return "mcbulletexplode_orange";
    STATE[BLAST] = now;
    return name;
}

/* one more enemy is alive in this frame (patch_lib.py calls this for each of them) */
void seen(void *o) {
    if (!STATE[FIGHT]) return;
    if (THE(seen) < FOES) THE(ids)[THE(seen)++] = I(o, 4);
}

static void look_round(void) {
    int n = 0;
    for (int i = 0; i < THE(seen); i++) {
        void *o = g_4e0094(objects(), THE(ids)[i]);
        if (o && I(o, 0x64) && P(o, 0x74) && g_6b55ac(P(o, 0x74)) > 0) THE(foe)[n++] = o;
    }
    for (int i = 0; i < THE(many); i++) {
        int k = 0;
        while (k < n && I(THE(foe)[k], 4) != THE(before)[i]) k++;
        if (k < n) continue;
        void *o = g_4e0094(objects(), THE(before)[i]);
        if (o && P(o, 0x74) && g_6b55ac(P(o, 0x74)) <= 0) THE(kills)++;
        else THE(fled)++;
    }
    for (int i = 0; i < n; i++) THE(before)[i] = I(THE(foe)[i], 4);
    THE(many) = THE(foes) = n;
    THE(seen) = 0;
}

static void squad(int level) {
    char *all = *(char **) p_110bc24[0], *n = all ? P(all, 8) : 0;
    while (n && I(n, 0x10) != level) n = P(n, I(n, 0x10) < level ? 0xc : 8);
    if (!n) return;
    void **first = P(n, 0x14), *text;
    int many = ((char *) P(n, 0x18) - (char *) first) >> 2, one = any(many);
    if (many <= 0) return;
    if (level * 16 + one == THE(last) && ++one >= many) one = 0;
    THE(last) = level * 16 + one;
    g_41ab74(&text, first + one);
    g_4d1c20(all, &text);
    g_418938(&text);
}

static void rest(int ms) {
    THE(phase) = RESTING;
    THE(time) = ms;
}

static void heal(void *player, int part) {              /* a part of 256 */
    void *body = P(player, 0x74);
    int now = g_6b55ac(body), most = g_6b55b4(body);
    if (now > 0) I(body, 0x10) = now + (most * part >> 8) > most ? most : now + (most * part >> 8);
}

static int boss_wave(int wave) {                        /* every third */
    while (wave > 0) wave -= 3;
    return !wave;
}

static void call_boss(char *level) {
    if (++THE(boss) >= BOSSES) THE(boss) = 0;
    I(level, 0xe8) = THE(boss);
    I(level, 0xec) = 0;                                 /* the next piece of the map that is laid out is his: about 20 seconds from here */
    THE(called) = 1;
}

static void next_wave(char *level) {
    int wave = ++THE(wave);
    THE(quiet) = THE(time) = THE(met) = THE(fled) = THE(again) = 0;
    THE(squads) = 4 + wave > 14 ? 14 : 4 + wave;
    THE(phase) = FIGHTING;
    if (boss_wave(wave)) {
        THE(phase) = AGAINST_BOSS;
        THE(squads) = 1;
        if (!THE(called)) call_boss(level);
    }
}

static __attribute__((noinline)) void battle(void *player, int ms) {
    if (!STATE[FIGHT]) {
        int *new = g_8c6ed4(sizeof(struct battle));
        for (u32 i = 0; i < sizeof(struct battle) / 4; i++) new[i] = 0;
        STATE[FIGHT] = (int) new;
        THE(boss) = any(BOSSES);
    }
    look_round();
    if (!BATTLE) return;
    char *level = P(*(void **) p_110b1b0[0], 0x70);
    if (!level || STATE[SCREEN] != 1 || g_4a1004(player)) return;
    if (P(player, 0x68) && g_3bd67c(P(player, 0x68)) == 0x15) return;       /* the take-off */
    int wave = THE(wave), hard = wave + 1 > TOP_LEVEL ? TOP_LEVEL : wave + 1, alive = THE(foes);
    if (THE(phase) == BEFORE_IT) {
        I(level, 0xe8) = -1;                            /* no boss of the mission */
        THE(wave) = THE(kills) = THE(called) = 0;
        rest(FIRST_REST);
    }
    if (in_clouds() && STATE[TRAVEL]) {                 /* on to the next map: the wave waits until he is there */
        STATE[TRAVEL] = 0;
        THE(time) = 1500;
    }
    if (in_clouds() || g_65519c(*(void **) p_110b3e8[0])) return;
    THE(time) -= ms;
    THE(quiet) = g_4c9234() ? THE(quiet) + ms : 0;
    if (THE(phase) == RESTING) {
        if (THE(time) <= 0) next_wave(level);
        return;
    }
    if (THE(phase) == AGAINST_BOSS) {
        void *boss = I(level, 0xdc) >= 0 ? g_4e0094(objects(), I(level, 0xdc)) : 0, *here = g_5d56b0(level), *then = g_5d56c8(level);
        int close = (here && I(here, 0x1dc) == BOSS_BLOCK) || (then && I(then, 0x1dc) == BOSS_BLOCK);
        if (boss && percent(boss)) {
            if (!THE(met)) {                            /* the game gives them enough for minutes: here it goes with the wave */
                int most = 2400 + 250 * wave, *body = P(boss, 0x74);
                if (g_6b55b4(body) > most) body[4] = body[5] = most;
                THE(met) = 1, THE(time) = 12000;
            }
            if (wave > 5 && THE(time) <= 0 && alive < 5) squad(hard - 3), THE(time) = 14000;     /* he is not alone */
        } else if (THE(met) && !(I(*(void **) p_110b1fc[0], 8) & 1)) {      /* beaten, and he has said what he had to say */
            heal(player, 90);
            STATE[TRAVEL] = 1;
            THE(called) = 0;
            rest(12000);                                /* that long for a place where the clouds can come */
        } else if (!THE(met) && !close && THE(time) <= 0 && alive < 3) squad(hard - 1), THE(time) = 6000;
        return;
    }
    if (THE(squads) > 0) {
        int most = 6 + wave > 16 ? 16 : 6 + wave;
        if ((THE(time) <= 0 && alive < most) || THE(quiet) > 700) {
            int easy = any(4);
            squad(hard - easy < 1 ? 1 : hard - easy);
            if (!--THE(squads) && boss_wave(wave + 1) && !THE(called)) call_boss(level);
            THE(quiet) = 0;
            THE(time) = 3600 - 200 * wave < 1600 ? 1600 : 3600 - 200 * wave;
        }
    } else if (THE(fled) > 3 && THE(again) < 3 && THE(quiet) > 300) {      /* they got away: some come back */
        THE(squads)++, THE(again)++;
        THE(fled) = 0;
    } else if (THE(quiet) > 900) {
        heal(player, 50);
        rest(REST);
    }
}

/* another flight begins */
static void battle_over(void) {
    if (STATE[FIGHT]) THE(phase) = BEFORE_IT, THE(called) = THE(seen) = THE(foes) = THE(many) = THE(kills) = 0;
    STATE[TRAVEL] = 0;
}

static int battle_news(void) {                          /* wave 0-7, phase 8-9, squads to come 10-13, enemies 14-18 */
    return STATE[FIGHT] && BATTLE ? THE(wave) | THE(phase) << 8 | THE(squads) << 10 | THE(foes) << 14 : 0;
}
