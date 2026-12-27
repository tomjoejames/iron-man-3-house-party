// Do not modify this file directly, plz check *.gx
// default.gx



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

#ifdef NO_FOG
#  ifdef Shader_Toned
#    undef Shader_Toned
#    define Shader_Toned 0
#  endif
#endif

//////////////////////////////////////////////////
#define LOWP lowp
#define MEDIUMP mediump

#if Shader_NoHIGHP+0
#  define HIGHP mediump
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

UNIFORM highp MAT4 wvp;
UNIFORM highp MAT4 viewt;
UNIFORM highp MAT4 viewit;
UNIFORM highp MAT4 world;
UNIFORM highp MAT4 worldit;

UNIFORM highp MAT4 viewprojection;

UNIFORM highp VEC3 EyePos;
UNIFORM highp VEC3 EyePosOs;
UNIFORM LOWP VEC3 LightDir;
UNIFORM LOWP VEC3 LightDirOs;
UNIFORM MEDIUMP VEC4 LightColorMultiplied;//iOS update


/*
  Use GLshort for UV, see options in data/game/convert_meshes.py, 
  params +=' geometry_texture_format=SHORT '

  comment it if using FLOAT for uv.
*/
#define USE_TEX_MAT

#ifdef USE_TEX_MAT
#  define DECL_TEX_COORD(coord, coord_scaleoffset) attribute highp VEC2 coord; UNIFORM HIGHP VEC4 coord_scaleoffset
#  define TEX_COORD(coord, coord_scaleoffset) (coord*coord_scaleoffset.xy+coord_scaleoffset.zw)
#else
#  define DECL_TEX_COORD(coord, _) attribute MEDIUMP VEC2 coord
#  define TEX_COORD(coord, _) coord
#endif



#if Shader_Toned+0
  VARYING_T LOWP VEC3 VARYING(vToneGain);
  VARYING_T LOWP VEC3 VARYING(vToneOffset);
#endif



////////////////////////////////////////////////// VERTEX

UNIFORM MEDIUMP VEC2 fogStartEnd;
MEDIUMP FLOAT viewDistance;

LOWP FLOAT fog(HIGHP VEC4 WorldPosition)
{
	viewDistance = dot(viewt[2], WorldPosition); // column major here
	return clamp((-viewDistance-fogStartEnd[0])/(fogStartEnd[1]-fogStartEnd[0]), 0.0, 1.0);
}


#if Shader_Toned+0
  UNIFORM LOWP VEC3 global_ToneGain_Near;
  UNIFORM LOWP VEC3 global_ToneOffset_Near;
  UNIFORM LOWP VEC3 global_ToneGain_Far;
  UNIFORM LOWP VEC3 global_ToneOffset_Far;

  void tone(LOWP FLOAT fogFactor)
  {
#ifdef NO_NEARTONE
	  VARYING(vToneGain) = MIX(VEC3(1.0, 1.0, 1.0), global_ToneGain_Far, fogFactor);
	  VARYING(vToneOffset) = global_ToneOffset_Far*fogFactor;
#else
	  VARYING(vToneGain) = MIX(global_ToneGain_Near, global_ToneGain_Far, fogFactor);
	  VARYING(vToneOffset) = MIX(global_ToneOffset_Near, global_ToneOffset_Far, fogFactor);
#endif
  }
#else
# define tone(x)
#endif




////////////////////////////////////////////////// ALL

#if defined(USE_NORMALMAP) && Shader_Device >= 30
#undef USE_NORMALMAP
#elif defined(USE_STATIC_REFL) && Shader_Device >= 30
#undef USE_STATIC_REFL
#elif defined(USE_DYNAMIC_REFL) && Shader_Device >= 30
#undef USE_DYNAMIC_REFL
#endif

#ifndef Shader_ParticleDistorsion
#  define Shader_ParticleDistorsion 0
#endif

#if Shader_ParticleDistorsion==0 && defined(USE_DISTORSION)
#undef USE_DISTORSION
#endif

VARYING_T MEDIUMP VEC2 VARYING(vTexcoord0);

#ifndef NO_LM
  VARYING_T MEDIUMP VEC2 VARYING(vTexcoord1); 
#endif

#ifdef USE_WAVE
  VARYING_T MEDIUMP VEC2 VARYING(vTexcoord2);
#endif

#ifdef USE_NORMALMAP
VARYING_T highp VEC3 VARYING(vV);
VARYING_T highp VEC3 VARYING(vL);
#endif

#ifdef USE_CUBEMAP
  VARYING_T MEDIUMP VEC3 VARYING(vReflect);
#elif (defined USE_DYNAMIC_REFL) || (defined USE_STATIC_REFL)
  VARYING_T LOWP VEC2 VARYING(vReflect);
#endif

#if defined USE_VCOLOR || defined USE_PCOLOR
  VARYING_T LOWP VEC4 VARYING(vColor0);
#endif


////////////////////////////////////////////////// VERTEX

attribute highp VEC3 position;
attribute highp VEC3 normal;
#ifdef USE_NORMALMAP
  attribute highp VEC3 binormal;
  attribute highp VEC3 tangent;
#endif

DECL_TEX_COORD(texcoord0, texcoord0_scaleoffset);

#if !(defined NO_LM) || ((defined USE_NORMALMAP) && (defined USE_BUMP_CH2))
  DECL_TEX_COORD(texcoord1, texcoord1_scaleoffset); // lightmap
#endif

#if defined USE_VERTEX_ANIM || defined USE_VCOLOR
  attribute LOWP VEC4 color0;
#endif

#ifdef USE_PCOLOR
  UNIFORM LOWP VEC4 Color;
#endif

#if defined USE_UV_SCALE_OFFSET || defined USE_UVANIM
  UNIFORM LOWP VEC2 UVOffset, UVScale;
#endif

UNIFORM HIGHP FLOAT Time;

highp VEC4 vertexAnim(highp VEC4 WorldPosition)
{
#ifdef USE_VERTEX_ANIM
	mediump FLOAT strength = 1.0-color0.a;
	highp VEC3 WindForce = normalize(WorldPosition.xyz); // from the world center
	highp VEC3 WindTangentForce = cross(WindForce, VEC3(0.0, 0.0, 1.0));
	highp FLOAT WindForceFrequency = (WindTangentForce.x * WindTangentForce.y);
	WindTangentForce.x += .0001;
	WindTangentForce = normalize(WindTangentForce);
	lowp FLOAT MovementAmplitude = sin(Time + WindForceFrequency)*strength;
	WorldPosition.xyz += WindTangentForce*MovementAmplitude;
	WorldPosition.xyz += VEC3(0.0, MovementAmplitude, 0.0);
#endif
	return viewprojection*WorldPosition;
}


#ifdef USE_WAVE
  UNIFORM LOWP FLOAT WaveSpeed;
  UNIFORM LOWP FLOAT WaveOffset;
#endif

#if defined NO_FOG && defined USE_BLEND && defined USE_VCOLOR
uniform highp vec4 global_IRON_CloudFogParams;
#endif
void main()
{
	highp VEC4 P = VEC4(position, 1.0);
	highp VEC4 worldP = world*P;
	gl_Position = vertexAnim(worldP);

#if Shader_Toned+0
	LOWP FLOAT fogFactor = fog(worldP);
	tone(fogFactor);
#endif

	MEDIUMP VEC2 Coord0 = TEX_COORD(texcoord0, texcoord0_scaleoffset);

#if defined USE_WAVE
	LOWP FLOAT SinT = (sin(Time*0.8)*0.5+0.5)*0.8;
	vTexcoord0 = Coord0*VEC2(1.0, 0.2+SinT);
	vTexcoord0.y += (1.0-Coord0.y)*0.4*SinT;
	vTexcoord2.x = min(0.4+SinT, 1.0);
#elif defined USE_UV_SCALE_OFFSET
	LOWP FLOAT Tu = 0.5/UVScale.x-UVOffset.x-0.5;
	LOWP FLOAT Tv = -0.5/UVScale.y+UVOffset.y-0.5;
	vTexcoord0 = (Coord0+VEC2(Tu, Tv))*UVScale;
#elif defined USE_UVANIM
    vTexcoord0 = Coord0+VEC2(fract(UVOffset.x*Time), fract(UVOffset.y*Time));
#else
	vTexcoord0 = Coord0;
#endif

#ifndef NO_LM
	MEDIUMP VEC2 Coord1 = TEX_COORD(texcoord1, texcoord1_scaleoffset);
	vTexcoord1 = Coord1;
#endif


#if defined USE_VCOLOR
	VARYING(vColor0) = color0;
# ifdef USE_PCOLOR
	VARYING(vColor0) *= Color;
# endif
#elif defined USE_PCOLOR
    VARYING(vColor0) = Color;
#endif

#if defined NO_FOG && defined USE_BLEND && defined USE_VCOLOR
	if (gl_Position.w > 600.0)
		VARYING(vColor0).a *= clamp(1.0-global_IRON_CloudFogParams.x*1.25, 0.0, 1.0);
#endif

	LOWP VEC3 worldN = (worldit*VEC4(normal, 0.0)).xyz;
	worldN = normalize(worldN);
	highp VEC3 worldV = EyePos-worldP.xyz;

#if defined USE_CUBEMAP
	VARYING(vReflect) = reflect(-worldV, worldN).xzy;
#elif (defined USE_DYNAMIC_REFL) || (defined USE_STATIC_REFL)
	VARYING(vReflect) = (viewit*VEC4(normalize(reflect(worldV, worldN)), 0.0)).xy*0.49+0.5;
#endif

	
#ifdef USE_NORMALMAP

	highp mat3 objToTangent;
	objToTangent[0] = tangent;
	objToTangent[1] = binormal;
	objToTangent[2] = normal;
	VARYING(vV) = normalize((EyePosOs - P.xyz)*objToTangent);
	VARYING(vL) = normalize(LightDirOs*objToTangent);

#endif



}


////////////////////////////////////////////////// FRAGMENT
