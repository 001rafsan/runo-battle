// Shader text shared by the square, the people, the weapons and the smoke.
import { Vector3, Vector4, Color, Matrix4, DepthTexture, LessEqualCompare, FloatType } from 'three';
// stands in for the shadow picture until the real one exists
const blank = new DepthTexture(1, 1, FloatType); blank.compareFunction = LessEqualCompare; blank.needsUpdate = true;
export const U = {
  uTime: { value: 0 }, uSun: { value: new Vector3(.2556, .3746, -.8913).normalize() }, uSunCol: { value: new Color(1.9, 1.0, .44) },
  uEye: { value: new Vector3() }, uAmb: { value: new Color(.19, .235, .36) }, uFireCol: { value: new Color(1.2, .45, .11) }, uNeonCol: { value: new Color(1, .2, .08) },
  uHaze: { value: new Color(.017, .020, .028) }, uGold: { value: new Color(.17, .092, .036) }, uFog: { value: new Vector4(.0125, .07, .60, .86) },
  uLamp: { value: [new Vector4(0, -99, 0, 0), new Vector4(0, -99, 0, 0), new Vector4(0, -99, 0, 0)] }, uLampCol: { value: [new Color(0, 0, 0), new Color(0, 0, 0), new Color(0, 0, 0)] },
  uEnv: { value: null }, uEnvPos: { value: new Vector3(0, 3.2, -1) }, uEnvOn: { value: 0 }, uNoise: { value: null }, uExpo: { value: 1 },
  uShade: { value: blank }, uShadeM: { value: new Matrix4() }, uShadeOn: { value: 0 },
};
export const HEAD = `precision highp float; precision highp int; precision highp sampler2DArray; precision highp samplerCube;
uniform float uTime,uEnvOn,uShadeOn; uniform vec3 uSun,uSunCol,uEye,uAmb,uFireCol,uNeonCol,uHaze,uGold,uEnvPos; uniform vec4 uFog,uLamp[3]; uniform vec3 uLampCol[3]; uniform samplerCube uEnv; uniform sampler2D uNoise;
#define sat(x) clamp(x,0.,1.)
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
// smoke in the air: thicker near the ground, golden towards the sun
vec4 air(vec3 P){ vec3 d=P-uEye; float L=length(d); d/=max(L,1e-4); float y0=max(uEye.y,0.),k=uFog.y,ey=exp(-k*y0),t=k*d.y*L; float m=uFog.x*L*ey*(abs(t)>1e-3?(1.-exp(-t))/t:1.); m=1.-exp(-m); float s=sat(dot(d,uSun)); vec3 c=uHaze+uGold*(pow(s,6.)*uFog.z+pow(s,40.)*uFog.z*.9+.05*s*s); return vec4(c,m*uFog.w); }
vec3 lamps(vec3 P,vec3 n){ vec3 r=vec3(0); for(int i=0;i<3;i++){ vec3 d=uLamp[i].xyz-P; float q=dot(d,d); if(uLamp[i].w>0.&&q<uLamp[i].w*uLamp[i].w){ float f=sat(1.-q/(uLamp[i].w*uLamp[i].w)); r+=uLampCol[i]*f*f*(.25+.75*sat(dot(n,d*inversesqrt(q+1e-3))))/(1.+q*.6); } } return r; }
vec3 envAt(vec3 P,vec3 R,float rough){ if(uEnvOn<.5) return mix(uHaze*.9,uGold*.7,pow(sat(dot(R,uSun)),3.)); vec3 q=R; if(abs(P.x)<19.05&&abs(P.z)<20.05){ vec3 a=(vec3(19.,60.,20.)-P)/R,b=(vec3(-19.,-60.,-20.)-P)/R,t=max(a,b); float d=min(min(t.x,t.y),t.z); q=P+R*d-uEnvPos; } return min(textureLod(uEnv,vec3(-q.x,q.yz),rough*6.).rgb,vec3(2.3)); }
float ggx(float nh,float a){ float a2=a*a,d=nh*nh*(a2-1.)+1.; return a2/(3.1416*d*d); }
`;
export const SHADE = `uniform highp sampler2DShadow uShade; uniform mat4 uShadeM;
float shaded(vec3 P,float s){ if(uShadeOn<.5||s<.02) return 1.; vec4 q=uShadeM*vec4(P,1.); vec3 c=q.xyz/q.w*.5+.5; if(any(lessThan(c,vec3(.002)))||any(greaterThan(c,vec3(.998)))) return 1.; vec2 e=vec2(1./1024.); c.z-=.0012; return .25*(texture(uShade,c+vec3(e.x*.7,e.y*.3,0))+texture(uShade,c+vec3(-e.x*.7,-e.y*.3,0))+texture(uShade,c+vec3(-e.x*.3,e.y*.7,0))+texture(uShade,c+vec3(e.x*.3,-e.y*.7,0))); }
`;
