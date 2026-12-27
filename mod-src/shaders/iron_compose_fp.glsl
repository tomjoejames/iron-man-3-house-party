// Do not modify this file directly, plz check *.gx
// -*- mode: glsl; -*-

// common.h

#ifndef Shader_Win32
#  define Shader_Win32 0
#endif

#ifndef Shader_Device
#  define Shader_Device 0
#endif

#ifndef Shader_ObjTangentSpace
#  define Shader_ObjTangentSpace 1
#endif

#ifndef Shader_SplitAlphaTex
#  define Shader_SplitAlphaTex 0
#endif

#ifndef Shader_NoHIGHP
#  define Shader_NoHIGHP 0
#endif

#ifndef Shader_Toned
#  define Shader_Toned 0
#endif

#ifdef NO_TONE
#  undef Shader_Toned
#  define Shader_Toned 0
#endif

#ifndef Shader_LightmapFixedScale
#  define Shader_LightmapFixedScale 1
#endif



#ifndef Shader_UseTexBias
#  define Shader_UseTexBias 0
#endif

#ifndef Shader_UseGodRay
#  define Shader_UseGodRay 0
#endif

#if defined(NO_FOG) && Shader_Toned == 1
#    undef Shader_Toned
#    define Shader_Toned 0
#endif

//////////////////////////////////////////////////
#define LOWP lowp
#define MEDIUMP mediump

#if Shader_NoHIGHP+0
#  define HIGHP highp
#else
#  define HIGHP highp
#endif

#define INT int
#define FLOAT float
#define VEC2 vec2
#define VEC3 vec3
#define VEC4 vec4
#define MAT3 mat3
#define MAT4 mat4


#define MIX mix
#define SATURATE(x) clamp((x), 0.0, 1.0)

#define UNIFORM uniform

#define VARYING_T varying
#define VARYING(var) var


////////////////////////////////////////////////// ALL

UNIFORM HIGHP MAT4 wvp;
UNIFORM HIGHP MAT4 worldviewt;
UNIFORM HIGHP MAT4 worldviewit;
UNIFORM HIGHP MAT4 view;
UNIFORM HIGHP MAT4 viewt;
UNIFORM HIGHP MAT4 viewi;
UNIFORM HIGHP MAT4 viewit;
UNIFORM HIGHP MAT4 world;
UNIFORM HIGHP MAT4 worldi;
UNIFORM HIGHP MAT4 worldit;

UNIFORM HIGHP MAT4 viewprojection;

UNIFORM HIGHP VEC3 EyePos;
UNIFORM HIGHP VEC3 EyePosOs;
UNIFORM LOWP VEC3 LightDir;
UNIFORM LOWP VEC3 LightDirOs;
UNIFORM MEDIUMP vec4 LightColorMultiplied; //iOS update


/*
  Use GLshort for UV, see options in data/game/convert_meshes.py, 
  params +=' geometry_texture_format=SHORT '

  comment it if using FLOAT for uv.
*/
#define USE_TEX_MAT

#ifdef USE_TEX_MAT
#  define DECL_TEX_COORD(coord, coord_scaleoffset) attribute HIGHP VEC2 coord; UNIFORM HIGHP VEC4 coord_scaleoffset
#  define TEX_COORD(coord, coord_scaleoffset) (coord*coord_scaleoffset.xy+coord_scaleoffset.zw)
#else
#  define DECL_TEX_COORD(coord, _) attribute MEDIUMP VEC2 coord
#  define TEX_COORD(coord, _) coord
#endif

#if Shader_Toned+0
  VARYING_T LOWP VEC3 VARYING(vToneGain);
  VARYING_T LOWP VEC3 VARYING(vToneOffset);
#endif



////////////////////////////////////////////////// FRAGMENT


#define SAMPLERCUBE(x) UNIFORM LOWP samplerCube x

#define SAMPLER2D_RAW(x) UNIFORM LOWP sampler2D x


#if Shader_SplitAlphaTex+0

#  if Shader_UseTexBias+0

#    define SAMPLER2D(x, x_bias, x_alpha) UNIFORM LOWP sampler2D x; UNIFORM LOWP sampler2D x_alpha; UNIFORM LOWP FLOAT x_bias
#    define SAMPLER2D_NOALPHA(x, x_bias) UNIFORM LOWP sampler2D x; UNIFORM LOWP FLOAT x_bias

#  else // !Shader_UseTexBias

#    define SAMPLER2D(x, disc, x_alpha) UNIFORM LOWP sampler2D x; UNIFORM LOWP sampler2D x_alpha
#    define SAMPLER2D_NOALPHA(x, disc) UNIFORM LOWP sampler2D x

#  endif

#else // !Shader_SplitAlphaTex

#  if Shader_UseTexBias+0
#    define SAMPLER2D(x, x_bias, disc) UNIFORM LOWP sampler2D x; UNIFORM LOWP FLOAT x_bias
#    define SAMPLER2D_NOALPHA(x, x_bias) UNIFORM LOWP sampler2D x; UNIFORM LOWP FLOAT x_bias
#  else
#    define SAMPLER2D(x, disc, disca) UNIFORM LOWP sampler2D x
#    define SAMPLER2D_NOALPHA(x, disc) UNIFORM LOWP sampler2D x
#  endif



#endif // Shader_SplitAlphaTex



#if Shader_SplitAlphaTex+0

#  if Shader_UseTexBias+0
#    define HANDLE_TEX2D_READ(sampler, uv, bias, sampler_alpha) VEC4(texture2D(sampler, uv, bias).rgb, texture2D(sampler_alpha, uv, bias).r)
#    define HANDLE_TEX2D_READ_NOALPHA(sampler, uv, bias) texture2D(sampler, uv, bias)
#  else
#    define HANDLE_TEX2D_READ(sampler, uv, disc, sampler_alpha) VEC4(texture2D(sampler, uv).rgb, texture2D(sampler_alpha, uv).r)
#    define HANDLE_TEX2D_READ_NOALPHA(sampler, uv, disc) texture2D(sampler, uv)
#  endif

#else // !Shader_SplitAlphaTex

#  if Shader_UseTexBias+0
#    define HANDLE_TEX2D_READ(sampler, uv, bias, disc) texture2D(sampler, uv, bias)
#    define HANDLE_TEX2D_READ_NOALPHA(sampler, uv, bias) texture2D(sampler, uv, bias)
#  else
#    define HANDLE_TEX2D_READ(sampler, uv, disc, disca) texture2D(sampler, uv)
#    define HANDLE_TEX2D_READ_NOALPHA(sampler, uv, disc) texture2D(sampler, uv)
#  endif


#endif // Shader_SplitAlphaTex


#define HANDLE_TEX2D_READ_RAW(sampler, uv) texture2D(sampler, uv)
#define HANDLE_TEXCUBE_READ(sampler, uvw) textureCube(sampler, uvw)

#define HANDLE_COLOR_READ(color) color

#define HANDLE_COLOR_WRITE(target, color) target = color


lowp float grayScaled(lowp vec3 color)
{
	return dot(color, vec3(0.299, 0.587, 0.114));
}


lowp vec3 gain(lowp float g, lowp vec3 x)
{
	lowp vec3 f = (1.0/g-2.0)*(1.0-2.0*x);
	lowp vec3 v1 = x/(f+1.0);
	lowp vec3 v2 = (f-x)/(f-1.0);
	return mix(v1, v2, step(0.5, x));
}


#if Shader_Toned+0

  uniform lowp float global_GainFactor;
  uniform lowp float global_Saturation;

  lowp vec3 tone(lowp vec3 color)
  {
	  lowp vec3 tonedColor = clamp(vToneGain*color + vToneOffset, 0.0, 1.0);

#if Shader_Device == 0
      lowp float lum = grayScaled(tonedColor);
	  lowp vec3 gray = vec3(lum, lum, lum);
	  tonedColor = gain(global_GainFactor, tonedColor);
	  tonedColor = MIX(gray, tonedColor, global_Saturation);
#endif
	  return tonedColor;
  }
#else
#  define tone(color) color
#endif

SAMPLER2D_RAW(global_PreviousScene);
SAMPLER2D_RAW(global_StaticReflTexture);

#ifndef Shader_UseBokeh
#  define Shader_UseBokeh 0
#endif

#ifndef Shader_UseVignetting 
#  define Shader_UseVignetting  0
#endif

#ifndef Shader_UseLUT
#  define Shader_UseLUT 0
#endif

#ifndef Shader_SoftParticle
#  define Shader_SoftParticle 0
#endif

#ifndef Shader_UseBokehRange
#  define Shader_UseBokehRange 0
#endif



#if defined(DISABLE_GODRAY) && Shader_UseGodRay == 1
#    undef Shader_UseGodRay
#    define Shader_UseGodRay 0
#endif

#ifndef Shader_UseBloom
#  define Shader_UseBloom 0
#endif

#ifndef Shader_UseDistorsion
#  define Shader_UseDistorsion 0
#endif

#if Shader_UseGodRay==0
#  undef Shader_UseBokehRange
#  define Shader_UseBokehRange 0
#endif


varying highp vec2 vTexcoord0;
varying lowp float vBokehIntensity;

#if Shader_UseDistorsion+0
  VARYING_T MEDIUMP VEC2 VARYING(vDistortUV);
#endif

uniform lowp sampler2D textureLUT;
uniform lowp sampler2D textureScreenMask;
uniform lowp sampler2D textureScene;

uniform lowp sampler2D textureBokeh;
uniform lowp sampler2D textureGodRay;
uniform lowp sampler2D textureBloom;
uniform lowp sampler2D textureDistorsion;
uniform lowp sampler2D textureDistorsionMask;

uniform lowp float textureSceneFactor;
uniform lowp vec3 GodRayColor;
uniform lowp float textureGodRayFactor;
uniform lowp float textureBloomFactor;


#ifdef USE_DOF
  uniform lowp sampler2D textureDepth;
  uniform lowp sampler2D textureDof;

# ifdef USE_DOF2
  uniform highp float dof_Start;
  uniform highp float dof_End;
# else
  uniform MEDIUMP float dof_Range;
  uniform highp float dof_Focus;
# endif

  uniform lowp float dof_Factor;
  uniform highp float dof_Near;
  uniform highp float dof_Far;

  highp float depthValue(lowp float s)
  {
	  return (dof_Near*dof_Far)/(s*dof_Near+(1.0-s)*dof_Far);
  }
#endif



lowp vec3 colorGrading(lowp vec3 hc)
{
	const mediump float cellSize = 16.0;
	const mediump float cellCount = 32.0;
	const mediump float texWidth = (cellSize*cellCount);
	const mediump float pixelSizeX = (1.0/texWidth);
	const mediump float pixelSizeY = (1.0/cellSize);
	const mediump float pixelHalfSizeX = (pixelSizeX*0.5);
	const mediump float pixelHalfSizeY = (pixelSizeY*0.5);

	mediump float r = hc.r * (pixelSizeX * (cellSize - 2.0)) + pixelHalfSizeX;
	lowp float g = hc.g * (pixelSizeY * (cellSize - 1.0)) + pixelHalfSizeY;
	mediump float blue = hc.b * (cellCount - 1.0);
	mediump float b = floor(blue);
	mediump float b2 = min(b + 1.0, cellCount - 1.0);
    return mix(texture2D(textureLUT, vec2(r + b/cellCount, g)).rgb, texture2D(textureLUT, vec2(r + b2/cellCount, g)).rgb, blue - b);
}


lowp vec3 screen(lowp vec3 c1, lowp vec3 c2) 
{
	return 1.0-(1.0-c1)*(1.0-c2);
}

lowp vec3 linearDodge(lowp vec3 c1, lowp vec3 c2)
{
	return c1 + c2;
}

#ifndef CombineFunc
#  define CombineFunc screen
#endif

uniform lowp vec3 DarkCornerColor;
uniform MEDIUMP float DistortAmplitude;


#ifdef COLOR_CORRECTION
uniform lowp mat4 colorcorrectionmatrix;
#endif

varying highp vec2 vScreen;      // 0..1 over the screen; the scene itself is stored upside down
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

uniform highp vec4 global_IRON_CloudFogParams;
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
{
	#if SMOOTH
	lowp vec3 scene = smoothEdges(vTexcoord0);
#else
	lowp vec3 scene = PART*STORED < 0.999 ? stretched(vTexcoord0) : texture2D(textureScene, vTexcoord0).rgb;
#endif

#if Shader_UseGodRay+0
	lowp vec3 godray = HANDLE_TEX2D_READ_RAW(textureGodRay, vTexcoord0).rgb*GodRayColor;
#endif

#if Shader_UseBloom+0
	lowp vec3 bloom;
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
	}
#endif

#ifdef USE_DOF
	lowp vec3 dof = HANDLE_TEX2D_READ_RAW(textureDof, vTexcoord0).rgb;
	lowp float depthSample = HANDLE_TEX2D_READ_RAW(textureDepth, vTexcoord0).x;
	highp float depth = depthValue(depthSample);
#  ifdef USE_DOF2
	lowp float kf = clamp((depth-dof_Start)/(dof_End-dof_Start), 0.0, 1.0);
#  else
	lowp float kf = clamp(abs(dof_Focus-depth)/dof_Range, 0.0, 1.0);
#  endif
	scene = mix(scene, dof, kf*dof_Factor);
#endif


#if Shader_UseBokeh+0

	lowp vec3 bokeh = HANDLE_TEX2D_READ_RAW(textureBokeh, vTexcoord0).rgb;
	lowp float BokehIntensity;

#  if Shader_UseGodRay!=0 && Shader_UseBokehRange!=0
#      if Shader_Win32+0
	BokehIntensity = godray.r*2.0*float(DEBUG_GodRaySwitch);
#      else
	BokehIntensity = godray.r*2.0;
#      endif // Shader_Win32
#  else
	BokehIntensity = vBokehIntensity;
#  endif

#endif

#if EFFECTS
	scene = effects(scene, vTexcoord0);
#endif
	scene = SATURATE(scene);

#if Shader_UseDistorsion+0
	HIGHP VEC2 distortUV = HANDLE_TEX2D_READ_RAW(textureDistorsion, VARYING(vDistortUV)).rr*2.0-1.0;
	distortUV = VARYING(vTexcoord0)+distortUV*(0.005*DistortAmplitude);
	LOWP VEC3 distortScene = HANDLE_TEX2D_READ_RAW(textureScene, distortUV).rgb;
	LOWP FLOAT distorsionMask = HANDLE_TEX2D_READ_RAW(textureDistorsionMask, VARYING(vTexcoord0)).a;
# if Shader_Win32+0
	if (bool(DEBUG_ShowDistorsionOnly))
		distorsionMask = 1.0;
# endif
	scene = MIX(scene, distortScene, distorsionMask);
#endif

#if Shader_UseLUT+0
	scene = colorGrading(scene);
#endif


#if Shader_UseBloom+0
	lowp vec3 bloomScene = CombineFunc(SATURATE(scene*textureSceneFactor), SATURATE(bloom*textureBloomFactor));
	scene = bloomScene;
#endif
	lowp vec3 final = scene
#if Shader_UseGodRay+0
		+ godray*textureGodRayFactor;
#endif

#if Shader_UseBokeh+0
		+ bokeh*BokehIntensity
#endif
		;

#if Shader_UseVignetting +0
	final -= 1.0-mix(DarkCornerColor, vec3(1.0, 1.0, 1.0), HANDLE_TEX2D_READ_RAW(textureScreenMask, vTexcoord0).r);
#endif

	highp float noise = fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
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
	gl_FragColor = vec4(final + (noise-0.5)/255.0, 1.0); //Hieu.dotri change
#ifdef COLOR_CORRECTION
	gl_FragColor = clamp(colorcorrectionmatrix * gl_FragColor, vec4(0), vec4(1));
#endif
}


