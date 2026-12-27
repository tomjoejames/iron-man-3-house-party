"""Adds two-handed firing, the super speed switch, choosing the special weapon, fast special
recharge, owning every armor, flying through all six maps in one run, and skipping the
tutorial and the logos to libIM3arm32.so.
usage: patch_lib.py in.so out.so      (needs clang and pyelftools)
Each change only runs when ModMenu lists its functions in aot_skip.txt."""
import os, re, struct, subprocess, sys, tempfile
from elftools.elf.elffile import ELFFile
src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
CAVE, STATE = 0x10c26e0, 0x1162e00       # padding after segment 1; slack after .bss
CAVE2, CAVE2_END = 0x82c9a4, 0x82f490    # CLiSPShadowReceiverTarget::computeConvexHullV2 and most of computeConvexHull (0x82e5a0):
                                         # no call, table or address leads into them
CAVE3, CAVE3_END = 0x8242d8, 0x824e50    # CMeshConnectivity::creatEdgeList: nothing leads into it either
# nothing leads into these either; they hold companion.c, one function here and one there: Json::Reader::getFormatedErrorMessages, gameswf::resample
# (two), S3DSShaderFixedFragment::serializeAttributes, Curl_ftp_parselist, glf::Fs::LoadObfuscationMap, gameswf::FilterEngine::run, GenerateHDIDFV,
# deque<glotv3::Event>, compareParameter
CAVES = [(0xdc5df4, 0xdc75b8), (0xa99070, 0xa9a784), (0x77b9ac, 0x77ccc0), (0xcd9d88, 0xcdad5c), (0x99cc18, 0x99d920), (0xa7cce0, 0xa7d93c),
         (0xc8ea5c, 0xc8f678), (0xe87f58, 0xe88aec), (0x7a47a0, 0x7a522c),
         # glitch::io::save (two), CJacobianIK::compute and computeLiSPMatrix, FireBarrageBullet, curl_formadd, IAPMgr::transformPrice, SceneNode, PKCS7_dataDecode, png_set_quantize
         (0x87d930, 0x87ec14), (0x822ddc, 0x823fec), (0x728eb0, 0x7299d8), (0xcd88c4, 0xcd922c), (0x55c730, 0x55d034), (0xa22fc0, 0xa23878),
         (0xd4a178, 0xd4aa24), (0x963238, 0x963ad8)]
COND = {'': 14, 'eq': 0, 'ne': 1, 'hs': 2, 'lo': 3, 'mi': 4, 'pl': 5, 'hi': 8, 'ls': 9, 'ge': 10, 'lt': 11, 'gt': 12, 'le': 13}
def asm(text, addr):
    """assemble ARM code placed at addr; branches to absolute addresses are encoded here"""
    jumps = []
    def mark(m):
        jumps.append((COND[m[2]] << 28 | (0xb if m[1] else 0xa) << 24, int(m[3], 16)))
        return f'.word {0xdead0000 + len(jumps) - 1:#x}'
    text = re.sub(r'\bb(l??)(' + '|'.join(COND) + r') #(0x[0-9a-f]+)', mark, text)
    with tempfile.TemporaryDirectory() as t:
        open(t + '/a.s', 'w').write('.syntax unified\n.arm\n' + text + '\n')
        subprocess.run(['clang', '-target', 'armv7a-none-eabi', '-c', t + '/a.s', '-o', t + '/a.o'], check=True)
        with open(t + '/a.o', 'rb') as f:
            elf = ELFFile(f)
            assert not elf.get_section_by_name('.rel.text')
            code = bytearray(elf.get_section_by_name('.text').data())
    for o in range(0, len(code), 4):
        w, = struct.unpack_from('<I', code, o)
        if w >> 16 == 0xdead:
            op, target = jumps[w & 0xffff]
            struct.pack_into('<I', code, o, op | ((target - addr - o - 8) >> 2) & 0xffffff)
    return bytes(code)
def put(a, old, new):
    assert d[a:a+4].hex() == old, f'{a:x}: {d[a:a+4].hex()} != {old}'   # vaddr == offset in segment 1
    d[a:a+len(new)] = new

# grow segment 1 over the cave and segment 2 over the state block
phoff, = struct.unpack_from('<I', d, 28); n, = struct.unpack_from('<H', d, 44)
for i in range(n):
    p = phoff + 32*i; t, off, va, pa, fs, ms = struct.unpack_from('<6I', d, p)
    if t == 1 and va == 0: struct.pack_into('<2I', d, p+16, 0x10c3000, 0x10c3000)
    if t == 1 and va == 0x10c4290: struct.pack_into('<I', d, p+20, STATE + 0x400 - va)
assert not any(d[CAVE:0x10c3000])

# state: +0 speed 0 to 4, +4 finger 2 down (1 = new), +8 id, +12 x, +14 y,
#        +20 fingers on both halves, +24 chosen special weapon + 1 (0 = the suit's own), +28 weapon shown in the HUD
# all maps in one run: +32 map file being loaded, +36 map the run starts in, +40 map new blocks come from,
#        +44 blocks made from it, +48 last used row of the list below, +52 map whose sky is shown,
#        +56.. number of blocks after each of the six files, +80.. the last 32 blocks made and their map
# +348 a block is being made right now, +352 the newest block, if it leads into the clouds, +356 (byte) it is the first of a map, +357 (byte) a fight is due
# +400 how far the clouds are closed while the scenery is exchanged, 0 to 256
# +416 part of the 3D picture that is drawn (256 = all), +420 average frame time in 1/16 ms, +424 frames to wait, +428 good frames
#      in a row, +432 how many of them are needed, +436 the size can be changed (counts down)
# +440 and +460 the beams of finger 1 and 2: 0 none, 1 down, 2 on; +4 its place; +8 hand (1 left); +12 strength 0 to 256; +16 since when
# +404 screen: 1 flying, 2 pause menu, 4 results, 3 any other in a mission; +408 our own music was on; +412 the armor the flight
#      began with + 1; +480 mission time, +484 number of the flight, +488 map we are on the way to + 1; +492 all this in one word
#      for the app, +500 as it was last told; +496 from the app: own music on, suit that is called << 8; +504 the last call done;
#      +508 flash of a new suit 256 to 0
# -12 the pattern of the newest block, -8 when the player came to this map, -4 the block before was outdoors
# +360 clouds and +364 SPEED as the shaders have them, +368 both, +372 mission running, +376 clock, +380 "Global"
# +336 firing state and touch points of finger 2 (see FIELDS), +340 time of the last frame it was down, +344 clouds between two maps
blocks = {}
def build(name, text, lits):
    """two passes: first finds label addresses, second fills pc-relative literals"""
    global cur
    body = text + '\n' + '\n'.join(f'lit_{l}: .word 0' for l, _ in lits)
    code = bytearray(asm(body, cur))
    base = len(code) - 4*len(lits)
    for k, (l, target) in enumerate(lits):
        # find the add for this literal: its ldr is "ldr rX,[pc,#..]" pointing at the literal slot
        slot = base + 4*k
        for o in range(0, base, 4):
            w, = struct.unpack_from('<I', code, o)
            if w & 0x0fff0000 == 0x059f0000 and o + 8 + (w & 0xfff) == slot:
                struct.pack_into('<i', code, slot, target - (cur + o + 4 + 8)); break
        else: raise SystemExit('literal not used: ' + l)
    # every jump out of the block must land where it was written (clang gets absolute targets wrong)
    want = sorted(int(t, 16) for t in re.findall(r'^\s*b[a-z]*\s+#(0x[0-9a-f]+)', text, re.M))
    got = []
    for o in range(0, base, 4):
        w, = struct.unpack_from('<I', code, o)
        if w >> 25 & 7 == 5:
            t = cur + o + 8 + ((w & 0xffffff) - (w >> 23 & 1) * 0x1000000) * 4
            if not cur <= t < cur + base: got.append(t)
    assert want == sorted(got), (name, [hex(x) for x in want], [hex(x) for x in got])
    blocks[name] = cur; take(name, cur, len(code))
    d[cur:cur+len(code)] = code; cur += len(code)
used = []        # (from, to, name): two pieces of code must never lie on top of each other
def take(name, at, size):
    for a, b, n in used: assert at + size <= a or b <= at, f'{name} at {at:#x} would overwrite {n} at {a:#x}'
    used.append((at, at + size, name))
late = []        # places in the C code that wait for a block written further down: b_name
def compiled(path, caves):
    """compile a C file, place its functions in unused ones and join them to the game: g_xxxxxx and p_xxxxxx are addresses"""
    free = [list(c) for c in caves]
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['clang', '-target', 'armv7a-none-eabi', '-marm', '-mcpu=cortex-a8', '-mfpu=vfpv3-d16', '-mfloat-abi=softfp', '-Os', '-fPIC',
                        '-fvisibility=hidden', '-ffreestanding', '-ffunction-sections', '-fno-unwind-tables', '-fno-exceptions', '-fno-stack-protector',
                        '-fomit-frame-pointer', '-fno-math-errno', '-fno-jump-tables', '-Wall', *os.environ.get('TRY', '').split(), '-c', path, '-o', t + '/c.o'], check=True)
        with open(t + '/c.o', 'rb') as f:
            elf = ELFFile(f); place = {}; parts = []
            for i, x in enumerate(elf.iter_sections()):
                if x['sh_flags'] & 2 and x['sh_size'] and x.name.startswith(('.text', '.rodata')): parts.append((x['sh_size'], i, x))
                else: assert not (x['sh_flags'] & 1 and x['sh_size']), f'{x.name}: put variables in STATE'
            for size, i, x in sorted(parts, key=lambda q: -q[0]):       # the largest first, each into the fullest place where it fits
                fits = [c for c in free if (c[0] + 7 & ~7) + size <= c[1]]
                assert fits, f'{path}: no room for {x.name}, {size} bytes'
                c = min(fits, key=lambda q: q[1] - q[0]); at = c[0] + 7 & ~7
                place[i] = at; code = x.data(); take(x.name, at, len(code)); d[at:at+len(code)] = code; c[0] = at + len(code)
            names = elf.get_section_by_name('.symtab')
            def join(o, kind, to):
                w, = struct.unpack_from('<I', d, o)
                if kind == 3: w = (w + to - o) & 0xffffffff                                             # R_ARM_REL32
                elif kind in (28, 29): w = w & 0xff000000 | (((w & 0xffffff ^ 0x800000) - 0x800000) + (to - o >> 2)) & 0xffffff    # CALL, JUMP24
                else: raise SystemExit(f'{path}: relocation {kind}')
                struct.pack_into('<I', d, o, w)
            def where(y):
                if y['st_shndx'] in place: return place[y['st_shndx']] + y['st_value']
                return STATE if y.name == 'STATE' else int(re.fullmatch('[gp]_([0-9a-f]+)', y.name)[1], 16)
            for x in elf.iter_sections():
                if x['sh_type'] != 'SHT_REL' or x['sh_info'] not in place: continue
                for r in x.iter_relocations():
                    o = place[x['sh_info']] + r['r_offset']; y = names.get_symbol(r['r_info_sym'])
                    if y.name.startswith('b_'): late.append((join, o, r['r_info_type'], y.name[2:]))
                    else: join(o, r['r_info_type'], where(y))
            for y in names.iter_symbols():
                if y['st_info']['bind'] == 'STB_GLOBAL' and y['st_shndx'] in place: blocks[y.name] = where(y)
            print(path, sum(q[0] for q in parts), 'bytes, room left', sum(c[1] - c[0] for c in free))
            return max(free, key=lambda c: c[1] - c[0])
SPARE = compiled('companion.c', CAVES)       # the largest place that is still free
cur = CAVE
def lit(reg, target, lab): return f'ldr {reg}, lit_{lab}\nadd {reg}, pc, {reg}\n'

# a touch that is not the tracked finger: remember it instead of dropping it
build('began_other', 'beq #0x4c2a98\n' + lit('r3', STATE, 'a') + '''
 ldr r2, [r3, #4]
 cmp r2, #0
 bne #0x4c2a88
 str r6, [r3, #8]
 ldr r2, [sp, #0x48]
 str r2, [r3, #12]
 mov r2, #1
 str r2, [r3, #4]
 b #0x4c2a88''', [('a', STATE)])
# finger 2 becomes the tracked finger once finger 1 is gone
build('began_main', lit('r3', STATE, 'a') + '''
 ldr r2, [r3, #8]
 cmp r2, r6
 moveq r2, #0
 streq r2, [r3, #4]
 ldr r3, [r4, #0x2f0]
 ldr r2, [r4, #0x258]
 b #0x4c2a9c''', [('a', STATE)])
build('moved_other', lit('r3', STATE, 'a') + '''
 mov ip, #0
 ldr r2, [r3, #4]
 cmp r2, #0
 beq #0x4c2d10
 ldr r2, [r3, #8]
 cmp r2, r6
 ldreq r2, [sp, #0x48]
 streq r2, [r3, #12]
 b #0x4c2d10''', [('a', STATE)])
build('ended', lit('r3', STATE, 'a') + '''
 ldr r2, [r3, #8]
 cmp r2, r5
 moveq r2, #0
 streq r2, [r3, #4]
 ldr r2, [r4, #0x300]
 b #0x4c2ed4''', [('a', STATE)])
# special recharge x10: load 0.01 instead of 0.001. The constant itself must stay as it is,
# because the recompiled version of this function reads it too (it runs when the switch is off).
build('recharge', '''movw r1, #0xd70a
 movt r1, #0x3c23
 .word 0xee071a90          @ vmov s15, r1
 b #0x4a3208''', [])

G_GAME, G_MISSION, G_OBJS, G_CINEMA, G_MC = 0x110b1b0, 0x110b1fc, 0x110b3a8, 0x110b3e8, 0x110b3dc    # GOT slots
region2 = []
def second_region():
    """the next blocks go into the unused function"""
    global cur
    region2.append(cur); assert cur <= 0x10c3000
    cur = CAVE2 + 4
# exchange the firing state of the player (r4) with that of finger 2 (r6)
FIELDS = [0x290, 0x294, 0x298, 0x29c, 0x2a4, 0x2f0, 0x2f4, 0x2f8, 0x2fc, 0x300, 0x304, 0x308, 0x30c, 0x3fc, 0x40c, 0x42c, 0x434]
TABLE = cur
d[cur:cur+36] = struct.pack('<17Hxx', *FIELDS); cur += 36
build('swap', lit('r0', TABLE, 't') + '''
 mov r1, #0
swap_word:
 ldrh r2, [r0], #2
 ldr r3, [r4, r2]
 ldr ip, [r6, r1]
 str ip, [r4, r2]
 str r3, [r6, r1]
 add r1, r1, #4
 cmp r1, #0x44
 blt swap_word
 ldrb r3, [r4, #0x3f8]
 ldrb ip, [r6, #0x44]
 strb ip, [r4, #0x3f8]
 strb r3, [r6, #0x44]
 ldrb r3, [r4, #0x4e8]
 ldrb ip, [r6, #0x45]
 strb ip, [r4, #0x4e8]
 strb r3, [r6, #0x45]
 bx lr''', [('t', TABLE)])
build('frame', ('''push {r4, r5, r6, r7, r8, r9, sl, fp, lr}
 sub sp, sp, #0x3c
 mov r4, r0
 bl #0x4c0a98
''' + lit('r5', STATE, 's') + '''
 mov r0, #0
 str r0, [r5, #20]
''' + lit('r0', G_CINEMA, 'c') + '''
 ldr r0, [r0]
 ldr r0, [r0]
 bl #0x65519c
 cmp r0, #0
 ldreq r0, [r5]
 movne r0, #0               @ no super speed during cutscenes
 ldr r1, [r4, #0x398]
 cmp r0, #0
 beq speed_off
 vmov s0, r0                @ 1 to 4: 1.375, 1.75, 2.125 or 2.5 times as fast
 vcvt.f32.s32 s0, s0
 vmov.f32 s1, #0.375
 vmov.f32 s2, #1.0
 vmla.f32 s2, s0, s1
 cmp r1, #0
 movgt r1, #1000            @ switched on: keep the boost from running out
 strgt r1, [r4, #0x398]
 vstrgt s2, [r4, #0x39c]
 bgt weapon
 mov r0, r4
 vmov r1, s2
 movw r2, #1000
 bl #0x4a1948
 b weapon
speed_off:
 cmp r1, #1
 movgt r1, #1
 strgt r1, [r4, #0x398]
weapon:                     @ redraw the special button when another weapon was chosen
 ldr r0, [r5, #24]
 ldr r1, [r5, #28]
 cmp r0, r1
 beq fire
 str r0, [r5, #28]
''' + lit('r0', G_GAME, 'w') + '''
 ldr r0, [r0]
 ldr r0, [r0]
 add r0, r0, #4
 bl #0x3da274
 ldr r0, [r0, #8]
 cmp r0, #0
 beq fire
 bl #0x615ce4
 cmp r0, #0
 beq fire
 mov r6, r0
 bl #0x6213a4
 add r0, r4, #0x5a0         @ and show it again as full as it was
 vldr s15, [r0, #0xc]
 vcvt.s32.f32 s15, s15
 vmov r1, s15
 mov r0, r6
 bl #0x615d98
fire:
 ldr r0, [r5, #4]
 cmp r0, #0
 beq done
''' + lit('r0', G_GAME, 'g') + '''
 ldr r0, [r0]
 ldr r0, [r0]
 ldr r1, [r5, #8]
 bl #0x3b7eb0
 cmp r0, #0
 streq r0, [r5, #4]
 beq done
 ldrb r0, [r4, #0x3f5]
 cmp r0, #0
 bne two
 mov r0, #200               @ finger 1 was lifted: finger 2 becomes the main finger, without a pause
 str r0, [r4, #0x2a4]
 ldr r0, [r5, #8]
 str r0, [sp, #0x1c]
 ldr r0, [r5, #12]
 str r0, [sp, #0x20]
 mov r0, r4
 add r1, sp, #8
 bl #0x4c2a10
 b done
two:
 add r0, sp, #8
 bl #0x469c30
 ldr r0, [sp, #8]
 asr r0, r0, #1
 ldrsh r7, [r5, #12]
 ldrsh r8, [r5, #14]
 cmp r7, r0
 movlt r9, #1               @ left half of the screen: left hand
 movge r9, #0
 ldrb r0, [r4, #0x4e8]
 cmp r0, r9
 movne r0, #1
 moveq r0, #0
 str r0, [r5, #20]
 ldr r0, [r4, #0x258]
 cmp r0, #0
 bne done
 ldrb r0, [r4, #0x400]
 cmp r0, #0
 bne done
 ldr r6, [r5, #336]
 cmp r6, #0
 bne have_list
 mov r0, #0x2c0
 bl #0x8c6ed4
 mov r6, r0
 str r6, [r5, #336]
have_list:
 ldr r1, [r4, #0x1c0]
 ldr r0, [r5, #4]
 cmp r0, #1
 bne add_point
 mov r0, #2                 @ finger 2 has just come down
 str r0, [r5, #4]
 mvn r0, #0
 str r0, [r6, #0x08]        @ no shot path yet
 str r0, [r6, #0x0c]
 str r0, [r6, #0x38]
 mov r0, #0
 str r0, [r6, #0x34]
 str r0, [r6, #0x44]
 mov r0, #200               @ long enough since the last shot: fire at once
 str r0, [r6, #0x10]
 str r1, [r5, #340]
 add r0, r6, #0x50
 str r0, [r6, #0x48]
 sub r1, r1, #2
 mov sl, #1                 @ two points right away, as one is not enough to fire
 mov r2, #0
 b store
add_point:
 mov sl, #0
 ldr r2, [r6, #0x4c]
 cmp r2, #24
 blt store
 add r0, r6, #0x50          @ full: drop the oldest point
 mov r2, #0
shift:
 add r3, r0, r2
 ldr ip, [r3, #20]
 str ip, [r3]
 add r2, r2, #4
 cmp r2, #460
 blt shift
 ldr r3, [r0, #12]
 ldr r2, [r6, #0x38]
 cmn r2, #1
 beq shifted
 cmp r2, r3
 strlt r3, [r6, #0x38]
shifted:
 mov r2, #23
store:                      @ point: id, position, position, time, second time
 add r0, r2, r2, lsl #2
 add r0, r6, r0, lsl #2
 ldr r3, [r5, #8]
 str r3, [r0, #0x50]
 ldr r3, [r5, #12]
 str r3, [r0, #0x54]
 str r3, [r0, #0x58]
 str r1, [r0, #0x5c]
 ldr r3, [r4, #0x1c4]
 str r3, [r0, #0x60]
 add r2, r2, #1
 str r2, [r6, #0x4c]
 ldr r1, [r4, #0x1c0]
 subs sl, sl, #1
 bpl store
 ldr r0, [r5, #340]         @ time since finger 2 fired
 str r1, [r5, #340]
 sub r0, r1, r0
 ldr r3, [r6, #0x10]
 add r3, r3, r0
 str r3, [r6, #0x10]
 add r0, r6, #0x50          @ the list as the game keeps it: begin and end position
 add r1, r0, #500
 add r3, r6, #0x48
 str r0, [r6, #0x14]
 str r0, [r6, #0x18]
 str r1, [r6, #0x1c]
 str r3, [r6, #0x20]
 str r0, [r6, #0x28]
 str r1, [r6, #0x2c]
 str r3, [r6, #0x30]
 add r2, r2, r2, lsl #2
 add r0, r0, r2, lsl #2
 str r0, [r6, #0x24]
 str r7, [r6]
 str r8, [r6, #4]
 strb r9, [r6, #0x45]
 add r0, r6, #0x250         @ the aim trail belongs to finger 1: finger 2 writes to a spare place
 str r0, [r6, #0x3c]
 add r0, r0, #0x1000
 str r0, [r6, #0x40]
 add r0, r4, #0x310
 bl #0x4c6110
 bl #SWAP
 mov r0, r4
 mov r1, #0xd7
 bl #0x4c0a98
 bl #SWAP
 add r0, r4, #0x310
 bl #0x4c6110
done:
 add sp, sp, #0x3c
 pop {r4, r5, r6, r7, r8, r9, sl, fp, pc}''').replace('#SWAP', f'#{blocks["swap"]:#x}'), [('s', STATE), ('c', G_CINEMA), ('w', G_GAME), ('g', G_GAME)])

# runs once at startup, after the save is loaded: mark every tutorial as finished
build('skip_tutorial', '''push {r4, r5, r6, lr}
 mov r4, r0
 ldr r3, [r4, #0x40]
 cmp r3, #25
 movle r3, #26
 strle r3, [r4, #0x40]     @ tutorial step: above 25 means all done
 ldr r3, [r4, #0x18]
 orr r3, r3, #3
 str r3, [r4, #0x18]       @ special weapon and boss bonus hints seen
 ldr r3, [r4, #0x1c]
 orr r3, r3, #3
 str r3, [r4, #0x1c]       @ control hints seen
''' + lit('r5', G_MISSION, 'm') + '''
 ldr r5, [r5]
slots:                     @ finishing the tutorial also opens the first 3 mission slots
 ldr r0, [r5]
 bl #0x45f3a0
 cmp r0, #2
 bgt slots_ok
 ldr r0, [r5]
 bl #0x4639e8
 b slots
slots_ok:
 mov r0, r4
 pop {r4, r5, r6, lr}
 ldr r3, [r0, #0x40]
 b #0x5de100''', [('m', G_MISSION)])

# runs when the game opens: store and build every armor that is not owned yet
build('all_armors', '''push {r4, r5, r6, lr}
 mov r4, r0
 mov r5, #0
armor:
 mov r0, r4
 mov r1, r5
 bl #0x5d4c10
 cmp r0, #0
 bne armor_next
 mov r0, r4
 mov r1, r5
 bl #0x5d2028
 add r1, r4, #0x40         @ "no such armor"
 cmp r0, r1
 beq armor_next
 mov r0, r4
 mov r1, r5
 bl #0x5dff20
armor_next:
 add r5, r5, #1
 cmp r5, #32
 blt armor
 mov r1, #255
 str r1, [r4, #0xe24]     @ refresh all armor categories
 mov r0, r4
 bl #0x5ec7d8
 mov r0, r4
 pop {r4, r5, r6, lr}
 push {r4, r5, r6, r7, lr}
 b #0x5f4ad0''', [])
second_region()
# fingers on both halves of the screen: raise both arms (suits whose arms are aimed by bone keep their own pose)
BOTH = cur
d[cur:cur+24] = b'flying_bothhand_attack\0\0'; cur += 24
build('both_pose', '''add r8, sp, #0xd4
''' + lit('r3', STATE, 'a') + '''
 ldr r3, [r3, #20]
 cmp r3, #0
 beq #0x4ae484
''' + lit('r1', BOTH, 'n') + '''
 mov r0, r8
 bl #0x39c318
 mov r0, r4
 mov r1, r8
 bl #0x6edea0
 cmp r0, #0
 beq #0x4ae484
 mov r0, r4
 mov r1, #0
 bl #0x4a42fc
 cmp r0, #0
 bne #0x4ae484
 mov r7, #0
 b #0x4ae9b8''', [('a', STATE), ('n', BOTH)])
# leaving that pose: go back to the normal flying pose instead of keeping it
build('pose_name', '''mov sl, r1
 ldrb r6, [sl, #7]
 cmp r6, #0x62
 ldrbeq r6, [sl, #8]
 cmpeq r6, #0x6f
 bne same
''' + lit('sl', 0xf5a164, 'n') + '''
same:
 cmp r7, #0
 b #0x4ae33c''', [('n', 0xf5a164)])

# the game shakes the camera at random while flying fast, which made the enemies look as if they stutter
build('no_shake', '''ldr r1, [r3]
''' + lit('ip', STATE, 'a') + '''
 ldr ip, [ip]
 cmp ip, #0
 movne r1, #0
 b #0x62d294''', [('a', STATE)])
# super speed is for the player only: enemies and their shots run at half speed meanwhile
VT = lambda a: a + 8
build('slow_enemies', '''mov r1, fp
''' + lit('ip', STATE, 'a') + '''
 ldr ip, [ip]
 cmp ip, #0
 beq #0x4dd5cc
 ldr ip, [r8]
''' + lit('lr', VT(0x10dce20), 'v') + '''
 sub ip, ip, lr
 movw lr, #0x4cff           @ from LandObject to FlyObject
 cmp ip, lr
 bhi #0x4dd5cc
 movw lr, #0x3a38           @ the two cameras
 cmp ip, lr
 beq #0x4dd5cc
 movw lr, #0x4508
 cmp ip, lr
 beq #0x4dd5cc
 movw lr, #0x1468           @ TerrainBlock
 cmp ip, lr
 beq #0x4dd5cc
''' + lit('r2', G_MC, 'm') + '''
 ldr r2, [r2]
 ldr r2, [r2]
 cmp r2, #0
 beq #0x4dd5cc
 ldr r2, [r2, #4]
 cmp ip, #0x128             @ CMissile: only the ones aimed at the player
 bne not_missile
 ldr lr, [r8, #0x210]
 cmp lr, r2
 bne #0x4dd5cc
not_missile:
 movw lr, #0x398            @ CBullet: not the player's own
 cmp ip, lr
 bne slow
 ldr lr, [r8, #0x1b0]
 cmp lr, r2
 beq #0x4dd5cc
slow:                       @ at the highest of the four speeds half as fast
''' + lit('ip', STATE, 'b') + '''
 ldr ip, [ip]
 rsb ip, ip, #8
 mul r1, fp, ip
 add r1, r1, #4
 lsr r1, r1, #3
 b #0x4dd5cc''', [('a', STATE), ('b', STATE), ('v', VT(0x10dce20)), ('m', G_MC)])

# the special weapon chosen on screen. Damage code still asks for the suit's own type and
# then falls back to the stats of the suit that weapon belongs to, as the game already does.
build('weapon_type', lit('r1', STATE, 'a') + '''
 ldr r1, [r1, #24]
 cmp r1, #0
 beq #0x5d2268
 sub r0, r1, #1
 bx lr''', [('a', STATE)])

# start-up: straight to the Iron Man 3 picture, without the Marvel video, Gameloft and Stark Industries
build('splash_name', lit('r2', 0xf4db90, 'n') + ' b #0x3da0ac', [('n', 0xf4db90)])
build('splash_only', '''mov r3, #1
 strb r3, [r4, #0xbc]
 strb r3, [r4, #0xbd]
 b #0x3d9dfc''', [])
# the hidden loading animation no longer reports its end, so do that here
build('loading_over', '''mov r0, r4
''' + lit('r1', 0xf4db60, 'n') + '''
 mov r2, #0
 bl #0x3d0e08
 b #0x3da00c''', [('n', 0xf4db60)])

# ---- all six maps in one run ----
# Blocks with a roof (indoor.txt, made by make_maps.py), kept at the end of the spare room. A change of maps needs the open sky.
ROOFS = [int(m) << 24 | int(i) for m, i in (l.split() for l in open('indoor.txt'))]
ROOM = 0x110                   # for the code up to "cur = here"
here, cur = cur, CAVE2_END - 4*len(ROOFS) - 4 - ROOM
CAVE2_END = cur
blocks['roofs'] = cur + ROOM
take('roofs', cur + ROOM, 4 + 4 * len(ROOFS)); d[cur+ROOM:cur+ROOM+4+4*len(ROOFS)] = struct.pack(f'<{len(ROOFS)+1}I', *ROOFS, 0)
# id of a block in r0 -> r0 = 1 if it is outdoors
build('outdoors', 'push {r4, lr}\n' + lit('r2', STATE, 'a') + lit('r1', blocks['roofs'], 't') + '''
 ldr r2, [r2, #36]
roof:
 ldr r3, [r1], #4
 cmp r3, #0
 moveq r0, #1
 popeq {r4, pc}
 bic r4, r3, #0xff000000
 cmp r4, r0
 bne roof
 lsr r3, r3, #24            @ ids of the map the run started in are the game's own, all others are unique
 cmp r3, #255
 cmpne r3, r2
 bne roof
 mov r0, #0
 pop {r4, pc}''', [('a', STATE), ('t', blocks['roofs'])])
# a block is made after the pattern r1: remember which one that is
build('note_block', lit('r3', STATE, 'a') + ('''
 ldr r2, [r3, #600]         @ tests only
 cmp r2, #0
 movne r1, r2
 mov r2, #0
 str r2, [r3, #600]''' if os.environ.get('FORCE') else '') + '''
 str r1, [r3, #-12]
 b #0x4e0164''', [('a', STATE)])
# may this pattern (r0) be next? The first one of a map comes down from the clouds, so it must not have a roof
build('open_first', 'push {r0, r1, r2, r3, r4, lr}\n' + lit('ip', STATE, 'a') + f'''
 ldrb ip, [ip, #356]
 cmp ip, #1
 bne any_block
 ldr r0, [r0, #4]
 bl #{blocks['outdoors']:#x}
 cmp r0, #0
 bne any_block
 str r0, [sp]
 pop {{r0, r1, r2, r3, r4, pc}}
any_block:
 pop {{r0, r1, r2, r3, r4, lr}}
 b #0x64f558''', [('a', STATE)])
# No pattern fits. The first block of a map: look again without that condition. A special block (the one with armor parts): the
# game only knows that the map the run started in has some, the current map may have none, or none that was not used lately, so
# plan an ordinary block instead. Otherwise take any block that goes on from here, as the game crashes without one.
here2, cur = cur, region2[0]
build('none_fits', lit('r3', STATE, 'a') + '''
 ldrb r2, [r3, #356]
 cmp r2, #1
 moveq r2, #2
 strbeq r2, [r3, #356]
 beq #0x5fec30
 ldr r2, [sp, #0x44]
 cmp r2, #0
 beq any_block
 mov r2, #0
 str r2, [sp, #0x44]
''' + lit('r2', G_MISSION, 'q') + '''
 ldr r2, [r2]
 str r2, [sp, #0x34]        @ as it was before the special block was planned
''' + lit('r5', G_MC, 'm') + '''
 ldr r5, [r5]
 b #0x5ff1a0
any_block:
 cmp sb, #0                 @ only the second of two blocks is missing
 mvnne r5, #0
 bne #0x5fef68
 ldr r0, [r4, #0x44]
 ldr ip, [r4, #0x48]
 ldr r1, [r4, #0x90]
 ldr r2, [r4, #0x94]
 mov r5, #0
next_pattern:
 cmp r0, ip
 beq chosen
 ldr r3, [r0], #4
 ldr lr, [r3, #0x1cc]       @ begins and ends at the right height
 cmp lr, r1
 ldreq lr, [r3, #0x1d0]
 cmpeq lr, r2
 bne next_pattern
 ldr lr, [r3, #0x1c4]       @ straight on
 cmp lr, #0
 bne next_pattern
 ldr lr, [r3, #0x1d8]       @ needs no other block after it
 cmp lr, #0
 bgt next_pattern
 ldr r5, [r3, #4]
 ldr lr, [r4, #0x8c]        @ not the same one twice, if possible
 cmp lr, r5
 beq next_pattern
chosen:
 cmp r5, #0
 ldreq r3, [r4, #0x44]
 ldreq r3, [r3]
 ldreq r5, [r3, #4]
 b #0x5fee18''', [('a', STATE), ('q', G_MISSION), ('m', G_MC)])
assert cur <= 0x10c3000, hex(cur)
region2[0], cur = cur, here2
# HasSpeedScale: the game leaves its own speed alone while a boost lasts, which was a few seconds at most. With super speed
# on all the time, the player stayed as slow as in the last scene that had slowed them down (18 m/s instead of 90)
build('has_scale', lit('ip', STATE, 'a') + """
 ldr ip, [ip]
 cmp ip, #0
 beq as_before
""" + lit('ip', 0x11103b4, 'g') + """
 ldr ip, [ip]
 movw r1, #0
 movt r1, #0x42b4           @ 90.0
 cmp ip, r1
 movlt r0, #0
 bxlt lr
as_before:
 push {r3, lr}
 b #0x4a254c""", [('a', STATE), ('g', 0x11103b4)])
assert cur <= CAVE2_END + ROOM, hex(cur)
cur = here
STAY = 60                      # seconds in one map before the next change may begin
NMAPS = 6
LAST_KM = (3, 4, 5, 6, 7)      # while a boss is still to come: of every ten kilometres, those that may climb into the clouds and end
                               # a map. The bosses come at multiples of 10 km, so there is no change close to those
MAPS = ['SantaMonica', 'NewYork', 'China', 'Desert', 'Yellowstone', 'Space']    # the order in make_maps.py
NEXT = [3, 5, 0, 4, 1, 2]       # the route: Santa Monica, Desert, Yellowstone, New York, up into Space, down to China and home
SPACE, CLIMB = 5, 250           # metres to climb into the clouds; Space lies twice that above the ground
# flight height over blocks without a path of their own, for each kind of ground (LevelInitInfo.bin).
# The game only knows those of the map a run starts in, which put the player below the ground of the others.
HEIGHTS = [(38, 38, 38), (38, 38, 38), (25.76, 70, 70), (4, 24, 4), (30, 22.29, 22.29), (3.61, 8.61, 3.61)]
PLACES = ['SANTA MONICA', 'NEW YORK', 'CHINA', 'NEVADA DESERT', 'YELLOWSTONE', 'SPACE']
def text(name, items, size):
    global cur
    blocks[name] = cur; take(name, cur, size * len(items))
    for i in items:
        t = i.encode(); assert len(t) < size
        d[cur:cur+size] = t.ljust(size, b'\0'); cur += size
text('map_paths', [f'/sdcard/Android/data/com.redmemories.ironman3/files/maps/map{k}.lvc' for k in range(NMAPS)], 72)
text('map_names', ['aerial_level_' + n for n in MAPS], 28)
text('map_titles', ['NEXT STOP: ' + n for n in PLACES], 28)
# ---- clouds between two maps ----
# The fog thickens to a cloud bank before the border, the scenery is exchanged inside it, and it clears slowly.
# Values blended: name in the game's settings, name for blocks of the second sky, value inside the cloud
f32 = lambda x: struct.unpack('<I', struct.pack('<f', x))[0]
CLOUD = 0xffd00600              # colours are hue (lowest byte), saturation, brightness, alpha
FADE = [('FogStart', 'FogStart', f32(0)), ('FogEnd', 'FogEnd', f32(260)), ('Saturation', 'Saturation_B', f32(.8)), ('GainFactor', 'GainFactor', f32(.55)),
    ('SkyToneGain0', 'SkyToneGain0', 0xff000000), ('SkyToneGain1', 'SkyToneGain1', 0xff000000), ('ToneGain_Far', 'ToneGain_Far_FogB', 0xff000000),
    ('SkyToneOffset0', 'SkyToneOffset0', CLOUD), ('SkyToneOffset1', 'SkyToneOffset1_FogB', CLOUD), ('ToneOffset_Far', 'ToneOffset_Far_FogB', CLOUD)]
NF, FLOATS = len(FADE), 4
HAZE, HAZE_SPACE, INSIDE, CLEARING = 1800, 1150, 200, 1000      # metres: haze begins before the border, scenery is exchanged, clear again after it
blocks['heights'] = cur; d[cur:cur+72] = struct.pack('<18f', *[h for m in HEIGHTS for h in m]); cur += 72
text('fade_names', [a for a, _, _ in FADE] + [b for _, b, _ in FADE], 20)
blocks['fade_cloud'] = cur; d[cur:cur+4*NF] = struct.pack(f'<{NF}I', *[c for _, _, c in FADE]); cur += 4*NF
blocks['map_next'] = cur; d[cur:cur+8] = bytes(NEXT) + b'\0\0'; cur += 8
blocks['fade_group'] = cur; d[cur:cur+8] = b'Global\0\0'; cur += 8
GE_STATE = 0x11212d4            # the game's own fog blending: +0x70 current mix of the two skies, +0x88 blending now
# fade block (STATE+344): +0 phase (0 none, 1 thickening, 2 inside the cloud, 3 clearing), +4 how thick it is (0 to 256), +8 its length,
#        +12 map to show once inside (-1: border not reached yet), +16 values at the start, +56 at the end, +96 "Global"
# r0 name -> r0 address of its value, r5 = the group of settings
build('fade_slot', '''push {r4, lr}
 bl #0x439804
 mov r1, r0
 mov r0, r5
 bl #0x445790
 cmn r0, #1
 moveq r0, #0
 popeq {r4, pc}
 ldr r1, [r5, #4]
 add r0, r0, r1
 add r0, r0, #4
 pop {r4, pc}''', [])
# read the current values into r0, those of the second sky if r1 is 1
build('fade_read', f'''push {{r4, r5, r6, r7, r8, lr}}
 mov r4, r0
 mov r8, r1
''' + lit('r1', STATE, 'a') + '''
 ldr r1, [r1, #344]
 add r1, r1, #96
 bl #0x5bfde0
 mov r5, r0
 mov r6, #0
''' + lit('r7', blocks['fade_names'], 'n') + f'''
 cmp r8, #1
 addeq r7, r7, #{20*NF}
read_one:
 mov r0, r7
 bl #{blocks['fade_slot']:#x}
 cmp r0, #0
 ldrne r0, [r0]
 str r0, [r4, r6, lsl #2]
 add r7, r7, #20
 add r6, r6, #1
 cmp r6, #{NF}
 blt read_one
 pop {{r4, r5, r6, r7, r8, pc}}''', [('a', STATE), ('n', blocks['fade_names'])])
# write the values r0/256 of the way from the start to the end
build('fade_write', '''push {r4, r5, r6, r7, r8, r9, lr}
 sub sp, sp, #12
 mov r8, r0
''' + lit('r4', STATE, 'a') + '''
 ldr r4, [r4, #344]
 add r1, r4, #96
 bl #0x5bfde0
 mov r5, r0
 mov r6, #0
''' + lit('r7', blocks['fade_names'], 'n') + f'''
write_one:
 add r0, r4, r6, lsl #2
 ldr r9, [r0, #16]
 ldr r0, [r0, #56]
 cmp r6, #{FLOATS}
 bge colour
 vmov s0, r9
 vmov s1, r0
 vmov s2, r8
 vcvt.f32.s32 s2, s2
 vmov.f32 s3, #0.125
 vmul.f32 s2, s2, s3
 vmul.f32 s2, s2, s3
 vmov.f32 s3, #0.25
 vmul.f32 s2, s2, s3
 vsub.f32 s1, s1, s0
 vmla.f32 s0, s1, s2
 vmov r9, s0
 b put_it
colour:
 mov r1, #0
 mov ip, #0
channel:
 lsr r2, r9, r1
 and r2, r2, #255
 lsr r3, r0, r1
 and r3, r3, #255
 sub r3, r3, r2
 mul r3, r3, r8
 add r2, r2, r3, asr #8
 orr ip, ip, r2, lsl r1
 add r1, r1, #8
 cmp r1, #32
 blt channel
 mov r9, ip
put_it:
 mov r0, r7
 bl #{blocks['fade_slot']:#x}
 cmp r0, #0
 beq no_value
 str r9, [r0]
 ldr r1, [r0, #-4]          @ change counter, above the type
 add r1, r1, #256
 str r1, [r0, #-4]
 str r7, [sp, #4]
 add r1, sp, #4
 bl #0x5bfd84               @ pass it on to the shaders
no_value:
 add r7, r7, #20
 add r6, r6, #1
 cmp r6, #{NF}
 blt write_one
 add sp, sp, #12
 pop {{r4, r5, r6, r7, r8, r9, pc}}''', [('a', STATE), ('n', blocks['fade_names'])])
# begin to thicken over r0 ms, and name the next place (map r1) on screen
build('fade_begin', '''push {r4, r5, r6, r7, lr}
 sub sp, sp, #4
 mov r5, r0
 mov r7, r1
''' + lit('r6', STATE, 'a') + '''
 ldr r4, [r6, #344]
 cmp r4, #0
 bne have_block
 mov r0, #128
 bl #0x8c6ed4
 mov r4, r0
 str r4, [r6, #344]
 add r0, r4, #96
''' + lit('r1', blocks['fade_group'], 'g') + '''
 bl #0x5a0324
have_block:
 add r0, r7, #1
 str r0, [r6, #488]
 mov r0, #1
 str r0, [r4]
 mov r0, #0
 str r0, [r4, #4]
 str r5, [r4, #8]
 mvn r0, #0
 str r0, [r4, #12]
 add r0, r4, #16
 mov r1, #0
''' + f''' bl #{blocks['fade_read']:#x}
''' + lit('r1', blocks['fade_cloud'], 'c') + f'''
 mov r2, #0
cloud_one:
 ldr r0, [r1, r2, lsl #2]
 add r3, r4, r2, lsl #2
 cmp r2, #{FLOATS}
 ldrbge ip, [r3, #16]       @ keep the hue, so that no odd colours appear on the way
 orrge r0, r0, ip
 str r0, [r3, #56]
 add r2, r2, #1
 cmp r2, #{NF}
 blt cloud_one
''' + lit('r0', G_GAME, 'w') + '''
 ldr r0, [r0]
 ldr r0, [r0]
 add r0, r0, #4
 bl #0x3da274
 ldr r0, [r0, #8]
 cmp r0, #0
 beq no_title
 bl #0x615cb4
 cmp r0, #0
 beq no_title
''' + lit('r1', blocks['map_titles'], 't') + '''
 rsb r2, r7, r7, lsl #3
 add r1, r1, r2, lsl #2
 movw r2, #4000
 mov r3, #0
 bl #0x61b22c
no_title:
 add sp, sp, #4
 pop {r4, r5, r6, r7, pc}''', [('a', STATE), ('g', blocks['fade_group']), ('c', blocks['fade_cloud']), ('w', G_GAME), ('t', blocks['map_titles'])])
# r0 block -> r0 the map it is from, or -1. Newest first, as memory of old blocks is used again
build('block_map', 'push {r4, lr}\n' + lit('ip', STATE, 'a') + """
 ldr r1, [ip, #48]
 mov r2, #32
row:
 add r3, ip, r1, lsl #3
 ldr r4, [r3, #80]
 cmp r4, r0
 ldreq r0, [r3, #84]
 popeq {r4, pc}
 sub r1, r1, #1
 and r1, r1, #31
 subs r2, r2, #1
 bne row
 mvn r0, #0
 pop {r4, pc}""", [('a', STATE)])
# r0 block -> 'eq' if known: r1 its place in the row of blocks in order of flight, r2 how many come after it. Keeps r0
build('row_pos', 'push {r4, lr}\n' + lit('ip', STATE, 'a') + """
 ldr r1, [ip, #48]
 mov r2, #0
place:
 add r3, ip, r1, lsl #3
 ldr r4, [r3, #80]
 cmp r4, r0
 popeq {r4, pc}
 sub r1, r1, #1
 and r1, r1, #31
 add r2, r2, #1
 cmp r2, #32
 bne place
 cmp r2, #0
 pop {r4, pc}""", [('a', STATE)])
# way point r0, direction r1 (0 +x, 1 +y, 2 -x, 3 -y) -> s0 how far through its block, 0..1. Blocks are 1000 long and begin at ..500
build('along', '''and r1, r1, #3
 tst r1, #1
 vldreq s0, [r0, #0x10]
 vldrne s0, [r0, #0x14]
 tst r1, #2
 vnegne.f32 s0, s0
 movw r1, #0
 movt r1, #0x447a
 vmov s1, r1
 vdiv.f32 s0, s0, s1
 movw r1, #0
 movt r1, #0x4281           @ 64.5, so that it is positive
 vmov s1, r1
 vadd.f32 s0, s0, s1
 vcvt.s32.f32 s1, s0
 vcvt.f32.s32 s1, s1
 vsub.f32 s0, s0, s1
 bx lr''', [])
# flight height for kind of ground r1 over block r5
build('way_height', """push {r4, lr}
 mov r4, r1
 cmp r4, #2
 movhi r4, #0
""" + lit('r2', STATE, 'a') + f"""
 ldr r0, [r2, #348]         @ the block is being made right now: it is not in the list yet
 cmp r0, #0
 ldrne r0, [r2, #40]
 bne have_map
 mov r0, r5
 bl #{blocks['block_map']:#x}
 cmp r0, #0
 movlt r0, #0
have_map:
 add r0, r0, r0, lsl #1
 add r0, r0, r4
""" + lit('r1', blocks['heights'], 'h') + """
 ldr r0, [r1, r0, lsl #2]
 pop {r4, pc}""", [('a', STATE), ('h', blocks['heights'])])
# bend the path of block r0 (from map r1) towards the clouds: at its end if r2 is 1, at its beginning if 0
build('ramp', f"""push {{r4, r5, r6, r7, r8, lr}}
 vpush {{d8}}
 sub sp, sp, #16
 mov r4, r0
 mov r5, r2
 movw r3, #{f32(CLIMB) & 0xffff}
 movt r3, #{f32(CLIMB) >> 16}
 cmp r1, #{SPACE}           @ from Space the clouds are below
 eoreq r3, r3, #0x80000000
 vmov s16, r3
 ldr r6, [r4, #0x228]
 cmp r6, #0
 beq ramp_done
 ldr r7, [r6, #0xf8]
point:
 ldr r3, [r6, #0xfc]
 cmp r7, r3
 beq ramp_done
 ldr r1, [r7], #4
""" + lit('r3', 0x110b3a8, 'o') + f"""
 ldr r3, [r3]
 ldr r0, [r3]
 bl #0x4e0094
 cmp r0, #0
 beq point
 ldr r1, [r0, #8]
 cmp r1, #2
 bne point
 ldr r1, [r0, #0x10]
 str r1, [sp]
 ldr r1, [r4, #0x1c8]       @ the direction it is left in
 bl #{blocks['along']:#x}
 ldr r2, [r4, #0x1c4]       @ 1 and 2: it bends, so add the way in and the way out
 cmp r2, #1
 cmpne r2, #2
 bne straight
 vmov.f32 s3, s0
 ldr r1, [r4, #0x1c8]
 cmp r2, #1
 subeq r1, r1, #1
 addne r1, r1, #1
 bl #{blocks['along']:#x}
 vadd.f32 s0, s0, s3
 vmov.f32 s1, #0.5
 vsub.f32 s0, s0, s1
straight:
 cmp r5, #0
 vmoveq.f32 s1, #1.0
 vsubeq.f32 s0, s1, s0
 vmov.f32 s1, #3.0
 vsub.f32 s1, s1, s0
 vsub.f32 s1, s1, s0
 vmul.f32 s1, s1, s0
 vmul.f32 s1, s1, s0        @ ease in and out
 vldr s2, [r0, #0x18]
 vmla.f32 s2, s1, s16
 vstr s2, [sp, #8]
 ldr r1, [r0, #0x14]
 str r1, [sp, #4]
 mov r1, sp
 ldr r3, [r0]
 ldr r3, [r3, #0x74]
 blx r3
 b point
ramp_done:
 add sp, sp, #16
 vpop {{d8}}
 pop {{r4, r5, r6, r7, r8, pc}}""", [('o', 0x110b3a8)])
# level r4, STATE r6 -> 'eq' if the next block may be from another map
build('may_change', '''add r0, r4, #0x244         @ not in the middle of a planned row of blocks
 ldr r1, [r0]
 cmp r0, r1
 bxne lr
 add r0, r4, #0x24c
 ldr r1, [r0]
 cmp r0, r1
 bxne lr
 ldr r0, [r6, #40]          @ nor before the player has reached this map
 ldr r1, [r6, #52]
 cmp r0, r1
 bx lr''', [])
# block r5 was just put in its place
build('climb', """push {r4, r5, r6, r7, r8, lr}
 sub sp, sp, #16
""" + lit('r6', STATE, 'a') + f"""
 ldr r0, [r6, #-12]
 bl #{blocks['outdoors']:#x}
 ldr r1, [r6, #-4]
 str r0, [r6, #-4]
 and r0, r0, r1
 str r0, [sp, #12]          @ this block and the one before it are outdoors
 ldr r7, [r6, #40]
 cmp r7, #{SPACE}
 bne on_earth
 ldr r0, [r5, #0x10]
 str r0, [sp]
 ldr r0, [r5, #0x14]
 str r0, [sp, #4]
 vldr s0, [r5, #0x18]
 movw r0, #{f32(2*CLIMB) & 0xffff}
 movt r0, #{f32(2*CLIMB) >> 16}
 vmov s1, r0
 vadd.f32 s0, s0, s1
 vstr s0, [sp, #8]
 mov r0, r5
 mov r1, sp
 ldr r3, [r5]
 ldr r3, [r3, #0x74]
 blx r3
on_earth:
 ldr r8, [r6, #352]
 cmp r8, #0                 @ the block before this one ended in the clouds: come down from them
 beq end_of_map
 mov r0, r5
 mov r1, r7
 mov r2, #0
 bl #{blocks['ramp']:#x}
end_of_map:
 mov r3, #0
 str r3, [r6, #352]
 ldrb r0, [r6, #356]
 cmp r0, #0
 beq same_map               @ else this is the first block of a map: not to be seen before the clouds are closed
 mov r0, r5
 mov r1, #1
 mov r2, #0
 bl #0x6baaa4
 b climb_done
same_map:
 cmp r8, #0
 bne go_up                  @ it should have been, but could not: stay in the clouds
 ldr r0, [sp, #12]
 cmp r0, #0
 beq climb_done
 ldrb r1, [r6, #496]
 tst r1, #8
 beq by_the_clock
 ldr r0, [r6, #844]         @ TRAVEL in companion.c: a boss was beaten in this map
 cmp r0, #0
 beq climb_done
 b go_up
by_the_clock:
 ldr r0, [r6, #480]
 ldr r1, [r6, #-8]
 sub r0, r0, r1
 movw r1, #{STAY*1000 & 0xffff}
 movt r1, #{STAY*1000 >> 16}
 cmp r0, r1                 @ not long enough in this map yet
 blt climb_done
 ldr r0, [r4, #0xdc]
 cmp r0, #0                 @ a boss is here
 bge climb_done
 ldr r0, [r4, #0xe8]
 cmp r0, #0                 @ and none is to come in this flight
 blt go_up
 ldr r0, [r6, #44]
kilometre:
 cmp r0, #10
 subge r0, r0, #10
 bge kilometre
 mov r1, #1
 movw r2, #{sum(1 << k for k in LAST_KM)}
 tst r2, r1, lsl r0
 beq climb_done
go_up:
 bl #{blocks['may_change']:#x}
 bne climb_done
 mov r0, r5
 mov r1, r7
 mov r2, #1
 bl #{blocks['ramp']:#x}
 str r5, [r6, #352]
climb_done:
 ldrb r3, [r5, #0x1b4]
 add sp, sp, #16
 pop {{r4, r5, r6, r7, r8, pc}}""", [('a', STATE)])
# every 20 km the game moves the world back to its beginning: keep the height of a block (r5)
build('keep_height', '''ldr r0, [r5, #0x18]
 str r0, [sp, #0x14]
 mov r0, r4
 b #0x5d6224''', [])
# level loading starts: find out which map this run was started in
build('maps_begin', lit('r2', STATE, 'a') + """
 ldr r1, [r0, #0x200]
 ldrb r3, [r1, #13]
 mov ip, #0
 cmp r3, #0x4e
 moveq ip, #1
 cmp r3, #0x43
 moveq ip, #2
 cmp r3, #0x44
 moveq ip, #3
 cmp r3, #0x59
 moveq ip, #4
 cmp r3, #0x53
 bne found
 ldrb r3, [r1, #14]
 cmp r3, #0x70
 moveq ip, #5
found:
 str ip, [r2, #36]
 str ip, [r2, #40]
 str ip, [r2, #52]
 mov r3, #0
 str r3, [r2, #32]
 str r3, [r2, #352]
 mvn r1, #0
 str r1, [r2, #44]
 ldr r1, [r2, #344]
 cmp r1, #0
 strne r3, [r1]
 b #0x5e05d0""", [('a', STATE)])
# the file to open: the game's own one for the starting map, a renumbered copy for the others
build('map_path', lit('r2', STATE, 'a') + """
 ldr r3, [r2, #32]
 ldr r2, [r2, #36]
 cmp r3, r2
 beq #0x41ab74
""" + lit('r1', blocks['map_paths'], 'p') + """
 add r3, r3, r3, lsl #3
 add r1, r1, r3, lsl #3
 b #0x5c92c8""", [('a', STATE), ('p', blocks['map_paths'])])
# one file is finished: note how many blocks there are now and go on with the next file
build('map_done', lit('r7', STATE, 'a') + """
 ldr r6, [r7, #32]
 ldr r0, [r4, #0x44]
 ldr r1, [r4, #0x48]
 sub r1, r1, r0
 lsr r1, r1, #2
 add r2, r7, #56
 str r1, [r2, r6, lsl #2]
 add r6, r6, #1
 cmp r6, #6
 beq last
 str r6, [r7, #32]
 ldr r0, [r4, #0x6c8]
 bl #0x5a70c4
 ldr r8, [r4, #0x6c8]
 mov r0, r8
 bl #0x5a53bc
 mov r0, r8
 bl #0x8c81f8
 mov r0, r4
 bl #0x5e05d0
 add r7, r4, #0x44
 movw r6, #0x2712
 b #0x5d6640
last:
 mov r0, #1
 mov r3, #0
 str r3, [r4, #0x6c4]
 b #0x5d65f0""", [('a', STATE)])
# the game counts which kinds of block exist: count only those of the current map. r4 level, r6 state
build('map_count', """push {r4, r5, r7, r8, lr}
 add r5, r4, #0x660
 mov r0, #0
 mov r3, #0
tables:
 ldr r1, [r5, r3, lsl #2]
 cmp r1, #0
 beq next_table
 mov r2, #0
clear:
 str r0, [r1, r2, lsl #2]
 add r2, r2, #1
 cmp r2, #0x1a
 bne clear
next_table:
 add r3, r3, #1
 cmp r3, #16
 bne tables
 ldr r0, [r6, #40]
 add r1, r6, #56
 ldr r7, [r1, r0, lsl #2]
 subs r0, r0, #1
 movmi r8, #0
 ldrpl r8, [r1, r0, lsl #2]
one:
 cmp r8, r7
 bge done
 ldr r0, [r4, #0x44]
 ldr r0, [r0, r8, lsl #2]
 ldr r1, [r0, #0x1cc]
 ldr r2, [r0, #0x1d0]
 add r2, r2, r1, lsl #2
 ldr r1, [r5, r2, lsl #2]
 mov r2, #0
flags:
 add r3, r0, r2
 ldrb r3, [r3, #0x1ec]
 cmp r3, #0
 ldrne r3, [r1, r2, lsl #2]
 addne r3, r3, #1
 strne r3, [r1, r2, lsl #2]
 add r2, r2, #1
 cmp r2, #0x1a
 bne flags
 add r8, r8, #1
 b one
done:
 pop {r4, r5, r7, r8, pc}""", [])
# sky, sea, fog and colours of map r1 for level r0
build('map_scenery', """push {r4, r5, r6, lr}
 mov r4, r0
""" + lit('r2', STATE, 'a') + """
 str r1, [r2, #52]
 ldr r3, [r2, #480]
 str r3, [r2, #-8]          @ the time in this map counts from here
 rsb r3, r1, r1, lsl #3
""" + lit('r1', blocks['map_names'], 'n') + """
 add r1, r1, r3, lsl #2
 add r0, r4, #0x208
 bl #0x41bc44
 bl #0x5a8ed8
 mov r0, r4
 mov r1, #1
 bl #0x5f2620
 mov r0, r4
 mov r1, #2
 bl #0x5f2620
 mvn r3, #0
 str r3, [r4, #0x148]       @ no sky chosen yet: the game picks one from the new list
""" + lit('r0', G_MC, 'm') + """
 ldr r0, [r0]
 ldr r0, [r0]
 cmp r0, #0
 movne r1, #0
 strbne r1, [r0, #0x5b7]    @ away from the water of the last map: the drops on the picture dry
 pop {r4, r5, r6, pc}""", [('a', STATE), ('n', blocks['map_names']), ('m', G_MC)])
# every frame, before the level looks at its blocks (r0 level, r1 ms)
build('fade_update', ('''push {r4, r5, r6, r7, r8, r9, sl, lr}
 mov r5, r0
 mov r6, r1
''' + lit('r7', STATE, 'a') + '''
 ldr r4, [r7, #344]
 ldr r8, [r5, #0x54]
 mov r0, r5
 bl #0x5d56b0
 cmp r0, #0
 beq fade_done
 mov r0, r5
 bl #0x5d5720
 mov r9, r0                 @ metres flown in this block
 ldr r0, [r7, #388]
 cmp r0, r9
 strne r9, [r7, #388]
 ldrne r0, [r7, #392]
 addne r0, r0, #1
 strne r0, [r7, #392]       @ counted for buttons_event
 movne r0, #20
 strne r0, [r7, #372]       @ moving, so a mission is running and not paused: for fx_update, which counts down
 ldr r0, [r7, #400]
 subs r0, r0, #16
 movmi r0, #0
 str r0, [r7, #400]
 cmp r4, #0
 beq look
''' + lit('r1', GE_STATE, 'h') + '''
 ldr r0, [r4]
 cmp r0, #0
 movne r2, #0
 strbne r2, [r1, #0x88]
 cmp r0, #2
 beq inside
 bgt clearing
look:                       @ how far is it to the next map?
 mov r8, #0                 @ thickness of the clouds, 0 to 256
 mov sl, #0
 mov r0, r5
 bl #0x5d56b0
 bl #ROW_POS
 bne thicken
 cmp r2, #0
 bne look_next
 ldr r3, [r7, #352]
 cmp r0, r3
 beq last_block
 b thicken
look_next:
 add sl, sl, #1
 add r1, r1, #1
 and r1, r1, #31
 add r3, r7, r1, lsl #3
 ldr r0, [r3, #84]
 ldr ip, [r7, #52]
 cmp r0, ip
 movne r1, r0
 bne distance
 ldr r0, [r3, #80]
 ldr ip, [r7, #352]
 cmp r0, ip                 @ the last one of this map
 beq last_block
 cmp sl, #2
 bge thicken
 subs r2, r2, #1
 bne look_next
 b thicken
last_block:
 add sl, sl, #1
 ldr r0, [r7, #52]
''' + lit('r1', blocks['map_next'], 'n') + '''
 ldrb r1, [r1, r0]
distance:
 movw r0, #1000
 mul sl, r0, sl
 sub sl, sl, r9             @ metres to the border
 movw r0, #HAZE
 ldr r2, [r7, #52]
 cmp r2, #SPACE
 movweq r0, #NEAR
 subs r0, r0, sl
 ble thicken
 lsl r0, r0, #8
 push {r0, r1}
 cmp r4, #0
 ldrne r2, [r4]
 cmpne r2, #0
 bne begun
 ldr r2, [r7, #520]
 cmp r2, #5                 @ not while another suit leaves its hangar (LAUNCH in companion.c)
 popeq {r0, r1}
 beq thicken
 ldr r2, [r7, #936]
 cmp r2, #0               @ nor during a scene of the House Party (SHOW in party.c)
 popne {r0, r1}
 bne thicken
 bl #BEGIN
begun:
 pop {r0, r1}
 ldr r4, [r7, #344]
 cmp r4, #0
 beq fade_done
 movw r1, #THICK
 ldr r2, [r7, #52]
 cmp r2, #SPACE
 movweq r1, #NEAR
 subeq r1, r1, #INSIDE
 bl #0xf05210               @ r0 / r1, unsigned
 cmp r0, #256
 movgt r0, #256
 rsb r0, r0, #256           @ slower towards the end, so that the haze always ends before the border
 mul r0, r0, r0
 lsr r0, r0, #8
 rsb r8, r0, #256
 cmp r8, #1
 movlt r8, #1
 cmp sl, #INSIDE
 movle r0, #2
 strle r0, [r4]
thicken:
 cmp r4, #0
 beq fade_done
 ldr r0, [r4]
 cmp r0, #0
 beq fade_done
 ldr r1, [r4, #4]           @ never change it suddenly
 add r2, r1, #4
 cmp r8, r2
 movgt r8, r2
 sub r2, r1, #4
 cmp r8, r2
 movlt r8, r2
 str r8, [r4, #4]
 cmp r8, #0
 cmpeq r1, #0
 streq r8, [r4]             @ no change of map after all
 mov r0, r8
 bl #WRITE
 b fade_done
clearing:
 mov r0, r5
 bl #0x5d56b0
 ldr r1, [r4, #100]
 cmp r0, r1
 beq near_border
 movw r3, #1000
 add r9, r9, r3
 bl #ROW_POS
 bne far_away
 sub r1, r1, #1
 and r1, r1, #31
 add r3, r7, r1, lsl #3
 ldr r0, [r3, #80]
 ldr r1, [r4, #100]
 cmp r0, r1
 beq near_border
far_away:
 movw r9, #CLEARING
near_border:
 lsl r0, r9, #8
 movw r1, #CLEARING
 bl #0xf05210
 cmp r0, #256
 movgt r0, #256
 mul r0, r0, r0
 lsr r0, r0, #8
 rsb r9, r0, #256
 ldr r0, [r4, #4]           @ never change it suddenly
 sub r0, r0, #4
 cmp r9, r0
 movlt r9, r0
 cmp r9, #0
 movlt r9, #0
 str r9, [r4, #4]
 rsb r0, r9, #256
 bl #WRITE
 cmp r9, #0
 streq r9, [r4]
 b fade_done
inside:
 mov r7, #0
 mov r0, r5
 bl #0x5d56b0
 ldr r1, [r4, #12]
 cmp r1, #0
 strge r0, [r4, #100]
 bge show
 cmn r1, #2
 bne not_ready
 ldr r1, [r4, #100]         @ the next map is showing already: clear up once its first block is reached
 cmp r0, r1
 bne fade_done
 b clear_up
not_ready:                  @ the clouds hide everything: exchange the scenery just before the border
 bl #ROW_POS
 bne fade_done
 cmp r2, #0
 beq fade_done
 add r2, r1, #1
 and r2, r2, #31
''' + lit('ip', STATE, 'b') + '''
 add r2, ip, r2, lsl #3
 ldr r9, [r2, #80]          @ the block after this one
 ldr r1, [r2, #84]
 ldr r2, [ip, #52]
 cmp r1, r2
 beq fade_done
 ldr r3, [ip, #400]         @ close the clouds completely first
 add r3, r3, #40
 cmp r3, #256
 movgt r3, #256
 str r3, [ip, #400]
 blt fade_done
 ldr r2, [r5, #0x1a0]
 ldr r3, [r5, #0x1a4]
 mov r0, #0
its_place:                  @ on the game's grid
 cmp r2, r3
 bhs fade_done
 ldr ip, [r2], #4
 cmp ip, r9
 addne r0, r0, #1
 bne its_place
 str r9, [r4, #100]
 mov r7, #1
 ldr r2, [r5, #0x54]        @ let the game read the settings of that block for a moment
 str r2, [r4, #112]
 str r0, [r5, #0x54]
show:
''' + lit('r8', GE_STATE, 'g') + '''
 str r1, [r4, #108]
 ldr r0, [r4, #100]
 mov r1, #1
 mov r2, #1
 bl #0x6baaa4               @ it may be seen now
 mov r0, r5
 bl #0x5d56b0
 str r0, [r4, #104]
 cmp r0, #0
 beq sky_known
 ldr r1, [r0, #0x1d0]
 cmp r1, #3                 @ 3 means "keep the sky you have", but that one belongs to the last map: take the first
 moveq r1, #0
 streq r1, [r0, #0x1d0]
 movne r0, #0
 str r0, [r4, #104]
sky_known:
 ldr r1, [r4, #108]
 mov r0, r5
 bl #SCENERY
 mov r0, r5
 mov r1, #0
 bl #0x5d6bb0               @ the new sky now, not 800 m later
 add r0, r8, #0x70
 movw r1, #0
 movt r1, #0x4974           @ 1000000 ms: finish the game's own blending at once
 bl #0x625008
 mov r0, #0
 strb r0, [r8, #0x88]
 mov r0, r5
 bl #0x5d56b0
 cmp r0, #0
 ldrne r0, [r0, #0x1d0]
 mov r1, r0
 add r0, r4, #56
 bl #READ
 ldr r0, [r4, #104]
 cmp r0, #0
 movne r1, #3
 strne r1, [r0, #0x1d0]
 cmp r7, #0
 ldrne r0, [r4, #112]
 strne r0, [r5, #0x54]
''' + lit('r1', blocks['fade_cloud'], 'c') + f'''
 mov r2, #0
clear_one:
 ldr r0, [r1, r2, lsl #2]
 add r3, r4, r2, lsl #2
 cmp r2, #{FLOATS}
 ldrbge ip, [r3, #56]
 orrge r0, r0, ip
 str r0, [r3, #16]
 add r2, r2, #1
 cmp r2, #{NF}
 blt clear_one
 mov r0, #0
 bl #WRITE
 cmp r7, #0
 mvnne r0, #1
 strne r0, [r4, #12]
 bne fade_done
clear_up:
 mov r0, #3
 str r0, [r4]
fade_done:
 mov r0, r5
 mov r1, r6
 pop {{r4, r5, r6, r7, r8, r9, sl, lr}}
 b #0x600fe4''').replace('#WRITE', f"#{blocks['fade_write']:#x}").replace('#READ', f"#{blocks['fade_read']:#x}")
    .replace('#SCENERY', f"#{blocks['map_scenery']:#x}")
    .replace('#THICK', f'#{HAZE - INSIDE}').replace('#NEAR', f'#{HAZE_SPACE}').replace('#SPACE', f'#{SPACE}').replace('#HAZE', f'#{HAZE}').replace('#INSIDE', f'#{INSIDE}').replace('#CLEARING', f'#{CLEARING}')
    .replace('#ROW_POS', f"#{blocks['row_pos']:#x}").replace('#BEGIN', f"#{blocks['fade_begin']:#x}"),
    [('a', STATE), ('b', STATE), ('g', GE_STATE), ('h', GE_STATE), ('n', blocks['map_next']), ('c', blocks['fade_cloud'])])
# every frame, in menus too (r1 ms): pass thickness of the clouds, a clock that runs with the flight, and SPEED to the
# shaders as global_IRON_CloudFogParams, which nothing else uses: x 0..1, y seconds, z 1 in missions, w 1..2
text('fx_names', ['IRON_CloudFogParams', 'Global'], 20)
text('state_file', ['/sdcard/Android/data/com.redmemories.ironman3/files/state', '%d %d %d %d %d.'], 60)      # see tell_state, for GameButtons.java
text('flying', ['/sdcard/Android/data/com.redmemories.ironman3/files/flying', 'w'], 60)     # there while a mission runs, for GameButtons.java
# touchEvent(3, speed 0 to 4, weapon + 1, 0) comes from the on-screen buttons, several times a second. The answer to them is
# the file 'flying': it exists while Iron Man has moved since they last asked (not in pauses, menus and results)
build('buttons_event', '''cmp r4, #3
 bne #0x9a5284
''' + lit('r4', STATE, 'a') + '''
 str r6, [r4]
 str r5, [r4, #24]
 str r7, [r4, #496]
 ldr r0, [r4, #392]
 ldr r1, [r4, #396]
 str r0, [r4, #396]
 cmp r0, r1
 moveq r5, #0
 movne r5, #1
 ldr r1, [r4, #384]
 cmp r5, r1
 beq tell
 str r5, [r4, #384]
''' + lit('r0', blocks['flying'], 'f') + '''
 cmp r5, #0
 bne fly_begins
 bl #0x39c150               @ remove
 b tell
fly_begins:
''' + lit('r1', blocks['flying'] + 60, 'w') + '''
 bl #0x39c1f8               @ fopen
 cmp r0, #0
 blne #0x39c1d4             @ fclose
tell:
 add r4, r4, #808           @ NEWS in companion.c: four more numbers, and TOLD, those that were told last
 ldr r5, [r4, #-316]
 ldr r6, [r4, #-308]
 cmp r5, r6
 bne tell_it
 add ip, r4, #56
 ldm r4, {r0, r1}
 ldm ip, {r2, r3}
 cmp r0, r2
 cmpeq r1, r3
 ldreq r0, [r4, #8]
 ldreq r2, [r4, #64]
 cmpeq r0, r2
 ldreq r0, [r4, #12]
 ldreq r2, [r4, #68]
 cmpeq r0, r2
 beq #0x9a5284              @ r8 and above belong to the caller
tell_it:
''' + lit('r0', blocks['state_file'], 's') + lit('r1', blocks['flying'] + 60, 'x') + '''
 bl #0x39c1f8               @ fopen
 subs r6, r0, #0
 beq #0x9a5284
 ldm r4, {r0, r1, r2, r3}
 add ip, r4, #56
 stm ip, {r0, r1, r2, r3}
 push {r1, r2, r3, ip}
 mov r3, r0
 mov r2, r5
''' + lit('r1', blocks['state_file'] + 60, 'p') + '''
 mov r0, r6
 bl #0x39c4b0               @ fprintf
 add sp, sp, #16
 mov r0, r6
 bl #0x39c1d4
 str r5, [r4, #-308]
 b #0x9a5284''', [('a', STATE), ('f', blocks['flying']), ('w', blocks['flying'] + 60), ('s', blocks['state_file']), ('x', blocks['flying'] + 60), ('p', blocks['state_file'] + 60)])
# below the horizon the game draws nothing at all, not even its haze: clear the picture to the haze's own grey (CLOUD, before
# colour grading) instead of black while there are clouds. r4 = the drawing pass 'scene', r3 stays
build('gap_colour', lit('r1', STATE, 'a') + '''
 ldr r0, [r1, #360]
 add r0, r0, r0, lsr #1
 cmp r0, #256
 movgt r0, #256
 mov r1, #205
 mul r0, r1, r0
 lsr r0, r0, #8
 orr r0, r0, r0, lsl #8
 orr r0, r0, r0, lsl #8
 orr r0, r0, #0xff000000
 str r0, [r4, #12]
 mov r0, r5
 bx lr''', [('a', STATE)])
build('fx_update', '''push {r0, r1, r2, r3, r4, r5, r6, r7, r8, lr}
 mov r6, r1
 mov r7, #0
 mov r8, #0
''' + lit('r4', STATE, 'a') + '''
 ldr r0, [r4, #372]
 subs r0, r0, #1
 movmi r0, #0
 str r0, [r4, #372]
 cmp r0, #0
 beq fx_ease                @ no mission is running, or it is paused
 ldr r1, [r4, #344]
 cmp r1, #0
 beq fx_speed
 ldr r0, [r1]
 cmp r0, #0
 ldrne r7, [r1, #4]
fx_speed:
 ldr r0, [r4]
 ldr r1, [r4, #576]         @ he hovers (stop and shoot): nothing rushes by
 cmp r1, #0
 movne r0, #0
 lsl r8, r0, #6             @ 0 to 256
fx_ease:
 ldr r0, [r4, #360]
 add r1, r0, #12
 cmp r7, r1
 movgt r7, r1
 sub r1, r0, #12
 cmp r7, r1
 movlt r7, r1
 str r7, [r4, #360]
 ldr r0, [r4, #364]
 add r1, r0, #10
 cmp r8, r1
 movgt r8, r1
 sub r1, r0, #10
 cmp r8, r1
 movlt r8, r1
 str r8, [r4, #364]
 ldr r2, [r4, #372]
 orr r0, r7, r8
 orr r0, r0, r2
 ldr r1, [r4, #368]
 str r0, [r4, #368]
 orrs r0, r0, r1
 beq fx_done
 vmov.f32 s4, #0.125
 vmov.f32 s5, #1.0
 vmov s0, r8
 vcvt.f32.s32 s0, s0
 vmul.f32 s0, s0, s4
 vmul.f32 s0, s0, s4
 vmul.f32 s0, s0, s4
 vadd.f32 s0, s0, s0        @ SPEED 0..1
 vadd.f32 s1, s0, s5
 vmov s2, r6
 vcvt.f32.s32 s2, s2
 vmul.f32 s2, s2, s4
 vmul.f32 s2, s2, s4
 vmul.f32 s2, s2, s4
 vadd.f32 s2, s2, s2
 vmov.f32 s6, #0.25
 vmul.f32 s2, s2, s6        @ seconds
 vldr s3, [r4, #376]
 vmla.f32 s3, s2, s1
 movw r0, #0
 movt r0, #0x4280
 vmov s6, r0
 vcmpe.f32 s3, s6
 vmrs apsr_nzcv, fpscr
 vsubgt.f32 s3, s3, s6      @ 0..64, so that it stays exact
 vstr s3, [r4, #376]
 ldr r0, [r4, #380]
 cmp r0, #0
 bne fx_group
 add r0, r4, #380
''' + lit('r1', blocks['fx_names'] + 20, 'g') + '''
 bl #0x5a0324
fx_group:
 add r1, r4, #380
 bl #0x5bfde0
 mov r5, r0
''' + lit('r0', blocks['fx_names'], 'n') + f'''
 bl #{blocks['fade_slot']:#x}
 cmp r0, #0
 beq fx_done
 vmov.f32 s4, #0.125
 vmov.f32 s5, #1.0
 ldr r2, [r4, #372]
 cmp r2, #0
 ldrne r2, [r4, #400]
 add r2, r2, r7
 vmov s0, r2
 vcvt.f32.s32 s0, s0
 vmul.f32 s0, s0, s4
 vmul.f32 s0, s0, s4
 vmul.f32 s0, s0, s4
 vadd.f32 s0, s0, s0
 vstr s0, [r0]
 ldr r1, [r4, #376]
 str r1, [r0, #4]
 vmov s0, r8
 vcvt.f32.s32 s0, s0
 vmul.f32 s0, s0, s4
 vmul.f32 s0, s0, s4
 vmul.f32 s0, s0, s4
 vadd.f32 s0, s0, s0
 vadd.f32 s0, s0, s5
 vstr s0, [r0, #12]
 ldr r1, [r4, #372]
 cmp r1, #0
 vmov.f32 s0, #0.5
 vmovne s0, s5
 vstr s0, [r0, #8]
 ldr r1, [r0, #-4]
 add r1, r1, #256
 str r1, [r0, #-4]
''' + lit('r1', blocks['fx_names'], 'm') + '''
 push {r1, r2}
 mov r1, sp
 bl #0x5bfd84
 pop {r1, r2}
fx_done:
 pop {r0, r1, r2, r3, r4, r5, r6, r7, r8, lr}
 mov r6, r1
 bx lr''', [('a', STATE), ('g', blocks['fx_names'] + 20), ('n', blocks['fx_names']), ('m', blocks['fx_names'])])
# The game plans a few blocks with obstacles, then one with a fight. A fight that fell into the clouds is lost, as nobody
# attacks in there, and blocks with obstacles come in chains, which left up to a minute without enemies. So a map begins with
# a fight, or has one as soon as the plan is asked again.
build('fight_due', lit('ip', STATE, 'a') + '''
 ldrb r3, [ip, #357]
 ldrb ip, [ip, #496]
 cmp r3, #1
 ldreq r3, [sp, #0x40]      @ only the first try, in case no fight fits here
 cmpeq r3, #0
 moveq r3, #1
 streq r3, [sp, #0x20]
 tst ip, #4                 @ Free Play: only obstacles
 movne r3, #0
 strne r3, [sp, #0x20]
 tst ip, #8                 @ the battle mode: only fights, unless none fits here
 ldrne r3, [sp, #0x40]
 cmpne r3, #1
 movlo r3, #1
 strlo r3, [sp, #0x20]
 ldr ip, [sp, #0x20]
 b #0x5ff988''', [('a', STATE)])
# fights in which he stops in the air and shoots down soldiers on the road (types 11 and 12) come up twice as often
build('more_stops', ''' ldr r1, [r2], #4
 cmp lr, #1
 cmpne lr, #2
 lsleq r1, r1, #1
 b #0x5d53a8''', [])
# the battle mode calls its squads itself (battle.c): those the game has planned for this piece of the map are forgotten
build('no_squads', 'beq fights\n b #0x4d2848\nfights:\n' + lit('r3', STATE, 'a') + '''
 ldrb r3, [r3, #496]
 tst r3, #8
 bne #0x4d2878
 b #0x4d2860''', [('a', STATE)])
# the talk with a boss belongs to the mission, not to him: in the battle mode there is none, and he bursts instead of flying off.
# (CMission +0x67 says the same for bosses that are not a mission's; it is saved, so only the questions about it are answered here)
DIALOG = {0x45f914: ('r0', 'r0'), 0x45f92c: ('r3', 'r4'), 0x45f950: ('r3', 'r0'), 0x45fb6c: ('r3', 'r0'), 0x472e08: ('r2', 'r0')}
for _a, (_r, _o) in DIALOG.items():
    build(f'talk_{_a:x}', f'ldrb {_r}, [{_o}, #0x67]\n' + lit('ip', STATE, 'a') + f''' ldrb ip, [ip, #496]
 tst ip, #8
 movne {_r}, #1
 b #{_a + 4:#x}''', [('a', STATE)])
# Free Play: no boss after 10,000 m, and no fight because the last stretch asked for one
build('no_boss', lit('r3', STATE, 'a') + '''
 ldrb r3, [r3, #496]
 tst r3, #4
 ldr r3, [r0, #0xe8]
 mvnne r3, #0
 b #0x5fe9b0''', [('a', STATE)])
build('no_fight', lit('r6', STATE, 'a') + '''
 ldrb r6, [r6, #496]
 tst r6, #4
 ldr r6, [sp, #0x38]
 movne r6, #0
 b #0x5ff238''', [('a', STATE)])
# a block is about to be made at position r1: take it from the current map only
build('map_block', """push {r4, r5, r6, r7, r8, r9, sl, lr}
 mov r4, r0
 mov r5, r1
""" + lit('r6', STATE, 'a') + f"""
 ldr r0, [r4, #0x84]
 cmp r0, #0
 bne running
 ldr r0, [r6, #36]          @ a new run starts in its own map again
 str r0, [r6, #40]
 mov r1, #0
 str r1, [r6, #352]
 ldr r0, [r6, #480]
 str r0, [r6, #-8]
 str r1, [r6, #-4]
 mvn r1, #0
 str r1, [r6, #44]
 bl #{blocks['map_count']:#x}
 ldr r1, [r6, #36]
 ldr r2, [r6, #344]         @ the last run may have ended inside the clouds
 cmp r2, #0
 beq no_fade
 ldr r3, [r2]
 mov r0, #0
 str r0, [r2]
 cmp r3, #0
 bne scenery
no_fade:
 ldr r0, [r6, #52]
 cmp r0, r1
 beq running
scenery:
 mov r0, r4
 bl #{blocks['map_scenery']:#x}
running:
 ldr r0, [r6, #44]
 add r0, r0, #1
 str r0, [r6, #44]
 mov r0, #0
 strb r0, [r6, #356]
 ldr r0, [r6, #352]
 cmp r0, #0                 @ the last block does not lead into the clouds
 beq make
 bl #{blocks['may_change']:#x}
 bne make
""" + lit('r1', blocks['map_next'], 'n') + f"""
 ldrb r0, [r1, r0]
 str r0, [r6, #40]
 mov r0, #1
 strb r0, [r6, #356]
 strb r0, [r6, #357]         @ a fight is due as soon as the clouds are gone, see fight_due
 mov r0, #0
 str r0, [r4, #0x90]
 str r0, [r4, #0x94]
 bl #{blocks['map_count']:#x}
make:
 ldr r7, [r4, #0x44]
 ldr r8, [r4, #0x48]
 ldr r0, [r6, #40]
 add r1, r6, #56
 ldr r2, [r1, r0, lsl #2]
 add r2, r7, r2, lsl #2
 str r2, [r4, #0x48]
 subs r0, r0, #1
 movmi r2, #0
 ldrpl r2, [r1, r0, lsl #2]
 add r2, r7, r2, lsl #2
 str r2, [r4, #0x44]
 mov r0, #1
 str r0, [r6, #348]
 mov r0, r4
 mov r1, r5
 bl #0x5fe5f8
 mov r1, #0
 str r1, [r6, #348]
 ldr r2, [r0, #0x1dc]
 cmp r2, #1
 strbeq r1, [r6, #357]
 str r7, [r4, #0x44]
 str r8, [r4, #0x48]
 ldr r1, [r6, #48]          @ remember which map this block is from
 add r1, r1, #1
 and r1, r1, #31
 str r1, [r6, #48]
 add r1, r6, r1, lsl #3
 ldr r2, [r6, #40]
 str r0, [r1, #80]
 str r2, [r1, #84]
 pop {{r4, r5, r6, r7, r8, r9, sl, pc}}""", [('a', STATE), ('n', blocks['map_next'])])
# the player flies into a new block. Its position says nothing: the game renumbers those where the way splits
build('map_enter', """push {r4, lr}
 mov r4, r0
 bl #0x5d56b0
 cmp r0, #0
 beq same
""" + lit('r2', STATE, 'a') + f"""
 ldr r1, [r2, #48]
 mov r3, #32
search:                     @ newest first, as memory of old blocks is used again
 add lr, r2, r1, lsl #3
 ldr ip, [lr, #80]
 cmp ip, r0
 beq known
 sub r1, r1, #1
 and r1, r1, #31
 subs r3, r3, #1
 bne search
 b same
known:
 ldr r3, [lr, #84]          @ the map of this block
 ldr ip, [r2, #52]
 cmp r3, ip
 bne border
 b same
border:                     @ flew into the next map: change the scenery as soon as the cloud is thick enough
 push {{r3, r4}}
 ldr r0, [r2, #344]
 cmp r0, #0
 beq hurry
 ldr r0, [r0]
 cmp r0, #0
 beq hurry
 cmp r0, #3
 bne in_time
hurry:
 mov r1, r3
 movw r0, #1200
 bl #{blocks['fade_begin']:#x}
in_time:
 pop {{r3, r4}}
""" + lit('r2', STATE, 'b') + f"""
 ldr r2, [r2, #344]
 str r3, [r2, #12]
 mov r0, #2
 str r0, [r2]
same:
 mov r0, r4
 pop {{r4, lr}}
 b #0x5f66c8""", [('a', STATE), ('b', STATE)])

# ---- no new enemies from the first haze of a change of maps until the clouds are almost gone: the clocks of the four places
# that make them stand still ----
SPAWN = {0x601744: 0x4d2920, 0x601758: 0x4c9898, 0x60176c: 0x4c9a08, 0x601b18: 0x4ce074}
build('calm', lit('r3', STATE, 'a') + """
 ldrb r2, [r3, #496]
 tst r2, #4                 @ Free Play: nobody at all
 bxne lr
 ldr r3, [r3, #344]
 cmp r3, #0
 ldrne r2, [r3]
 cmpne r2, #0
 bxeq ip
 cmp r2, #3
 bxne lr
 ldr r2, [r3, #4]
 cmp r2, #100
 bxle ip
 bx lr""", [('a', STATE)])
for _a, _t in SPAWN.items(): build(f'calm_{_a:x}', lit('ip', _t, 't') + f" b #{blocks['calm']:#x}", [('t', _t)])

# the aircraft over stretches of obstacles and the groups that stand in the map's pieces: held back at the same times
GROUPS = {0x4cb4dc: ('f0412de9', 'push {r4, r5, r6, r7, r8, lr}'), 0x669df8: ('f04f2de9', 'push {r4, r5, r6, r7, r8, r9, sl, fp, lr}')}
for _a, (_o, _s) in GROUPS.items():
    build(f'group_{_a:x}', f'{_s}\n b #{_a + 4:#x}', [])
    build(f'calm_{_a:x}', lit('ip', blocks[f'group_{_a:x}'], 't') + f" b #{blocks['calm']:#x}", [('t', blocks[f'group_{_a:x}'])])
# spawn points that stand in the map's pieces and are set off by its scripts (each jumps straight to its maker)
POINTS = {0x64c050: 0x64b94c, 0x64da8c: 0x64d9c8, 0x6616ac: 0x661510, 0x689940: 0x65adbc}
for _a, _t in POINTS.items(): build(f'calm_{_a:x}', lit('ip', _t, 't') + f" b #{blocks['calm']:#x}", [('t', _t)])
# Free Play, whoever made it: an enemy counts as gone the first time its turn comes, and the game removes it before it is drawn
build('nobody', lit('r3', STATE, 'a') + '''
 ldrb r3, [r3, #496]
 tst r3, #4
 beq count_him
 ldr r0, [r8, #8]           @ its kind
 cmp r0, #14                @ helicopter
 beq gone
 bl #0x714064               @ G_isEnemy
 cmp r0, #0
 beq as_ever
gone:
 mov r3, #0
 str r3, [r8, #0x64]
 b #0x4dd568
count_him:                  @ somebody to shoot at, for companion.c
 ldr r0, [r8, #8]
 sub r1, r0, #0xda00
 sub r1, r1, #0xc0         @ 56000: soldiers and vehicles on the ground
 cmp r1, #100
 blo enemy
 cmp r0, #14
 beq enemy
 bl #0x714064
 cmp r0, #0
 beq as_ever
enemy:
''' + lit('r3', STATE, 'b') + f'''
 mov r0, #1
 str r0, [r3, #584]
 mov r0, r8
 bl #{blocks['seen']:#x}             @ battle.c
as_ever:
 ldr r0, [r8]               @ something he would crash into: the armors of the House Party avoid it, see party.c
''' + lit('r1', 0x10e29a8, 'w') + f'''
 cmp r0, r1                 @ CTriggerDoDamageToMC
 moveq r0, r8
 bleq #{blocks['wall']:#x}
 ldrb r3, [r8, #0x48]
 b #0x4dd554''', [('a', STATE), ('b', STATE), ('w', 0x10e29a8)])
build('hover_spot', 'push {r3, r4, r5, lr}\n' + lit('r4', STATE, 'a') + '''
 ldrb r5, [r4, #496]
 tst r5, #12                @ nor in the battle mode
 popne {r3, r4, r5, pc}
 ldr r4, [r4, #344]
 cmp r4, #0
 ldrne r4, [r4]
 cmpne r4, #0
 popne {r3, r4, r5, pc}
 b #0x4c58b0''', [('a', STATE)])
# the window can lose its focus while the game is still starting: there is nothing to pause yet, and the original crashed
build('pause_early', lit('ip', 0x110b244, 'a') + '''
 ldr ip, [ip]
 ldr ip, [ip]
 cmp ip, #0
 ldrne ip, [ip, #0x2f8]
 cmpne ip, #0
 bxeq lr
 push {r4, r5, r6, r7, r8, sb, sl, fp, lr}
 b #0x467038''', [('a', 0x110b244)])
# missiles that come out of nowhere: not in Free Play
MISSILES = {0x6694a4: ('f0452de9', 'push {r4, r5, r6, r7, r8, sl, lr}'), 0x66964c: ('f0452de9', 'push {r4, r5, r6, r7, r8, sl, lr}')}
for _a, (_o, _s) in MISSILES.items():
    build(f'free_{_a:x}', lit('ip', STATE, 'a') + f'''
 ldrb ip, [ip, #496]
 tst ip, #4
 bxne lr
 {_s}
 b #{_a + 4:#x}''', [('a', STATE)])

# ---- the size of the 3D picture follows the frame rate ----
# r0 = r5 the driver, r8 the drawing pass, r1 what to clear. The picture keeps its memory; only a part of it is drawn when the
# phone cannot keep up, and the last shader (iron_compose_fp) stretches that part over the screen
build('scene_size', """push {r0, r1, r4, lr}
 sub sp, sp, #16
""" + lit('r2', 0x11201e4 + 0xe8, 'n') + """
 ldr r2, [r2]
 ldr r3, [r8, #4]
 ldr r0, [r5, #0xb0]
 ldr r0, [r0]
 cmp r0, #0
 beq size_done
""" + lit('r4', STATE, 'a') + """
 cmp r2, r3
 beq size_of_flight
 ldr r1, [r4, #436]         @ another pass of a flight keeps the part. The menus draw into the same memory without the
 cmp r1, #0                 @ last shader: after a flight that ended with a small part they must get all of it back
 bne size_done
 mov r3, #256
 b size_set
size_of_flight:
 mov r1, #8
 str r1, [r4, #436]
 ldr r3, [r4, #416]
 cmp r3, #0
 moveq r3, #256
size_set:
 ldr r1, [r0, #0xc]
 ldr r2, [r0, #0x10]
 mul r1, r3, r1
 mul r2, r3, r2
 lsr r1, r1, #8
 lsr r2, r2, #8
 str r1, [sp, #8]
 str r2, [sp, #12]
 mov r1, #0
 str r1, [sp]
 str r1, [sp, #4]
 mov r1, sp
 bl #0x74accc
size_done:
 add sp, sp, #16
 pop {r0, r1, r4, lr}
 b #0x77a424""", [('n', 0x11201e4 + 0xe8), ('a', STATE)])

# ---- one steady beam per finger ----
# finger down (r0 = 1) or not, r1 its beam, r4 the player
build('beam_note', """ldr r3, [r4, #0x1c0]
 cmp r0, #0
 streq r0, [r1]
 bxeq lr
 ldr r2, [r1]
 cmp r2, #0
 streq r3, [r1, #16]
 streq r0, [r1]
 bxeq lr
 ldr r2, [r1, #16]
 sub r3, r3, r2
 cmp r3, #90                @ a short tap is a bolt, holding on is a beam
 movgt r2, #2
 strgt r2, [r1]
 bx lr""", [])

# ---- what the app is told: screen, flight, music volume and the next map in one word ----
here2, cur = cur, region2[0]
# r0 the player -> r0 = 1 while he takes off at the start of a mission
build('in_intro', lit('r1', STATE, 'a') + '''
 ldr ip, [r1, #936]
 cmp ip, #0                 @ a scene of the House Party (SHOW in party.c)
 movne r0, #1
 bxne lr
 ldr r1, [r1, #520]
 cmp r1, #5                 @ another suit leaves its hangar (LAUNCH in companion.c)
 moveq r0, #1
 bxeq lr
 push {r4, lr}
 ldr r0, [r0, #0x68]
 cmp r0, #0
 popeq {r4, pc}
 bl #0x3bd67c               @ StateAutomat::GetCurrentStateType
 sub r0, r0, #0x15          @ AerialMCIntroState
 clz r0, r0
 lsr r0, r0, #5
 pop {r4, pc}''', [('a', STATE)])
text('screens', ['MainHud', '_root.Inactive.IGM', '_root.Inactive.Result'], 24)
# r0 the name of the screen that a mission shows -> r0 its number
build('screen', """push {r4, lr}
 subs r4, r0, #0
 moveq r0, #3
 popeq {r4, pc}
""" + lit('r1', blocks['screens'], 'a') + """
 mov r0, r4
 bl #0x39c294
 cmp r0, #0
 moveq r4, #1
 beq screen_known
""" + lit('r1', blocks['screens'] + 24, 'b') + """
 mov r0, r4
 bl #0x39c294
 cmp r0, #0
 moveq r4, #2
 beq screen_known
""" + lit('r1', blocks['screens'] + 48, 'c') + """
 mov r0, r4
 bl #0x39c294
 cmp r0, #0
 moveq r4, #4
 movne r4, #3
screen_known:
 mov r0, r4
 pop {r4, pc}""", [('a', blocks['screens']), ('b', blocks['screens'] + 24), ('c', blocks['screens'] + 48)])
region2[0], cur = cur, here2
assert region2[0] <= 0x10c3000, hex(region2[0])
here3, cur = cur, CAVE3
# [STATE+358] how far down they are, in 16 steps, [STATE+359] the player's own volume in 200ths. The game's options and its saved
# settings always see the player's own.
build('sfx_volume', lit('r1', STATE, 'a') + '''
 ldrb r2, [r1, #358]
 cmp r2, #0
 beq as_it_is
 ldrb r0, [r1, #359]
 vmov s0, r0
 vcvt.f32.s32 s0, s0
 movw r0, #0xd70a
 movt r0, #0x3ba3           @ 1/200
 vmov s1, r0
 vmul.f32 s0, s0, s1
 vmov r0, s0
 bx lr
as_it_is:
''' + lit('r1', 0xf56458, 'd') + '''
 b #0x5cdb38''', [('a', STATE), ('d', 0xf56458)])
build('duck', '''push {r4, r5, r6, r7, r8, lr}      @ r0 sounds, r1 1 while he flies
 mov r6, r0
''' + lit('r4', STATE, 'a') + f'''
 ldrb r5, [r4, #358]
 ldrb r0, [r4, #496]
 and r0, r0, #2             @ from the app: a voice speaks
 lsl r7, r0, #3             @ 16 or 0
 cmp r1, #0
 moveq r7, #0
 cmp r5, r7
 beq duck_done
 cmp r5, #0
 bne have_own
 mov r0, r6
 bl #0x5cdc08
 vmov s0, r0
 vmov.f32 s1, #25.0
 vmul.f32 s0, s0, s1
 vmov.f32 s1, #8.0
 vmul.f32 s0, s0, s1
 vmov.f32 s1, #0.5
 vadd.f32 s0, s0, s1
 vcvt.s32.f32 s0, s0
 vmov r0, s0
 strb r0, [r4, #359]
have_own:
 cmp r5, r7
 addlt r5, r5, #1
 subgt r5, r5, #1
 cmp r1, #0
 moveq r5, #0               @ paused or over: back at once
 strb r5, [r4, #358]
 ldrb r0, [r4, #359]
 mov r1, #20
 sub r1, r1, r5             @ down to a fifth
 mul r0, r0, r1
 vmov s0, r0
 vcvt.f32.s32 s0, s0
 movw r0, #0x126f
 movt r0, #0x3983           @ 1/4000
 vmov s1, r0
 vmul.f32 s0, s0, s1
 vmov r1, s0
 mov r0, r6
 bl #0x5cdb60
duck_done:
 pop {{r4, r5, r6, r7, r8, pc}}''', [('a', STATE)])
build('tell_state', f"""push {{r4, r5, r6, r7, r8, lr}}
""" + lit('r4', STATE, 'a') + """
 mov r5, #0
 mov r7, #0
""" + lit('r0', G_GAME, 'g') + """
 ldr r0, [r0]
 ldr r0, [r0]
 cmp r0, #0
 beq no_mission
 add r0, r0, #4
 bl #0x3da274
 cmp r0, #0
 beq no_mission
 ldrb r7, [r0, #0x30]       @ a message is open: gxGameState::SetMessageBoxState
 mov r6, r0
 ldr r1, [r0]
 ldr r1, [r1, #0x44]
 blx r1
 cmp r0, #3
 bne no_mission
 ldr r0, [r6, #0x18]        @ GS_AirCombat::Update compares it in every frame too
""" + f""" bl #{blocks['screen']:#x}
""" + """ mov r5, r0
no_mission:
 str r5, [r4, #404]
""" + lit('r0', G_MC, 'm') + """
 ldr r0, [r0]
 ldr r0, [r0]
 cmp r0, #0
 beq time_known
 mov r6, r0
 cmp r5, #1
 bne not_intro
""" + f""" bl #{blocks['in_intro']:#x}
""" + """ cmp r0, #0
 movne r5, #5               @ the take-off: the app keeps its buttons away
not_intro:
 mov r0, r6
 ldr r1, [r0, #0x1c0]
 ldr r2, [r4, #480]
 str r1, [r4, #480]
 cmp r1, r2                 @ the clock went back: another flight
 ldrlt r2, [r4, #484]
 addlt r2, r2, #1
 strlt r2, [r4, #484]
 strlt r1, [r4, #-8]        @ also counts the time in this map
time_known:
 cmp r7, #0
 orrne r5, r5, #0x80000
 ldrb r2, [r4, #484]
 orr r5, r5, r2, lsl #4
 ldr r0, [r4, #344]
 cmp r0, #0
 ldrne r0, [r0]
 cmp r0, #0
 streq r0, [r4, #488]
 ldr r0, [r4, #488]
 orr r5, r5, r0, lsl #20
 ldr r0, [r4, #520]
 cmp r0, #3                 @ CLOSE in companion.c
 orreq r5, r5, #0x40000000  @ the two suits are closing in on each other
""" + lit('r6', 0x110b1b4, 's') + """
 ldr r6, [r6]
 ldr r6, [r6]
 cmp r6, #0
 beq told
 and r0, r5, #0xf
 cmp r0, #1
 cmpne r0, #5
 mov r1, #0
 moveq r1, #1
 mov r0, r6
""" + f""" bl #{blocks['duck']:#x}
""" + """ mov r0, r6
 bl #0x5cdbf8
 vmov s0, r0
 mov r1, #0x42000000
 orr r1, r1, #0xc80000      @ 100
 vmov s1, r1
 vmul.f32 s0, s0, s1
 vcvt.s32.f32 s0, s0
 vmov r0, s0
 cmp r0, #100
 movgt r0, #100
 cmp r0, #0
 movlt r0, #0
 orr r5, r5, r0, lsl #12
 ldr r1, [r4, #496]         @ the player's songs instead of the game's, or back
 and r1, r1, #1
 ldr r2, [r4, #408]
 cmp r1, r2
 beq told
 str r1, [r4, #408]
 cmp r1, #0
 mov r0, r6
 bne own_music
 bl #0x5f7c90
 b told
own_music:
 bl #0x5cdc18
told:
""" + lit('r0', 0x110b1f8, 'f') + """
 ldr r0, [r0]
 ldr r0, [r0]
 cmp r0, #0
 ldrne r0, [r0, #0x24]
 mvneq r0, #0
 add r0, r0, #1
 and r0, r0, #0x3f
 orr r5, r5, r0, lsl #24
 str r5, [r4, #492]
 and r5, r5, #0xf
 cmp r5, #4                 @ the flight is over: back to the armor that was chosen for it
 cmpne r5, #0
 bne armor_kept
 ldr r5, [r4, #412]
 cmp r5, #0
 beq armor_kept
 mov r0, #0
 str r0, [r4, #412]
""" + lit('r0', 0x110b1f8, 'e') + """
 ldr r0, [r0]
 ldr r0, [r0]
 add r0, r0, #0x20
 sub r1, r5, #1
 bl #0x5d132c
armor_kept:
 pop {r4, r5, r6, r7, r8, pc}""", [('a', STATE), ('g', G_GAME), ('m', G_MC), ('s', 0x110b1b4), ('e', 0x110b1f8), ('f', 0x110b1f8)])
assert cur <= CAVE3_END, hex(cur)
cur = here3
# a called suit is only for this flight: whatever the game saves meanwhile gets the armor that was chosen for it (r1), so that it
# is worn again even if the app is closed in the air
build('save_armor', lit('r3', STATE, 'a') + '''
 ldr r3, [r3, #412]
 cmp r3, #0
 subne r1, r3, #1
 b #0x5a5928''', [('a', STATE)])
# after the hands have fired (r0 the player): where the two fingers are, and which hand belongs to them
build('frame_all', f"""push {{r4, r5, r6, r7, r8, lr}}
 mov r4, r0
 mov r8, r5                 @ the caller's: milliseconds since the last frame
 bl #{blocks['frame']:#x}
""" + lit('r5', STATE, 'a') + f"""
 mov r7, #0                 @ may he fire at all?
 ldr r0, [r4, #0x258]
 cmp r0, #0
 ldrbeq r0, [r4, #0x400]
 cmpeq r0, #0
 moveq r7, #1
 mov r0, r4
 bl #{blocks['in_intro']:#x}
 cmp r0, #0                 @ a finger that is still down from the menu is no shot
 movne r7, #0
 mov r0, #0
 ldrb r1, [r4, #0x3f5]
 cmp r1, #0
 beq note_one
 ldr r1, [r4, #0x300]
 ldr r2, [r4, #0x2f0]
 cmp r1, r2
 beq note_one
 ldr r2, [r4, #0x304]
 cmp r1, r2
 ldreq r2, [r4, #0x30c]
 ldreq r1, [r2, #-4]
 addeq r1, r1, #500
 ldr r1, [r1, #-16]
 str r1, [r5, #444]
 ldrb r1, [r4, #0x4e8]
 str r1, [r5, #448]
 mov r0, r7
note_one:
 add r1, r5, #440
 bl #{blocks['beam_note']:#x}
 mov r0, #0
 ldr r1, [r5, #4]
 cmp r1, #0
 beq note_two
 ldr r6, [r5, #336]
 cmp r6, #0
 beq note_two
 ldr r1, [r5, #12]
 str r1, [r5, #464]
 ldrb r1, [r6, #0x45]
 str r1, [r5, #468]
 mov r0, r7
note_two:
 add r1, r5, #460
 bl #{blocks['beam_note']:#x}
 ldr r0, [r5, #440]         @ the arm stays up for as long as a beam is on
 ldr r1, [r5, #460]
 cmp r0, #2
 cmpne r1, #2
 moveq r0, #0xc9
 streq r0, [r4, #0x2ac]
 mov r0, r4
 mov r1, r8
 bl #{blocks['companion']:#x}
 pop {{r4, r5, r6, r7, r8, pc}}""", [('a', STATE)])
# a shot is made (r5 the player, r8 = 1 if it is one of the laser's): while the beam is on every shot belongs to it
build('beam_shot', """ldr r3, [r5, #0x3b0]
 cmp r3, #0
 bgt shot_done
""" + lit('r1', STATE, 'a') + """
 ldr r2, [r1, #336]
 cmp r2, #0
 addne r2, r2, #0x50
 ldr r3, [r5, #0x2f0]
 cmp r2, r3
 ldreq r2, [r1, #460]
 ldrne r2, [r1, #440]
 cmp r2, #2
 moveq r8, #1
shot_done:
 ldr r3, [r5, #0x328]
 b #0x4bc74c""", [('a', STATE)])
text('beam_names', ['IRON_BeamA', 'IRON_BeamB', 'IRON_BeamK', 'IRON_BeamS', 'IRON_Plane', 'IRON_Scene'], 12)
# hand a value of four numbers to the shaders: r0 its name, r1 the numbers, r5 the group of settings
build('put_vec', f"""push {{r4, r6, r7, lr}}
 sub sp, sp, #8
 mov r6, r0
 mov r4, r1
 bl #{blocks['fade_slot']:#x}
 cmp r0, #0
 beq vec_done
 ldm r4, {{r1, r2, r3, ip}}
 stm r0, {{r1, r2, r3, ip}}
 ldr r1, [r0, #-4]
 add r1, r1, #256
 str r1, [r0, #-4]
 str r6, [sp]
 mov r1, sp
 bl #0x5bfd84
vec_done:
 add sp, sp, #8
 pop {{r4, r6, r7, pc}}""", [])
# where the player is on the screen, for the flash of a new suit (r5 the group of settings)
build('suit_spot', """push {r4, lr}
 sub sp, sp, #40
""" + lit('r0', G_MC, 'm') + """
 ldr r0, [r0]
 ldr r0, [r0]
 cmp r0, #0
 beq spot_done
 ldr r1, [r0, #0x84]
 cmp r1, #0
 beq spot_done
 add r0, sp, #16
 bl #0x7fdd20
 add r0, sp, #28
 mov r1, r0
 add r2, sp, #16
 bl #0x5dd008
 add r0, sp, #16
 bl #0x469c30
 vldr s0, [sp, #28]
 vldr s1, [sp, #32]
 vldr s2, [sp, #16]
 vldr s3, [sp, #20]
 vcvt.f32.s32 s0, s0
 vcvt.f32.s32 s1, s1
 vcvt.f32.s32 s2, s2
 vcvt.f32.s32 s3, s3
 vdiv.f32 s0, s0, s2
 vdiv.f32 s1, s1, s3
 vmov.f32 s4, #1.0
 vsub.f32 s1, s4, s1
 vstr s0, [sp]
 vstr s1, [sp, #4]
 mov r0, #0
 str r0, [sp, #8]
 str r0, [sp, #12]
""" + lit('r0', blocks['beam_names'] + 36, 'n') + f"""
 mov r1, sp
 bl #{blocks['put_vec']:#x}
spot_done:
 add sp, sp, #40
 pop {{r4, pc}}""", [('m', G_MC), ('n', blocks['beam_names'] + 36)])
# every frame (r1 ms), also in menus: the frame rate, and the beams from hand to finger, 0..1 over the screen from its lower left
build('fx_all', f"""push {{r0, r1, r2, r3, r4, r5, r6, r7, r8, r9, sl, lr}}
 sub sp, sp, #64
 bl #{blocks['fx_update']:#x}
""" + lit('r4', STATE, 'a') + """
 ldr r7, [r4, #372]         @ a mission is running
 ldr r0, [r4, #436]
 subs r0, r0, #1
 movmi r0, #0
 str r0, [r4, #436]
 ldr r8, [r4, #416]
 cmp r7, #0
 cmpne r0, #0
 bne measure
 mov r8, #256
 mov r0, #272
 str r0, [r4, #420]
 mov r0, #60
 str r0, [r4, #424]
 mov r0, #0
 str r0, [r4, #428]
 mov r0, #240
 str r0, [r4, #432]
 b size_known
measure:
 mov r1, r6                 @ one long frame alone must not count as slow
 cmp r1, #33
 movgt r1, #33
 ldr r0, [r4, #420]
 rsb r1, r0, r1, lsl #4
 add r0, r0, r1, asr #3
 str r0, [r4, #420]
 ldr r1, [r4, #424]
 subs r1, r1, #1
 strpl r1, [r4, #424]
 bpl size_known
 cmp r0, #312               @ over 19.5 ms: draw less
 ble not_slow
 mov r1, #0
 str r1, [r4, #428]
 cmp r8, #160
 ble size_known
 sub r8, r8, #24
 mov r1, #15
 str r1, [r4, #424]
 ldr r1, [r4, #432]
 lsl r1, r1, #1
 cmp r1, #1440
 movgt r1, #1440
 str r1, [r4, #432]
 b size_known
not_slow:
 cmp r0, #280               @ under 17.5 ms for a while: draw more again
 mov r1, #0
 strgt r1, [r4, #428]
 bgt size_known
 ldr r1, [r4, #428]
 add r1, r1, #1
 ldr r2, [r4, #432]
 cmp r1, r2
 movge r1, #0
 str r1, [r4, #428]
 addge r8, r8, #24
 cmp r8, #256
 movgt r8, #256
size_known:
 str r8, [r4, #416]
 ldr r0, [r4, #380]
 cmp r0, #0
 bne have_group
 add r0, r4, #380
""" + lit('r1', blocks['fx_names'] + 20, 'g') + """
 bl #0x5a0324
have_group:
 add r1, r4, #380
 bl #0x5bfde0
 mov r5, r0
 vmov.f32 s16, #1.0
 movw r0, #0
 movt r0, #0x3b80           @ 1/256
 vmov s17, r0
 vmov s0, r8
 vcvt.f32.s32 s0, s0
 vmul.f32 s0, s0, s17
 vstr s0, [sp, #56]         @ K.z
 ldr r0, [r4, #508]
 cmp r0, #256
 ble flash
 sub r0, r0, r6, lsr #2     @ energy gathers, about a second
 movw r1, #257
 cmp r0, r1
 movlt r0, r1
 cmp r7, #0                 @ paused, or the flight is over
 moveq r0, #0
 str r0, [r4, #508]
 vmov s0, r0
 b flash_known
flash:
 vmov s0, r0
 add r1, r6, r6, lsl #1
 subs r0, r0, r1, lsr #3
 movmi r0, #0
 str r0, [r4, #508]
flash_known:
 vcvt.f32.s32 s0, s0
 vmul.f32 s0, s0, s17
 vstr s0, [sp, #60]         @ K.w: above 1 while it gathers
 mov r9, #0
 add sl, r4, #440
one_beam:
 ldr r0, [sl]
 ldr r1, [sl, #12]
 cmp r7, #0                 @ not flying: no beam
 moveq r0, #0
 cmp r0, #2
 addeq r1, r1, #64
 subne r1, r1, #48
 cmp r1, #256
 movgt r1, #256
 cmp r1, #0
 movlt r1, #0
 str r1, [sl, #12]
 vmov s0, r1
 vcvt.f32.s32 s0, s0
 vmul.f32 s0, s0, s17
 add r0, sp, r9, lsl #2
 vstr s0, [r0, #48]
 cmp r1, #0
 beq next_beam
""" + lit('r0', G_MC, 'm') + """
 ldr r0, [r0]
 ldr r0, [r0]
 cmp r0, #0
 beq next_beam
 ldr r1, [r0, #0x84]
 cmp r1, #0
 beq next_beam
 ldr r0, [sl, #8]
 cmp r0, #0
""" + lit('r2', 0xf5a0e4, 'l') + lit('r3', 0xf5a0f0, 'r') + """
 moveq r2, r3
 add r0, sp, #16
 bl #0x80350c
 ldr r1, [sp, #16]
 cmp r1, #0
 beq next_beam
 add r0, sp, #20
 bl #0x7fdd20
 add r0, sp, #16
 bl #0x4c5fd8
 add r0, sp, #32
 mov r1, r0
 add r2, sp, #20
 bl #0x5dd008
 add r0, sp, #40
 bl #0x469c30
 vldr s4, [sp, #40]
 vldr s5, [sp, #44]
 vcvt.f32.s32 s4, s4
 vcvt.f32.s32 s5, s5
 vldr s0, [sp, #32]
 vldr s1, [sp, #36]
 ldrsh r0, [sl, #4]
 vmov s2, r0
 ldrsh r0, [sl, #6]
 vmov s3, r0
 vcvt.f32.s32 s0, s0
 vcvt.f32.s32 s1, s1
 vcvt.f32.s32 s2, s2
 vcvt.f32.s32 s3, s3
 vdiv.f32 s0, s0, s4
 vdiv.f32 s1, s1, s5
 vdiv.f32 s2, s2, s4
 vdiv.f32 s3, s3, s5
 vsub.f32 s1, s16, s1
 vsub.f32 s3, s16, s3
 vstr s0, [sp]
 vstr s1, [sp, #4]
 vstr s2, [sp, #8]
 vstr s3, [sp, #12]
""" + lit('r0', blocks['beam_names'], 'b') + f"""
 add r1, r9, r9, lsl #1
 add r0, r0, r1, lsl #2
 mov r1, sp
 bl #{blocks['put_vec']:#x}
next_beam:
 add sl, sl, #20
 add r9, r9, #1
 cmp r9, #2
 blt one_beam
""" + lit('r0', blocks['beam_names'] + 24, 'k') + f"""
 add r1, sp, #48
 bl #{blocks['put_vec']:#x}
 ldr r0, [sp, #60]
 cmp r0, #0
 blne #{blocks['suit_spot']:#x}
 bl #{blocks['tick']:#x}
 add sp, sp, #64
 pop {{r0, r1, r2, r3, r4, r5, r6, r7, r8, r9, sl, lr}}
 mov r6, r1
 bx lr""", [('a', STATE), ('g', blocks['fx_names'] + 20), ('m', G_MC), ('l', 0xf5a0e4), ('r', 0xf5a0f0), ('b', blocks['beam_names']), ('k', blocks['beam_names'] + 24)])
assert cur <= CAVE2_END, hex(cur)

# an archive of our own, asked before the game's: better shaders and the player's own suit artwork
MODS_PAK = cur
_p = b'/sdcard/Android/data/com.redmemories.ironman3/files/mods.pak'; _n = (len(_p) + 4) & ~3
d[cur:cur+_n] = _p.ljust(_n, b'\0'); cur += _n
build('mods_pak', '''push {r4, lr}
 sub sp, sp, #8
 ldr r0, [r6, #0x318]
''' + lit('r1', MODS_PAK, 'p') + '''
 mov r2, #1
 str r2, [sp]
 mov r3, #1
 ldr ip, [r0]
 ldr ip, [ip, #0x1c]
 blx ip
 add sp, sp, #8
 pop {r4, lr}
 b #0x9a49a8''', [('p', MODS_PAK)])

# Every call to an Android method goes through one of these small wrappers. The game calls some methods it never looked
# up (the Google+ button after a reward, for one), which closes the app: skip those calls and answer 0 instead.
JAVA_CALLS = {0x3a4b50: 'push {r2, r3}', 0x3a4b84: 'push {r2, r3}', 0x3a4bb8: 'push {r2, r3}', 0x3a4bec: 'push {r2, r3}',
              0x3a4c20: 'ldr ip, [r0]', 0x3a550c: 'push {r2, r3}', 0x3a5540: 'ldr ip, [r0]', 0x3a7298: 'push {r2, r3}',
              0x3a72cc: 'push {r2, r3}', 0x9a6ea8: 'push {r2, r3}', 0xbdb60c: 'push {r2, r3}'}
for _a, _first in JAVA_CALLS.items():
    build(f'java_{_a:x}', f"""cmp r2, #0
 moveq r0, #0
 moveq r1, #0
 bxeq lr
 {_first}
 b #{_a + 4:#x}""", [])
assert cur <= CAVE2_END, hex(cur)

b = lambda a, name, op='b': asm(f'{op} #{blocks[name]:#x}', a)
put(0x47c440, '58a114eb', b(0x47c440, 'mods_pak', 'bl'))
put(0x5390b4, '003090e5', asm('mov r3, #0', 0x5390b4))      # draw the 3D scene at full size
for _a, _first in JAVA_CALLS.items(): put(_a, asm(_first, _a).hex(), b(_a, f'java_{_a:x}'))
put(0x57e158, '84009fe5', asm('bx lr', 0x57e158))    # Google+ button (the service no longer exists)
put(0x3f0084, '6886ffeb', asm('nop', 0x3f0084))     # "do you enjoy the game" pop-up
# Enemies look ahead along the path. Past its end the game ends the flight and forgets its place, which soon closes the
# app (it then reads way points deleted long ago). Stop at the last point instead; the path goes on with the next block.
put(0x67e3b8, '3c6084e5', asm('nop', 0x67e3b8))
put(0x67e3bc, '4830c4e5', asm('nop', 0x67e3bc))
put(0x67e3c0, '1c608de5', asm('nop', 0x67e3c0))
put(0x4c2a84, '0300000a', b(0x4c2a84, 'began_other'))
put(0x4c2a98, '582294e5', b(0x4c2a98, 'began_main'))
put(0x4c2d40, '07c0a011', b(0x4c2d40, 'moved_other', 'bne'))
put(0x4c2ed0, '002394e5', b(0x4c2ed0, 'ended'))
put(0x9a5240, '0f00001a', b(0x9a5240, 'buttons_event', 'bne'))
put(0x4c5638, '16edffeb', b(0x4c5638, 'frame_all', 'bl'))
put(0x6281e8, '73feffea', b(0x6281e8, 'camera'))            # the last step of the cameras' update goes through companion.c
put(0x6ef210, 'c0e9f6eb', b(0x6ef210, 'new_look', 'bl'))      # a power-up changes his look: parts hung on the old model come off first (companion.c)
put(0x5cdc08, '04109fe5', b(0x5cdc08, 'sfx_volume', 'b'))       # SoundManager::GetSfxVolume
# places where he stops, hovers and shoots: not in Free Play and not between two maps. companion.c lets him fly on when nobody comes
put(0x3b65bc, '70402de9', b(0x3b65bc, 'text_match'))     # stringutils::gmatch: a quarter of the loading time
put(0x4ed688, 'f0452de9', asm('bx lr', 0x4ed688))      # GaiaManager::RetrieveFriendsForIngame: waited 2 s for servers that are gone, at every start
# CSparksMgr::AllocSparkUnit: at most 26 explosions, flashes and sparks at once; "no such effect" is an answer the game knows
keep, cur = cur, SPARE[0] + 7 & ~7
build('effect_room', """ cmp r2, #0
 bne go
 ldr ip, [r0, #0x54]
 cmp ip, #26
 movge r0, #0
 bxge lr
 push {r0, r1, r2, r3, r4, lr}
 mov r0, r1
 bl #"""+f"{blocks['calmer']:#x}"+"""
 str r0, [sp, #4]
 pop {r0, r1, r2, r3, r4, lr}
go:
 push {r4, r5, r6, r7, r8, sb, sl, fp, lr}
 b #0x5bbb30""", [])
SPARE[0], cur = cur, keep
put(0x5bbb2c, 'f04f2de9', b(0x5bbb2c, 'effect_room'))
put(0x3c79a8, 'f04f2de9', asm('bx lr', 0x3c79a8))      # gxGameState::UpdateAdbanner: searched all pages for windows that hide a banner, four times in every frame
put(0x467034, 'f04f2de9', b(0x467034, 'pause_early'))         # applicationDidEnterBackground
put(0x4c58ac, '38402de9', b(0x4c58ac, 'hover_spot'))    # AerialMainCharactor::EnterHoverSpot
for _a, (_o, _s) in GROUPS.items(): put(_a, _o, b(_a, f'calm_{_a:x}'))
put(0x4dd550, '4830d8e5', b(0x4dd550, 'nobody'))
for _a in POINTS: put(_a, d[_a:_a + 4].hex(), b(_a, f'calm_{_a:x}'))
for _a, (_o, _s) in MISSILES.items(): put(_a, _o, b(_a, f'free_{_a:x}'))
for _a, _t in SPAWN.items(): put(_a, asm(f'bl #{_t:#x}', _a).hex(), b(_a, f'calm_{_a:x}', 'bl'))
put(0x43eb90, asm('bl #0x77a424', 0x43eb90).hex(), b(0x43eb90, 'scene_size', 'bl'))
put(0x4bc748, '283395e5', b(0x4bc748, 'beam_shot'))
put(0x4bcee4, 'd100001a', asm('b #0x4bd230', 0x4bcee4))       # no flash over the hand for each of the laser's shots: the beam is there
put(0x4a3204, '077adfed', b(0x4a3204, 'recharge'))
put(0x5de0fc, '403090e5', b(0x5de0fc, 'skip_tutorial'))
put(0x5f4acc, 'f0402de9', b(0x5f4acc, 'all_armors'))
# which hand fires: the half of the screen the finger is on, at once
put(0x4c3200, 'c660a0e1', asm('asr r6, r1, #1', 0x4c3200))
put(0x4c3230, '7600001a', asm('nop', 0x4c3230))
put(0x4ae480, 'd4808de2', b(0x4ae480, 'both_pose'))
put(0x4ae338, '01a0a0e1', b(0x4ae338, 'pose_name'))
put(0x62d290, '001093e5', b(0x62d290, 'no_shake'))
put(0x4dd5c8, '0b10a0e1', b(0x4dd5c8, 'slow_enemies'))
put(0x6f0760, 'c086fbeb', b(0x6f0760, 'weapon_type', 'bl'))
put(0x40d5bc, '291307eb', b(0x40d5bc, 'weapon_type', 'bl'))
put(0x6153f8, '9af3feeb', b(0x6153f8, 'weapon_type', 'bl'))
put(0x621528, '4ec3feeb', b(0x621528, 'weapon_type', 'bl'))
put(0x3d9e7c, 'ab4302eb', asm('nop', 0x3d9e7c))
put(0x3da0a8, '02208fe0', b(0x3da0a8, 'splash_name'))
put(0x3da0d4, '0ca094e5', b(0x3da0d4, 'splash_only'))
put(0x3da1bc, '0c5094e5', b(0x3da1bc, 'loading_over'))
put(0x3e05e0, 'bcb716eb', asm('nop', 0x3e05e0))
put(0x3af588, '10c408ea', b(0x3af588, 'maps_begin'))
put(0x5e05f4, '5ee9f8eb', b(0x5e05f4, 'map_path', 'bl'))
put(0x5d65e4, '0100a0e3', b(0x5d65e4, 'map_done'))
put(0x600880, '5cf7ffeb', b(0x600880, 'map_block', 'bl'))
put(0x6016bc, '48feffeb', b(0x6016bc, 'fade_update', 'bl'))
put(0x5d6220, '0400a0e1', b(0x5d6220, 'keep_height'))
put(0x5fe770, d[0x5fe770:0x5fe774].hex(), b(0x5fe770, 'note_block', 'bl'))
put(0x5fe8e0, d[0x5fe8e0:0x5fe8e4].hex(), b(0x5fe8e0, 'note_block', 'bl'))
put(0x5fee28, d[0x5fee28:0x5fee2c].hex(), b(0x5fee28, 'note_block', 'bl'))
put(0x5ffdac, d[0x5ffdac:0x5ffdb0].hex(), b(0x5ffdac, 'note_block', 'bl'))
put(0x4a2548, d[0x4a2548:0x4a254c].hex(), b(0x4a2548, 'has_scale'))
put(0x5fed2c, d[0x5fed2c:0x5fed30].hex(), b(0x5fed2c, 'open_first', 'bl'))
put(0x600898, 'b431d5e5', b(0x600898, 'climb', 'bl'))
put(0x6baddc, '029a93ed', asm('vldr s18, [r6, #0x18]', 0x6baddc))   # what stands on a block is as high as the block itself, not on the ground
put(0x65085c, 'a812feeb', b(0x65085c, 'way_height', 'bl'))
put(0x5350c8, '0160a0e1', b(0x5350c8, 'fx_all', 'bl'))
put(0x3b7c04, '1eff2fe1', b(0x3b7c04, 'tell_state'))      # CGame::UpdateControls: empty, called in every frame of every screen
put(0x533280, '0500a0e1', b(0x533280, 'gap_colour', 'bl'))
put(0x60113c, '61d5ffeb', b(0x60113c, 'map_enter', 'bl'))
put(0x5ff3cc, '0050e0e3', b(0x5ff3cc, 'none_fits'))
put(0x5d13c4, '5751ffea', b(0x5d13c4, 'save_armor'))
put(0x5ff984, '20c09de5', b(0x5ff984, 'fight_due'))
for _a, (_r, _o) in DIALOG.items(): put(_a, asm(f'ldrb {_r}, [{_o}, #0x67]', _a).hex(), b(_a, f'talk_{_a:x}'))
put(0x4d2844, asm('beq #0x4d2860', 0x4d2844).hex(), b(0x4d2844, 'no_squads'))
put(0x5d53a4, '041092e4', b(0x5d53a4, 'more_stops'))
put(0x5fe9ac, 'e83090e5', b(0x5fe9ac, 'no_boss'))
put(0x5ff234, '38609de5', b(0x5ff234, 'no_fight'))
# slim_data.py leaves out other languages, the half-size pictures and the screens of other devices: never ask for them
put(0x3ea60c, '0140a0e1', asm('mov r4, #0', 0x3ea60c))      # StringMgr::SetLanguage: always English
put(0x3ea610, '010053e1', asm('cmp r3, r4', 0x3ea610))
for a in (0x3d0dc4, 0x3d1924):                             # the phone's language, and the question on the first start
    put(a, '10402de9', asm('mov r0, #0', a)); put(a + 4, '08d04de2', asm('bx lr', a + 4))
put(0x3c2db0, '0400a0e3', asm('mov r0, #1', 0x3c2db0)); put(0x3c2db4, d[0x3c2db4:0x3c2db8].hex(), asm('bx lr', 0x3c2db4))   # IsIphone5Flash: the one set of screens there is
put(0x47cd1c, '0080a0e1', asm('mov r8, #0', 0x47cd1c)); put(0x47cd94, '04a093e5', asm('mov sl, #0', 0x47cd94))
# the menus laid out for a wide screen (make_menu.py): the game finds its own files first, so ours need another name
for old, new in ((b'Iphone5_MainMenu.swf\0', b'Iphone5_MainWide.swf\0'), (b'Iphone5_HUD.swf\0', b'Iphone5_HU2.swf\0')):
    assert d.count(old) == 1 and len(old) == len(new)
    d[d.find(old):d.find(old) + len(old)] = new
for _join, _at, _kind, _name in late: _join(_at, _kind, blocks[_name])
open(dst, 'wb').write(d)
print({k: hex(v) for k, v in blocks.items()}, 'end', hex(cur))
