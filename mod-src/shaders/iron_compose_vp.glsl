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

uniform highp vec3 EyePos;
uniform highp vec3 EyePosOs;
uniform lowp vec3 LightDir;
uniform lowp vec3 LightDirOs;
uniform mediump vec4 LightColorMultiplied; //iOS update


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
  VARYING_T lowp VEC3 VARYING(vToneGain);
  VARYING_T lowp VEC3 VARYING(vToneOffset);
#endif



////////////////////////////////////////////////// VERTEX

attribute highp vec3 position;
attribute highp vec2 texcoord0;

varying highp vec2 vTexcoord0;
varying lowp float vBokehIntensity;

uniform mediump vec2 fogStartEnd;
mediump float viewDistance;

lowp float fog(highp vec4 WorldPosition)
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

#if Shader_UseGodRay == 0
#  undef Shader_UseBokehRange
#  define Shader_UseBokehRange 0
#endif


uniform lowp vec3 CameraDir;
uniform mediump float BokehFalloff;

#if Shader_UseDistorsion+0
  VARYING_T MEDIUMP VEC2 VARYING(vDistortUV);
#endif

uniform mediump vec2 distortUVSpeedScale;
uniform highp float Time;

varying highp vec2 vScreen;
void main()
{
	vTexcoord0 = texcoord0;

#if Shader_UseBokeh+0 && !(Shader_UseGodRay+0 && Shader_UseBokehRange+0)
	vBokehIntensity = pow(max(dot(CameraDir,LightDir),0.0), BokehFalloff);
#endif

#if Shader_UseDistorsion+0
	VARYING(vDistortUV) = (texcoord0+fract(distortUVSpeedScale.x*Time))*distortUVSpeedScale.y;
#endif
    gl_Position = wvp*vec4(position, 1.0);
	vScreen = gl_Position.xy/gl_Position.w*0.5+0.5;

}



