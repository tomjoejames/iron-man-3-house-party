"""Makes shaders/iron_compose_fp.glsl: the game's own final-picture shader plus smooth edges and smooth colours,
and shaders/iron_compose_vp.glsl, its partner, which must hand over exact pixel positions for that.
usage: make_shader.py main.obb"""
import io, re, sys, zipfile
pak = zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(sys.argv[1]).read('effects.pak')))
t = pak.read('iron_compose_fp.glsl').decode('latin1')
def swap(old, new):
    global t
    assert t.count(old) == 1, old
    t = t.replace(old, new)
# Edge smoothing (the idea of FXAA): find edges by brightness, follow each one to both ends, and mix a pixel with
# its neighbour across the edge by how much of the pixel the edge covers. Uses whole pixels only, as the scene is
# stored without filtering. With "Full sharpness" off the scene is 75% of the screen; the mod menu then sets
# FULL_SIZE to 0. A smaller scene (that, or a busy phone) is smoothed in its own pixels and stretched in one go:
# the place the colour is read from moves across the edge.
swap('void main()\n', '''varying highp vec2 vScreen;      // 0..1 over the screen; the scene itself is stored upside down
uniform highp vec4 global_IRON_BeamA;    // from the hand (xy) to the finger (zw), 0..1 over the screen
uniform highp vec4 global_IRON_BeamB;
uniform highp vec4 global_IRON_BeamS;    // where the suit is
uniform highp vec4 global_IRON_Scene;    // black bars 0..1 while suits change
uniform highp vec4 global_IRON_BeamK;    // strength of both, part of the stored scene that is in use, a new suit: 2-1 on its way, 1-0 flash
#define PART global_IRON_BeamK.z
#define FULL_SIZE 1
#define SMOOTH 1
#if FULL_SIZE
#define STORED 1.0
#else
#define STORED 0.75
#endif
lowp vec3 stretched(highp vec2 uv)
{
	highp vec2 size = gl_FragCoord.xy/vScreen*STORED;     // of the memory the scene is stored in, without filtering
	highp vec2 p = min(uv*PART*size, size*PART-0.51)-0.5;
	highp vec2 f = fract(p);
	highp vec2 a = (floor(p)+0.5)/size;
	highp vec2 b = min(a+1.0/size, PART-0.5/size);
	return mix(mix(texture2D(textureScene, a).rgb, texture2D(textureScene, vec2(b.x, a.y)).rgb, f.x),
		mix(texture2D(textureScene, vec2(a.x, b.y)).rgb, texture2D(textureScene, b).rgb, f.x), f.y);
}
#if SMOOTH
mediump float bright(highp vec2 p)
{
	return dot(texture2D(textureScene, p).rgb, vec3(0.299, 0.587, 0.114));
}
lowp vec3 smoothEdges(highp vec2 uv)
{
	highp vec2 px = vScreen/(gl_FragCoord.xy*STORED);
	bool whole = PART*STORED > 0.999;
	highp vec2 from = uv;
	if (!whole)
		uv = min((floor(uv*PART/px)+0.5)*px, PART-1.5*px);
	lowp vec3 here = texture2D(textureScene, uv).rgb;
	mediump float M = dot(here, vec3(0.299, 0.587, 0.114));
	mediump float N = bright(uv+vec2(0.0, px.y));
	mediump float S = bright(uv-vec2(0.0, px.y));
	mediump float E = bright(uv+vec2(px.x, 0.0));
	mediump float W = bright(uv-vec2(px.x, 0.0));
	mediump float hi = max(M, max(max(N, S), max(E, W)));
	mediump float range = hi-min(M, min(min(N, S), min(E, W)));
	if (range < max(0.03, hi*0.085))
		return whole ? here : stretched(from);
	mediump float NE = bright(uv+px);
	mediump float SW = bright(uv-px);
	mediump float NW = bright(uv+vec2(-px.x, px.y));
	mediump float SE = bright(uv+vec2(px.x, -px.y));
	bool level = abs(NW+SW-2.0*W)+2.0*abs(N+S-2.0*M)+abs(NE+SE-2.0*E) >= abs(NW+NE-2.0*N)+2.0*abs(W+E-2.0*M)+abs(SW+SE-2.0*S);
	mediump float one = level ? S : W;
	mediump float two = level ? N : E;
	mediump float d1 = abs(one-M);
	mediump float d2 = abs(two-M);
	highp vec2 across = level ? vec2(0.0, px.y) : vec2(px.x, 0.0);
	highp vec2 along = level ? vec2(px.x, 0.0) : vec2(0.0, px.y);
	if (d1 >= d2)
		across = -across;
	mediump float middle = 0.5*(M+(d1 >= d2 ? one : two));
	mediump float enough = 0.25*max(d1, d2);
	mediump float endA = 0.0;
	mediump float endB = 0.0;
	mediump float farA = 0.0;
	mediump float farB = 0.0;
	bool goA = true;
	bool goB = true;
	mediump float o = 0.0;
	for (int i = 0; i < 9; i++)
	{
		o += i < 4 ? 1.0 : i < 7 ? 2.0 : 4.0;
		if (goA)
		{
			farA = o;
			endA = 0.5*(bright(uv-along*o)+bright(uv-along*o+across))-middle;
			goA = abs(endA) < enough;
		}
		if (goB)
		{
			farB = o;
			endB = 0.5*(bright(uv+along*o)+bright(uv+along*o+across))-middle;
			goB = abs(endB) < enough;
		}
		if (!goA && !goB)
			break;
	}
	mediump float end = farA < farB ? endA : endB;
	mediump float k = (end < 0.0) != (M-middle < 0.0) ? 0.5-min(farA, farB)/(farA+farB) : 0.0;
	mediump float dot1 = clamp(abs((2.0*(N+S+E+W)+NE+NW+SE+SW)/12.0-M)/range, 0.0, 1.0);
	dot1 = dot1*dot1*(3.0-2.0*dot1);
	k = max(k, dot1*dot1*0.7);
	return whole ? mix(here, texture2D(textureScene, uv+across).rgb, k) : stretched(from+across*(k/PART));
}
#endif

void main()
''')
swap('lowp vec3 scene = HANDLE_TEX2D_READ_RAW(textureScene, vTexcoord0).rgb;', '''#if SMOOTH
	lowp vec3 scene = smoothEdges(vTexcoord0);
#else
	lowp vec3 scene = PART*STORED < 0.999 ? stretched(vTexcoord0) : texture2D(textureScene, vTexcoord0).rgb;
#endif''')
# colours: blend between two of the 32 steps of blue instead of jumping, and hide the last bands with fine noise
swap('lowp float b = floor(hc.b * (cellCount - 1.0) + 0.5) * (cellSize * pixelSizeX);', '''mediump float blue = hc.b * (cellCount - 1.0);
	mediump float b = floor(blue);
	mediump float b2 = min(b + 1.0, cellCount - 1.0);''')
swap('return HANDLE_TEX2D_READ_RAW(textureLUT, vec2(r+b, g)).rgb;', '''return mix(texture2D(textureLUT, vec2(r + b/cellCount, g)).rgb, texture2D(textureLUT, vec2(r + b2/cellCount, g)).rgb, blue - b);''')
swap('gl_FragColor = vec4(final, 1.0);', '''highp float noise = fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
	mediump vec3 light = vec3(0.0);
	if (global_IRON_BeamK.x > 0.0)
		light += beam(global_IRON_BeamA, global_IRON_BeamK.x);
	if (global_IRON_BeamK.y > 0.0)
		light += beam(global_IRON_BeamB, global_IRON_BeamK.y);
	if (global_IRON_BeamK.w > 1.0)           // a new suit is on its way: rings and sparks close in on him
	{
		highp vec2 q = (vScreen-global_IRON_BeamS.xy)*vec2(gl_FragCoord.x/vScreen.x*vScreen.y/gl_FragCoord.y, 1.0);
		highp float r = length(q);
		highp float t = 2.0-global_IRON_BeamK.w;                        // 0 -> 1
		highp float turn = atan(q.y, q.x)*0.15915494+0.5;
		mediump float power = t*t;
		final *= 1.0-0.55*smoothstep(0.0, 0.5, t)*smoothstep(0.10, 0.75, r);
		for (int i = 0; i < 2; i++)
		{
			highp float n = 34.0+float(i)*19.0;
			highp float cell = floor(turn*n);
			highp float h = fract(sin(cell*12.9898+float(i)*7.7)*43758.547);
			highp float head = 0.85*fract(h-t*(1.6+h))+0.02;            // distance of this spark, shrinking
			highp float tail = (r-head)/(0.05+0.13*head);
			mediump float side = abs(fract(turn*n)-0.5)*2.0;
			mediump float thin = 1.0-smoothstep(0.10, 0.42, side*max(r*2.4, 0.25));
			if (tail > 0.0 && tail < 1.0)
				light += mix(vec3(0.35, 0.75, 1.0), vec3(1.0, 0.72, 0.30), step(0.6, h))*((1.0-tail)*thin*(0.35+power));
		}
		for (int i = 0; i < 3; i++)
		{
			highp float f = fract(t*1.5+float(i)*0.3333);
			highp float at = 0.62*(1.0-f)*(1.0-f)+0.045;
			highp float arc = fract(turn*3.0+t*(1.2+float(i)*0.7)*(i == 1 ? -1.0 : 1.0));
			light += vec3(0.45, 0.85, 1.0)*((1.0-smoothstep(0.0, 0.0045, abs(r-at)))*smoothstep(0.0, 0.25, f)*step(arc, 0.72)*0.9);
		}
		light += vec3(0.55, 0.85, 1.0)*(exp(-r*r*mix(260.0, 70.0, power))*power*1.3);
	}
	else if (global_IRON_BeamK.w > 0.0)      // it has come
	{
		highp vec2 q = (vScreen-global_IRON_BeamS.xy)*vec2(gl_FragCoord.x/vScreen.x*vScreen.y/gl_FragCoord.y, 1.0);
		mediump float r = length(q);
		mediump float late = 1.0-global_IRON_BeamK.w;
		mediump float ring = 1.0-smoothstep(0.0, 0.03+late*0.04, abs(r-late*0.8));
		mediump float inside = exp(-r*r*(24.0+late*60.0));
		light += vec3(0.62, 0.86, 1.0)*(ring*0.75+inside*1.5)*global_IRON_BeamK.w;
	}
	final = 1.0-(1.0-clamp(final, 0.0, 1.0))*(1.0-clamp(light, 0.0, 1.0));
	if (global_IRON_Scene.x > 0.0 && abs(vScreen.y-0.5) > 0.5-0.095*global_IRON_Scene.x)
		final = vec3(0.0);
	gl_FragColor = vec4(final + (noise-0.5)/255.0, 1.0);''')
# effects: clouds that rush past on the way to another map, and blur and streaks of light with SPEED on. They cost nothing
# while they are not to be seen. patch_lib.py (fx_update) sends the values, make_clouds.py makes the picture.
swap('void main()\n', '''uniform highp vec4 global_IRON_CloudFogParams;
#define EFFECTS 1
#if EFFECTS
#if Shader_UseDistorsion == 0
#define PUFFS textureDistorsion
#endif
lowp vec3 effects(lowp vec3 scene, highp vec2 uv)
{
	highp float clouds = min(global_IRON_CloudFogParams.x, 1.0);
	mediump float closed = clamp(global_IRON_CloudFogParams.x-1.0, 0.0, 1.0);
	highp float speed = global_IRON_CloudFogParams.w-1.0;
	highp float time = global_IRON_CloudFogParams.y;
	highp vec2 size = gl_FragCoord.xy/vScreen;
	highp vec2 away = uv-vec2(0.5, 0.5);
	highp vec2 p = vec2(away.x*size.x/size.y, away.y);
	highp float r = length(p);
	if (speed > 0.01)
	{
		mediump float k = speed*smoothstep(0.42, 1.2, r);
		highp vec2 d = away*(-0.015*k);
		highp vec2 q = uv*PART+d*fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
		if (k > 0.02)
			scene = scene*0.24+(texture2D(textureScene, q+d).rgb+texture2D(textureScene, q+d*2.0).rgb
				+texture2D(textureScene, q+d*3.0).rgb+texture2D(textureScene, q+d*4.0).rgb)*0.19;
		mediump float line = texture2D(PUFFS, vec2(atan(p.y, p.x)*0.95493, 0.05/(r+0.1)+time*0.35)).b;
		scene += vec3(0.62, 0.86, 1.0)*(smoothstep(0.7, 1.0, line)*k*0.3);
	}
	if (clouds > 0.01)
	{
		mediump float thick = 0.0;
		mediump float light = 0.0;
		for (int i = 0; i < 3; i++)
		{
			highp float at = time*0.42+float(i)*0.33333;
			highp float f = fract(at);
			highp vec2 c = p*mix(1.15, 0.16, sqrt(f))+vec2(0.37, 0.61)*floor(at)+vec2(0.31, 0.17)*float(i);
			mediump vec3 puff = texture2D(PUFFS, c).rgb;
			mediump float w = f*(1.0-f)*4.0;
			thick += w*puff.r;
			light += w*puff.g;
		}
		mediump float cover = smoothstep(0.62, 1.32, thick)*smoothstep(0.0, 0.75, clouds);
		cover *= mix(0.42, 0.9, smoothstep(0.1, 0.9, r));
		cover = mix(cover, 0.97, closed*closed*(3.0-2.0*closed));      // while the scenery is exchanged
		scene = mix(scene, vec3(0.70, 0.71, 0.73)+vec3(0.2, 0.19, 0.18)*smoothstep(0.5, 1.4, light), cover);
	}
	return scene;
}
#endif

// a beam from a hand to a finger: white inside, blue around it, thinner with distance, with light running along it
mediump vec3 beam(highp vec4 e, mediump float k)
{
	highp float wide = gl_FragCoord.x/vScreen.x*vScreen.y/gl_FragCoord.y;
	highp vec2 a = vec2(e.x*wide, e.y);
	highp vec2 ab = vec2(e.z*wide, e.w)-a;
	highp vec2 p = vec2(vScreen.x*wide, vScreen.y)-a;
	highp float l2 = dot(ab, ab)+0.00001;
	highp float t = clamp(dot(p, ab)/l2, 0.0, 1.0);
	highp float d = length(p-ab*t);
	mediump float from = length(p);
	mediump float to = length(p-ab);
	if (d > 0.16 && to > 0.24)
		return vec3(0.0);
	highp float time = global_IRON_CloudFogParams.y;
	highp float run = t*sqrt(l2);
	mediump float flick = 0.88+0.08*sin(run*55.0-time*70.0)+0.04*sin(run*131.0-time*113.0);
	mediump float w = mix(0.0125, 0.0050, sqrt(t))*(0.55+0.45*k)*flick;
	mediump float core = 1.0-smoothstep(w*0.45, w, d);
	mediump float near = w/(d+w);
	mediump float glow = near*near*(1.0-smoothstep(0.05, 0.16, d));
	mediump float hit = 0.0085/(to+0.0085);
	hit = hit*hit*(1.0-smoothstep(0.10, 0.24, to))*(0.8+0.2*sin(time*97.0));
	mediump float palm = 0.012/(from+0.012);
	palm = palm*palm*(1.0-smoothstep(0.05, 0.14, from))*0.7;
	return (vec3(0.80, 0.95, 1.0)*core+vec3(0.16, 0.52, 1.0)*glow*1.25+vec3(0.55, 0.82, 1.0)*(hit*1.7+palm))*k;
}

void main()
''')
swap('\tscene = SATURATE(scene);', '''#if EFFECTS
	scene = effects(scene, vTexcoord0);
#endif
	scene = SATURATE(scene);''')
# glow: the picture it comes from is only 128 cells wide and stored without filtering, so blend between its cells. In
# missions only bright spots glow, else everything would look foggy; menus stay as they were
swap('lowp vec3 bloom = HANDLE_TEX2D_READ_RAW(textureBloom, vTexcoord0).rgb;', '''lowp vec3 bloom;
	{
		highp vec2 cell = vTexcoord0*vec2(128.0, 64.0)-0.5;
		highp vec2 a = (floor(cell)+0.5)/vec2(128.0, 64.0);
		highp vec2 b = a+1.0/vec2(128.0, 64.0);
		mediump vec2 f = fract(cell);
		f = f*f*(3.0-2.0*f);
		bloom = mix(mix(texture2D(textureBloom, a).rgb, texture2D(textureBloom, vec2(b.x, a.y)).rgb, f.x),
			mix(texture2D(textureBloom, vec2(a.x, b.y)).rgb, texture2D(textureBloom, b).rgb, f.x), f.y);
#if EFFECTS
		if (global_IRON_CloudFogParams.z > 0.75)
			bloom = max(bloom-0.3, 0.0)*(0.95-0.8*min(global_IRON_CloudFogParams.x, 1.0));
#endif
	}''')
def finish(name):
    global t
    # phones calculate "mediump" with 16 bits, which is coarser than one pixel; both shaders must agree on it
    swap('varying mediump vec2 vTexcoord0;', 'varying highp vec2 vTexcoord0;')
    t = re.sub(r'(#\s*define\s+HIGHP\s+)mediump', r'\1highp', re.sub(r'(uniform\s+)HIGHP\b', r'\1highp', t))
    open('shaders/' + name, 'w', encoding='latin1').write(t)
finish('iron_compose_fp.glsl')
t = pak.read('iron_compose_vp.glsl').decode('latin1')
swap('attribute mediump vec2 texcoord0;', 'attribute highp vec2 texcoord0;')
swap('void main()', 'varying highp vec2 vScreen;\nvoid main()')
swap('gl_Position = wvp*vec4(position, 1.0);', 'gl_Position = wvp*vec4(position, 1.0);\n	vScreen = gl_Position.xy/gl_Position.w*0.5+0.5;')
finish('iron_compose_vp.glsl')
# the glowing rim of the earth is drawn without fog: let it disappear in the clouds
t = pak.read('iron_default_vp.glsl').decode('latin1').replace('\r', '')
swap('void main()\n', '''#if defined NO_FOG && defined USE_BLEND && defined USE_VCOLOR
uniform highp vec4 global_IRON_CloudFogParams;
#endif
void main()
''')
swap('\tLOWP VEC3 worldN = ', '''#if defined NO_FOG && defined USE_BLEND && defined USE_VCOLOR
	if (gl_Position.w > 600.0)
		VARYING(vColor0).a *= clamp(1.0-global_IRON_CloudFogParams.x*1.25, 0.0, 1.0);
#endif

	LOWP VEC3 worldN = ''')
open('shaders/iron_default_vp.glsl', 'w', encoding='latin1').write(t)
# only a part of the stored scene may be in use: the glow is made from that part
t = pak.read('blit_fp.glsl').decode('latin1').replace('\r', '')
swap('#elif defined HIGH_PASS\n', '#elif defined HIGH_PASS\n\n  uniform highp vec4 global_IRON_BeamK;\n')
swap('    lowp vec4 c = texture2D(texture0, varyingTexcoord0);\n', '''#if defined HIGH_PASS && !defined USE_BLEND && !defined ALPHA_AS_MASK
    lowp vec4 c = texture2D(texture0, varyingTexcoord0*global_IRON_BeamK.z);
#else
    lowp vec4 c = texture2D(texture0, varyingTexcoord0);
#endif
''')
open('shaders/blit_fp.glsl', 'w', encoding='latin1').write(t)
# The suits: AdditiveColor, which the game sets for each object and its own shader leaves out for armor, says how far the plates are off
# (red), how brightly it lights up (green) and what happens (blue, see plates() in companion.c).
t = pak.read('iron_armor_vp.glsl').decode('latin1').replace('\r', '')
swap('void main()\n{', """#ifdef MC_SHADER
uniform lowp vec3 AdditiveColor;
uniform highp vec4 global_IRON_Plane;     // 0 at the boots, 1 at the helmet
varying mediump float vOpen;
#endif
void main()
{""")
swap('	gl_Position = wvp*pos;', """#ifdef MC_SHADER
	vOpen = 0.0;
	if (AdditiveColor.b > 0.1) {
		highp vec3 along = global_IRON_Plane.xyz;
		highp float h = dot(along, (world*pos).xyz)+global_IRON_Plane.w;
		highp float front = AdditiveColor.r*1.55-0.42;
		vOpen = AdditiveColor.b > 0.9 ? AdditiveColor.r : AdditiveColor.b > 0.5 ? 1.0-smoothstep(front, front+0.25, h) : smoothstep(front, front+0.4, h);
		highp float size = length(world[0].xyz);
		highp vec3 back = (along*mat3(world))/(size*size);      // the way he flies, in the numbers of the model
		highp float wild = fract(sin(dot(floor(pos.xyz*size*7.0), vec3(12.99, 78.23, 37.72)))*43758.5);
		pos.xyz += vOpen*(normalize(N.xyz)*(0.10+0.38*wild)/size - back*(0.3+1.1*wild)*(AdditiveColor.b > 0.5 && AdditiveColor.b < 0.9 ? 1.6 : 1.0));
	}
#endif
	gl_Position = wvp*pos;""")
open('shaders/iron_armor_vp.glsl', 'w', encoding='latin1').write(t)
t = pak.read('iron_armor_fp.glsl').decode('latin1').replace('\r', '')
t = re.sub(r'uniform HIGHP vec3 (EyePos|EyePosOs);', r'uniform highp vec3 \1;', t)      # as in the other half, or the two do not fit together
i = t.rindex('void main()\n')
t = t[:i] + """#ifdef MC_SHADER
varying mediump float vOpen;
#endif
""" + t[i:]
i = t.rindex('	gl_FragColor = vec4(final,ParamAlpha);')
t = t[:i] + """#ifdef MC_SHADER
	if (AdditiveColor.b > 0.1 && vOpen > 0.004) {
		// small plates, each with a glowing rim; they are gone one by one
		highp vec2 uv = vTexcoord0*34.0;
		highp vec2 cell = floor(uv);
		mediump vec2 in_cell = abs(fract(uv)-0.5);
		mediump float when = fract(sin(dot(cell, vec2(12.9898, 78.233)))*43758.5453);
		if (when*0.95+0.05 < vOpen)
			discard;
		mediump float rim = smoothstep(0.30, 0.5, max(in_cell.x, in_cell.y));
		mediump float hot = smoothstep(0.0, 0.25, vOpen);
		lowp vec3 light = AdditiveColor.b > 0.5 && AdditiveColor.b < 0.9 ? vec3(1.0, 0.45, 0.10) : vec3(0.25, 0.80, 1.0);
		final = mix(final, light, hot*(0.25+0.75*rim)) + light*rim*hot;
	}
	if (AdditiveColor.b > 0.04 && AdditiveColor.b < 0.1) {
		// hit badly (BURNT in companion.c): soot around ragged holes in the paint whose edges glow; red: how much, green: flickers
		highp vec2 uv = vTexcoord0*17.0;
		highp vec2 c = floor(uv);
		highp vec2 f = fract(uv);
		f = f*f*(3.0-2.0*f);
		highp vec4 h = fract(sin(vec4(dot(c, vec2(12.99, 78.23)), dot(c+vec2(1.0, 0.0), vec2(12.99, 78.23)), dot(c+vec2(0.0, 1.0), vec2(12.99, 78.23)), dot(c+vec2(1.0, 1.0), vec2(12.99, 78.23))))*43758.5);
		mediump float n = mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
		uv = vTexcoord0*71.0;
		c = floor(uv);
		f = fract(uv);
		h = fract(sin(vec4(dot(c, vec2(12.99, 78.23)), dot(c+vec2(1.0, 0.0), vec2(12.99, 78.23)), dot(c+vec2(0.0, 1.0), vec2(12.99, 78.23)), dot(c+vec2(1.0, 1.0), vec2(12.99, 78.23))))*43758.5);
		mediump float small = mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
		n = n*0.7+small*0.3;
		mediump float edge = 0.2+0.38*AdditiveColor.r;
		mediump float soot = 1.0-smoothstep(edge-0.04, edge+0.16, n);
		mediump float ember = (1.0-smoothstep(0.0, 0.045, abs(n-edge)))*smoothstep(0.45, 0.8, small);
		final = mix(final, final*0.16+vec3(0.012), soot)+vec3(1.0, 0.34, 0.05)*(ember*(0.35+0.75*AdditiveColor.g));
	}
	else
		final += vec3(0.55, 0.85, 1.0)*AdditiveColor.g*(0.35+NdotV*0.65);
#endif

""" + t[i:]
# the reactor, the eyes, the palms and the boots are marked in every suit's picture: a white-hot middle in the light's own colour,
# bright enough for the picture's glow to take it up. Some suits are marked weakly (Mark 42), hence the clamp
i = 'glow *= 2.0;'
assert t.count(i) == 1
t = t.replace(i, """#ifdef MC_SHADER
	mediump float lamp = clamp((1.0-color.a)*2.2, 0.0, 1.0);
	glow = base.rgb*(lamp*1.6)+vec3(0.80, 0.92, 1.0)*(lamp*lamp*0.55);
#else
	glow *= 2.0;
#endif""")
open('shaders/iron_armor_fp.glsl', 'w', encoding='latin1').write(t)
# more settings that the shaders can read (see fx_all in patch_lib.py and tell() in companion.c)
for name in pak.namelist():
    if re.fullmatch(r'globaleffects_\w+\.xml', name):
        t = pak.read(name).decode('latin1')
        t, n = re.subn(r'([ \t]*)<vector4d name="IRON_CloudFogParams"[^>]*/>\r?\n', lambda m: m[0]+''.join(
            f'{m[1]}<vector4d name="IRON_{k}" value="0.000000, 0.000000, {z}, 0.000000"/>\n' for k, z in (('BeamA', '0.000000'), ('BeamB', '0.000000'),
            ('BeamS', '0.000000'), ('BeamK', '1.000000'), ('Plane', '0.000000'), ('Scene', '0.000000'))), t)
        assert n == 1, name
        open('shaders/' + name, 'w', encoding='latin1').write(t)
