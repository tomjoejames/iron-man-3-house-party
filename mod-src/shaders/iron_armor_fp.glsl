// Do not modify this file directly, plz check *.gx
// -*- mode: glsl; -*-

// common.h
#ifndef Shader_Win32
#  define Shader_Win32 0
#endif

#ifndef Shader_Device
#  define Shader_Device 0
#endif

#define Shader_ObjTangentSpace 0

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

#ifndef Shader_UseCustomLightForArmor
#	define Shader_UseCustomLightForArmor 0
#endif

#ifdef NO_FOG
#  ifdef Shader_Toned
#    undef Shader_Toned
#    define Shader_Toned 0
#  endif
#endif

#ifdef COLOR_CORRECTION_HACK
uniform lowp mat4 colorcorrectionmatrix;
#endif

//////////////////////////////////////////////////
#ifdef Shader_UseHighPrecisionForEverything
	#define LOWP highp
	#define MEDIUMP highp
	#define HIGHP highp
#else
	#define LOWP lowp
	#define MEDIUMP mediump
	#if Shader_NoHIGHP+0
		#define HIGHP mediump
	#else
		#define HIGHP highp
	#endif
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



/*
  Use GLshort for UV, see options in data/game/convert_meshes.py, 
  params +=' geometry_texture_format=SHORT '

  comment it if using FLOAT for uv.
*/
#define USE_TEX_MAT

#ifdef USE_TEX_MAT
#  define DECL_TEX_COORD(coord, coord_scaleoffset) attribute mediump vec2 coord; uniform mediump vec4 coord_scaleoffset
#  define TEX_COORD(coord, coord_scaleoffset) (coord*coord_scaleoffset.xy + coord_scaleoffset.zw)
#else
#  define DECL_TEX_COORD(coord, temp) attribute mediump vec2 coord
#  define TEX_COORD(coord, temp) coord
#endif

#if Shader_Toned+0
  VARYING_T LOWP VEC3 VARYING(vToneGain);
  VARYING_T LOWP VEC3 VARYING(vToneOffset);
#endif

////////////////////////////////////////////////// UNIFORM
#define GlowIntensity 2.0

//MAT4
uniform highp MAT4 wvp;
uniform HIGHP MAT4 worldviewt;
uniform HIGHP MAT4 viewt;
uniform HIGHP MAT4 viewit;
uniform highp MAT4 world;
uniform HIGHP MAT4 worldit;

uniform highp MAT4 viewprojection;

//VEC4
uniform lowp vec4 LightColorMultiplied;
uniform lowp vec4 Blend_GlowColor;

//VEC3
uniform highp vec3 EyePos;
uniform highp vec3 EyePosOs;
uniform lowp vec3 LightDir;
uniform lowp vec3 LightDirOs;

uniform lowp vec3 AmbColor;
uniform lowp vec3 VarColor;
uniform lowp vec3 AdditiveColor;
uniform lowp vec3 InvincibleColor;
uniform lowp vec3 RimColor;

#if Shader_UseCustomLightForArmor+0
  uniform LOWP VEC3 CustomLightDir;
  uniform MEDIUMP VEC3 CustomLightColor;
#  define LIGHT_DIR CustomLightDir
#  define LIGHT_COLOR CustomLightColor
#else
#  define LIGHT_DIR LightDir
#  define LIGHT_COLOR LightColorMultiplied
#endif

uniform lowp sampler2D textureNormal;
uniform lowp sampler2D texture0;
uniform lowp sampler2D texture0_alpha;
uniform lowp sampler2D texture1;
uniform lowp sampler2D textureMask;
uniform lowp sampler2D textureSpecular;
uniform lowp sampler2D textureSpecular_alpha;
uniform lowp sampler2D textureEnv;

uniform lowp float textureMask_bias;
uniform lowp float textureSpecular_bias;
uniform lowp float texture1_bias;
uniform lowp float texture0_bias;

uniform lowp float textureNormal_bias;
uniform lowp float InvincibleColorFactor;
uniform lowp float RimLevel;
uniform lowp float GlowFactor;

uniform mediump float SpecularLevel0;
uniform mediump float SpecularLevel1;
uniform mediump float SpecularFactor0;
uniform mediump float SpecularFactor1;
uniform lowp float FresnelFactor;

uniform lowp float FresnelLevel;
uniform lowp float DiffuseIntensity;


#if Shader_Toned+0

  UNIFORM LOWP FLOAT global_GainFactor;
  UNIFORM LOWP FLOAT global_Saturation;

#endif


////////////////////////////////////////////////// FRAGMENT


#define SAMPLERCUBE(x) UNIFORM LOWP samplerCube x
#define SAMPLER2D_RAW(x) UNIFORM LOWP sampler2D x
#define HANDLE_TEX2D_READ_RAW(sampler, uv) texture2D(sampler, uv)
#define HANDLE_TEXCUBE_READ(sampler, uvw) textureCube(sampler, uvw)
#define HANDLE_COLOR_READ(color) color
#define HANDLE_COLOR_WRITE(target, color) target = color

LOWP FLOAT grayScaled(LOWP VEC3 color)
{
	return dot(color, VEC3(0.299, 0.587, 0.114));
}



LOWP VEC3 gain(LOWP FLOAT g, LOWP VEC3 x)
{
	LOWP VEC3 f = (1.0/g-2.0)*(1.0-2.0*x);
	LOWP VEC3 v1 = x/(f+1.0);
	LOWP VEC3 v2 = (f-x)/(f-1.0);
	return MIX(v1, v2, step(0.5, x));
}


#if Shader_Toned+0
  LOWP VEC3 tone(LOWP VEC3 color)
  {
	  LOWP VEC3 tonedColor = clamp(vToneGain*color + vToneOffset,0.0,1.0);

#if Shader_Device == 0
      LOWP FLOAT lum = grayScaled(tonedColor);
	  LOWP VEC3 gray = VEC3(lum, lum, lum);
	  tonedColor = gain(global_GainFactor, tonedColor);
	  tonedColor = MIX(gray, tonedColor, global_Saturation);
#endif
	  return tonedColor;
  }
#else
#  define tone(color) color
#endif



////////////////////////////////////////////////// ALL

#if Shader_Device >= 30


#  ifndef DISABLE_BUMP
#    define DISABLE_BUMP
#  endif

#  ifdef USE_LIGHT
#    undef USE_LIGHT
#  endif

#  ifdef MC_SHADER
#    ifndef UI
#      ifdef HAS_ENVCOLOR
#        undef HAS_ENVCOLOR
#      endif
#    endif
#  else
#    ifdef HAS_ENVCOLOR
#      undef HAS_ENVCOLOR
#    endif
#    ifdef USE_SPEC
#      undef USE_SPEC
#    endif
#  endif
#  ifndef SIMPLE_SPEC
#    define SIMPLE_SPEC
#  endif

#endif
#ifdef DISABLE_BUMP
# ifdef NO_BUMP
#  undef NO_BUMP
# endif
# define NO_BUMP
#endif



VARYING_T mediump VEC2 VARYING(vTexcoord0);
VARYING_T mediump VEC2 VARYING(vTexcoord1);
VARYING_T LOWP VEC3 VARYING(vT);
VARYING_T LOWP VEC3 VARYING(vB);
VARYING_T LOWP VEC3 VARYING(vN);
VARYING_T LOWP VEC3 VARYING(vV);
VARYING_T LOWP VEC3 VARYING(vL);

VARYING_T mediump VEC2 VARYING(vScreenN);


#ifdef NO_BUMP
  VARYING_T LOWP FLOAT VARYING(vFresnelForEnv);
  VARYING_T LOWP VEC3 VARYING(vSpecColor);
  VARYING_T LOWP VEC3 VARYING(vDiffuse);
#endif




lowp VEC3 getDiffuse(lowp VEC3 Nn, lowp VEC3 Ln)
{
#  ifdef MC_SHADER
	lowp FLOAT NdotL = dot(Nn, Ln)*0.5+0.5;
	NdotL *= NdotL;
#  else
	lowp FLOAT NdotL = clamp(dot(Nn, Ln), 0.0,1.0);
#  endif
	return (AmbColor+NdotL*DiffuseIntensity);
}

lowp VEC3 getSpec(lowp vec3 Nn, lowp vec3 Ln, lowp vec3 Vn, lowp FLOAT blend, lowp FLOAT mask)
{
    lowp vec3 Hn = normalize(Ln+Vn);
	lowp FLOAT NdotH = clamp(dot(Nn, Hn), 0.0, 1.0);
#  ifdef SIMPLE_SPEC
	lowp FLOAT spec = pow(NdotH, SpecularLevel0)*SpecularFactor0*mask;
#  else
	lowp FLOAT SpecularLevel = mix(SpecularLevel0, SpecularLevel1, blend);
	SpecularLevel *= 0.8;
	lowp FLOAT spec = pow(NdotH, SpecularLevel)*mix(SpecularFactor0, SpecularFactor1, blend)*mask;
#  endif
	return LIGHT_COLOR.rgb*spec;
}



////////////////////////////////////////////////// FRAGMENT



#ifdef SHADOW_CASTER
void main()
{
	gl_FragColor = vec4(0.0, 0.0, 1.0, 1.0); //Hieu.dotri change
	return;
}
#else

#ifdef MC_SHADER
varying mediump float vOpen;
#endif
void main()
{
	lowp FLOAT InvincibleMask = 1.0;

	//Putting the texture sampling in a single function crashes on Adreno 220 and 225
	//Please don't do it
#if Shader_UseTexBias+0 && Shader_SplitAlphaTex+0
	LOWP VEC4 color = vec4(texture2D(texture0, vTexcoord0, texture0_bias).rgb, texture2D(texture0_alpha, vTexcoord0, texture0_bias).r);
	LOWP VEC3 mask = vec4(texture2D(textureMask, vTexcoord0, textureMask_bias).rgb, texture2D(texture0_alpha, vTexcoord0, textureMask_bias).r).rgb;
#ifndef NO_BUMP
	lowp vec3 bump = vec4(texture2D(textureNormal, vTexcoord0, textureNormal_bias).rgb, texture2D(texture0_alpha, vTexcoord0, textureNormal_bias).r).rgb;
#endif
	lowp VEC4 specColor = vec4(texture2D(textureSpecular, vTexcoord0, textureSpecular_bias).rgb, texture2D(textureSpecular_alpha, vTexcoord0, textureSpecular_bias).r);
	lowp vec3 addi = vec4(texture2D(texture1, vTexcoord1, texture1_bias).rgb, texture2D(texture0_alpha, vTexcoord1, texture1_bias).r).rgb;
#elif Shader_UseTexBias+0 && Shader_SplitAlphaTex == 0
	lowp VEC4 color = vec4(texture2D(texture0, vTexcoord0, texture0_bias).rgb, 1.0);
	lowp vec3 mask = vec4(texture2D(textureMask, vTexcoord0, textureMask_bias).rgb, 1.0).rgb;
	lowp vec3 bump = vec4(texture2D(textureNormal, vTexcoord0, textureNormal_bias).rgb, 1.0).rgb;
	lowp VEC4 specColor = vec4(texture2D(textureSpecular, vTexcoord0, textureSpecular_bias).rgb, 1.0);
	lowp vec3 addi = vec4(texture2D(texture1, vTexcoord1, texture1_bias).rgb, 1.0).rgb;
#elif Shader_UseTexBias == 0 && Shader_SplitAlphaTex == 1
	lowp VEC4 color = vec4(texture2D(texture0, vTexcoord0).rgb, texture2D(texture0_alpha, vTexcoord0).r);
	lowp vec3 mask = vec4(texture2D(textureMask, vTexcoord0).rgb, texture2D(texture0_alpha, vTexcoord0).r).rgb;
	lowp vec3 bump = vec4(texture2D(textureNormal, vTexcoord0).rgb, texture2D(texture0_alpha, vTexcoord0).r).rgb;
	lowp VEC4 specColor = vec4(texture2D(textureSpecular, vTexcoord0).rgb, texture2D(textureSpecular_alpha, vTexcoord0).r);
	lowp vec3 addi = vec4(texture2D(texture1, vTexcoord1).rgb, texture2D(texture0_alpha, vTexcoord1).r).rgb;
#else
	lowp VEC4 color = vec4(texture2D(texture0, vTexcoord0).rgb, 1.0);
	lowp vec3 mask = vec4(texture2D(textureMask, vTexcoord0).rgb, 1.0).rgb;
	lowp vec3 bump = vec4(texture2D(textureNormal, vTexcoord0).rgb, 1.0).rgb;
	lowp VEC4 specColor = vec4(texture2D(textureSpecular, vTexcoord0).rgb, 1.0);
	lowp vec3 addi = vec4(texture2D(texture1, vTexcoord1).rgb, 1.0).rgb;
#endif

	InvincibleMask = specColor.a;



#ifndef NO_BUMP

#if Shader_ObjTangentSpace+0

	lowp vec3 Ln = VARYING(vL);
	lowp vec3 Vn = VARYING(vV);
	lowp vec3 Nn = normalize(bump*2.0-1.0);

#else

	lowp vec3 Tn = VARYING(vT);
	lowp vec3 Bn = VARYING(vB);
	lowp vec3 Ln = LIGHT_DIR;
	lowp vec3 Vn = VARYING(vV);
	lowp vec3 Nn = VARYING(vN);
	bump = bump*2.0-1.0;//BumpScale*(bump-vec3(0.5,0.5,0.5));
	Nn = Nn + bump.x*Tn + bump.y*Bn;
	Nn = normalize(Nn);

#endif

#else

	// [yqq] view and normal without bump
	lowp vec3 Vn = VARYING(vV);
	lowp vec3 Nn = VARYING(vN);
	lowp vec3 Ln = LIGHT_DIR;
	
#endif

	lowp float NdotV = clamp(dot(Nn, Vn), 0.0, 1.0);

//[CB]For Android removing these for now untill we get a stable build
#if defined(USE_PER_PIXEL_SCREEN_COORD) && !defined(NO_BUMP)
	LOWP VEC2 screenCoord = 0.5-((viewit*VEC4(reflect(-Vn, Nn), 0.0)).xy*0.49);
	LOWP VEC3 envColor = HANDLE_TEX2D_READ_RAW(textureEnv, screenCoord).rgb;
#else
	lowp vec3 envColor = texture2D(textureEnv, vScreenN.xy).rgb;
#endif



#ifdef MC_SHADER
	envColor *= mask.r;
#else
	envColor *= mask.b;
#endif

	// spec
#ifdef NO_BUMP
	specColor.rgb *= VARYING(vSpecColor);
#else
	specColor.rgb *= getSpec(Nn, Ln, Vn, mask.g, 1.0);
#endif


	// var
# ifndef NO_VARCOLOR
	lowp vec3 base = color.rgb*mix(vec3(1.0, 1.0, 1.0), VarColor, mask.r);
# else
	lowp vec3 base = color.rgb;
# endif

	// glow
	lowp vec3 glow = base.rgb * (1.0 - color.a);
	#ifdef MC_SHADER
	mediump float lamp = clamp((1.0-color.a)*2.2, 0.0, 1.0);
	glow = base.rgb*(lamp*1.6)+vec3(0.80, 0.92, 1.0)*(lamp*lamp*0.55);
#else
	glow *= 2.0;
#endif
#ifdef UI
	glow *= GlowFactor;  // [yqq] add a factor to control luminance of glow
#endif

# ifdef USE_LIGHT

#  ifdef NO_BUMP
	base *= VARYING(vDiffuse);
#  else
	base = getDiffuse(Nn, Ln)*base.rgb;
#  endif

# else 

	base = base.rgb*DiffuseIntensity*1.2; // Light MM

# endif

	// final
	lowp vec3 final = 
		base
# ifdef USE_SPEC
		+ specColor.rgb*0.5;
#endif
		+ glow;

# ifdef USE_GRAYSCALE_REFL
	lowp FLOAT envLum = grayScaled(envColor);
	envColor = vec3(envLum, envLum, envLum);
# endif


# ifdef HAS_ENVCOLOR
#   ifdef NO_BUMP
	final = mix(final, envColor*0.5, vFresnelForEnv); // Glow ,and Light MM
#   else
	lowp float fresnelForEnv = clamp(pow((1.0-NdotV), FresnelLevel)*FresnelFactor,0.0,1.0);
	final = mix(final, envColor, fresnelForEnv);
#   endif
# endif


#ifdef USE_INVINCIBLE0
	lowp vec3 addiFinal = addi*InvincibleColor*InvincibleColorFactor;
#else
	lowp vec3 addiFinal = addi*InvincibleColor*InvincibleMask*InvincibleColorFactor;
#endif

# ifdef USE_INVINCIBLE 
#  ifdef HAS_INVINCIBLE
	final += addiFinal;
#  endif
# endif

#ifndef NO_ADDICOLOR
	final += AdditiveColor;
#endif

#ifdef USE_BLEND
#  if defined USE_POWER
	lowp VEC4 c = VEC4(addi.rgb*Blend_GlowColor.rgb, Blend_GlowColor.a);
#  elif defined(USE_BLUEPRINT)
	lowp VEC4 c = VEC4(Blend_GlowColor.rgb*(addi.r+addi.g)*2.0, Blend_GlowColor.a);

	// [yqq] add a simple rim light color
	//[CB]ADRENO compile issues. Missing defined variables when a certain combination of defines are used
	lowp vec3 rim = RimColor * pow((1.0 - NdotV), RimLevel);
	c.rgb += rim;
	
	// [yqq] todo: rim light calculate need optimize
	// 1. use fresnelForEnv as rim luminance
	// 2. keep params in materials_ui.xml
	// 3. fake rim params as fresnel params
	
#  else
	lowp vec4 c = mix(vec4(Blend_GlowColor.rgb*2.0, addi.r*Blend_GlowColor.a), vec4(final, 1.0), Blend_GlowColor.a);
#  endif
	final.rgb = c.rgb;
#  define ParamAlpha c.a
#else
#  define ParamAlpha 1.0
#endif

#ifdef MC_SHADER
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

	gl_FragColor = vec4(final,ParamAlpha); //Hieu.dotri change
	
#ifdef COLOR_CORRECTION_HACK
	gl_FragColor = clamp(colorcorrectionmatrix * gl_FragColor, vec4(0), vec4(1));
#endif

}
#endif

