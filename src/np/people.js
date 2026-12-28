// People: skeletons turned by recorded steps, hands that find the weapon by themselves, one light for all.
import * as THREE from 'three';
import { U, HEAD, SHADE } from './glsl.js';
import { picture } from './world.js';
import { np } from './path.js';

export async function openPeople(lean, tell = () => {}) {
  const t = lean ? '_s' : '', names = ['rifle', 'gunner', 'chief', 'rusher', 'arms', 'gun', 'bits'], pics = {}; let n = 0; const total = 15, step = () => tell(++n / total);
  const file = async () => { const r = await fetch(np('people.bin')); if (!r.ok) throw new Error('people ' + r.status); const raw = await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); step(); return raw; };
  const [raw] = await Promise.all([file(), ...names.flatMap(k => ['d', 'n'].map(async c => { pics[k + c] = await picture(np(`p/${k}${c}${t}.avif`)); step(); }))]);
  const hl = new Uint32Array(raw, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, hl))), T = { i2: Int16Array, u2: Uint16Array, i1: Int8Array, u1: Uint8Array }, get = ([k, o, c]) => new T[k](raw, 4 + hl + o, c);
  return { head, get, pics };
}

// ---- small maths on flat arrays; a turn is w, x, y, z
export const qmul = (o, a, b) => { const [aw, ax, ay, az] = a, [bw, bx, by, bz] = b; o[0] = aw * bw - ax * bx - ay * by - az * bz; o[1] = aw * bx + ax * bw + ay * bz - az * by; o[2] = aw * by - ax * bz + ay * bw + az * bx; o[3] = aw * bz + ax * by - ay * bx + az * bw; return o; };
export const qrot = (o, q, v) => { const [w, x, y, z] = q, [a, b, c] = v, tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); o[0] = a + w * tx + y * tz - z * ty; o[1] = b + w * ty + z * tx - x * tz; o[2] = c + w * tz + x * ty - y * tx; return o; };
export const qaxis = (o, x, y, z, a) => { const s = Math.sin(a / 2); o[0] = Math.cos(a / 2); o[1] = x * s; o[2] = y * s; o[3] = z * s; return o; };
export const qfrom = (o, a, b) => { let w = 1 + a[0] * b[0] + a[1] * b[1] + a[2] * b[2], x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0]; if (w < 1e-4) { w = 0; if (Math.abs(a[0]) < .8) { x = 0; y = a[2]; z = -a[1]; } else { x = -a[2]; y = 0; z = a[0]; } } const l = 1 / Math.hypot(w, x, y, z); o[0] = w * l; o[1] = x * l; o[2] = y * l; o[3] = z * l; return o; };
export const qlerp = (o, a, b, t) => { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1; let l = 0; for (let i = 0; i < 4; i++) { o[i] = a[i] + (b[i] * s - a[i]) * t; l += o[i] * o[i]; } l = 1 / Math.sqrt(l); for (let i = 0; i < 4; i++) o[i] *= l; return o; };
export const norm = v => { const l = 1 / (Math.hypot(v[0], v[1], v[2]) || 1); v[0] *= l; v[1] *= l; v[2] *= l; return v; };
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
// the turn that takes one pair of directions to another
export function qpair(a1, a2, b1, b2) {
  const F = (d, n) => { const x = norm([...d]), z = norm(cross(x, n)), y = cross(z, x); return [x, y, z]; }, A = F(a1, a2), B = F(b1, b2), m = (r, c) => B[0][r] * A[0][c] + B[1][r] * A[1][c] + B[2][r] * A[2][c], t = m(0, 0) + m(1, 1) + m(2, 2), q = [0, 0, 0, 0];
  if (t > 0) { const s = Math.sqrt(t + 1) * 2; q[0] = s / 4; q[1] = (m(2, 1) - m(1, 2)) / s; q[2] = (m(0, 2) - m(2, 0)) / s; q[3] = (m(1, 0) - m(0, 1)) / s; } else { const i = m(0, 0) > m(1, 1) ? (m(0, 0) > m(2, 2) ? 0 : 2) : m(1, 1) > m(2, 2) ? 1 : 2, j = (i + 1) % 3, k = (i + 2) % 3, s = Math.sqrt(1 + m(i, i) - m(j, j) - m(k, k)) * 2; q[1 + i] = s / 4; q[0] = (m(k, j) - m(j, k)) / s; q[1 + j] = (m(j, i) + m(i, j)) / s; q[1 + k] = (m(k, i) + m(i, k)) / s; } return q;
}

export class Rig {
  constructor(names, parent, rest) { this.names = names; this.parent = parent; this.rest = rest; this.n = names.length; this.at = Object.fromEntries(names.map((k, i) => [k, i])); this.q = names.map(() => [1, 0, 0, 0]); this.p = rest.map(r => [...r]); this.m = new Float32Array(this.n * 12); this.off = rest.map((r, i) => parent[i] < 0 ? r : sub(r, rest[parent[i]])); this.root = [0, 0, 0]; }
  // joints follow from the turns, parents first
  place(from = 0) { for (let i = from; i < this.n; i++) { const a = this.parent[i]; if (a < 0) { if (this.free) continue; this.p[i][0] = this.root[0]; this.p[i][1] = this.root[1]; this.p[i][2] = this.root[2]; continue; } const o = qrot(T0, this.q[a], this.off[i]), b = this.p[a], c = this.p[i]; c[0] = b[0] + o[0]; c[1] = b[1] + o[1]; c[2] = b[2] + o[2]; } }
  // matrices for the card, with the whole body's place in the world
  fill(yaw = [1, 0, 0, 0], pos = O3, k = 1) { const m = this.m; for (let i = 0; i < this.n; i++) { const q = qmul(Q0, yaw, this.q[i]), [w, x, y, z] = q, r = this.rest[i], P = qrot(T0, yaw, this.p[i]), j = i * 12; const a = 1 - 2 * (y * y + z * z), b = 2 * (x * y - w * z), c = 2 * (x * z + w * y), d = 2 * (x * y + w * z), e = 1 - 2 * (x * x + z * z), f = 2 * (y * z - w * x), g = 2 * (x * z - w * y), h = 2 * (y * z + w * x), l = 1 - 2 * (x * x + y * y); m[j] = a * k; m[j + 1] = b * k; m[j + 2] = c * k; m[j + 3] = (P[0] - a * r[0] - b * r[1] - c * r[2]) * k + pos[0]; m[j + 4] = d * k; m[j + 5] = e * k; m[j + 6] = f * k; m[j + 7] = (P[1] - d * r[0] - e * r[1] - f * r[2]) * k + pos[1]; m[j + 8] = g * k; m[j + 9] = h * k; m[j + 10] = l * k; m[j + 11] = (P[2] - g * r[0] - h * r[1] - l * r[2]) * k + pos[2]; } }
  // bend shoulder and elbow so that the hand reaches a place; pole says where the elbow points
  reach(a, b, c, goal, pole, qa) {
    const P = this.p[a], L1 = Math.hypot(...this.off[b]), L2 = Math.hypot(...this.off[c]); let d = sub(goal, P), D = Math.hypot(...d); const lim = (L1 + L2) * .998; if (D > lim) { d = d.map(v => v * lim / D); D = lim; } D = Math.max(D, Math.abs(L1 - L2) + .02); norm(d);
    const x = (L1 * L1 - L2 * L2 + D * D) / (2 * D), h = Math.sqrt(Math.max(0, L1 * L1 - x * x)); let u = add(pole, d, -dot(pole, d)); norm(u); const e = add(add(P, d, x), u, h), g = add(P, d, D), r1 = norm(qrot([0, 0, 0], qa, this.off[b])), t1 = norm(sub(e, P)); this.q[a] = qmul([0, 0, 0, 0], qfrom(Q1, r1, t1), qa);
    const r2 = norm(qrot([0, 0, 0], this.q[a], this.off[c])), t2 = norm(sub(g, e)); this.q[b] = qmul([0, 0, 0, 0], qfrom(Q1, r2, t2), this.q[a]); this.p[b] = e; this.p[c] = g; return g;
  }
}
const T0 = [0, 0, 0], O3 = [0, 0, 0], Q0 = [0, 0, 0, 0], Q1 = [0, 0, 0, 0];

// how the hand stands in the resting model: along the fingers, out of the palm, and the middle of the palm
export function handFrame(rest, at, s) { const H = rest[at[`${s} Hand`]], F = i => rest[at[`${s} Finger${i}`]], f2 = F(2), d = norm(sub(f2, H)), sp = norm(sub(F(4), F(1))), n = norm(cross(d, sp)).map(v => s === 'R' ? v : -v); return { d, n, palm: add(add([0, 0, 0], d, .085), n, .025) }; }

export class Clips {
  constructor(o) { this.c = {}; for (const k in o.head.clip) { const c = o.head.clip[k]; this.c[k] = { ...c, q: o.get(c.q), p: o.get(c.p) }; } this.nb = o.head.bones.length; }
  // a looping movement read at time t into turns and hip place
  read(k, t, q, hip) { const c = this.c[k], x = ((t / c.dt) % c.n + c.n) % c.n, i = Math.floor(x), j = (i + 1) % c.n, f = x - i, B = this.nb; for (let b = 0; b < B; b++) { const u = (i * B + b) * 4, v = (j * B + b) * 4; for (let e = 0; e < 4; e++) { QA[e] = c.q[u + e] / 32767; QB[e] = c.q[v + e] / 32767; } qlerp(q[b], QA, QB, f); } for (let e = 0; e < 3; e++) hip[e] = (c.p[i * 3 + e] * (1 - f) + c.p[j * 3 + e] * f) / 8192; }
}
const QA = [0, 0, 0, 0], QB = [0, 0, 0, 0];

// ---- drawing
const SKIN = n => `uniform vec4 uB[${n * 3}]; in vec4 aBi,aBw; mat4x3 bone(){ vec4 r0=vec4(0),r1=vec4(0),r2=vec4(0); for(int i=0;i<4;i++){ int j=int(aBi[i]+.5)*3; float w=aBw[i]; r0+=uB[j]*w; r1+=uB[j+1]*w; r2+=uB[j+2]*w; } return transpose(mat3x4(r0,r1,r2)); }`;
const PV = (n, k) => `precision highp float; precision highp int; in vec4 aPos; in vec4 aNor; in vec2 aUv; uniform mat4 projectionMatrix,viewMatrix,modelMatrix; ${n ? SKIN(n) : ''} out vec3 vP,vN; out vec2 vUv; void main(){ vec3 p=aPos.xyz/${k}.; ${n ? 'mat4x3 b=bone(); vP=b*vec4(p,1.); vN=mat3(b)*aNor.xyz;' : 'vP=(modelMatrix*vec4(p,1.)).xyz; vN=mat3(modelMatrix)*aNor.xyz;'} vUv=aUv; gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.); }`;
const PF = HEAD + SHADE + `uniform sampler2D uT,uS; uniform vec3 uC[6]; uniform vec4 uL; uniform float uFireSide[6],uNeonSide[6]; uniform vec2 uFlick; uniform vec4 uLook; in vec3 vP,vN; in vec2 vUv; layout(location=0) out vec4 o;
vec3 six(vec3 n){ vec3 q=n*n; return q.x*(n.x>0.?uC[0]:uC[1])+q.y*(n.y>0.?uC[2]:uC[3])+q.z*(n.z>0.?uC[4]:uC[5]); } float sixf(float s[6],vec3 n){ vec3 q=n*n; return q.x*(n.x>0.?s[0]:s[1])+q.y*(n.y>0.?s[2]:s[3])+q.z*(n.z>0.?s[4]:s[5]); }
void main(){ vec3 V=normalize(uEye-vP); float nl0=length(vN); vec3 N=nl0>1e-3?vN/nl0:V; if(!gl_FrontFacing) N=-N; vec3 al=texture(uT,vUv).rgb; vec3 q=texture(uS,vUv).rgb; vec2 b=(q.rg*2.-1.)*uLook.x; float me=uLook.z,mz=q.b; if(uLook.z<0.){ me=smoothstep(.46,.54,mz); mz=mz>.5?(mz-.5)*2.:mz*2.; } float ro=clamp(mz*uLook.y,.08,1.); vec2 dx=dFdx(vUv),dy=dFdy(vUv); vec3 p1=dFdx(vP),p2=dFdy(vP),A=cross(p2,N),C=cross(N,p1),T=A*dx.x+C*dy.x,B=A*dx.y+C*dy.y; float s=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-24)); vec3 n=normalize(N*sqrt(max(1.-dot(b,b),.05))+(T*b.x+B*b.y)*s+N*1e-4);
 vec3 am=six(n)*uAmb; float sv=uL.x*shaded(vP+N*.02,1.); vec3 fr=uFireCol*uFlick.x*sixf(uFireSide,n),ne=uNeonCol*uFlick.y*sixf(uNeonSide,n); float nl=sat(dot(n,uSun)),nv=sat(dot(n,V));
 vec3 li=am+uSunCol*sv*nl+fr+ne+lamps(vP,n); vec3 f0=mix(vec3(.035),al*1.25+.03,me),F=f0+(max(vec3(1.-ro),f0)-f0)*pow(1.-nv,5.); vec3 col=al*(1.-me*.85)*li; vec3 H=normalize(uSun+V); col+=uSunCol*sv*nl*F*min(ggx(sat(dot(n,H)),max(ro*ro,.03))*.8,8.);
 vec3 R=reflect(-V,n); float oc=sat(lum(am)*3.5+.1); col+=envAt(vP,R,ro)*F*oc*(uLook.z!=0.?.75:.5); col+=(fr+lamps(vP,normalize(n+V)))*F*(1.-ro)*2.;
 col+=uGold*pow(1.-nv,3.)*pow(sat(dot(-V,uSun)*.5+.5),4.)*uL.y*.3; vec4 f=air(vP); col=mix(col,f.rgb,f.a*uLook.w); if(!(dot(col,vec3(1.))<4e3)) col=al*.1; o=vec4(col,0.); }`;
const DF = `precision highp float; layout(location=0) out vec4 o; void main(){ o=vec4(1.); }`;

export function buildPeople(r, data, flick) {
  const { head, get, pics } = data, clips = new Clips(data), tex = {}; const plain = (im, srgb) => { const x = new THREE.Texture(im); x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.anisotropy = 4; x.needsUpdate = true; r.initTexture(x); return x; };
  for (const k in pics) { tex[k] = plain(pics[k], k.endsWith('d')); delete pics[k]; }
  const geo = (m, skin) => { const g = new THREE.BufferGeometry(); g.setAttribute('aPos', new THREE.BufferAttribute(get(m.p), 4)); g.setAttribute('aNor', new THREE.BufferAttribute(get(m.n), 4, true)); g.setAttribute('aUv', new THREE.BufferAttribute(get(m.u), 2, true)); if (skin) { g.setAttribute('aBi', new THREE.BufferAttribute(get(m.bi), 4)); g.setAttribute('aBw', new THREE.BufferAttribute(get(m.bw), 4, true)); } g.setIndex(new THREE.BufferAttribute(get(m.i), 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 3); return g; };
  const light = () => ({ uC: { value: Array.from({ length: 6 }, () => new THREE.Vector3(.1, .1, .1)) }, uL: { value: new THREE.Vector4(0, 1, 0, 0) }, uFireSide: { value: new Float32Array(6) }, uNeonSide: { value: new Float32Array(6) } });
  const mat = (t, n, k, L, look, B) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: PV(n, k), fragmentShader: PF, side: THREE.FrontSide, uniforms: { ...U, ...L, uFlick: flick, uT: { value: tex[t + 'd'] }, uS: { value: tex[t + 'n'] }, uLook: { value: new THREE.Vector4(...look) }, ...(n ? { uB: { value: B } } : {}) } });
  const deep = (n, k, B) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: PV(n, k), fragmentShader: DF, uniforms: n ? { uB: { value: B } } : {} });
  const who = {}; for (const k in head.who) { const w = head.who[k]; who[k] = { ...w, geo: w.lod.map(m => geo(m, true)) }; }
  const part = {}; for (const k in head.part) part[k] = { geo: geo(head.part[k]), o: head.part[k].o };
  return {
    clips, who, part, tex, head, light, mat, deep, NB: head.bones.length,
    person(k) { const w = who[k], rig = new Rig(head.bones, w.parent, w.rest), L = light(), m = new THREE.Mesh(w.geo[0], mat(k, head.bones.length, 8192, L, [1, 1, 0, 1], rig.m)); m.frustumCulled = false; m.matrixAutoUpdate = false; m.customDepth = deep(head.bones.length, 8192, rig.m); return { kind: k, rig, mesh: m, light: L, lod(i) { m.geometry = w.geo[i]; } }; },
    thing(k, L, look) { const m = new THREE.Mesh(part[k].geo, mat(['machete', 'pistol', 'grenade', 'ammo', 'med'].includes(k) ? 'bits' : 'gun', 0, 16384, L, look)); m.customDepth = deep(0, 16384); m.frustumCulled = false; return m; },
    hands(L) { const a = head.arms, rig = new Rig(a.bones, a.parent, a.rest), m = new THREE.Mesh(geo(a.mesh, true), mat('arms', a.bones.length, 8192, L, [1, 1, 0, 0], rig.m)); rig.free = true; m.frustumCulled = false; m.matrixAutoUpdate = false; return { rig, mesh: m }; },
  };
}
export function lit(L, probe) { for (let i = 0; i < 6; i++) { L.uC.value[i].copy(probe.box[i]); L.uFireSide.value[i] = probe.fire[i]; L.uNeonSide.value[i] = probe.neon[i]; } L.uL.value.x = probe.sun; }
