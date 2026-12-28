// What the player chose, and what they have done; kept on this device only.
const KEY = 'runo-battle-np', touch = matchMedia('(pointer: coarse)').matches || /android|iphone|ipad/i.test(navigator.userAgent);
export const DEF = { level: 'normal', sound: 75, music: 45, sens: 50, fov: 64, gfx: 'auto', cap: 0, hold: true, radar: true, shake: true, inv: false, assist: touch, name: '' };
let s = {}; try { s = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { /* first visit or private window */ }
export const P = { ...DEF, ...s.set }, past = Array.isArray(s.past) ? s.past : [], isTouch = touch; export let best = s.best || 0;
export const save = () => { try { localStorage.setItem(KEY, JSON.stringify({ set: P, past: past.slice(0, 30), best })); } catch { /* not remembered */ } };
export const reset = () => { const n = P.name; Object.assign(P, DEF, { name: n }); save(); };
export const remember = r => { past.unshift({ ...r, at: Date.now() }); past.length = Math.min(30, past.length); const rec = r.score > best; if (rec) best = r.score; save(); return rec; };
// how strong the machine looks before anything was measured
// graphics built into the processor get the middle setting; a card of its own the high one
const small = () => { try { const g = document.createElement('canvas').getContext('webgl2'), e = g.getExtension('WEBGL_debug_renderer_info'), n = e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : ''; g.getExtension('WEBGL_lose_context')?.loseContext(); return /intel|uhd|iris|radeon\(tm\) graphics|vega \d+ graphics|apple (m\d|gpu)$|swiftshader|llvmpipe|basic render/i.test(n) && !/arc\(tm\) [ab]\d/i.test(n); } catch { return true; } };
let weak; export const guess = () => { if (P.gfx !== 'auto') return P.gfx; const m = navigator.deviceMemory || 8, c = navigator.hardwareConcurrency || 4; if (touch) return m <= 3 || c <= 4 ? 'light' : 'mid'; weak ??= small(); return m <= 2 || c <= 2 || weak ? 'mid' : 'high'; };
