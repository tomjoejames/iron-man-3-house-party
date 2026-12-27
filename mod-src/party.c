/* The House Party Protocol, in the battle mode: five armors that fly and fight by themselves. Each picks its own enemy, shoots from its
 * hands, dodges walls, can be shot at, and falls burning when its health is gone: then the next one flies in. Two of them keep
 * beside the player, three range ahead; now and then all fire together, and when he is badly hurt the two beside him shield him.
 * The player can change into any of them. It begins with a scene in the hangar and ends with fireworks.
 * Part of companion.c. */
HID void *g_4dc324(void *, int);                        /* CreateObjectFromLibrary */
HID void g_662fc4(void *);                              /* CBullet::SyncPosWithLauncherAndTarget */
HID void g_64b278(void *, float, float);                /* CBullet::SetSpeed */
HID void g_66c7e4(V *, void *);                         /* WayPointMgr::GetCurrentDir */
HID int g_73cbb8(void *);                               /* CTriggerDoDamageToMC::CheckCollideBoxToMC: has the player flown into it since the last frame? */
HID void *g_41a44c(void);                               /* CGlobalVisualController::Instance */
HID void g_5411c8(void *, void *, const V *);           /* TR_fixedPosTracer */
HID int g_740398(void *triangle, const V *line, V *at);  /* triangle3d::getIntersectionWithLimitedLine */
HID void *p_11213f0[];                                   /* the effects that are running */
HID void g_53cfbc(void *, void *, void *, void *);      /* SP_trace: an effect at a tracer */
HID void g_419f44(void *);                              /* ~shared_count */
HID void g_4a0a1c(void *, const char *);                /* STR(char const *) */

enum { TEAM = 5, SUITS = 7, RESERVE = 7, SHOTS = 6, WALLS = 12, BULLET = 0x4e24, COOL = 45000, SHORT_COOL = 15000 };
enum { NOBODY, COMING, FLYING, BURSTING, GOING, LENT, FALLING, STAGED };     /* LENT: the player is changing into it, STAGED: in the hangar */
enum { SHOW = 234, NO_SHOW = 0, HANGAR, HERO, FAREWELL };       /* the scenes; patch_lib.py knows SHOW too */
enum { GIANT = 17, WINGS = 2, HURT = 100, GATHER = 1100, STRIKE = 13000 };  /* the first two fly beside him; hp below which it smokes; ms */
#define SCENE_GO 1500                                   /* the first one leaves the hangar, the others after it */
#define SCENE_NEXT 210
#define SCENE_OVER 2950
#define HERO_OVER 3400
#define FAREWELL_OVER 4300
struct armor {
    int id, armor, from, step, hp, time;                /* from: which of the stored suits, hp: 0 to 256 */
    int target, reload, shots, hand, plan, look, roll;  /* look: until when it may only look ahead; roll: ms left of a barrel roll */
    int hit, sparks;                                    /* ms: how long it still reels from a hit, until the next sparks */
    void *tracer[2];                                    /* what its smoke follows */
    const char *smoke;
    float at[3], speed[3], to[3], lean, yaw, pitch, up;     /* to the right, ahead and up from the middle of the route */
    const char *moves;
};
struct stored { int id, armor, busy, since; };          /* seven suits are loaded when the flight begins, and used again and again */
struct party {
    int on, left, cool, heard, next, lost, loaded;      /* left: how many can still come */
    int volley, enemy_fire, turn, load_ms, load_time;
    int wish, patience;                                 /* into which one he wants to change: it waits while he is being hit */
    int fired_at, hits;
    int strike, gather, volleys, struck, common;        /* all together: ms until the next one, ms they still gather, shots left, how many so far, at whom */
    int cover, health;                                  /* the two beside him shield him; his health a frame ago */
    int scene_ms, set, seen;                            /* the scene: real ms, the hangar, how many this flight */
    struct stored suit[SUITS];
    int order[32];                                      /* all suits, shuffled */
    int walls, wall[WALLS];
    V d;                                                /* where the route leads, without the jerks */
    struct armor team[TEAM];
    struct { int id, at; } shot[SHOTS];                 /* on their way to an armor: the bullet, and which of the team */
#ifdef TRY
    int spy;
#endif
};
#define OUR ((struct party *) STATE[PARTY])

static void word(void *field, const char *s) {
    u32 n = 0;
    while (s[n]) n++;
    g_44b1b4(field, s, n);
}

static void effect(const char *name, const V *at) {
    void *tracer[2], *what, *none, *all = g_41a44c();
    g_5411c8(tracer, all, at);
    g_4a0a1c(&what, name);
    g_4a0a1c(&none, "");
    g_53cfbc(all, tracer, &what, &none);
    g_418938(&none);
    g_418938(&what);
    g_419f44(&tracer[1]);
}

/* smoke or fire that stays with an armor: the effect asks the tracer every frame where to be */
static void trail(struct armor *a, const char *name, const V *at) {
    if (a->smoke != name) {
        if (a->tracer[0]) {
            I(a->tracer[0], 0x14) = 0;                  /* ms it has left */
            g_419f44(&a->tracer[1]);
        }
        a->tracer[0] = a->tracer[1] = 0;
        a->smoke = name;
        if (name) {
            void *what, *none, *all = g_41a44c();
            g_5411c8(a->tracer, all, at);
            g_4a0a1c(&what, name);
            g_4a0a1c(&none, "");
            g_53cfbc(all, a->tracer, &what, &none);
            g_418938(&none);
            g_418938(&what);
        }
    }
    if (a->tracer[0] && at) *VEC(a->tracer[0], 0x24) = *at;
}

/* they do not all fly alike */
static int one_of(u32 which, int armor) { return which >> armor & 1; }
#define HEAVY (1u << 17 | 1u << 15 | 1u << 3 | 1u << 7 | 1u << 11 | 1u << 27 | 1u << 1 | 1u << 23)     /* Igor, Hammerhead, War Machines, Patriot, Tank, Striker, Peacemaker */
#define FAST (1u << 19 | 1u << 14 | 1u << 10 | 1u << 25 | 1u << 20 | 1u << 5)       /* Hot Rod, Shotgun, Starboost, Sneaky, Tiger, Mark 42 */

/* something the player would crash into (patch_lib.py calls this in every frame, while the party is on) */
void wall(void *o) {
    struct party *p = OUR;
    if (p && p->on && p->walls < WALLS) {
        void *player = *(void **) p_110b3dc[0];
        const V *a = VEC(o, 0x10), *b = VEC(player, 0x10);
        V d = {a->x - b->x, a->y - b->y, a->z - b->z};
        if (dot(&d, &d) < 110 * 110) p->wall[p->walls++] = I(o, 4);
    }
}

static int blocked(void *player, const V *from, const V *to) {      /* the game's own tests, asked for somebody else */
    V here = *VEC(player, 0x10), before = *VEC(player, 0x1b0);
    int hit = 0;
    for (int i = 0; i < OUR->walls && !hit; i++) {
        void *o = g_4e0094(objects(), OUR->wall[i]);
        if (!o) continue;
        if (I(o, 8) == 300029) {                        /* boxes */
            *VEC(player, 0x1b0) = *from, *VEC(player, 0x10) = *to;
            hit = g_73cbb8(o);
            *VEC(player, 0x1b0) = before, *VEC(player, 0x10) = here;
        } else {                                        /* triangles, seen from the middle of the object */
            const V *m = VEC(o, 0x10);
            V line[2] = {{from->x - m->x, from->y - m->y, from->z - m->z}, {to->x - m->x, to->y - m->y, to->z - m->z}}, at;
            for (char *t = P(o, 0x1f0), *end = P(o, 0x1f4); t < end && !hit; t += 36) hit = g_740398(t, line, &at) & 255;
        }
    }
#ifdef TRY
    if (STATE[227]) {                                   /* test: a disc that is not there, 3 m around */
        const V *c = (V *) &STATE[228], *d = &OUR->d;
        V a = {from->x - c->x, from->y - c->y, from->z - c->z}, b = {to->x - c->x, to->y - c->y, to->z - c->z};
        float f = dot(&a, d), g = dot(&b, d);
        if (f < 0 && g >= 0) {
            float t = f / (f - g);
            V q = {a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t};
            if (dot(&q, &q) < 9) return 1;
        }
    }
#endif
    return hit;
}

static void *suit_of(struct armor *a) {
    void *o = a->id ? g_4e0094(objects(), a->id) : 0;
    return o && I(o, 8) == KIND && I(o, 0x64) ? o : 0;
}

static void move_like(struct armor *a, void *o, const char *moves, int fade) {
    V from = {0, 0, 0};
    if (a->moves == moves) return;
    a->moves = moves;
    g_6ef030(o, moves, &from, 0, fade);
}

/* one shot from a hand of o at the enemy e: the player's own kind of bullet. What it does on a hit is in its combat component */
/* so many flashes and explosions are to be seen that a few less will not be missed */
static int crowded(void) {
    void *all = P(p_11213f0, 0);
    return all && I(all, 0x54) > 12;
}

static int shoot(void *o, int left, void *e, int damage, int ours, int loud) {
    int plain = ours && crowded();
#ifdef TRY
    if (STATE[232]) plain = ours && STATE[232] == 1;
#endif
    void *b = g_4dc324(objects(), BULLET);
    if (!b) return 0;
    I(b, 0x1b0) = I(b, 0x224) = I(o, 4);
    if (ours) word((char *) b + 0x1b4, left ? "lefthand" : "righthand"), word((char *) b + 0x228, left ? "lefthand" : "righthand");
    I(b, 0x1b8) = I(e, 4);
    *((u8 *) b + 0x248) = 1;
    I(b, 0x1c0) = ours ? 500 : 1400;
    I(b, 0x208) = ours ? 1000 : 1500;
    F(b, 0x244) = 3;
    word((char *) b + 0x210, ours ? "BCBullet004" : "BCBullet004_orange");
    word((char *) b + 0x220, ours ? "SP_MCHandBulletBullet" : "SP_MCHandBulletBullet_orange");
    word((char *) b + 0x23c, plain ? "" : ours ? "SP_MCBulletHit01" : "SP_MCBulletHit01_orange");
    if (ours && !plain) word((char *) b + 0x22c, "SP_MCHandBullet");
    if (loud) word((char *) b + 0x230, "ev_mc_shoot_laser");
    if (P(b, 0x74)) I(P(b, 0x74), 0x48) = damage;
    g_662fc4(b);
    if (ours) g_64b278(b, 200, -1), g_64b278(b, 1200, 2500);
    else {                                              /* the game only aims forwards along the route */
        const V *q = VEC(e, 0x10), *at = VEC(b, 0x10);
        V v = {q->x - at->x, q->y - at->y, q->z - at->z};
        float n = 1 / __builtin_sqrtf(dot(&v, &v) + .001f);
        *VEC(b, 0x1d4) = (V) {v.x * n, v.y * n, v.z * n};
        F(b, 0x20c) = 2;                                /* how near is a hit */
        g_64b278(b, 40, -1), g_64b278(b, 90, 100);
    }
#ifdef TRY
    if (!ours) OUR->spy = (int) b;
#endif
    return I(b, 4);
}

static int worn(int armor) {
    if (I(profile(), 0x24) == armor) return 1;
    for (int i = 0; i < SUITS; i++) if (OUR->suit[i].id && OUR->suit[i].armor == armor) return 1;
    return 0;
}

static void *stored(struct stored *s) {
    void *o = s->id ? g_4e0094(objects(), s->id) : 0;
    if (o && I(o, 8) == KIND && I(o, 0x64)) return o;
    s->id = 0;
    return 0;
}

/* out of sight until he is needed again */
static void put_away(struct armor *a, void *o) {
    if (o) {
        I(o, 0x54) = 0;
        VEC(o, 0x10)->z += 900;
        g_6c6c24(o, 0, 1);
        plates(o, 0, 0, WHOLE);
    }
    trail(a, 0, 0);
    if (OUR->suit[a->from].id == a->id) OUR->suit[a->from].since = ++OUR->turn, OUR->suit[a->from].busy = 0;
    a->step = NOBODY, a->time = 0, a->id = 0;
}

static void load_suit(void *player, struct stored *s) {
    struct party *p = OUR;
    for (int k = 0; k < 32; k++) {
        int armor = p->order[p->next++ & 31];
        if (worn(armor)) continue;
        V far = {VEC(player, 0x10)->x, VEC(player, 0x10)->y, VEC(player, 0x10)->z + 900};
        unsigned t = g_990d60();
        void *o = make(player, armor, &far);
        p->load_ms = g_990d60() - t;
        if (!o) continue;
        I(o, 0x54) = 0;
        s->id = I(o, 4), s->armor = armor, s->busy = 0, s->since = 0;
        return;
    }
}

static const signed char PLACES[TEAM][3] = {{-3, 0, 0}, {3, 0, 0}, {-5, 9, 2}, {5, 10, 2}, {0, 15, 3}};       /* right, ahead, up; the first two: from the player */
static const signed char LINE[TEAM][3] = {{-3, 0, 0}, {3, 0, 0}, {-4, 6, 2}, {4, 6, 2}, {0, 7, 4}};             /* when they all fire together */

static int join(int slot, void *player) {               /* the one that has waited longest flies in from behind the camera */
    struct party *p = OUR;
    struct armor *a = &p->team[slot];
    struct stored *next = 0;
    for (int i = 0; i < SUITS; i++) {
        struct stored *s = &p->suit[i];
        if (slot < WINGS && s->armor == GIANT) continue;        /* right beside him it would cover everything */
        if (stored(s) && !s->busy && s->armor != I(profile(), 0x24) && (!next || s->since < next->since)) next = s;
    }
    if (!next) return 0;
    void *o = stored(next);
    float side = PLACES[slot][0] < 0 ? -1 : 1;
    trail(a, 0, 0);
    for (u32 k = 0; k < sizeof(struct armor) / 4; k++) ((volatile int *) a)[k] = 0;
    a->id = I(o, 4), a->armor = next->armor, a->from = next - p->suit, a->step = COMING, a->hp = 256;
    next->busy = 1;
    a->at[0] = side * 7, a->at[1] = -16, a->at[2] = 5;
    a->speed[1] = 34;
    for (int k = 0; k < 3; k++) a->to[k] = PLACES[slot][k];
    a->reload = 500 + any(700);
    a->plan = 1500;
    I(o, 0x54) = 1;
    plates(o, 0, 0, WHOLE);
    return 1;
}

/* flames around the body, or sparks from its reactor. Neither goes on by itself, so it begins anew. (Smoke cannot be seen here: it stays behind at once.) */
static void burn(struct armor *a, void *o, const char *name, int again, int ms) {
    if ((a->sparks -= ms) <= 0 || !a->smoke) {
        a->sparks = again;
        trail(a, 0, 0);
        if (!crowded() || a->step == FALLING) trail(a, name, VEC(o, 0x10));
    } else trail(a, a->smoke, VEC(o, 0x10));
}

/* its engines fail: it falls, burning and turning, */
static void lose(struct armor *a, void *o) {
    a->step = FALLING, a->time = 0, a->hp = 0, a->target = 0, a->roll = 0;
    OUR->lost++;
    a->speed[0] = a->at[0] < 0 ? -2.2f : 2.2f, a->speed[2] = 1.4f, a->speed[1] = 9;     /* away from the camera: what explodes in front of it hides everything */
    effect("SP_MCHurtDead", VEC(o, 0x10));
    a->smoke = 0;
    burn(a, o, "SP_SuiciderEnemyFire", 600, 0);
    move_like(a, o, "flying_fail", 120);
}

/* and is gone in an explosion */
static void explode(struct armor *a, void *o) {
    a->step = BURSTING, a->time = 0;
    trail(a, 0, 0);
    effect(a->at[1] < 45 ? "SP_Boom03" : "SP_MiniBossGeneratorBlowUp", VEC(o, 0x10));      /* the same fire in two sizes: near him a big one hides everything */
    effect("SP_DeadExplode001", VEC(o, 0x10));
}

static void *pick_enemy(struct armor *a, const V *at, const V *d) {     /* the nearest one ahead that few others are after */
    void *best = 0;
    float least = 1e9f;
    int boss = I(*(char **) ((char *) *(void **) p_110b1b0[0] + 0x70), 0xdc);
    for (int i = 0; i < THE(foes); i++) {
        void *e = THE(foe)[i];
        const V *q = VEC(e, 0x10);
        V v = {q->x - at->x, q->y - at->y, q->z - at->z};
        float far = dot(&v, &v), ahead = dot(&v, d);
        if (ahead < (STATE[STANDS] ? 0 : 5) || far > (I(e, 4) == boss ? 300 * 300 : 120 * 120)) continue;       /* some bosses keep their distance */
        for (int k = 0; k < TEAM; k++) if (&OUR->team[k] != a && OUR->team[k].target == I(e, 4)) far += 900;
        far += any(200);
        if (far < least) least = far, best = e;
    }
    return best;
}

static __attribute__((noinline)) void fly(struct armor *a, void *o, void *player, const V *mid, const V *d, const V *r, const V *u, int ms) {
    int beside = a - OUR->team < WINGS && a->look <= 0;
    float dt = (float) ms / 1000, w = a->step == COMING ? 2.2f : a->look > 0 ? 5.5f : OUR->gather > 0 ? 3.4f : beside ? 4.2f : one_of(HEAVY, a->armor) ? 1.35f : one_of(FAST, a->armor) ? 2.3f : 1.7f;
    a->time += ms;
    if (a->step == GOING && !STATE[SHOW]) a->to[1] = 60, a->to[2] = 40;
    if (a->step == FALLING) {
        a->speed[2] -= 7.5f * dt;
        for (int i = 0; i < 3; i++) a->at[i] += a->speed[i] * dt;
    } else for (int i = 0; i < 3; i++) {
        a->speed[i] += (w * w * (a->to[i] - a->at[i]) - 2 * w * a->speed[i]) * dt;
        a->at[i] += a->speed[i] * dt;
    }
    V *at = VEC(o, 0x10);
    int weak = a->hp < HURT && a->step == FLYING;       /* it can hardly keep itself in the air */
    float sway = weak ? wave(a->time, 512) * .1f + wave(a->time, 1024) * .28f : wave(a->time + a->armor * 300, 2048) * .12f;
    at->x = mid->x + r->x * a->at[0] + d->x * a->at[1] + u->x * (a->at[2] + sway);
    at->y = mid->y + r->y * a->at[0] + d->y * a->at[1] + u->y * (a->at[2] + sway);
    at->z = mid->z + r->z * a->at[0] + d->z * a->at[1] + u->z * (a->at[2] + sway);
    a->up += ((STATE[STANDS] ? 1 : 0) - a->up) * clamp(5 * dt, 1);      /* standing, his boots are at his place */
    at->z -= a->up * 1.05f;
    /* it turns to its enemy a little, and leans into its curves */
    void *e = a->target ? g_4e0094(objects(), a->target) : 0;
    float yaw = 0, pitch = 0;
    if (e && a->step == FLYING) {
        const V *q = VEC(e, 0x10);
        V v = {q->x - at->x, q->y - at->y, q->z - at->z};
        float ahead = dot(&v, d);
        if (ahead > 3) yaw = clamp(dot(&v, r) / ahead, .5f), pitch = clamp(dot(&v, u) / ahead, STATE[STANDS] ? .12f : .4f);
    }
    float k = clamp(4 * dt, 1);
    a->yaw += (yaw - a->yaw) * k, a->pitch += (pitch - a->pitch) * k;
    a->lean += (clamp(a->speed[0] * .16f, .9f) - a->lean) * k;
    float turn = a->lean * .159f;
    if (weak) turn += wave(a->time, 1024) * .035f;
    if (a->step == FALLING) turn += (float) (a->time * (a->time + 700)) * (a->at[0] < 0 ? -.0000009f : .0000009f), a->pitch = -.35f - (float) a->time * .0004f;
    if (a->roll > 0) {
        a->roll -= ms;
        turn += ease(1 - (float) (a->roll < 0 ? 0 : a->roll) / 900) * (a->speed[0] < 0 ? -1 : 1);
    }
    float c = sine(turn + .25f), s = sine(turn);
    V f = {d->x + r->x * a->yaw + u->x * a->pitch, d->y + r->y * a->yaw + u->y * a->pitch, d->z + r->z * a->yaw + u->z * a->pitch};
    float n = 1 / __builtin_sqrtf(dot(&f, &f));
    f.x *= n, f.y *= n, f.z *= n;
    V side = {r->x - f.x * dot(r, &f), r->y - f.y * dot(r, &f), r->z - f.z * dot(r, &f)};
    n = 1 / __builtin_sqrtf(dot(&side, &side));
    side.x *= n, side.y *= n, side.z *= n;
    V top = {side.y * f.z - side.z * f.y, side.z * f.x - side.x * f.z, side.x * f.y - side.y * f.x};
    if (dot(&top, u) < 0) top.x = -top.x, top.y = -top.y, top.z = -top.z;
    *VEC(o, 0x9c) = f;
    V *ou = VEC(o, 0xa8), *or = VEC(o, 0xb4);
    ou->x = top.x * c + side.x * s, ou->y = top.y * c + side.y * s, ou->z = top.z * c + side.z * s;
    or->x = side.x * c - top.x * s, or->y = side.y * c - top.y * s, or->z = side.z * c - top.z * s;
    g_6c6c24(o, 0, 1);
}

/* is something in the way within the next second? Then to the nearest free place, with some room to it */
static __attribute__((noinline)) void look_ahead(struct armor *a, void *o, void *player, const V *mid, const V *d, const V *r, const V *u) {
    static const signed char WAYS[8][2] = {{0, 1}, {-4, 1}, {4, 1}, {0, 5}, {-6, 3}, {6, 3}, {-6, -1}, {6, -1}};
    const V *at = VEC(o, 0x10);
    float far = STATE[0] > 0 ? 108 : 78, best = 1e9f;
    V to = {at->x + d->x * far, at->y + d->y * far, at->z + d->z * far};
    if (!blocked(player, at, &to)) return;
#ifdef TRY
    STATE[224]++;
#endif
    int way = 3;
    for (int i = 0; i < 8; i++) {
        float x = WAYS[i][0] - a->at[0], z = WAYS[i][1] - a->at[2], off = x * x + z * z;
        if (off < 6 || off >= best) continue;
        int hit = 0;
        for (int n = 0; n < 2 && !hit; n++) {           /* there, and on this side of it */
            float k = n ? .7f : 1;
            V q = {to.x + (r->x * x + u->x * z) * k, to.y + (r->y * x + u->y * z) * k, to.z + (r->z * x + u->z * z) * k};
            V p = {q.x - d->x * (far - 12), q.y - d->y * (far - 12), q.z - d->z * (far - 12)};
            hit = blocked(player, &p, &q);
        }
        if (!hit) best = off, way = i;
    }
    a->to[0] = WAYS[way][0], a->to[2] = WAYS[way][1];
    a->look = 1250, a->plan = 1500;
    if (a->roll <= 0) a->roll = 900;
}

static __attribute__((noinline)) void fight(struct armor *a, void *o, const V *d, int slot, int ms) {
    if (OUR->gather > 0) {                              /* they line up, their lights grow, */
        if (slot >= WINGS) for (int k = 0; k < 3; k++) a->to[k] = LINE[slot][k];
        a->target = OUR->common, a->plan = 500, a->reload = 700;
        plates(o, 0, ease(1 - (float) OUR->gather / GATHER) * .75f, WHOLE);
        if (!STATE[STANDS]) move_like(a, o, "flying_idle_righthand", 200);
        return;
    }
    if (OUR->volleys > 0) return;
    void *e = a->target ? g_4e0094(objects(), a->target) : 0;
    if (!e || !I(e, 0x64) || !P(e, 0x74) || g_6b55ac(P(e, 0x74)) <= 0) a->target = 0, e = 0;
    a->reload -= ms;
    if ((a->plan -= ms) <= 0) {                         /* another place and maybe another enemy */
        a->plan = 1400 + any(2200);
        if (slot >= WINGS) {
            a->to[0] = clamp((float) (PLACES[slot][0] + any(7) - 3), STATE[STANDS] ? 3.8f : 6.5f);     /* upright he would cover the health in the corner */
            a->to[1] = PLACES[slot][1] + any(8) - 3;
            a->to[2] = (float) any(9) * .5f;
            if (one_of(FAST, a->armor)) a->plan -= 500;
            if (!one_of(HEAVY, a->armor) && !any(one_of(FAST, a->armor) ? 2 : 4) && a->roll <= 0 && a->hp >= HURT) a->roll = 900;
        }
        e = pick_enemy(a, VEC(o, 0x10), d);
        a->target = e ? I(e, 4) : 0;
    }
    if (!e && a->reload < 0) {
        e = pick_enemy(a, VEC(o, 0x10), d);
        a->target = e ? I(e, 4) : 0;
        a->reload = 250;
    } else if (e && a->reload < 0 && OUR->volley <= 0) {
        int heavy = one_of(HEAVY, a->armor);
        shoot(o, a->hand, e, (heavy ? 15 : 10) + THE(wave), 1, !any(3));
        OUR->volley = 70;                               /* not more than fourteen shots a second of all five together */
        if (++a->shots & 3) a->reload = heavy ? 290 : 190;
        else a->reload = 700 + any(500), a->hand ^= 1;
    }
    if (STATE[STANDS]) {
        move_like(a, o, "flying_hover_idle", 300);
        g_4a80b0(o, 1);                                 /* to hover switches the boots off */
    } else if (a->hit > 0) move_like(a, o, slot & 1 ? "flying_hurt_minor01" : "flying_hurt_minor02", 80);
    else move_like(a, o, e ? a->hand ? "flying_idle_lefthand" : "flying_idle_righthand" : "flying_idle", 160);
}

/* the enemies shoot at them too */
static void fire_back(const V *d, int ms) {
    struct party *p = OUR;
    int free = -1;
    for (int i = 0; i < SHOTS; i++) {
        if (!p->shot[i].id) free = i;
        else if (!g_4e0094(objects(), p->shot[i].id)) {  /* it is there */
            struct armor *a = &p->team[p->shot[i].at];
            p->shot[i].id = 0;
            if (a->step != FLYING) continue;
            p->hits++;
            a->hp -= 16 + THE(wave) + (I(*(char **) ((char *) *(void **) p_110b1b0[0] + 0x70), 0xdc) >= 0 ? 6 : 0);
            a->hit = 420;
            void *o = suit_of(a);
            if (o && !crowded()) effect("SP_MCBeenShot", VEC(o, 0x10));
        }
    }
    if ((p->enemy_fire -= ms) > 0 || !THE(foes) || free < 0) return;
    p->enemy_fire = 1200 - 50 * THE(wave) < 550 ? 550 : 1200 - 50 * THE(wave);
    int one = any(TEAM);
    struct armor *a = &p->team[one];
    void *o = a->step == FLYING ? suit_of(a) : 0, *e = THE(foe)[any(THE(foes))];
    if (!o) return;
    const V *at = VEC(o, 0x10), *q = VEC(e, 0x10);
    V v = {q->x - at->x, q->y - at->y, q->z - at->z};
    if (dot(&v, d) > 0) p->shot[free].id = shoot(e, 0, o, 1, 0, 0), p->shot[free].at = one, p->fired_at++;
}

static __attribute__((noinline)) void change_into(struct armor *a, void *o, void *player, const V *mid, const V *d, const V *r, const V *u) {
    V v = {VEC(o, 0x10)->x - VEC(player, 0x10)->x, VEC(o, 0x10)->y - VEC(player, 0x10)->y, VEC(o, 0x10)->z - VEC(player, 0x10)->z};
    move_like(a, o, "flying_idle", 200);
    plates(o, 0, 0, WHOLE);
    a->step = LENT;
    trail(a, 0, 0);
    STATE[NEW] = a->armor, STATE[ID] = a->id;
    f(REL) = dot(&v, VEC(player, 0xb4)), f(REL + 1) = dot(&v, VEC(player, 0x9c)) - 1.2f, f(REL + 2) = dot(&v, VEC(player, 0xa8));
    f(SPEED) = f(SPEED + 1) = f(SPEED + 2) = 0;
    f(SIDE) = f(REL) < 0 ? -1 : 1;
    f(ROLL) = a->lean;
    const V *q = VEC(player, 0x10);
    V off = {q->x - mid->x, q->y - mid->y, q->z - mid->z};
    f(OFF) = dot(&off, VEC(player, 0xb4)), f(OFF + 1) = dot(&off, VEC(player, 0xa8));
    start(BESIDE);
    STATE[TIME] = -400;
}

/* he has changed: the suit he wore takes that place in the team, with the health he had in it */
static __attribute__((noinline)) void change_done(struct armor *a, void *player, const V *mid, const V *d, const V *r, const V *u) {
    void *o = other(), *body = P(player, 0x74);
    if (STATE[STEP] == LEAVE && f(REAL) < OVER && o) return;
    if (o) plates(o, 0, 0, WHOLE);
    int before = percent(player) * 256 / 100, armor = STATE[NEW];
    if (o && I(profile(), 0x24) == armor) {
        const V *q = VEC(o, 0x10);
        V v = {q->x - mid->x, q->y - mid->y, q->z - mid->z};
        int most = g_6b55b4(body), gets = most * a->hp >> 8;
        if (gets > g_6b55ac(body)) I(body, 0x10) = gets;
        a->hp = before < 40 ? 40 : before;
        a->id = I(o, 4), a->armor = STATE[WAS];
        OUR->suit[a->from].id = a->id, OUR->suit[a->from].armor = a->armor;
        a->at[0] = dot(&v, r), a->at[1] = dot(&v, d), a->at[2] = dot(&v, u);
        a->speed[0] = a->speed[1] = a->speed[2] = 0;
        a->moves = 0, a->target = 0, a->plan = 0, a->reload = 600;
        a->step = FLYING;
    } else if (o) a->step = FLYING, a->moves = 0;       /* called off: nothing has changed */
    else put_away(a, 0);
    STATE[ID] = 0;
    start(IDLE);
    back_in_flight();
}

/* he calls an armor that is with him already: he changes into it, there are never two of a kind */
static int in_the_team(int armor) {
    struct party *p = OUR;
    if (!p || !p->on) return 0;
    for (int i = 0; i < TEAM; i++) if (p->team[i].armor == armor && (p->team[i].step == FLYING || p->team[i].step == COMING)) {
        p->wish = i + 1, p->patience = 6000;
        return 1;
    }
    return 0;
}

/* all of them at one enemy, at once */
static __attribute__((noinline)) void together(void *player, const V *d, int ms) {
    struct party *p = OUR;
    int able = 0, boss = I(*(char **) ((char *) *(void **) p_110b1b0[0] + 0x70), 0xdc);
    for (int i = 0; i < TEAM; i++) able += p->team[i].step == FLYING;
    if (p->gather > 0) {
        void *e = g_4e0094(objects(), p->common);
        if (!e || !I(e, 0x64) || !P(e, 0x74) || g_6b55ac(P(e, 0x74)) <= 0) {
            e = pick_enemy(&p->team[2], VEC(player, 0x10), d);
            p->common = e ? I(e, 4) : 0;
        }
        if ((p->gather -= ms) > 0 && e) return;
        p->gather = 0, p->volleys = e ? 4 : 0, p->volley = 0;
        for (int i = 0; i < TEAM; i++) {
            void *o = suit_of(&p->team[i]);
            if (o && p->team[i].step == FLYING) plates(o, 0, 0, WHOLE);
        }
    } else if (p->volleys > 0) {
        if (p->volley > 0) return;
        void *e = g_4e0094(objects(), p->common);
        p->volley = 170, p->volleys--;
        if (!e || !I(e, 0x64) || !P(e, 0x74)) {
            p->volleys = 0;
            return;
        }
        for (int i = 0; i < TEAM; i++) {
            struct armor *a = &p->team[i];
            void *o = a->step == FLYING ? suit_of(a) : 0;
            if (o) shoot(o, p->volleys & 1, e, 20 + THE(wave), 1, i == 0);
        }
    } else if ((p->strike -= ms) <= 0 && able >= 3 && (boss >= 0 ? THE(foes) > 0 : THE(foes) > 3)) {
        void *e = boss >= 0 ? g_4e0094(objects(), boss) : 0;
        if (!e) e = pick_enemy(&p->team[2], VEC(player, 0x10), d);
        p->strike = STRIKE;
        if (e) p->common = I(e, 4), p->gather = GATHER, p->struck++;
        else p->strike = 1500;
    }
}

/* where the two beside him belong; when he is badly hurt they fly in front of him and take half of what hits him */
static __attribute__((noinline)) void beside(void *player, const V *mid, const V *d, const V *r, const V *u) {
    struct party *p = OUR;
    const V *q = VEC(player, 0x10);
    V off = {q->x - mid->x, q->y - mid->y, q->z - mid->z};
    void *body = P(player, 0x74);
    int now = g_6b55ac(body), left = percent(player), many = 0;
    for (int i = 0; i < WINGS; i++) {
        struct armor *a = &p->team[i];
        if (a->step != FLYING && a->step != COMING) continue;
        many += a->step == FLYING;
        if (a->look > 0) continue;
        float side = i ? 1 : -1;
        a->to[0] = dot(&off, r) + side * (p->cover ? 1.5f : STATE[STANDS] ? 3.1f : 2.7f);
        a->to[1] = dot(&off, d) + (p->cover ? 3.4f : .1f);
        a->to[2] = dot(&off, u) + (p->cover ? .5f : .25f);
        float out = a->to[0] * side - 4.2f;             /* near the edge of the picture it flies further ahead, where there is more to see */
        if (out > 0) a->to[0] -= side * out * .55f, a->to[1] += out * 1.7f, a->to[2] += out * .3f;
        if (p->cover && now > 0 && now < p->health) {
            int part = (p->health - now) >> 2;
            I(body, 0x10) = now += part;
            a->hp -= 9, a->hit = 420;
        }
    }
    if (STATE[SHOW] == HERO && p->scene_ms < HERO_OVER - 1100)      /* a wedge, with him at the tip */
        for (int i = WINGS; i < TEAM; i++) {
            static const signed char WEDGE[TEAM - WINGS][3] = {{-11, -6, 3}, {11, -6, 3}, {1, -9, 5}};      /* half metres */
            struct armor *a = &p->team[i];
            a->to[0] = dot(&off, r) + WEDGE[i - WINGS][0] * .5f, a->to[1] = dot(&off, d) + WEDGE[i - WINGS][1] * .5f, a->to[2] = dot(&off, u) + WEDGE[i - WINGS][2] * .5f;
        }
    p->health = now;
    if (!many || left > 45 || left <= 0) p->cover = 0;
    else if (left < 30) p->cover = 1;
}

/* how it looks when it is hurt: burns in the paint, sparks, flames */
static void wounds(struct armor *a, void *o, int ms) {
    a->hit -= a->hit > 0 ? ms : 0;
    if (a->hp >= HURT) return;
    float bad = 1 - (float) (a->hp < 0 ? 0 : a->hp) / HURT;
    if (OUR->gather <= 0) plates(o, .45f + .55f * bad, .5f + .5f * wave(a->time, 256), BURNT);
    if (a->hp < HURT / 2) burn(a, o, "SP_SuiciderEnemyFire", 800, ms);
    else burn(a, o, "SP_mcbodymoderateleakage", 900 + 50 * a->armor, ms);
}

/* ---- the scenes ---- */
static void *stage(void) {
    void *o = OUR->set ? g_4e0094(objects(), OUR->set) : 0;
    return o && I(o, 8) == KIND ? o : 0;
}

static V on_stage(int i, int t) {                       /* where each stands in the hangar, and how it leaves: from its middle */
    static const signed char SPOT[TEAM][2] = {{-26, 0}, {-30, -20}, {-30, 20}, {-36, -38}, {-36, 38}};      /* half metres, decimetres */
    int go = SCENE_GO + SCENE_NEXT * i, up = t < go ? t : go;
    float s = t < go ? 0 : (float) (t - go) / 1000;
    V v = {SPOT[i][0] * .5f + 26 * s * s, SPOT[i][1] * .1f * (1 - .35f * ease(s)), 1.05f + (float) up * .0003f + 1.5f * s * s + wave(t + i * 400, 1024) * .02f};
    return v;
}

static void curtain(int show) {
    struct party *p = OUR;
    void *o = stage();
    if (o) I(o, 0x64) = 0;
    p->set = 0, p->scene_ms = 0;
    STATE[SHOW] = show;
    if (!show) {
        hud(0);
        f(SCENE) = 0;
        tell(5, SCENE);
    }
}

static __attribute__((noinline)) void hangar_scene(void *player, int t) {
    struct party *p = OUR;
    if (!stage() && !p->set) {                          /* one frame before the camera goes there */
        V far = {VEC(player, 0x10)->x, VEC(player, 0x10)->y, VEC(player, 0x10)->z + 900};
        p->set = I(scenery(player, "space_harbor_F_hangar.bdae", &far), 4);
        p->scene_ms = -300;
        hud(1);
        return;
    }
    void *place = stage();
    if (!place || t >= SCENE_OVER || in_clouds()) {
        curtain(HERO);
        for (int i = 0; i < TEAM; i++) if (p->team[i].step == STAGED) {        /* now they come from behind */
            struct armor *a = &p->team[i];
            a->step = COMING, a->time = 0, a->moves = 0;
            a->at[0] = PLACES[i][0] * 1.7f, a->at[1] = -15 - 4 * i, a->at[2] = 2.5f + (i & 1);
            a->speed[0] = a->speed[2] = 0, a->speed[1] = 34;
            for (int k = 0; k < 3; k++) a->to[k] = PLACES[i][k];
        }
        return;
    }
    for (int i = 0; i < TEAM; i++) {
        struct armor *a = &p->team[i];
        void *o = a->step == STAGED ? suit_of(a) : 0;
        if (!o) continue;
        int go = SCENE_GO + SCENE_NEXT * i, on = t - 200 - 190 * i;
        V v = on_stage(i, t);
        const V *m = VEC(place, 0x10);
        *VEC(o, 0x10) = (V) {m->x + v.x, m->y + v.y, m->z + v.z};
        *VEC(o, 0x9c) = (V) {1, 0, 0}, *VEC(o, 0xa8) = (V) {0, 0, 1}, *VEC(o, 0xb4) = (V) {0, -1, 0};
        move_like(a, o, t < go ? "flying_hover_idle" : "flying_exspeed_idle", t < 0 ? 0 : 160);
        g_4a80b0(o, 1);
        plates(o, 0, on < 0 ? 0 : 1 - ease((float) on / 650), WHOLE);           /* one after the other wakes up */
        g_6c6c24(o, 0, 1);
    }
}

static void bars(float k) {
    f(SCENE) = k;
    tell(5, SCENE);
    STATE[SLOWED] = 3;                                  /* tick() takes them away if this stops */
}

/* the frame of a scene. -> real ms for the armors */
static __attribute__((noinline)) int scene(void *player, int ms) {
    struct party *p = OUR;
    int real = STATE[SHOW] == HANGAR ? ms : (int) ((float) ms / (f(PACE) > .1f ? f(PACE) : 1)), t = p->scene_ms += real > 60 ? 60 : real;
    if (I(player, 0x390) < 3000) I(player, 0x390) = 3000, I(player, 0x394) = 0;
    if (STATE[SHOW] == HANGAR) {
        hangar_scene(player, t);
        if (STATE[SHOW] == HANGAR) f(PACE) = 1, bars(ease((float) (t + 300) / 300));
        else pace(.35f), bars(1);
        return ms;
    }
    int over = STATE[SHOW] == HERO ? HERO_OVER : FAREWELL_OVER;
    if (t >= over || g_4a1004(player) || in_clouds()) {
        curtain(NO_SHOW);
        return ms;
    }
    if (STATE[SHOW] == HERO) pace(t < over - 700 ? .35f : mix(.35f, 1, ease((float) (t - over + 700) / 700)));
    else pace(t < 500 ? mix(1, .5f, ease((float) t / 500)) : t < over - 600 ? .5f : mix(.5f, 1, ease((float) (t - over + 600) / 600)));
    bars(t < over - 500 ? 1 : 1 - ease((float) (t - over + 500) / 500));
    return real > 60 ? 60 : real;
}

static __attribute__((noinline)) void farewell(struct armor *a, void *o, int i) {      /* up, apart, and one after the other a firework */
    static const char LIGHTS[TEAM][24] = {"SP_LivingLaserBoom03", "SP_BoomFrost", "SP_LivingLaserBoom03", "SP_BoomFrost", "SP_LivingLaserBoom03"};
    static const signed char SKY[TEAM][3] = {{-30, 92, 22}, {26, 84, 20}, {-40, 104, 38}, {42, 100, 40}, {4, 120, 46}};     /* far: he flies towards them */
    for (int k = 0; k < 3; k++) a->to[k] = SKY[i][k];
    move_like(a, o, "flying_exspeed_idle", 200);
    if (a->roll <= 0 && a->time < 900) a->roll = 900;
    if (OUR->scene_ms < 1700 + 420 * i) return;
    effect(LIGHTS[i], VEC(o, 0x10));
    if (i & 1) effect("SP_DeadExplode002", VEC(o, 0x10));
    a->step = BURSTING, a->time = 0;
}

/* where the picture is taken from meanwhile */
static __attribute__((noinline)) void scene_camera(void *player) {
    struct party *p = OUR;
    float t = p->scene_ms, k;
    V at, to;
    if (STATE[SHOW] == HANGAR) {
        void *place = stage();
        if (!place || t < 0) return;
        const V *m = VEC(place, 0x10);
        if (t < SCENE_GO - 150) {                       /* along the row */
            k = ease(t / SCENE_GO);
            at = (V) {m->x - 9.2f + k * .9f, m->y - 3.4f + k * 2.2f, m->z + .75f + k * .35f};
            to = (V) {m->x - 15, m->y + .2f, m->z + 1.75f - k * .15f};
        } else {                                        /* they leave past it */
            k = (t - SCENE_GO + 150) / 1000;
            at = (V) {m->x - 6.4f + k * .9f, m->y - 1.1f, m->z + .7f};
            to = (V) {m->x - 14, m->y + .1f, m->z + 1.75f + k * .5f};
        }
        film(&at, &to);
        return;
    }
    void *game = P(*(void **) p_110b244[0], 0x314), *cam = game ? P(game, 0xe8) : 0;
    if (!cam) return;
    V from = *((V *(*)(void *)) (*(void ***) cam)[0xb4 / 4])(cam), look = *((V *(*)(void *)) (*(void ***) cam)[0x134 / 4])(cam);
    V d = p->d, q = *VEC(player, 0x10);
    k = 1 / __builtin_sqrtf(d.x * d.x + d.y * d.y + .0001f);
    d.x *= k, d.y *= k;
    q.x += d.x * 1.2f, q.y += d.y * 1.2f;
    if (STATE[STANDS]) q.z += 1.05f;
    if (STATE[SHOW] == HERO) {                          /* round him: from ahead to behind */
        k = ease((t - 900) / (HERO_OVER - 1300));       /* they gather behind him, seen from low in front; then the picture swings to where it belongs */
        float turn = mix(.06f, .5f, k) + t * .000012f * (1 - k), far = mix(7.6f, 5.2f, k), high = mix(-1.1f, 1.5f, k), c = sine(turn + .25f) * far, s = sine(turn) * far;
        at = (V) {q.x + d.x * c + d.y * s, q.y + d.y * c - d.x * s, q.z + high};
        to = (V) {q.x, q.y, q.z + mix(.9f, .3f, k)};
        k = ease((t - HERO_OVER + 900) / 900);
    } else {                                            /* low behind him, up to the sky */
        k = ease(t / 900);
        at = (V) {q.x - d.x * 5.4f, q.y - d.y * 5.4f, q.z + mix(1.4f, .2f, k)};
        to = (V) {q.x + d.x * 40, q.y + d.y * 40, q.z + mix(2, 13, k)};
        k = t < 500 ? 1 - ease(t / 500) : ease((t - FAREWELL_OVER + 800) / 800);
    }
    at = (V) {mix(at.x, from.x, k), mix(at.y, from.y, k), mix(at.z, from.z, k)};
    to = (V) {mix(to.x, look.x, k), mix(to.y, look.y, k), mix(to.z, look.z, k)};
    film(&at, &to);
}

static __attribute__((noinline)) void house_party(void *player, int ms) {
    if (!STATE[PARTY]) {
        int *new = g_8c6ed4(sizeof(struct party));
        for (u32 i = 0; i < sizeof(struct party) / 4; i++) ((volatile int *) new)[i] = 0;
        STATE[PARTY] = (int) new;
        for (int i = 0; i < 32; i++) OUR->order[i] = i;
        for (int i = 31; i > 0; i--) {
            int k = any(i + 1), t = OUR->order[i];
            OUR->order[i] = OUR->order[k], OUR->order[k] = t;
        }
        OUR->heard = STATE[CALL] >> 4 & 15;
    }
    struct party *p = OUR;
    int order = STATE[CALL] >> 4 & 15, asked = order != p->heard ? order & 7 : 0;
    p->heard = order;
    if (!BATTLE || !STATE[FIGHT] || STATE[SCREEN] != 1) return;
    if (!p->loaded) {                                   /* all at once, while the flight is only beginning */
        p->loaded = 1;
        for (int i = 0; i < SUITS; i++) load_suit(player, &p->suit[i]);
    }
    if (P(player, 0x68) && g_3bd67c(P(player, 0x68)) == 0x15) return;       /* the take-off */
    V mid, d, r, u = {0, 0, 1};
    g_650db8(&mid, *(void **) p_110b1bc[0]);
    g_66c7e4(&d, *(void **) p_110b1bc[0]);
    float k = clamp((float) ms * .006f, 1);
    if (dot(&p->d, &p->d) < .1f) p->d = d;
    p->d.x += (d.x - p->d.x) * k, p->d.y += (d.y - p->d.y) * k, p->d.z += (d.z - p->d.z) * k;
    k = 1 / __builtin_sqrtf(dot(&p->d, &p->d) + .0001f);
    d.x = p->d.x * k, d.y = p->d.y * k, d.z = p->d.z * k;
    r.x = d.y, r.y = -d.x, r.z = 0;                     /* to the right of the way, level */
    k = 1 / __builtin_sqrtf(dot(&r, &r) + .0001f);
    r.x *= k, r.y *= k;
    if (dot(&r, VEC(player, 0xb4)) < 0) r.x = -r.x, r.y = -r.y;
    u.x = r.y * d.z - r.z * d.y, u.y = r.z * d.x - r.x * d.z, u.z = r.x * d.y - r.y * d.x;
    if (u.z < 0) u.x = -u.x, u.y = -u.y, u.z = -u.z;

    int calm = STATE[STEP] == IDLE && !busy(player);
    if ((p->load_time -= ms) <= 0 && calm && !THE(foes)) {      /* one has gone (it can happen when the map changes): another one, in a quiet moment */
        p->load_time = 700;
        for (int i = 0; i < SUITS; i++) if (!stored(&p->suit[i])) {
            load_suit(player, &p->suit[i]);
            break;
        }
    }
    if (p->cool > 0) p->cool -= ms;
    if (asked && asked < 6) p->wish = asked, p->patience = 5000;
    else if ((p->patience -= ms) <= 0) p->wish = 0;
    p->volley -= ms;
    if (asked == 6 && !p->on && p->cool <= 0) {
        p->on = 1, p->left = TEAM + RESERVE, p->lost = 0, p->strike = STRIKE / 2, p->gather = p->volleys = p->cover = 0;
        for (int i = 0; i < TEAM; i++) if (!p->team[i].step) p->team[i].time = 0;       /* one after another */
        if (calm && !in_clouds()) {
            for (int i = 0; i < TEAM; i++) if (!p->team[i].step && join(i, player)) p->left--;
            if (!p->seen++) {                           /* the hangar only once in a flight */
                for (int i = 0; i < TEAM; i++) if (p->team[i].step == COMING) p->team[i].step = STAGED;
                STATE[SHOW] = HANGAR;
            } else STATE[SHOW] = HERO, hud(1), pace(.35f);
            p->set = p->scene_ms = 0;
        }
    } else if (asked == 6 && p->on && !STATE[SHOW]) {     /* back home */
        int up = 0;
        p->left = 0, p->gather = p->volleys = p->cover = 0;
        for (int i = 0; i < TEAM; i++) if (p->team[i].step == FLYING || p->team[i].step == COMING) p->team[i].step = GOING, p->team[i].time = 0, up++;
        p->cool = SHORT_COOL;
        if (up && calm && !in_clouds()) STATE[SHOW] = FAREWELL, p->scene_ms = 0, hud(1), pace(1);
    }
#ifdef TRY
    if (STATE[232]) p->team[STATE[232] >> 16 & 7].hp = STATE[232] & 0xffff, STATE[232] = 0;       /* test: so much health for this one */
#endif
    if (STATE[SHOW]) calm = 0, ms = scene(player, ms);
    if (p->on && !STATE[SHOW]) together(player, &d, ms);
    if (p->on) beside(player, &mid, &d, &r, &u);
    int there = 0;
    for (int i = 0; i < TEAM; i++) {
        struct armor *a = &p->team[i];
        void *o = suit_of(a);
        if (a->step == LENT) {
            there++;
            if (STATE[STEP] == IDLE || STATE[STEP] == LEAVE) change_done(a, player, &mid, &d, &r, &u);
            continue;
        }
        if (!a->step || !o) {
            if (a->step) put_away(a, 0);
            a->time += ms;
            if (p->on && p->left > 0) {
                there++;
                if (a->time > (p->lost ? 1600 : 350 * i) && calm && join(i, player)) p->left--;
            }
            continue;
        }
        there++;
        if (a->step == STAGED) {
            if (!STATE[SHOW]) a->step = COMING, a->time = 0;
            continue;
        }
        if (a->step == FALLING) {
            fly(a, o, player, &mid, &d, &r, &u, ms);
            burn(a, o, "SP_SuiciderEnemyFire", 600, ms);
            plates(o, 1, .5f + .5f * wave(a->time, 256), BURNT);
            if (a->time > 1250 || a->at[2] < -7) explode(a, o);
            continue;
        }
        if (a->step == BURSTING) {                      /* all its plates fly apart */
            a->time += ms;
            plates(o, ease((float) a->time / 420), 1 - clamp((float) a->time / 500, 1), LOOSE);
            VEC(o, 0x10)->z -= (float) ms * .004f;
            g_6c6c24(o, 0, 1);
            if (a->time > 520) put_away(a, o);
            continue;
        }
        a->look -= ms;
#ifdef TRY
        V was = *VEC(o, 0x10);
        if (STATE[227] && !i && !(STATE[TICKS] % 200)) *(V *) &STATE[228] = (V) {was.x + p->d.x * 90, was.y + p->d.y * 90, was.z + p->d.z * 90}, STATE[231]++;
        int walls = p->walls;
        if (STATE[227]) p->walls = walls ? walls : 1;
        if (!STATE[223])                                /* test: how often do they fly into something, with and without looking ahead */
#endif
        if (p->walls && a->look <= 0 && a->step != GOING && !((i + STATE[TICKS]) & 3)) look_ahead(a, o, player, &mid, &d, &r, &u);
        fly(a, o, player, &mid, &d, &r, &u, ms);
#ifdef TRY
        if (p->walls && a->step == FLYING) STATE[233]++, STATE[222] += blocked(player, &was, VEC(o, 0x10));
        p->walls = walls;
        if (p->walls && !i) {
            void *w = g_4e0094(objects(), p->wall[0]);
            const V *t = w ? P(w, 0x1f0) : 0;
            if (t && I(w, 8) != 300029) { V c = {VEC(w, 0x10)->x + (t[0].x + t[1].x + t[2].x) / 3, VEC(w, 0x10)->y + (t[0].y + t[1].y + t[2].y) / 3, VEC(w, 0x10)->z + (t[0].z + t[1].z + t[2].z) / 3},
                b = {c.x - 2.1f, c.y - 1.7f, c.z - 1.3f}, e = {c.x + 2.1f, c.y + 1.7f, c.z + 1.3f}; STATE[225]++, STATE[226] += blocked(player, &b, &e); }
        }
#endif
        if (a->step == COMING && a->time > 1500) a->step = FLYING;
        if (a->step == GOING) {
            if (STATE[SHOW] == FAREWELL) farewell(a, o, i);
            else if (a->time > 2200) put_away(a, o);
            continue;
        }
        if (a->step != FLYING) continue;
        if (a->hp <= 0) {
            lose(a, o);
            continue;
        }
        wounds(a, o, ms);
        if (p->wish == i + 1 && calm && !in_clouds()) {
            p->wish = 0;
            change_into(a, o, player, &mid, &d, &r, &u);
            calm = 0;
            continue;
        }
        fight(a, o, &d, i, ms);
    }
    if (p->on && !there) p->on = 0, p->cool = p->cool > 0 ? p->cool : COOL;
    if (p->on && !STATE[SHOW]) fire_back(&d, ms);
    STATE[TICKS]++;
    p->walls = 0;
}

static void party_over(void) {                          /* the flight has ended: the level takes the suits with it */
    struct party *p = OUR;
    if (!p) return;
    p->on = p->left = p->cool = p->lost = 0;
    p->gather = p->volleys = p->cover = p->set = p->seen = STATE[SHOW] = 0;
    p->d.x = p->d.y = p->d.z = 0;
    for (int i = 0; i < TEAM; i++) trail(&p->team[i], 0, 0), p->team[i].step = p->team[i].id = 0;
    for (int i = 0; i < SUITS; i++) p->suit[i].id = p->suit[i].busy = 0;
    for (int i = 0; i < SHOTS; i++) p->shot[i].id = 0;
    p->loaded = 0;
}

static void party_news(void) {
    struct party *p = OUR;
    int who = 0, health = 0;
    if (p && BATTLE) {
        for (int i = 0; i < TEAM; i++) {
            struct armor *a = &p->team[i];
            if (a->step == NOBODY || a->step == GOING) continue;
            who |= (a->armor + 1) << 6 * i;
            int h = a->hp <= 0 ? 0 : (a->hp + 7) >> 3;
            health |= (h > 31 ? 31 : h) << 5 * i;
        }
        who |= p->on << 30;
        health |= (p->on ? p->left : p->cool > 0 ? p->cool / 2000 + 1 : 0) << 25;
    }
    STATE[NEWS + 2] = who, STATE[NEWS + 3] = health;
    /* and beside the health of the player: how often they fired together 20-22, they shield him 23, a scene 24-25 */
    if (p && BATTLE) STATE[NEWS] |= (p->struck & 7) << 20 | (p->cover ? 1 : 0) << 23 | STATE[SHOW] << 24;
}
