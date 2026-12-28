// The long evening shadows of whoever moves: one picture of depth from the sun, followed around the defender.
import * as THREE from 'three';
import { U } from './glsl.js';
export function createShade(r, size) {
  const t = new THREE.WebGLRenderTarget(size, size, { depthBuffer: true, generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); t.depthTexture = new THREE.DepthTexture(size, size, THREE.UnsignedIntType); t.depthTexture.compareFunction = THREE.LessEqualCompare; t.depthTexture.magFilter = t.depthTexture.minFilter = THREE.LinearFilter;
  const c = new THREE.OrthographicCamera(-15, 15, 11, -11, 1, 90), s = new THREE.Scene(), M = new THREE.Matrix4(), right = new THREE.Vector3(), up = new THREE.Vector3(), f = new THREE.Vector3(); s.matrixWorldAutoUpdate = false;
  r.initRenderTarget(t); r.setRenderTarget(t); r.clear(); r.setRenderTarget(null); U.uShade.value = t.depthTexture;
  return {
    draw(list, x, z, yaw) {
      const d = U.uSun.value; f.set(x - Math.sin(yaw) * 8, .4, z - Math.cos(yaw) * 8); right.set(d.z, 0, -d.x).normalize(); up.crossVectors(d, right); const px = 30 / size, a = f.dot(right), b = f.dot(up); f.addScaledVector(right, Math.round(a / px) * px - a).addScaledVector(up, Math.round(b / px) * px - b); c.position.copy(f).addScaledVector(d, 45); c.up.set(0, 1, 0); c.lookAt(f); c.updateMatrixWorld(); c.updateProjectionMatrix(); U.uShadeM.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse);
      const old = [], hold = U.uShadeOn.value; U.uShadeOn.value = 0; for (const m of list) { if (!m.parent || !m.customDepth) continue; old.push([m, m.material]); m.material = m.customDepth; } const par = old.map(([m]) => m.parent); void par; const ch = s.children; s.children = old.map(([m]) => m); r.setRenderTarget(t); r.clear(); r.render(s, c); s.children = ch; for (const [m, q] of old) m.material = q; void hold; U.uShadeOn.value = 1; void M;
    },
    off() { U.uShadeOn.value = 0; }, free() { t.dispose(); },
  };
}
