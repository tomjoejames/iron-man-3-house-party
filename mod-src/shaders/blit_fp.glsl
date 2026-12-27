#ifndef Shader_SoftParticle
# define Shader_SoftParticle 0
#endif

uniform lowp sampler2D texture0;
varying mediump vec2 varyingTexcoord0;

#if defined USE_BLEND || defined ALPHA_AS_MASK
  uniform lowp sampler2D texture1;
#endif

#ifdef USE_BLEND
# ifdef USE_BLEND_ADD
  uniform lowp float texture0_factor;
  uniform lowp float texture1_factor;
# else
  uniform lowp float blend_factor;
# endif

#elif defined ALPHA_AS_MASK

  uniform lowp vec2 maskRange;

#elif defined HIGH_PASS

  uniform highp vec4 global_IRON_BeamK;

  uniform lowp float BrightnessOffset;
  uniform mediump float ContrastFactor;
  uniform lowp float Saturation;
  lowp vec3 highlights(lowp vec3 c)
  {
	  lowp vec3 hilite = clamp(c+BrightnessOffset, 0.0, 1.0);
	  hilite = clamp(hilite*ContrastFactor, 0.0, 1.0);
	  return hilite;
  }

#endif

#ifdef USE_GAIN

uniform lowp float gain_factor;

lowp vec3 bias(lowp float b, lowp vec3 x)
{
	return pow(x, log(vec3(b))/log(vec3(0.5)));
}

lowp vec3 gain(lowp float g, lowp vec3 x)
{
	lowp vec3 v = 2.0*x;
	lowp vec3 v1 = bias(1.0-g, v)*0.5;
	lowp vec3 v2 = 1.0-bias(1.0-g, 2.0-v)*0.5;
	return mix(v1, v2, step(0.5, x));
}

#endif

#ifdef USE_ACCUM
	uniform lowp float AccumValue;
	uniform lowp float AccumRange;
    uniform lowp vec2 AccumCenter;
#endif

#ifdef SET_ALPHA_MASK

void main()
{
	lowp float alpha = texture2D(texture0, varyingTexcoord0).a;
	gl_FragColor = vec4(0.0, 0.0, 0.0, alpha);
}

#else // !SET_ALPHA_MASK

void main()
{
#if defined HIGH_PASS && !defined USE_BLEND && !defined ALPHA_AS_MASK
    lowp vec4 c = texture2D(texture0, varyingTexcoord0*global_IRON_BeamK.z);
#else
    lowp vec4 c = texture2D(texture0, varyingTexcoord0);
#endif
#ifdef USE_BLEND

#  ifdef USE_BLEND_ADD
    c = c*texture0_factor+texture2D(texture1, varyingTexcoord0)*texture1_factor;
#  else
    c = mix(c, texture2D(texture1, varyingTexcoord0), blend_factor);
#  endif

#else
//NNCanh modified #elif struct for some devices which are not support - Bug id #5768397
	#if defined ALPHA_AS_MASK
		# if Shader_SoftParticle+0
			lowp float particle_a = texture2D(texture1, varyingTexcoord0).a;
			lowp float x = clamp(1.0-(c.a+(1.0-particle_a)*0.8), 0.0, 1.0);
		# else
			lowp float x = 1.0-c.a;
		# endif
			lowp float masked = step(maskRange[0], x)-step(maskRange[1], x);
			c *= masked;
	#else
		#if defined HIGH_PASS

		c.rgb = highlights(c.rgb);
		lowp vec3 desat = vec3(dot(vec3(0.3,0.59,0.11), c.rgb));
		c = vec4(mix(desat, c.rgb, Saturation), 1.0);

		#endif
	#endif
#endif

#ifdef USE_GAIN
	c.rgb = gain(gain_factor, c.rgb);
#endif

#ifdef USE_ACCUM
	lowp float value = smoothstep(0.0, AccumRange, length(varyingTexcoord0-AccumCenter));
	c.a = mix(1.0, AccumValue, value);
#endif

	gl_FragColor = c;
} 
#endif
