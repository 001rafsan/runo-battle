// The camera's film: glow, sun shafts through the smoke, colour, grain.
import * as THREE from 'three';
const V = `precision highp float; in vec3 position; out vec2 v; void main(){ v=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`, P = `precision highp float; in vec2 v; layout(location=0) out vec4 o; uniform sampler2D t; uniform vec2 px; `;
const DOWN = P + `uniform float first; vec4 s(float x,float y){ vec4 c=texture(t,v+px*vec2(x,y)); if(first>.5){ c.rgb=min(max(c.rgb,0.),vec3(24.)); } return c; }
void main(){ vec4 a=s(-1.,-1.)+s(1.,-1.)+s(-1.,1.)+s(1.,1.); vec4 b=s(-2.,-2.)+s(2.,-2.)+s(-2.,2.)+s(2.,2.),c=s(-2.,0.)+s(2.,0.)+s(0.,-2.)+s(0.,2.),d=s(0.,0.); vec4 r=a*.125+b*.03125+c*.0625+d*.125; if(first>.5){ float l=max(r.r,max(r.g,r.b)); r.rgb*=smoothstep(.0,1.6,l); } o=max(r,0.); }`;
const UP = P + `uniform sampler2D base; uniform float k; void main(){ vec4 r=texture(t,v)*4.; r+=(texture(t,v+px*vec2(-1,0))+texture(t,v+px*vec2(1,0))+texture(t,v+px*vec2(0,-1))+texture(t,v+px*vec2(0,1)))*2.; r+=texture(t,v+px*vec2(-1,-1))+texture(t,v+px*vec2(1,-1))+texture(t,v+px*vec2(-1,1))+texture(t,v+px*vec2(1,1)); o=texture(base,v)+r/16.*k; }`;
const RAYS = P + `uniform vec2 sun; uniform float len; uniform float first; float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); } void main(){ vec2 d=(sun-v)*len/10.; float j=h(gl_FragCoord.xy)*step(.5,first); vec3 c=vec3(0); float w=0.; for(int i=0;i<10;i++){ vec4 q=texture(t,v+d*(float(i)+j)); vec3 e=first>.5?min(q.rgb,vec3(6.))*q.a:q.rgb; float g=1.-float(i)*.045; c+=e*g; w+=g; } o=vec4(c/w,1.); }`;
const LAST = P + `uniform sampler2D glow,rays; uniform float time,expo,ray,hurt,slow,grain,bloom,fade,aim; uniform vec3 rayc; uniform vec2 hit; uniform float sharp,soft;
vec3 sq(vec3 c){ return c/(1.+max(c.r,max(c.g,c.b))); } vec3 un(vec3 c){ return c/max(1.-max(c.r,max(c.g,c.b)),1e-3); } vec3 at(vec2 p){ return sq(max(texture(t,p).rgb,0.)); }
// stairs along edges smoothed in the picture itself, for machines that cannot afford more samples
vec3 smoothed(vec3 c){ const vec3 W=vec3(.299,.587,.114); vec3 m=sq(c); float nw=dot(at(v-px),W),ne=dot(at(v+px*vec2(1.,-1.)),W),sw=dot(at(v+px*vec2(-1.,1.)),W),se=dot(at(v+px),W),l=dot(m,W),lo=min(l,min(min(nw,ne),min(sw,se))),hi=max(l,max(max(nw,ne),max(sw,se))); if(hi-lo<max(.016,hi*.09)) return c; vec2 d=vec2((sw+se)-(nw+ne),(nw+sw)-(ne+se)); float r=max((nw+ne+sw+se)*.03125,.0078),k=1./(min(abs(d.x),abs(d.y))+r); d=clamp(d*k,-6.,6.)*px; vec3 A=.5*(at(v+d*(1./3.-.5))+at(v+d*(2./3.-.5))),B=A*.5+.25*(at(v-d*.5)+at(v+d*.5)); float b=dot(B,W); return un(b<lo||b>hi?A:B); }
vec3 film(vec3 x){ x=mat3(.8425,.0423,.0424,.0784,.8785,.0784,.0792,.0792,.8791)*x; x=clamp((log2(max(x,1e-6))+12.47393)/16.5,0.,1.); vec3 x2=x*x,x4=x2*x2; x=15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232; x=pow(max(x,0.),vec3(1.32)); float m=dot(x,vec3(.2126,.7152,.0722)); x=m+(x-m)*1.24; return mat3(1.1969,-.0529,-.053,-.098,1.1519,-.098,-.099,-.099,1.1511)*x; }
float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
void main(){ vec2 c=v-.5; float r2=dot(c,c); vec3 a=max(texture(t,v).rgb,0.); if(soft>.5) a=smoothed(a); if(sharp>0.){ vec3 b=texture(t,v+px*vec2(1,0)).rgb+texture(t,v-px*vec2(1,0)).rgb+texture(t,v+px*vec2(0,1)).rgb+texture(t,v-px*vec2(0,1)).rgb; vec3 w=max(a,0.)*4.-b; a=max(a+clamp(w*sharp,-a*.35,a*.35),0.); }
 float ca=r2*(.0045+.02*hurt+.012*slow); a.r=mix(a.r,texture(t,v+c*ca).r,.85); a.b=mix(a.b,texture(t,v-c*ca).b,.85);
 a+=texture(glow,v).rgb*bloom; a+=texture(rays,v).rgb*rayc*ray; a*=expo; a*=1.-r2*(.75+.5*slow+aim*.7);
 a=film(a); float l=dot(a,vec3(.2126,.7152,.0722)); a=mix(a*vec3(.93,1.,1.1),a*vec3(1.05,1.01,.92),smoothstep(.12,.6,l)); a=mix(a,vec3(l)*vec3(.86,.96,1.08),slow*.55); a=mix(a,vec3(l*1.15+.10,l*.30+.012,l*.24+.008),sat2(hurt)*mix(.22,1.,smoothstep(.015,.30,r2))*.96); a*=fade;
 a+=(h(gl_FragCoord.xy+fract(time)*511.)-.5)*grain*(1.2-l); o=vec4(a,1.); }`.replace(/sat2/g, 'clamp').replace('clamp(hurt)', 'clamp(hurt,0.,1.)');

export function createPost(r, o) {
  const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const cam = new THREE.Camera(), sc = new THREE.Scene(), q = new THREE.Mesh(tri); q.frustumCulled = false; sc.add(q);
  const M = (f, u) => { const m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: V, fragmentShader: f, uniforms: { t: { value: null }, px: { value: new THREE.Vector2() }, ...Object.fromEntries(Object.entries(u).map(([k, v]) => [k, { value: v }])) }, depthTest: false, depthWrite: false }); return m; };
  const down = M(DOWN, { first: 0 }), up = M(UP, { base: null, k: 1 }), rays = M(RAYS, { sun: new THREE.Vector2(), len: 1, first: 1 }), last = M(LAST, { glow: null, rays: null, time: 0, expo: 2.7, ray: 0, hurt: 0, slow: 0, grain: .035, bloom: .045, fade: 1, aim: 0, rayc: new THREE.Color(1, .72, .42), hit: new THREE.Vector2(), sharp: .12, soft: 0 });
  const T = (w, h, s = 0, z = false) => new THREE.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), { type: THREE.HalfFloatType, format: THREE.RGBAFormat, samples: s, depthBuffer: z, stencilBuffer: false, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  let W = 0, H = 0, main, D = [], X = [], A, B; const free = () => { main?.dispose(); for (const x of [...D, ...X, A, B]) x?.dispose(); D = []; X = []; };
  const run = (m, src, to) => { m.uniforms.t.value = src.texture; m.uniforms.px.value.set(1 / src.width, 1 / src.height); q.material = m; r.setRenderTarget(to); r.render(sc, cam); };
  const sun = new THREE.Vector3(), fw = new THREE.Vector3();
  return {
    u: last.uniforms, get size() { return [W, H]; }, get target() { return main; },
    resize(w, h, s) { if (main && w === W && h === H && main.samples === s) return; free(); W = w; H = h; main = T(w, h, s, true); let a = w >> 1, b = h >> 1; const n = o.lean ? 4 : 6; for (let i = 0; i < n && Math.min(a, b) > 6; i++, a >>= 1, b >>= 1) { D.push(T(a, b)); X.push(i < n - 1 ? T(a, b) : null); } A = T(w >> 2, h >> 2); B = T(w >> 2, h >> 2); },
    draw(scene, camera, dir, dt, over) {
      // the arms and the rifle come first, in the nearest slice of depth: nothing behind them is worked out at all
      const gl = r.getContext(); r.setRenderTarget(main); r.clear(); r.autoClear = false; if (over) { gl.depthRange(0, .02); over(); } gl.depthRange(.02, 1); r.render(scene, camera); gl.depthRange(0, 1); r.autoClear = true;
      down.uniforms.first.value = 1; run(down, main, D[0]); down.uniforms.first.value = 0; for (let i = 1; i < D.length; i++) run(down, D[i - 1], D[i]);
      let g = D[D.length - 1]; for (let i = D.length - 2; i >= 0; i--) { up.uniforms.base.value = D[i].texture; up.uniforms.k.value = .92; run(up, g, X[i]); g = X[i]; }
      camera.getWorldDirection(fw); const f = fw.dot(dir); let k = Math.max(0, f - .15) / .85; if (k > 0) { sun.copy(dir).multiplyScalar(100).add(camera.position).project(camera); const x = sun.x * .5 + .5, y = sun.y * .5 + .5, off = Math.max(0, Math.abs(x - .5) - .5, Math.abs(y - .5) - .5); k *= Math.max(0, 1 - off * 1.4); if (k > .01) { const u = rays.uniforms; u.sun.value.set(x, y); u.first.value = 1; u.len.value = .85; run(rays, D[0], A); u.first.value = 0; u.len.value = .1; run(rays, A, B); } }
      const u = last.uniforms; u.ray.value = k > .01 ? k * (this.ray ?? .15) : 0; u.glow.value = g.texture; u.rays.value = B.texture; u.time.value += dt; run(last, main, null);
    },
    free,
  };
}
