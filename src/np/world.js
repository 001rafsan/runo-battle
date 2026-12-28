// The square itself: one packed mesh, one material, light that was worked out beforehand.
import * as THREE from 'three';
import { U, HEAD, SHADE } from './glsl.js';

import { np } from './path.js';
export const picture = (url, tries = 3) => new Promise((ok, bad) => { const im = new Image(); im.decoding = 'async'; im.onload = () => im.decode().then(() => ok(im), () => ok(im)); im.onerror = () => tries > 1 ? setTimeout(() => picture(url, tries - 1).then(ok, bad), 700) : bad(new Error('picture ' + url)); im.src = url; });

// name: colour factor, layer in the arrays, bumps, roughness factor, kind (0 plain, 1 ground, 2 light, 3 flat colour, 4 signs)
const FLAT = { metal: [[.05, .045, .04], .5], dark: [[.014, .012, .011], .85], glass: [[.012, .016, .02], .07], neon: [[1, .16, .06], .4] };

export async function openSquare(lean, tell = () => {}) {
  const t = lean ? '_s' : ''; let size = 0, seen = 0, total = lean ? 48 : 54; const step = () => tell(++seen / total);
  const data = new Promise((ok, bad) => { const w = new Worker(new URL('./unpack.worker.js', import.meta.url), { type: 'module' }); let last = 0; w.onmessage = e => { const m = e.data; if (m.got) { const k = Math.min(8, Math.floor(m.got / 340000)); while (last < k) { last++; step(); } return; } w.terminate(); m.error ? bad(new Error(m.error)) : ok(m); }; w.onerror = () => { w.terminate(); bad(new Error('worker')); }; w.postMessage({ url: new URL(np('world.bin'), location.href).href }); });
  const pics = {}; const need = ['la' + t, 'lb' + t, 'sky' + t, 't/signs' + t, 't/gh' + t]; for (let i = 0; i < 25; i++) for (const k of 'dn') need.push(`t/${i}${k}${t}`);
  let at = 0; const lane = async () => { while (at < need.length) { const n = need[at++]; pics[n] = await picture(np(n + '.avif')); step(); } };
  const [d] = await Promise.all([data, ...Array.from({ length: 8 }, lane)]);
  return { ...d, pics, t, lean };
}

const plain = (gl, im, srgb, o = {}) => { const x = new THREE.Texture(im); x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; Object.assign(x, { generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }, o); x.needsUpdate = true; gl.initTexture(x); return x; };
function stack(r, pics, srgb, aniso) {
  const gl = r.getContext(), s = pics[0].naturalWidth, x = new THREE.DataArrayTexture(null, s, s, pics.length); x.format = THREE.RGBAFormat; x.type = THREE.UnsignedByteType; x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; x.wrapS = x.wrapT = THREE.RepeatWrapping; x.generateMipmaps = false;
  // filled by hand: the pictures go straight from the decoder to the card
  const id = gl.createTexture(), lv = Math.floor(Math.log2(s)) + 1; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D_ARRAY, id); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, lv, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, s, s, pics.length); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
  pics.forEach((im, i) => gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, s, s, 1, gl.RGBA, gl.UNSIGNED_BYTE, im)); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  const e = r.extensions.get('EXT_texture_filter_anisotropic'); if (e) gl.texParameterf(gl.TEXTURE_2D_ARRAY, e.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(aniso, r.capabilities.getMaxAnisotropy())); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  const p = r.properties.get(x); p.__webglTexture = id; p.__webglInit = true; p.__version = x.version; r.resetState(); return x;
}

export function noiseTexture() {
  const n = 256, d = new Uint8Array(n * n * 4), g = (s, o) => { const v = new Float32Array(s * s).map((_, i) => { const k = Math.sin((i + 1) * 12.9898 + o * 78.233) * 43758.5453; return k - Math.floor(k); }); return (x, y) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), w = b * b * (3 - 2 * b), q = (p, r) => v[(p % s + s) % s + ((r % s + s) % s) * s]; return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - w) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * w; }; };
  for (let c = 0; c < 4; c++) { const L = [4, 8, 16, 32, 64].map((s, i) => [g(s << (c > 1 ? 1 : 0), c * 9 + i), (s << (c > 1 ? 1 : 0)) / n, .5 ** (i + 1)]); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { let v = 0; for (const [f, k, a] of L) v += f(x * k, y * k) * a; d[(y * n + x) * 4 + c] = Math.max(0, Math.min(255, (v - .16) * 385)); } }
  const x = new THREE.DataTexture(d, n, n); x.wrapS = x.wrapT = THREE.RepeatWrapping; x.minFilter = THREE.LinearMipmapLinearFilter; x.magFilter = THREE.LinearFilter; x.generateMipmaps = true; x.needsUpdate = true; return x;
}

const VS = `precision highp float; in vec4 aPos; in vec4 aNor; in vec2 aUv; in vec4 aL0; in vec4 aL1; uniform mat4 projectionMatrix,viewMatrix; uniform vec4 uMat[30]; uniform vec3 uEye; uniform float uFat; out vec3 vP,vN; out vec2 vUv,vLm; out vec4 vA; out vec4 vB; flat out int vM;
void main(){ vP=aPos.xyz/512.; if(uFat>0.) vP+=normalize(aNor.xyz)*max(0.,length(vP-uEye)*uFat-.007); vM=int(aPos.w+.5); vN=aNor.xyz; vUv=aUv/4096.; if(aUv.x>65400.) vUv=vec2(vP.x,-vP.z)*(vM==14?.625:.5); vA=aL0; vB=vec4(aL1.xy,aNor.w,aL1.w); vec4 b=floor(aL0*255.+.5); vLm=vec2(b.x+b.y*256.,b.z+b.w*256.)/65535.; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const FS = HEAD + SHADE + `
uniform sampler2DArray uD,uR; uniform sampler2D uLa,uLb,uSigns,uGh; uniform vec4 uMat[30]; uniform vec4 uFlat[4]; uniform vec2 uFlick; uniform float uWet; uniform vec4 uFires[6]; uniform float uFull;
in vec3 vP,vN; in vec2 vUv,vLm; in vec4 vA,vB; flat in int vM; layout(location=0) out vec4 o;
void main(){
  vec4 M=uMat[vM]; vec3 N=normalize(vN),V=normalize(uEye-vP); vec3 al; float ro,emit=0.; vec3 n=N; vec2 dx=dFdx(vUv),dy=dFdy(vUv);
  if(M.w>=3.){ if(M.w>3.5){ al=texture(uSigns,vUv).rgb; ro=.55; } else { vec4 f=uFlat[vM-25]; al=f.rgb; ro=f.w; if(vM==28) emit=9.; } }
  else {
    al=texture(uD,vec3(vUv,M.x)).rgb; vec3 q=texture(uR,vec3(vUv,M.x)).rgb; ro=q.b; vec2 b=(q.rg*2.-1.)*M.y; vec3 p1=dFdx(vP),p2=dFdy(vP),a=cross(p2,N),c=cross(N,p1),T=a*dx.x+c*dy.x,B=a*dx.y+c*dy.y; float s=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20)); n=normalize(N*sqrt(max(1.-dot(b,b),.05))+(T*b.x+B*b.y)*s);
    if(M.w==2.) emit=2.6;
  }
  // patches of soot and damp so that no two walls are alike
  vec4 z=texture(uNoise,vP.xz*.031+vP.y*vec2(.047,.023)),z2=texture(uNoise,vec2(vP.x+vP.z,vP.y)*.13); float grime=vB.z*smoothstep(.35,.95,z.r*.6+z2.g*.6); al*=mix(vec3(1.),vec3(.42,.37,.33),grime*.75); al*=.86+.28*z2.b; if(abs(N.y)<.5){ al*=mix(.62,1.,smoothstep(-.1,1.3,vP.y+z2.r*.7)); float w=dot(vP.xz,vec2(N.z,-N.x)); vec4 k=texture(uNoise,vec2(w*.55,vP.y*.030)),k2=texture(uNoise,vec2(w,vP.y)*.052+N.xz*.3); float st=smoothstep(.52,.95,k.r*.72+k2.g*.42)*smoothstep(.6,3.,vP.y),so=smoothstep(.60,.92,k2.r*.8+z2.g*.28); al*=mix(vec3(1.),vec3(.46,.42,.40),st*.62); al*=mix(vec3(1.),vec3(.20,.18,.17),so*.78); ro=mix(ro,.95,so*.6); }
  vec3 am,L=uSun; float sv,fi,ne; if(vB.w>.5){ am=vA.rgb*vA.rgb*4.; sv=vA.a; fi=vB.x*vB.x*6.; ne=vB.y*vB.y*4.; } else { am=textureLod(uLa,vLm,0.).rgb; am*=am*4.; vec3 b=textureLod(uLb,vLm,0.).rgb; sv=b.r; fi=b.g*b.g*6.; ne=b.b*b.b*4.; }
  float up=1.; float pud=0.,wet=0.;
  if(vM==0||vM==14||vM==1){ float h=texture(uGh,vUv).r; wet=uWet*smoothstep(.6,.95,N.y); float lvl=vP.y-(N.y>.9?0.:.2); if(vM==0) pud=uWet*smoothstep(.004,-.007,lvl+(h-.55)*.022+(z.b-.5)*.012)*smoothstep(.9,.98,N.y); al*=mix(1.,.62,wet); ro=mix(ro,ro*.55,wet); al*=mix(1.,.55,pud); ro=mix(ro,.045,pud); vec2 rp=(texture(uNoise,vP.xz*.9+uTime*.012).rg-.5)*.012; n=normalize(mix(n,vec3(rp.x,1.,rp.y),pud)); }
  sv*=shaded(vP,sv);
  float nl=sat(dot(n,L)),g=dot(n,N); vec3 bent=am*(1.+.55*(n.y-N.y))*(.4+.6*g); vec3 fire=uFireCol*uFlick.x*fi*(.35+.65*g),neon=uNeonCol*uFlick.y*ne*(.4+.6*g);
  vec3 col=al*(bent*uAmb+uSunCol*sv*nl+fire+neon+lamps(vP,n));
  // shine
  ro=clamp(ro*M.z,.04,1.); float nv=sat(dot(n,V)),f0=vM==25?.45:vM==27?.06:mix(.04,.022,pud),fr=f0+(max(1.-ro,f0)-f0)*pow(1.-nv,5.); vec3 H=normalize(L+V); float sp=ggx(sat(dot(n,H)),max(ro*ro,.02))*nl*.25/max(.1,nl*.5+nv*.5); col+=uSunCol*sv*min(sp*(f0+(1.-f0)*pow(1.-sat(dot(H,V)),5.))*3.14,6.);
  float occ=sat(lum(am)*3.2+.08); if(uFull>.5||pud>.02||ro<.5||vM==27){ vec3 R=reflect(-V,n); R.y=abs(R.y)*(N.y>.5?1.:0.)+R.y*(N.y>.5?0.:1.); col+=envAt(vP,R,ro)*fr*mix(occ,1.,pud*.7); }
  if(wet>.05&&uFull>.5) for(int i=0;i<6;i++){ vec3 d=uFires[i].xyz-vP; float q=dot(d,d); if(q<360.){ d*=inversesqrt(q); vec3 h=normalize(d+V); float a=max(ro*ro,.03); col+=uFireCol*uFires[i].w*uFlick.x*min(ggx(sat(dot(n,h)),a)*.25,9.)*(f0+(1.-f0)*pow(1.-sat(dot(h,V)),5.))*sat(dot(n,d)*3.)/(1.+q*.05); } }
  if(emit>0.){ float k=vM==28?(.75+.35*uFlick.y):1.; col=al*emit*k+col*.3; }
  vec4 f=air(vP); col=mix(col,f.rgb,f.a); o=vec4(col,0.);
}`;
const SKYV = `precision highp float; in vec3 position; uniform mat4 projectionMatrix,viewMatrix; out vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.); gl_Position=p.xyww; }`;
const SKYF = HEAD + `uniform sampler2D uSky; uniform float uSkyK; in vec3 vD; layout(location=0) out vec4 o;
void main(){ vec3 d=normalize(vD); float s=sat(dot(d,uSun)); vec2 uv=vec2(atan(-d.z,-d.x)/6.28318530718+.5,asin(max(d.y,.003))/1.57079632679); vec3 c=textureLod(uSky,uv,0.).rgb; c*=c*12.*uSkyK; float h=exp(-max(d.y,0.)*7.); vec3 f=uHaze*1.6+uGold*(pow(s,6.)*uFog.z+pow(s,40.)*uFog.z*.9+.05*s*s); c=mix(c,f,sat(h*.8+.08)*uFog.w); c+=uGold*(smoothstep(.99955,.99985,s)*26.+pow(s,900.)*5.+pow(s,120.)*.7); o=vec4(c,1.); }`;

export function buildSquare(r, sq) {
  const { head, out, pics, t, lean } = sq, S = THREE, g = new S.BufferGeometry(), gl = r.getContext(); void gl;
  g.setAttribute('aPos', new S.BufferAttribute(out.pos, 4)); g.setAttribute('aNor', new S.BufferAttribute(out.nor, 4, true)); g.setAttribute('aUv', new S.BufferAttribute(out.uv, 2)); g.setAttribute('aL0', new S.BufferAttribute(out.l0, 4, true)); g.setAttribute('aL1', new S.BufferAttribute(out.l1, 4, true)); g.setIndex(new S.BufferAttribute(out.idx, 1));
  const M = head.mat.map((n, i) => { const v = new S.Vector4(Math.min(i, 24), 1, 1, 0); if (n === 'ground') v.w = 1; if (n === 'glow') { v.w = 2; v.y = 0; } if (FLAT[n]) v.w = 3; if (n === 'signs') v.w = 4; if (n === 'pave') v.w = 0; if (n === 'cloth') v.y = 0; if (n === 'sack' || n === 'debris') v.y = 1.3; return v; });
  const flats = ['metal', 'dark', 'glass', 'neon'].map(k => new S.Vector4(...FLAT[k][0], FLAT[k][1])), D = [], R = []; for (let i = 0; i < 25; i++) { D.push(pics[`t/${i}d${t}`]); R.push(pics[`t/${i}n${t}`]); }
  U.uNoise.value = noiseTexture(); const u = { ...U, uD: { value: stack(r, D, true, lean ? 2 : 8) }, uR: { value: stack(r, R, false, lean ? 1 : 4) }, uLa: { value: plain(r, pics['la' + t]) }, uLb: { value: plain(r, pics['lb' + t]) }, uSigns: { value: plain(r, pics['t/signs' + t], true, { generateMipmaps: true, minFilter: S.LinearMipmapLinearFilter, anisotropy: lean ? 2 : 8 }) }, uGh: { value: plain(r, pics['t/gh' + t], false, { wrapS: S.RepeatWrapping, wrapT: S.RepeatWrapping, generateMipmaps: true, minFilter: S.LinearMipmapLinearFilter }) }, uMat: { value: M }, uFlat: { value: flats }, uFlick: { value: new S.Vector2(1, 1) }, uWet: { value: 1 }, uFires: { value: Array.from({ length: 6 }, () => new S.Vector4(0, -99, 0, 0)) }, uFull: { value: lean ? 0 : 1 }, uFat: { value: 0 } };
  const mat = new S.RawShaderMaterial({ glslVersion: S.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: u }), thin = new S.RawShaderMaterial({ glslVersion: S.GLSL3, vertexShader: VS, fragmentShader: FS, uniforms: { ...u, uFat: { value: .00085 } } }), group = new S.Group(); // a wire never gets thinner than a point of the picture group.name = 'square';
  for (const s of head.sec) { const q = new S.BufferGeometry(); for (const k in g.attributes) q.setAttribute(k, g.attributes[k]); q.setIndex(g.index); q.setDrawRange(s.i, s.c); q.boundingBox = new S.Box3(new S.Vector3(...s.lo), new S.Vector3(...s.hi)); q.boundingSphere = q.boundingBox.getBoundingSphere(new S.Sphere()); const m = new S.Mesh(q, s.n === 'wires' ? thin : mat); m.name = s.n; m.matrixAutoUpdate = false; group.add(m); }
  const sky = new S.Mesh(new S.SphereGeometry(1, 48, 24), new S.RawShaderMaterial({ glslVersion: S.GLSL3, vertexShader: SKYV, fragmentShader: SKYF, uniforms: { ...U, uSky: { value: plain(r, pics['sky' + t], false, { wrapS: S.RepeatWrapping }) }, uSkyK: { value: .085 } }, side: S.BackSide, depthWrite: false })); sky.frustumCulled = false; sky.renderOrder = 5; group.add(sky);
  for (const k in pics) delete pics[k];
  const fires = head.out.fires.map(([x, y, z, s, k]) => ({ x, y: z, z: -y, s, k })), near = fires.filter(f => f.k !== 'street' && f.k !== 'roof').slice(0, 6); near.forEach((f, i) => u.uFires.value[i].set(f.x, f.y + .5, f.z, 2.6 * f.s));
  return { group, u, head, sky, fires, probes: probeField(head, out.probes), ground: heightField(head, out.hm) };
}

// what light a person standing at (x, z) gets, from six sides
function probeField(h, p) {
  const [x0, y0, s, nx, ny] = h.grid, o = { box: Array.from({ length: 6 }, () => new THREE.Vector3()), sun: 0, fire: new Float32Array(6), neon: new Float32Array(6) };
  return (x, z, out = o) => {
    const u = Math.max(0, Math.min(nx - 1.001, (x - x0) / s)), v = Math.max(0, Math.min(ny - 1.001, (-z - y0) / s)), i = u | 0, j = v | 0, a = u - i, b = v - j; out.sun = 0;
    for (let k = 0; k < 6; k++) { let r = 0, g = 0, c = 0, sn = 0, f = 0, e = 0; for (let q = 0; q < 4; q++) { const w = (q & 1 ? a : 1 - a) * (q & 2 ? b : 1 - b), m = (((j + (q >> 1)) * nx + i + (q & 1)) * 6 + k) * 6; r += p[m] ** 2 * w; g += p[m + 1] ** 2 * w; c += p[m + 2] ** 2 * w; sn += p[m + 3] * w; f += p[m + 4] ** 2 * w; e += p[m + 5] ** 2 * w; } out.box[k].set(r, g, c).multiplyScalar(4 / 65025); out.sun = Math.max(out.sun, sn / 255 * 1.15); out.fire[k] = f * 6 / 65025; out.neon[k] = e * 4 / 65025; }
    out.sun = Math.min(1, out.sun); return out;
  };
}
function heightField(h, m) { const [nx, ny] = h.hm; return (x, z) => { const u = Math.max(0, Math.min(nx - 1.001, (x + 20) * 4)), v = Math.max(0, Math.min(ny - 1.001, (-z + 20) * 4)), i = u | 0, j = v | 0, a = u - i, b = v - j; return ((m[j * nx + i] * (1 - a) + m[j * nx + i + 1] * a) * (1 - b) + (m[j * nx + nx + i] * (1 - a) + m[j * nx + nx + i + 1] * a) * b) / 1000; }; }
