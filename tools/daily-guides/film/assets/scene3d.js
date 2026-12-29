// Three.js depth layer for RankBench guides.
// Everything drawn is a pure function of the composition time t, so HyperFrames
// can seek to any frame in any order (no animation loop, no clock, no timers).
// Inputs from the page: window.__CUTS = [{t,d,k}, ...] scene starts/durations/kinds,
// window.__OUTRO = outro start (or null), window.__W / __H = frame size.
import * as THREE from './three.module.min.js';

const CUTS = window.__CUTS || [];
const OUTRO = window.__OUTRO;
const W = window.__W || 1920, H = window.__H || 1080;
const SCALE = 0.6;                 // draw at 60% and let CSS scale up: the layer is soft anyway
const PAL = [0x2f6bff, 0x2f6bff, 0x5b8cff, 0x9fc0ff, 0xef4a3c, 0xffb547];

// deterministic random so every render worker draws the same dust
let seed = 7351;
const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

const canvas = document.getElementById('three');
const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(Math.round(W * SCALE), Math.round(H * SCALE), false);
renderer.setClearColor(0x000000, 0);

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x0a1120, 0.011);
const portrait = H > W;
const camera = new THREE.PerspectiveCamera(portrait ? 70 : 52, W / H, 0.1, 400);

// ---------- data dust: soft round points in a corridor that wraps around the camera ----------
const RANGE = 240, N = portrait ? 900 : 1100;
const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), ph = new Float32Array(N), sz = new Float32Array(N);
const c = new THREE.Color();
for (let i = 0; i < N; i++) {
  pos[i * 3] = (rnd() - 0.5) * 130;
  pos[i * 3 + 1] = (rnd() - 0.5) * 70;
  pos[i * 3 + 2] = -rnd() * RANGE;
  c.set(PAL[Math.floor(rnd() * PAL.length)]);
  col.set([c.r, c.g, c.b], i * 3);
  ph[i] = rnd() * 6.283;
  sz[i] = 0.6 + rnd() * rnd() * 2.6;
}
const dustGeo = new THREE.BufferGeometry();
dustGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
dustGeo.setAttribute('color', new THREE.BufferAttribute(col, 3));
dustGeo.setAttribute('phase', new THREE.BufferAttribute(ph, 1));
dustGeo.setAttribute('size', new THREE.BufferAttribute(sz, 1));
const dustMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  uniforms: { uTime: { value: 0 }, uCamZ: { value: 0 }, uFade: { value: 1 }, uPx: { value: H * SCALE } },
  vertexShader: `
    attribute vec3 color; attribute float phase; attribute float size;
    uniform float uTime, uCamZ, uPx; varying vec3 vC; varying float vA;
    void main(){
      vec3 p = position;
      p.z = uCamZ + 12.0 - mod(uCamZ + 12.0 - p.z, ${RANGE.toFixed(1)});
      p.y += sin(uTime * 0.35 + phase) * 0.8;
      vec4 mv = modelViewMatrix * vec4(p, 1.0);
      float d = -mv.z;
      gl_PointSize = size * uPx * 0.11 / max(d, 1.0) * 6.0;
      gl_Position = projectionMatrix * mv;
      float tw = 0.65 + 0.35 * sin(uTime * 1.7 + phase * 3.0);
      vA = tw * smoothstep(${RANGE.toFixed(1)}, 60.0, d) * smoothstep(1.5, 8.0, d);
      vC = color;
    }`,
  fragmentShader: `
    uniform float uFade; varying vec3 vC; varying float vA;
    void main(){
      vec2 q = gl_PointCoord - 0.5; float r = dot(q, q);
      if (r > 0.25) discard;
      float a = exp(-r * 14.0) * vA * uFade * 0.9;
      gl_FragColor = vec4(vC * a, a);
    }`
});
scene.add(new THREE.Points(dustGeo, dustMat));

// ---------- the data horizon: an endless glowing grid floor ----------
const gridMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false,
  uniforms: { uFade: { value: 1 }, uPulse: { value: 0 }, uPulseZ: { value: 0 } },
  vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: `
    uniform float uFade, uPulse, uPulseZ; varying vec3 vW;
    float line(float x, float w){ float f = abs(fract(x) - 0.5); return smoothstep(w, 0.0, 0.5 - f); }
    void main(){
      vec2 g = vW.xz / 6.0;
      float l = max(line(g.x, 0.035), line(g.y, 0.035));
      float dist = length(vW.xz - cameraPosition.xz);
      float fade = smoothstep(150.0, 20.0, dist) * smoothstep(0.0, 14.0, dist);
      float wave = uPulse * exp(-pow((uPulseZ - vW.z) / 5.0, 2.0));
      vec3 colr = mix(vec3(0.18, 0.42, 1.0), vec3(1.0, 0.71, 0.28), clamp(wave, 0.0, 1.0));
      float a = l * fade * (0.17 + wave * 0.7) * uFade;
      gl_FragColor = vec4(colr, a);
    }`
});
const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), gridMat);
floor.rotation.x = -Math.PI / 2;
floor.position.y = -13;
scene.add(floor);

// ---------- floating wireframe solids along the corridor ----------
const SOLIDS = [];
const geos = [new THREE.IcosahedronGeometry(3.2, 0), new THREE.OctahedronGeometry(3, 0), new THREE.TorusGeometry(2.6, 0.7, 8, 22), new THREE.DodecahedronGeometry(2.8, 0), new THREE.TetrahedronGeometry(3.2, 0)];
for (let i = 0; i < 12; i++) {
  const g = geos[i % geos.length];
  const colr = PAL[[0, 4, 5, 3][i % 4]];
  const grp = new THREE.Group();
  grp.add(new THREE.LineSegments(new THREE.EdgesGeometry(g), new THREE.LineBasicMaterial({ color: colr, transparent: true, opacity: 0.55, fog: true })));
  grp.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: colr, transparent: true, opacity: 0.06, depthWrite: false })));
  const side = i % 2 ? 1 : -1;
  grp.userData = { x: side * (portrait ? 13 + rnd() * 6 : 22 + rnd() * 14), y: (rnd() - 0.35) * 16, z: -i * (RANGE / 12), rx: rnd() * 0.5 + 0.15, ry: rnd() * 0.5 + 0.1, s: 0.7 + rnd() * 0.8 };
  scene.add(grp); SOLIDS.push(grp);
}

// ---------- a shockwave ring that rushes past at every scene change ----------
const ring = new THREE.Mesh(new THREE.RingGeometry(1, 1.05, 96), new THREE.MeshBasicMaterial({ color: 0x9fc0ff, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
scene.add(ring);

// ---------- camera path ----------
const MOVE = 1.15, LEADIN = 0.45, JUMP = 24, DRIFT = 0.9;
const ease = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const cutTimes = CUTS.slice(1).map((s) => s.t).concat(OUTRO != null ? [OUTRO] : []);
function camState(t) {
  let z = -t * DRIFT, roll = 0, x = -2.4;
  z += (1 - ease(Math.min(1, t / 2.2))) * 30;          // opening push-in from far back
  for (let j = 0; j < cutTimes.length; j++) {
    const k = ease((t - cutTimes[j] + LEADIN) / MOVE);
    if (k <= 0) break;
    z -= JUMP * k;
    const to = j % 2 ? -2.4 : 2.4;                       // swing to the other side each scene: parallax
    x += (to - x) * k;
    roll += (j % 2 ? -1 : 1) * 0.04 * Math.sin(Math.PI * k); // bank into the move, level out after
  }
  x += Math.sin(t * 0.11) * 2.2;
  const y = 1.5 + Math.sin(t * 0.17) * 1.2;
  return { x, y, z, roll };
}

function lastCut(t) { let c = -1e9; for (const ct of cutTimes) if (ct - LEADIN <= t) c = ct; return c; }

function render(t) {
  const s = camState(t);
  const inOutro = OUTRO != null && t >= OUTRO - 0.3;
  camera.position.set(s.x, s.y, s.z);
  camera.rotation.set(-0.06, Math.sin(t * 0.09) * 0.05, s.roll);

  // outro: dim the layer so the logo owns the frame
  const of = OUTRO != null ? 1 - 0.65 * ease((t - OUTRO) / 1.2) : 1;
  dustMat.uniforms.uTime.value = t;
  dustMat.uniforms.uCamZ.value = s.z;
  dustMat.uniforms.uFade.value = of;
  gridMat.uniforms.uFade.value = of;

  // a pulse of amber light runs along the floor after each cut
  const lc = lastCut(t), since = t - lc;
  gridMat.uniforms.uPulse.value = since >= 0 && since < 3 ? Math.max(0, 1 - since / 3) : 0;
  gridMat.uniforms.uPulseZ.value = s.z - 10 - since * 30;

  // ring: spawns ahead and flies through the camera during the move
  const rk = (t - lc + LEADIN) / MOVE;
  if (rk >= 0 && rk <= 1.2 && !inOutro) {
    ring.visible = true;
    ring.position.set(s.x, s.y, s.z - 26 + rk * 30);
    ring.scale.setScalar(4 + rk * 10);
    ring.material.opacity = 0.3 * Math.sin(Math.PI * Math.min(1, rk));
  } else ring.visible = false;

  for (const g of SOLIDS) {
    const u = g.userData;
    g.position.set(u.x, u.y + Math.sin(t * 0.4 + u.z) * 1.1, s.z + 12 - (((s.z + 12 - u.z) % RANGE) + RANGE) % RANGE);
    g.rotation.set(t * u.rx, t * u.ry, 0);
    g.scale.setScalar(u.s);
    g.children[0].material.opacity = 0.4 * of;
  }
  floor.position.x = s.x; floor.position.z = s.z - 120;
  renderer.render(scene, camera);
}

let last = -1;
function seek(t) { if (t === last) return; last = t; render(t); }
window.addEventListener('hf-seek', (e) => seek(e.detail.time));
window.__three = { seek, render };

(async () => {
  await renderer.compileAsync(scene, camera);
  render(0.0001);
  const px = new Uint8Array(4);
  const gl = renderer.getContext();
  gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
  last = -1; seek(0);
  // live preview in a browser: follow the GSAP timeline when it plays
  const tl = window.__timelines && window.__timelines.main;
  window.__onTime = window.__onTime || [];
  window.__onTime.push(seek);
  if (tl) tl.eventCallback('onUpdate', () => window.__onTime.forEach((f) => f(tl.time())));
  if (window.__threeReady) window.__threeReady();
})();
