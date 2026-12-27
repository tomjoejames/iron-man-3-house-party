/* The game compares the name of everything it loads with some hundred patterns ("wall_*", "[a-z]+_lod"). Its own matcher calls a function
   for every letter and starts anew at every letter; this one gives the same answers in one go. */
typedef struct node { int (*test)(struct node *, const char *); void *free; __INTPTR_TYPE__ is; void *drop; struct node *before, *next; } node;
HID int g_3b6008(node *, const char *), g_3b5fe8(node *, const char *), g_3af0c0(node *, const char *);          /* a letter, any letter, the end */
HID int g_3b602c(node *, const char *), g_3b5f50(node *, const char *), g_3b5ecc(node *, const char *);          /* a set, any number, one or more */

static int in_set(const signed char *set, signed char c) {
    for (set += 4; *set; ) {
        if (*set == 1) { if (c >= set[1] && c <= set[2]) return 1; set += 3; }
        else if (*set == 2) { if (c == set[1]) return 1; set += 2; }
        else return 0;                                                       /* the game would hang here */
    }
    return 0;
}

static __attribute__((noinline)) int fits(node *n, const char *p) {
    for (; n; n = n->next) {
        int (*t)(node *, const char *) = n->test;
        if (t == g_3b6008) { if (n->is != (signed char) *p++) return 0; }
        else if (t == g_3b5fe8) { if (!*p++) return 0; }
        else if (t == g_3b602c) { if (!in_set((const signed char *) n->is, *p++)) return 0; }
        else if (t == g_3af0c0) return !*p && !n->next;
        else if (t == g_3b5f50 || t == g_3b5ecc) {
            const char *q = p; node *one = (node *) n->is;
            if (one->test == g_3b5fe8 && !one->next) while (*q) q++;
            else while (*q && fits(one, q)) q++;
            if (t == g_3b5ecc && q == p) return 0;
            if (!n->next) return 1;
            for (; q >= p; q--) if (fits(n->next, q)) return 1;
            return 0;
        } else return t(n, p);
    }
    return 1;
}

int text_match(node *n, const char *s) {
    if (n->is == '^') return fits(n->next, s) ? 0 : -1;
    int first = n->test == g_3b6008 ? n->is : 0, all = n->test == g_3b5f50 && ((node *) n->is)->test == g_3b5fe8 && !((node *) n->is)->next;
    for (const char *p = s; ; p++) {
        if ((!first || first == (signed char) *p) && fits(n, p)) return p - s;
        if (all || !*p || !p[1]) return -1;                                  /* "anything" did not help here, so it will not help further on */
    }
}
