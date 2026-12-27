/* Another suit in the middle of a flight. The called one is a second suit in the air, built from the player's own mesh and
 * animation parts: it comes in from the side, flies next to him, closes in, they change places in a flash, and the old one
 * drifts away. Compiled and linked into libIM3arm32.so by patch_lib.py: g_xxxxxx is the game's function at that address,
 * p_xxxxxx a word of its data (a GOT slot). */
typedef unsigned int u32;
typedef unsigned char u8;
typedef struct { float x, y, z; } V;
#define HID extern __attribute__((visibility("hidden")))
#define I(o, a) (*(int *) ((char *) (o) + (a)))
#define F(o, a) (*(float *) ((char *) (o) + (a)))
#define P(o, a) (*(void **) ((char *) (o) + (a)))
#define VEC(o, a) ((V *) ((char *) (o) + (a)))
#define CALL(o, n) ((int (*)(void *, ...)) (*(void ***) (o))[(n) / 4])

HID void *p_110b3a8[], *p_110b1f8[];                    /* the object manager, the profile (suits) */
HID int STATE[];
HID void *g_8c6ed4(u32);                                /* operator new */
HID void g_6bb594(void *, const u32 *);                 /* SetAdditiveColor: three numbers for the shader of one suit */
HID void *g_5bfde0(int, int *);                         /* a group of settings by its name */
HID void g_880780(float);                               /* Timer::setSpeed */
HID char b_beam_names[], b_put_vec[];                   /* patch_lib.py: names of values for the shaders, 12 bytes each */
HID void g_6b8fb0(void *, int);                         /* CGameObject::CGameObject */
HID void *g_4dbcf0(void *, int, int);                   /* GetComponentTemplateFromObject */
HID void g_41ab74(void *, const void *);                /* STR(STR const &) */
HID void g_418938(void *);                              /* ~STR */
HID void g_6bf1d0(void *, void *);                      /* InitComponentMesh */
HID void *g_6d7ca8(int, void *, void *);                /* CreateComponent */
HID void g_6ba660(void *, void *);                      /* AddComponent */
HID void g_4dbd70(void *, void *);                      /* AddObject */
HID void *g_4e0094(void *, int);                        /* GetGameObjectFromId */
HID void g_6c6c24(void *, int, int);                    /* Sync3DObject */
HID void g_6ef030(void *, const char *, const V *, int, int);    /* SyncSwitchToAnim */
HID const char *g_6ecd4c(void *);                        /* the name of the current one */
HID void *g_5d2028(void *, int);                        /* GetArmorInfoFromId */
HID void *g_5d264c(void *, int);                        /* GetSuitInfoFromId */
HID void g_44b1b4(void *, const char *, u32);           /* STR::assign */
HID void g_650db8(V *, void *);                         /* WayPointMgr::GetMCPos */
HID int g_4a1004(void *);                               /* is he dying? */
HID int g_6b55ac(void *);                               /* hit points */
HID int g_6b55b4(void *);                               /* at most */
HID int g_65519c(void *);                               /* a cinematic is running */
HID int g_3bd67c(void *);                               /* GetCurrentStateType */
HID void g_4ad8b8(void *);                              /* FinaNogs */
HID void g_4b2e54(void *);                              /* InitNogs */
HID void g_5d132c(void *, int);                         /* SetArmor */
HID void g_4a9918(void *, void *);                      /* ChangeSuitTo */
HID void g_627bbc(void *, float);                       /* CCameraMgr::Transform */
HID void g_4a80b0(void *, int);                         /* SetFlyTracerVisible: the boots of everybody */
HID void g_4c586c(void *);                              /* LeaveHoverSpot */
HID void *g_3da274(void *);                             /* gxStateStack::CurrentState */
HID void g_615bfc(void *);                              /* CGameHUD::EnterCutscene, LeaveCutscene */
HID void g_615c40(void *);
HID void *p_110b1b0[], *p_110b3dc[], *p_110b1fc[];      /* the game, the player, the mission */
HID void *p_110b1bc[], *p_110b3e8[], *p_110b244[];                    /* the route, the cinematics, the app */

#define IGOR 17
#define MESH 0x152b87
#define ANIM 0xf5f8cfd
static void *objects(void) { return *(void **) p_110b3a8[0]; }
static void *profile(void) { return *(void **) p_110b1f8[0]; }

/* a piece of scenery */
static void *scenery(void *player, const char *file, const V *at) {
    void *all = objects();
    struct { void *kind, *name; u8 more[8]; } mesh = *(typeof(mesh) *) g_4dbcf0(all, I(player, 8), MESH);
    u32 n = 0;
    while (file[n]) n++;
    g_41ab74(&mesh.name, (char *) g_5d264c(profile(), I(g_5d2028(profile(), 0), 0xac)) + 0xc);
    g_44b1b4(&mesh.name, file, n);
    void *o = g_8c6ed4(0x1b0);
    g_6b8fb0(o, 30001);
    I(o, 0x54) = 1;
    *VEC(o, 0x10) = *at;
    I(o, 4) = I(all, 0x88)++;
    g_6bf1d0(o, &mesh);
    g_418938(&mesh.name);
    CALL(o, 8)(o);
    g_4dbd70(all, o);
    CALL(o, 0xc)(o);
    return o;
}

static void *make(void *player, int armor, const V *at) {
    void *all = objects(), *info = g_5d2028(profile(), armor);
    if ((u32) armor > 31 || I(info, -4) != armor) return 0;    /* the end of the list can look like number 33 */
    void *suit = g_5d264c(profile(), I(info, 0xac));
    struct { void *kind, *name; u8 more[8]; } mesh = *(typeof(mesh) *) g_4dbcf0(all, I(player, 8), MESH);
    g_41ab74(&mesh.name, (char *) suit + 0xc);
    void *o = g_8c6ed4(0x1b0);
    g_6b8fb0(o, 30001);
    I(o, 0x54) = 1;                                     /* to be seen */
    *VEC(o, 0x10) = *at;
    I(o, 4) = I(all, 0x88)++;
    g_6bf1d0(o, &mesh);
    if (armor == IGOR) g_44b1b4((char *) o + 0x168, "igor_", 5);        /* he moves in his own way */
    g_418938(&mesh.name);
    void *moves = g_6d7ca8(ANIM, o, g_4dbcf0(all, I(player, 8), ANIM));
    if (moves) {
        CALL(moves, 8)(moves, 0);
        g_6ba660(o, moves);
    }
    CALL(o, 8)(o);
    g_4dbd70(all, o);
    CALL(o, 0xc)(o);
    F(o, 0x90) = F(o, 0x94) = F(o, 0x98) = 1.2f;        /* as large as the player */
    *((u8 *) o + 0x171) = 1;
    V from = {0, 0, 0};
    g_6ef030(o, "flying_idle", &from, 0, 1);            /* 1 ms: the usual fade begins as a tiny suit */
    return o;
}

#define KIND 30001
enum { CALL = 124, HEARD = 126, FLASH = 127, FIRST = 103, WEAPON = 7,       /* shared with patch_lib.py */
       ID = 129, STEP, TIME, SIDE, NEW, REL, SPEED = REL + 3, OFF = SPEED + 3, ROLL = OFF + 2, SET, HOVER, ALONE, ENEMY,
       SLOWED = 151, REAL, AHEAD, PLANE = AHEAD + 3, SCENE = PLANE + 4, PACE = SCENE + 4, UPRIGHT, GROUP = 95, SCREEN = 101,
       NEWS = 202, BOSS = NEWS + 6, BEATEN, FIGHT, TRAVEL, PARTY, TICKS, FLOWN, WAS, TOLD, STANDS = TOLD + 4, BLAST, FLIGHT = 121 };     /* TOLD: four numbers, FLIGHT counts them */
enum { IDLE, ARRIVE, BESIDE, CLOSE, LEAVE, LAUNCH };       /* patch_lib.py knows CLOSE and LAUNCH too */
#define f(i) (*(float *) &STATE[i])

static float dot(const V *a, const V *b) { return a->x * b->x + a->y * b->y + a->z * b->z; }
static float clamp(float v, float m) { return v > m ? m : v < -m ? -m : v; }
static float wave(int ms, int period) {                 /* -1 .. 1, a sine for the eye */
    int t = ms & (period - 1);                          /* a power of two */
    float x = (float) t * 4 / (float) period - 1;       /* -1 .. 3 */
    return x < 1 ? 1 - x * x : (x - 2) * (x - 2) - 1;
}

static float sine(float turns) {                        /* of so many turns, all the way round */
    int whole = (int) turns;
    float x = turns - (float) whole, y;
    if (x < 0) x += 1;
    y = x < .5f ? 16 * x * (.5f - x) : -16 * (x - .5f) * (1 - x);
    return y * (.775f + .225f * (y < 0 ? -y : y));
}
static float ease(float x) { return x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x); }
static float mix(float a, float b, float k) { return a + (b - a) * k; }

/* what the shader of the suits makes of it (make_shader.py): plates that come off or lock on, and light. All 0..1 */
enum { WHOLE, BURNT = 20, LOCKING = 85, OPENING = 170, LOOSE = 255 };
static void plates(void *o, float open, float light, int kind) {
    u32 c = 0xff000000 | (u32) kind << 16 | (u32) (light * 255) << 8 | (u32) (open * 255);
    if (P(o, 0x174)) g_6bb594(o, &c);
}

/* four numbers for all shaders */
static void tell(int which, int at) {
    register void *group asm("r5") = STATE[GROUP] ? g_5bfde0(0, &STATE[GROUP]) : 0;
    register const char *name asm("r0") = b_beam_names + which * 12;
    register int *v asm("r1") = &STATE[at];
    if (group) asm volatile("bl b_put_vec" : "+r"(name), "+r"(v) : "r"(group) : "r2", "r3", "ip", "lr", "cc", "memory");
}

/* everything goes on more slowly, for as long as this is called every frame */
static void pace(float speed) {
    f(PACE) = speed;
    STATE[SLOWED] = 3;
    g_880780(speed);
}

static int percent(void *o) {
    void *body = o ? P(o, 0x74) : 0;
    int most = body ? g_6b55b4(body) : 0, now = body ? g_6b55ac(body) : 0;
    if (most <= 0 || now <= 0) return 0;
    float k = 100 * (float) now / (float) most;
    return k < 1 ? 1 : k > 100 ? 100 : (int) k;
}

static int in_clouds(void) {                            /* between two maps */
    int *clouds = (int *) STATE[86];
    return clouds && *clouds;
}

HID float p_11103b4[];
#include "textmatch.c"
#include "battle.c"

/* what the app talks about (Commentary.java): written to the file "state" whenever it changes.
 * NEWS: health 0-6, the bar of a boss is there 7, his health 8-14, he is talking 15, how many were beaten 16-19 */
static void party_over(void);
static void party_news(void);
static void news(void) {
    void *player = *(void **) p_110b3dc[0], *mission = *(void **) p_110b1fc[0], *level = P(*(void **) p_110b1b0[0], 0x70);
    void *state = STATE[SCREEN] ? g_3da274((char *) *(void **) p_110b1b0[0] + 4) : 0, *h = state && CALL(state, 0x44)(state) == 3 ? P(state, 8) : 0;
    int now = 0;
    if (h && player) {
        int id = level ? I(level, 0xdc) : -1;           /* his bar is over his head, so ask the level who he is */
        void *boss = id >= 0 ? g_4e0094(objects(), id) : 0;
        int left = percent(boss), talk = mission ? I(mission, 8) : 0;
        now = percent(player);
        if (boss && left) STATE[BOSS] = I(boss, 4), now |= 0x80 | left << 8;
        else if (STATE[BOSS]) {
            boss = g_4e0094(objects(), STATE[BOSS]);
            if (!boss || !percent(boss)) {
                if (now) STATE[BEATEN]++;
                STATE[BOSS] = 0;
            }
        }
        if (talk == 1 || talk == 3) now |= 0x8000;
    } else STATE[BOSS] = 0;
    STATE[NEWS] = now | (STATE[BEATEN] & 15) << 16;
    if (!STATE[SCREEN] || STATE[FLIGHT] != STATE[FLOWN]) {              /* the page with the results can lead right into another flight */
        STATE[FLOWN] = STATE[FLIGHT];
        battle_over();
        party_over();
    }
    STATE[NEWS + 1] = battle_news();
    party_news();
    p_11103b4[0] = !BATTLE ? 90 : STATE[TRAVEL] || in_clouds() ? 135 : 66;     /* how fast he flies: less travelling, more fighting */
}

/* every frame, also in menus */
void tick(void) {
    news();
    if (STATE[SLOWED] && !--STATE[SLOWED]) {
        g_880780(1);
        f(SCENE) = f(SCENE + 1) = 0;
        tell(5, SCENE);
    }
}

/* next to the player, in his directions: REL = right, ahead, up */
static void place(void *o, void *player, float sway) {
    const V *d = VEC(player, 0x9c), *u = VEC(player, 0xa8), *r = VEC(player, 0xb4), *p = VEC(player, 0x10);
    float right = f(REL), ahead = f(REL + 1) + 1.2f, up = f(REL + 2) + sway, a = f(ROLL) * .159f, c = sine(a + .25f), s = sine(a);
    V *at = VEC(o, 0x10), *ou = VEC(o, 0xa8), *or = VEC(o, 0xb4);
    at->x = p->x + r->x * right + d->x * ahead + u->x * up;
    at->y = p->y + r->y * right + d->y * ahead + u->y * up;
    at->z = p->z + r->z * right + d->z * ahead + u->z * up;
    *VEC(o, 0x9c) = *d;
    ou->x = u->x * c + r->x * s;
    ou->y = u->y * c + r->y * s;
    ou->z = u->z * c + r->z * s;
    or->x = r->x * c - u->x * s;
    or->y = r->y * c - u->y * s;
    or->z = r->z * c - u->z * s;
    g_6c6c24(o, 0, 1);
}

static void *other(void) {
    void *o = STATE[ID] ? g_4e0094(objects(), STATE[ID]) : 0;
    return o && I(o, 8) == KIND ? o : 0;
}

/* the game takes him away after this frame: it is going through all of its objects right now */
static void remove_other(void) {
    void *o = other();
    if (o) I(o, 0x64) = 0;
}

/* ---- the called suit leaves its hangar ---- */
#define BEFORE -350                                     /* ms: everything is loaded and the buttons go away */
#define GO 950                                          /* until then it hovers over the runway */
#define GONE 2150

static void *hangar(void) {
    void *o = STATE[SET] ? g_4e0094(objects(), STATE[SET]) : 0;
    return o && I(o, 8) == KIND ? o : 0;
}

static void hud(int away) {
    void *state = g_3da274((char *) *(void **) p_110b1b0[0] + 4), *h = state ? P(state, 8) : 0;
    if (h && *((u8 *) h + 0x2c) != away) (away ? g_615bfc : g_615c40)(h);
}

static void back_in_flight(void) {
    void *o = hangar();
    if (o) {
        I(o, 0x64) = 0;
        hud(0);
    }
    STATE[SET] = 0;
}

static V runway(const V *middle, int t) {               /* where the suit is */
    float s = (float) (t - GO) / 1000;
    V v = *middle;
    if (s < 0) s = 0;
    v.x += -14 + 28 * s * s;
    v.z += 1.3f + 1.6f * s * s + (float) (t < GO ? t : GO) * .0004f;
    return v;
}

static void launch(void *o, int before, int t) {
    if (before == BEFORE || (before < GO && t >= GO)) {
        V from = {0, 0, 0};
        g_6ef030(o, t < GO ? "flying_hover_idle" : "flying_idle", &from, 0, 0);
    }
    g_4a80b0(o, 1);                                     /* to hover switches the boots off, his and the player's */
    *VEC(o, 0x10) = runway(VEC(hangar(), 0x10), t);
    *VEC(o, 0x9c) = (V) {1, 0, 0};
    *VEC(o, 0xa8) = (V) {0, 0, 1};
    *VEC(o, 0xb4) = (V) {0, -1, 0};
    g_6c6c24(o, 0, 1);
}

static void start(int step) { STATE[STEP] = step; STATE[TIME] = 0; }

static void arrive(float right, float up) {
    f(SIDE) = right > -1 ? -1 : 1;                      /* from where there is more room */
    f(REL) = f(SIDE) * 4.5f, f(REL + 1) = -13, f(REL + 2) = 3.2f;        /* from behind, close past the camera */
    f(SPEED) = f(SPEED + 2) = f(ROLL) = 0, f(SPEED + 1) = 40;
    f(OFF) = right, f(OFF + 1) = up;
    start(ARRIVE);
}

/* the look that the game picks: with a power-up, or without */
static void *look(void *player, void *suit) {
    void **name = (void **) ((char *) suit + (I(player, 0x3a8) > 0 ? 0x14 : I(player, 0x3b0) > 0 ? 0x18 : 0xc));
    return I(*name, -0xc) ? name : (void **) ((char *) suit + 0xc);
}

/* some suits wear extra parts: objects of their own, hung on his skeleton (Hammerhead, the War Machines). FinaNogs only forgets
 * them, and their animation would go on moving parts of a skeleton that is gone. Back to their own root, and away with them */
static void take_off_parts(void *player) {
    void *part[2];
    for (int i = 0; i < 2; i++) {
        void **hung = (void **) ((char *) player + 0x6ac + i * 12);     /* the node on his skeleton; behind it the object's number */
        void *o = part[i] = I(hung, 4) > 0 ? g_4e0094(objects(), I(hung, 4)) : 0, *root = o ? P(o, 0x84) : 0;
        if (root && *hung && *hung != root) CALL(root, 0x68)(root, hung);       /* addChild */
    }
    g_4ad8b8(player);
    for (int i = 0; i < 2; i++) if (part[i]) I(part[i], 0x64) = 0;
}

/* another model for the player, with the parts that belong to it. The looks for power-ups have no place to hang them on */
void new_look(void *player, void *name) {
    void *all = profile(), *suit = g_5d264c(all, I(g_5d2028(all, I(all, 0x24)), 0xac));
    const char *a = *(const char **) name, *b = *(const char **) ((char *) suit + 0xc);
    take_off_parts(player);
    g_4a9918(player, name);
    while (*a && *a == *b) a++, b++;
    if (*a == *b) g_4b2e54(player);
}

static void change(void *player) {
    void *all = profile(), *info = g_5d2028(all, STATE[NEW]);
    int old = STATE[WAS] = I(all, 0x24);
    if (!STATE[FIRST]) STATE[FIRST] = old + 1;
    g_5d132c((char *) all + 0x20, STATE[NEW]);
    new_look(player, look(player, g_5d264c(all, I(info, 0xac))));
    V from = {0, 0, 0};
    g_6ef030(player, STATE[UPRIGHT] ? "flying_hover_idle" : "flying_idle", &from, 0, 1);
    if (I(player, 0x390) < 3000) I(player, 0x390) = 3000, I(player, 0x394) = 0;         /* nothing hurts him meanwhile */
    STATE[WEAPON] = -1;                                 /* its special weapon on the button */
    void *o = make(player, old, VEC(player, 0x10));
    STATE[ID] = o ? I(o, 4) : 0;
}


/* in front of a boss he hovers upright: his boots are at his place then */
static int upright(void *player) {
    const char *n = g_6ecd4c(player);
    if (n && n[0] == 'i' && n[1] == 'm') n += 4;        /* im3_hover_stance and its like */
    if (n && n[0] == 'h') STATE[STANDS] = 1;            /* hover_... */
    else if (n && n[0] == 'f' && !(n[7] == 'h' && n[8] == 'u'))         /* when he is hurt he stays as he was */
        STATE[STANDS] = (n[7] == 'h' && n[8] == 'o') || (n[7] == 't' && n[8] == 'o');       /* flying_hover_idle, flying_to_hover_... */
    return STATE[STANDS];
}
static void pose(void *o, int fade) {
    V from = {0, 0, 0};
    g_6ef030(o, STATE[UPRIGHT] ? "flying_hover_idle" : "flying_idle", &from, 0, fade);
    if (STATE[UPRIGHT]) g_4a80b0(o, 1);                 /* to hover switches the boots off */
}

static int busy(void *player) {
    void *automat = P(player, 0x68);
    return *((u8 *) player + 0x27d) || I(player, 0x258) || g_4a1004(player) || g_65519c(*(void **) p_110b3e8[0]) || g_6b55ac(P(player, 0x74)) <= 0 ||
           (automat && g_3bd67c(automat) == 0x15);      /* the take-off */
}

/* the picture is taken from here; the game's own camera goes on by itself and has it back afterwards */
static void film(const V *at, const V *to) {
    void *scene = P(*(void **) p_110b244[0], 0x314), *cam = scene ? P(scene, 0xe8) : 0;
    V up = {0, 0, 1};
    if (!cam) return;
    CALL(cam, 0xb8)(cam, at);
    CALL(cam, 0x130)(cam, to);
    CALL(cam, 0x13c)(cam, &up);
}

#ifdef TRY
#include "try.h"
#endif

/* the suits change: ms of real time */
#define MERGE 850                                       /* the called one is around him */
#define LOCKED 2350                                     /* the last plate, a flash, and the old suit comes off */
#define OVER 3300
#include "party.c"
static void around(void *player) {                      /* time slows down, and the camera goes round to his front */
    void *scene = P(*(void **) p_110b244[0], 0x314), *cam = scene ? P(scene, 0xe8) : 0;
    const V *d = (V *) &STATE[AHEAD];
    V middle = *VEC(player, 0x10), *p = &middle;        /* his model is ahead of his place */
    float t = f(REAL), k;
    middle.x += d->x * 1.2f, middle.y += d->y * 1.2f;
    if (STATE[UPRIGHT]) middle.z += 1.05f;
    if (!cam) return;
    V from = *((V *(*)(void *)) (*(void ***) cam)[0xb4 / 4])(cam), to, at, look = middle;
    to = *((V *(*)(void *)) (*(void ***) cam)[0x134 / 4])(cam);
    float side = f(SIDE), far, high, turn;
    if (t < LOCKED) {
        k = ease(t / LOCKED);
        turn = mix(.44f, .11f, k), far = mix(4.4f, 2.5f, k), high = mix(1.2f, .1f, k);        /* turns away from straight ahead */
        if (STATE[UPRIGHT]) far *= 1.3f;
        k = ease(t / 750);
    } else {                                            /* the flash hides the cut to right behind him */
        k = ease((t - LOCKED) / (OVER - LOCKED));
        turn = .5f, far = 2.6f, high = .55f;
    }
    float c = sine(turn + .25f) * far, s = sine(turn) * far * side;
    at = (V) {p->x + d->x * c + d->y * s, p->y + d->y * c - d->x * s, p->z + high};
    look.z += .05f;
    at = (V) {mix(from.x, at.x, t < LOCKED ? k : 1 - k), mix(from.y, at.y, t < LOCKED ? k : 1 - k), mix(from.z, at.z, t < LOCKED ? k : 1 - k)};
    look = (V) {mix(to.x, look.x, t < LOCKED ? k : 1 - k), mix(to.y, look.y, t < LOCKED ? k : 1 - k), mix(to.z, look.z, t < LOCKED ? k : 1 - k)};
    film(&at, &look);
}

/* the last step of the cameras' update */
void camera(void *all, float dt) {
    g_627bbc(all, dt);
    int t = STATE[TIME];
    if (STATE[SHOW]) {
        if (*(void **) p_110b3dc[0] && objects()) scene_camera(*(void **) p_110b3dc[0]);
    } else if (STATE[SLOWED] && *(void **) p_110b3dc[0] && f(REAL) < OVER) around(*(void **) p_110b3dc[0]);
    if (STATE[STEP] == LAUNCH && t >= 0 && *(void **) p_110b3dc[0] && objects() && hangar()) {
        const V *middle = VEC(hangar(), 0x10);
        V to = runway(middle, t), at = *middle;
        float s = (float) (t - GO) / 1000, chase = s > .45f ? s - .45f : 0;
        at.x += -9.8f + (float) t * .0005f + 28 * chase * chase, at.y -= 1.9f, at.z += .8f + chase;
        to.z += s < 0 ? 1.1f : s < .5f ? 1.1f - 1.8f * s : .2f;         /* a standing suit is above its place */
        film(&at, &to);
    }
#ifdef TRY
    try_camera();
#endif
}

/* he stops, hovers and shoots until the map's script lets him go: that may wait for troops which never came */
static void hover(void *player, int ms) {
    if (!*((u8 *) player + 0x27d)) STATE[HOVER] = STATE[ALONE] = 0;
    else {
        STATE[HOVER] += ms;
        STATE[ALONE] = STATE[ENEMY] ? 0 : STATE[ALONE] + ms;
        if (STATE[ALONE] > 5000 || STATE[HOVER] > 25000) g_4c586c(player);
    }
    STATE[ENEMY] = 0;
}

/* once per frame, from the player's own update */
void companion(void *player, int ms) {
#ifdef TRY
    try_frame(player);
#endif
    battle(player, ms > 50 ? 50 : ms);
    house_party(player, ms > 50 ? 50 : ms);
    int call = (u32) STATE[CALL] >> 8, step = STATE[STEP];
#ifdef STRESS
    call = stress(step, player);
#endif
    void *o = other();
    if (ms > 50) ms = 50;
    hover(player, ms);
    if (step != CLOSE && step != LEAVE) upright(player);
    float dt = (float) ms / 1000;
    if (o && !I(o, 0x64)) return;                       /* on his way out */
    if (step != IDLE && step != CLOSE && !o) {          /* the flight ended meanwhile */
        start(step = IDLE);
        STATE[ID] = 0;
        back_in_flight();
    }
    if (call != STATE[HEARD] && !(call & 0x3f)) {       /* called off, or, once he has changed, only settled */
        STATE[HEARD] = call;
        if (step == LAUNCH) back_in_flight();
        if (step != IDLE && step != LEAVE) {
            if (step == CLOSE) f(REAL) = LOCKED, hud(0);
            else f(REAL) = OVER;
            start(step = LEAVE);
        }
    }
    V middle, off;
    g_650db8(&middle, *(void **) p_110b1bc[0]);
    const V *p = VEC(player, 0x10);
    off.x = p->x - middle.x;
    off.y = p->y - middle.y;
    off.z = p->z - middle.z;
    float right = dot(&off, VEC(player, 0xb4)), up = dot(&off, VEC(player, 0xa8));
    if (call != STATE[HEARD] && step == IDLE && !busy(player) && !STATE[SHOW]) {
        STATE[HEARD] = call;
        int armor = (call & 0x3f) - 1;
        if ((u32) armor > 31 || armor == I(profile(), 0x24) || in_the_team(armor)) return;
        STATE[NEW] = armor;
        if (call & 0x40 || in_clouds()) {       /* no scene: JARVIS sent it, or the maps are changing */
            o = make(player, armor, p);
            if (!o) return;
            STATE[ID] = I(o, 4);
            arrive(right, up);
            return;
        }
        V far = {p->x, p->y, p->z + 900};
        o = make(player, armor, &far);
        if (!o) return;
        STATE[ID] = I(o, 4);
        STATE[SET] = 0;                                 /* the hangar is loaded a frame later: both at once are felt */
        start(step = LAUNCH);
        STATE[TIME] = BEFORE;
        return;
    }
    if (step == IDLE) return;
#ifdef STRESS
    STATE[TIME] += ms * STATE[193];
#endif
    int t = STATE[TIME] += ms;
    if (step == LAUNCH) {
        if (I(player, 0x390) < 3000) I(player, 0x390) = 3000, I(player, 0x394) = 0;     /* nobody steers him meanwhile */
        if (!STATE[SET] && !in_clouds()) {
            V here = *VEC(o, 0x10);
            STATE[SET] = I(scenery(player, "space_harbor_F_hangar.bdae", &here), 4);
            hud(1);
            launch(o, BEFORE, t = STATE[TIME] = BEFORE);
            return;
        }
        if (t < GONE && hangar() && !in_clouds()) {
            launch(o, t - ms, t);
            return;
        }
        back_in_flight();
        arrive(right, up);
        step = ARRIVE;
        t = 0;
    }
    float to[3] = {f(SIDE) * 1.7f, .35f, .1f}, w = step == ARRIVE ? 2 : 2.4f;
    if (step == ARRIVE && t > 2300) {
        start(step = BESIDE);
        if ((STATE[UPRIGHT] = upright(player)) != 0 && o) pose(o, 0);
    }
    if (step == BESIDE && t > 500 && !busy(player)) {
        start(step = CLOSE);
        f(REAL) = 0;
        STATE[UPRIGHT] = upright(player);
        *(V *) &STATE[AHEAD] = *VEC(player, 0x9c);
        f(PACE) = 1;
        hud(1);
    }
    if (step == CLOSE || (step == LEAVE && f(REAL) < OVER)) {
        const V *d = VEC(player, 0x9c);
        V *ahead = (V *) &STATE[AHEAD];
#ifdef STRESS
        ms *= 1 + STATE[193];
#endif
        float real = (float) ms / f(PACE), was = f(REAL), now = f(REAL) = was + real, k = clamp(real * .004f, 1), size;
        ahead->x += (d->x - ahead->x) * k, ahead->y += (d->y - ahead->y) * k, ahead->z = 0;
        size = 1 / __builtin_sqrtf(dot(ahead, ahead) + .0001f);
        ahead->x *= size, ahead->y *= size;
        if (I(player, 0x390) < 3000) I(player, 0x390) = 3000, I(player, 0x394) = 0;
        f(SCENE) = now < LOCKED ? ease(now / 500) : 1 - ease((now - LOCKED) / 700);     /* black bars */
        pace(now < LOCKED ? mix(1, .22f, ease(now / 600)) : mix(.3f, 1, ease((now - LOCKED) / 500)));
        /* boots 0, helmet 1 */
        const V *n = STATE[UPRIGHT] ? VEC(player, 0xa8) : d;
        f(PLANE) = n->x * .42f, f(PLANE + 1) = n->y * .42f, f(PLANE + 2) = n->z * .42f, f(PLANE + 3) = -dot(n, p) * .42f;
        tell(4, PLANE);
        tell(5, SCENE);
        dt = real / 1000;
        if (step == CLOSE) {
            float done = clamp((now - MERGE) / (LOCKED - 300 - MERGE), 1), open = ease((now - 350) / 450) * .93f, on = clamp((now - LOCKED + 350) / 350, 1);
            if (done < 0) done = 0;
            to[0] = to[1] = to[2] = 0, w = 6;
            if (now > MERGE - 200) f(REL) = f(REL + 1) = f(REL + 2) = 0;
            if (was < 350 && now >= 350) {              /* both in step */
                pose(player, 0);
                if (o) pose(o, 0);
            }
            if (was < MERGE && now >= MERGE) take_off_parts(player);
            if (on < 0) on = 0;
            if (o) plates(o, now < MERGE ? open : done, on * on * .8f, now < MERGE ? LOOSE : LOCKING);
            plates(player, done, 0, now < MERGE ? WHOLE : OPENING);
            if (g_4a1004(player) || now >= LOCKED) {
                if (o) {                                /* first, so that his model is there for the player a frame later */
                    STATE[FLASH] = 256;
                    remove_other();
                    return;
                }
                change(player);
                o = other();
                f(REAL) = LOCKED;
                hud(0);
                f(REL) = f(REL + 1) = f(REL + 2) = 0;
                f(SPEED) = f(SIDE) * 2.2f, f(SPEED + 1) = -.6f, f(SPEED + 2) = .9f;
                start(step = LEAVE);
            }
        }
        if (step == LEAVE) {
            float k = (now - LOCKED) / 700;
            if (o) plates(o, k < 0 ? 1 : 1 - ease(k), 0, k < 1 ? LOOSE : WHOLE);
            plates(player, 0, k < 0 ? .8f : .8f - .8f * ease(k), WHOLE);
        }
    }
    /* he does not move with the player like one piece: every dodge of his is made up for a moment later */
    f(REL) -= clamp(right - f(OFF), .5f) * .75f;
    f(REL + 2) -= clamp(up - f(OFF + 1), .5f) * .75f;
    f(OFF) = right, f(OFF + 1) = up;
    for (int i = 0; i < 3; i++) {
        float a = step == LEAVE ? (i == 0 ? f(SIDE) * 1.5f : i == 1 ? -1.0f : 1.1f) : w * w * (to[i] - f(REL + i)) - 2 * w * f(SPEED + i);
        f(SPEED + i) += a * dt;
        f(REL + i) += f(SPEED + i) * dt;
    }
    if (step == ARRIVE && t < 1500) f(ROLL) = f(SIDE) * -6.283f * ease((float) (t - 250) / 1100);         /* once round himself */
    else f(ROLL) = step == ARRIVE && t < 1550 ? 0 : f(ROLL) + (clamp(f(SPEED) * .22f, .75f) - f(ROLL)) * clamp(5 * dt, 1);
    if (step == LEAVE && t > 3200) {
        remove_other();
        start(IDLE);
        return;
    }
    if (o) place(o, player, step == CLOSE ? 0 : wave(t, 2048) * .05f);
}
