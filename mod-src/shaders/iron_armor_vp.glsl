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

#ifndef Shader_SimpleShader
#  define Shader_SimpleShader 0
#endif


#ifndef Shader_UseTexBias
#  define Shader_UseTexBias 0
#endif

#ifndef Shader_UseGodRay
#  define Shader_UseGodRay 0
#endif

#ifndef Shader_UseCustomLightForArmor
#define Shader_UseCustomLightForArmor 0
#endif 

#ifdef NO_FOG
#  ifdef Shader_Toned
#    undef Shader_Toned
#    define Shader_Toned 0
#  endif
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

//MAT4
uniform highp MAT4 wvp;
uniform HIGHP MAT4 worldviewt;
uniform HIGHP MAT4 viewt;
uniform HIGHP MAT4 viewit;
uniform highp MAT4 world;
uniform HIGHP MAT4 worldit;

#ifndef Shader_HardwareSkinning
#  define Shader_HardwareSkinning 0
#endif

#if (defined Host_NoHwSkinning) || (defined NO_HWSKIN)
#  undef Shader_HardwareSkinning
#  define Shader_HardwareSkinning 0
#endif

#ifdef MC_SHADER
#define MAX_BONE_COUNT 56
#endif

#ifndef MAX_BONE_COUNT
#undef Shader_HardwareSkinning
#define Shader_HardwareSkinning 0
#endif

#if Shader_HardwareSkinning+0 

  uniform highp MAT4 BoneMatrices[MAX_BONE_COUNT];
  uniform lowp VEC4 WeightMask;
  attribute highp VEC4 SkinWeights;
  attribute mediump VEC4 SkinIndices;

#endif



//VEC4
uniform lowp vec4 LightColorMultiplied;
uniform lowp vec4 Blend_GlowColor;

uniform highp vec3 EyePos;
uniform highp vec3 EyePosOs;
uniform lowp vec3 LightDir;
uniform lowp vec3 LightDirOs;

uniform lowp vec3 AmbColor;
uniform mediump float SpecularLevel0;

uniform mediump vec2 fogStartEnd;
uniform mediump float SpecularLevel1;
uniform mediump float SpecularFactor0;

uniform mediump float SpecularFactor1;
uniform lowp float FresnelFactor;
uniform lowp float FresnelLevel;
uniform lowp float DiffuseIntensity;

#if Shader_UseCustomLightForArmor+0
uniform lowp vec3 CustomLightDir;
uniform mediump vec3 CustomLightColor;
#  define LIGHT_DIR CustomLightDir
#  define LIGHT_COLOR CustomLightColor
#else
#  define LIGHT_DIR LightDir
#  define LIGHT_COLOR LightColorMultiplied
#endif


uniform highp float Time;
uniform lowp float InvincibleBlinkSpeed;

#ifdef USE_SILHOUETTE
uniform mediump float SilhouetteSize;
#endif



/*
  Use GLshort for UV, see options in data/game/convert_meshes.py, 
  params +=' geometry_texture_format=SHORT '

  comment it if using FLOAT for uv.
*/

#define USE_TEX_MAT


#if Shader_Toned+0
  varying lowp vec3 vToneGain;
  varying lowp vec3 vToneOffset;
#endif


////////////////////////////////////////////////// VERTEX



#if Shader_Toned+0
  uniform lowp vec3 global_ToneGain_Near;
  uniform lowp vec3 global_ToneOffset_Near;
  uniform lowp vec3 global_ToneGain_Far;
  uniform lowp vec3 global_ToneOffset_Far;

  void tone(lowp float fogFactor)
  {
#ifdef NO_NEARTONE
	  vToneGain = mix(vec3(1.0, 1.0, 1.0), global_ToneGain_Far, fogFactor);
	  vToneOffset = global_ToneOffset_Far*fogFactor;
#else
	  vToneGain = mix(global_ToneGain_Near, global_ToneGain_Far, fogFactor);
	  vToneOffset = mix(global_ToneOffset_Near, global_ToneOffset_Far, fogFactor);
#endif
  }
#else
# define tone(x)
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



varying lowp vec3 vT;
varying lowp vec3 vB;
varying lowp vec3 vN;
varying lowp vec3 vV;
varying lowp vec3 vL;

varying mediump vec2 vTexcoord0;
varying mediump vec2 vTexcoord1;
varying mediump vec2 vScreenN;

#ifdef NO_BUMP
  varying lowp float vFresnelForEnv;
  varying lowp vec3 vSpecColor;
  varying lowp vec3 vDiffuse;
#endif


lowp vec3 getDiffuse(lowp vec3 Nn, lowp vec3 Ln)
{
#  ifdef MC_SHADER
	lowp float NdotL = pow(dot(Nn, Ln)*0.5+0.5, 2.0);
#  else
	lowp float NdotL = clamp(dot(Nn, Ln), 0.0,1.0);
#  endif
	return (AmbColor+NdotL*DiffuseIntensity);
}

lowp vec3 getSpec(lowp vec3 Nn, lowp vec3 Ln, lowp vec3 Vn, lowp float mask)
{
    lowp vec3 Hn = normalize(Ln+Vn);
	lowp float NdotH = clamp(dot(Nn, Hn), 0.0,1.0);
#  ifdef SIMPLE_SPEC
	lowp float spec = pow(NdotH, 12.0);
#  else
	lowp float SpecularLevel = mix(SpecularLevel0, SpecularLevel1, mask);
	lowp float spec = pow(NdotH, SpecularLevel)*mix(SpecularFactor0, SpecularFactor1, mask);
#  endif
	return LIGHT_COLOR.rgb*spec;
}



////////////////////////////////////////////////// VERTEX
attribute highp vec3 position;
attribute lowp vec3 normal;
#ifndef NO_BUMP
  attribute lowp vec3 binormal;
  attribute lowp vec3 tangent;
#endif

#ifdef USE_TEX_MAT
#  define DECL_TEX_COORD(coord, coord_scaleoffset) attribute mediump vec2 coord; uniform mediump vec4 coord_scaleoffset
#  define TEX_COORD(coord, coord_scaleoffset) coord*coord_scaleoffset.xy + coord_scaleoffset.zw
#else
#  define DECL_TEX_COORD(coord, temp) attribute mediump vec2 coord
#  define TEX_COORD(coord, temp) coord
#endif

#ifdef USE_TEX_MAT
	attribute mediump vec2 texcoord0; 
	uniform mediump vec4 texcoord0_scaleoffset;
#else
	attribute mediump vec2 texcoord0; 
#endif


#ifdef MC_SHADER
uniform lowp vec3 AdditiveColor;
uniform highp vec4 global_IRON_Plane;     // 0 at the boots, 1 at the helmet
varying mediump float vOpen;
#endif
void main()
{
#if Shader_HardwareSkinning+0
	highp vec4 weights = SkinWeights * WeightMask;
    highp vec3 netPosition = vec3(0.0, 0.0, 0.0);

	lowp vec3 netNormal = vec3(0.0, 0.0, 0.0);
#ifndef NO_BUMP
	lowp vec3 netTangent = vec3(0.0, 0.0, 0.0);
	lowp vec3 netBinormal = vec3(0.0, 0.0, 0.0);
#endif

	mediump VEC4 indices = SkinIndices;
    for (lowp int i = 0; i < 4; i++)
    {
		mediump int index = int(indices[i]);
        netPosition += weights[i] * (BoneMatrices[index] * vec4(position.xyz, 1)).xyz;
        netNormal += weights[i] * (BoneMatrices[index] * vec4(normal.xyz, 0)).xyz;
#ifndef NO_BUMP
		netTangent += weights[i] * (BoneMatrices[index] * vec4(tangent.xyz, 0)).xyz;
		netBinormal += weights[i] * (BoneMatrices[index] * vec4(binormal.xyz, 0)).xyz;
#endif
    }

	highp vec4 pos = vec4(netPosition, 1.0);
	lowp vec4 N = vec4(netNormal, 0.0);
#ifndef NO_BUMP
	lowp vec4 B = vec4(netBinormal, 0.0);
	lowp vec4 T = vec4(netTangent, 0.0);
#endif

#else

	highp vec4 pos = vec4(position, 1.0);
	lowp vec4 N = vec4(normal, 0.0);
#ifndef NO_BUMP
	lowp vec4 B = vec4(binormal, 0.0);
	lowp vec4 T = vec4(tangent, 0.0);
#endif

#endif

	vTexcoord0 = TEX_COORD(texcoord0, texcoord0_scaleoffset);
	vTexcoord1 = vec2(vTexcoord0.x, vTexcoord0.y+Time*InvincibleBlinkSpeed);

	highp vec4 worldP = world*pos;
	lowp vec3 worldN = normalize((worldit*N).xyz);
	// [yqq]  fix precision problem on iphone4 device
	mediump vec3 worldV = normalize(EyePos-worldP.xyz);
#if Shader_UseCustomLightForArmor+0
	lowp vec3 worldL = CustomLightDir;
#else
	lowp vec3 worldL = LightDir;
#endif

#ifdef NO_BUMP

	// diffuse
	vDiffuse = getDiffuse(worldN, worldL);

	// spec
	vSpecColor = getSpec(worldN, worldL, worldV, 1.0);

	// fresnel
	lowp float NdotV = clamp(dot(worldN, worldV), 0.0,1.0);
	vFresnelForEnv = clamp(pow((1.0-NdotV), FresnelLevel)*FresnelFactor,0.0,1.0);
	
	// [yqq] rim light need normal and view ( opt : use varying NdotV )
	vN = worldN;
	vV = worldV;

#else

	vT = normalize((world*T).xyz);
	vB = normalize((world*(-B)).xyz);
	vN = worldN;
	vV = worldV;

#endif

	vScreenN = (viewit*vec4(normalize(reflect(worldV, worldN)), 0.0)).xy*0.49+0.5;
	vScreenN.y = 1.0 - vScreenN.y;
	
#ifdef USE_SILHOUETTE
	pos += normalize(N)*SilhouetteSize;
#endif

#ifdef MC_SHADER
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
	gl_Position = wvp*pos;

}

