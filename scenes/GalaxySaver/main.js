import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

/* ============================== 录制模式 ==============================
   ?record：固定随机种子（场景可复现、可多页并行分片渲染）+ 周期化运镜
   （所有相机参数都是 T_LOOP 的整数次谐波，首尾相位严格一致）+ 外部驱动逐帧渲染 */
const RECORD = new URLSearchParams(location.search).has('record');
const T_LOOP = 150;                       // 循环时长（秒）
if (RECORD) {
  let _s = 0x9e3779b9;
  Math.random = function () {             // mulberry32，全局确定性
    _s |= 0; _s = _s + 0x6D2B79F5 | 0;
    let t = Math.imul(_s ^ _s >>> 15, 1 | _s);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}

/* ============================== 配置（屏保加强版） ============================== */
const CFG = {
  radius: 14,
  arms: 2,
  windRate: 0.32,
  diskStars: 88000,
  bulgeStars: 22000,
  clusterCount: 70,      // 旋臂上的年轻星团数
  clusterStars: 36,      // 每个星团的恒星数
  hazeCount: 2600,
  dustCount: 1500,
  bgStars: 9000,
  spinA: 0.16,
  spinB: 0.9,
};

/* ============================== 随机工具 ============================== */
let _g2 = null;
function gauss() {
  if (_g2 !== null) { const v = _g2; _g2 = null; return v; }
  let u = 0; while (u === 0) u = Math.random();
  const v = Math.random();
  const m = Math.sqrt(-2 * Math.log(u));
  _g2 = m * Math.sin(2 * Math.PI * v);
  return m * Math.cos(2 * Math.PI * v);
}
const pick = (list) => list[(Math.random() * list.length) | 0];
function jitter(c) {
  const k = 0.9 + Math.random() * 0.2;
  return [Math.min(c[0] * k, 1), Math.min(c[1] * k, 1), Math.min(c[2] * k, 1)];
}

const PAL = {
  hot:   [[0.62, 0.74, 1.0], [0.72, 0.82, 1.0]],
  white: [[0.92, 0.94, 1.0], [1.0, 0.98, 0.95]],
  warm:  [[1.0, 0.90, 0.78], [1.0, 0.82, 0.62]],
  cool:  [[1.0, 0.72, 0.50], [1.0, 0.62, 0.42]],
};

/* ============================== 渲染器 ============================== */
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
} catch (e) {
  document.body.style.background = '#000';
  throw e;
}
/* 高清优先 Retina 2x，但限制总像素 ≤ ~9.4MP（4K 级），
   防止外接大屏时泛光缓冲区撑爆显存导致 WebGL 上下文丢失 */
const MAX_PIXELS = 4096 * 2304;
const _dpr = Math.min(window.devicePixelRatio || 1, 2);
const _fit = Math.sqrt(MAX_PIXELS / (window.innerWidth * window.innerHeight));
const PR = Math.max(1, Math.min(_dpr, _fit));
renderer.setPixelRatio(PR);
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setClearColor(0x010309, 1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 3000);

/* ============================== 共享着色器（差速自转） ============================== */
const VERT = /* glsl */`
  uniform float uTime;
  uniform float uScale;
  uniform float uSpinA;
  uniform float uSpinB;
  attribute float aRadius;
  attribute float aAngle;
  attribute float aY;
  attribute vec3  aColor;
  attribute float aSize;
  attribute float aPhase;
  attribute float aTw;
  varying vec3  vColor;
  varying float vTw;
  void main() {
    float omega = uSpinA / (aRadius + uSpinB);
    float ang = aAngle + uTime * omega;
    vec3 p = vec3(cos(ang) * aRadius, aY, sin(ang) * aRadius);
    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    gl_Position = projectionMatrix * mv;
    float tw = 1.0 + aTw * sin(uTime * 2.6 + aPhase);
    vTw = tw;
    vColor = aColor;
    gl_PointSize = aSize * uScale * tw / max(-mv.z, 0.2);
  }
`;
const FRAG = /* glsl */`
  uniform float uAlpha;
  varying vec3  vColor;
  varying float vTw;
  void main() {
    vec2 uv = gl_PointCoord - 0.5;
    float d = length(uv) * 2.0;
    if (d > 1.0) discard;
    float glow = exp(-d * d * 8.0) - 0.000335;
    float core = smoothstep(0.28, 0.0, d) * 0.9;
    float a = (glow + core) * uAlpha * vTw;
    gl_FragColor = vec4(vColor, a);
  }
`;

const materials = [];
function starMaterial({ alpha = 1, spinA = CFG.spinA, spinB = CFG.spinB, blending = THREE.AdditiveBlending } = {}) {
  const m = new THREE.ShaderMaterial({
    vertexShader: VERT,
    fragmentShader: FRAG,
    uniforms: {
      uTime:  { value: 0 },
      uScale: { value: 1 },
      uSpinA: { value: spinA },
      uSpinB: { value: spinB },
      uAlpha: { value: alpha },
    },
    transparent: true,
    depthWrite: false,
    blending,
  });
  materials.push(m);
  return m;
}

function buildPoints(count, fill, material) {
  const radius = new Float32Array(count);
  const angle  = new Float32Array(count);
  const ys     = new Float32Array(count);
  const color  = new Float32Array(count * 3);
  const size   = new Float32Array(count);
  const phase  = new Float32Array(count);
  const tws    = new Float32Array(count);
  const pos    = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    const s = fill(i);
    radius[i] = s.r; angle[i] = s.a; ys[i] = s.y;
    color[i * 3] = s.c[0]; color[i * 3 + 1] = s.c[1]; color[i * 3 + 2] = s.c[2];
    size[i] = s.size; phase[i] = Math.random() * Math.PI * 2; tws[i] = s.tw;
    pos[i * 3] = Math.cos(s.a) * s.r; pos[i * 3 + 1] = s.y; pos[i * 3 + 2] = Math.sin(s.a) * s.r;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('aRadius', new THREE.BufferAttribute(radius, 1));
  geo.setAttribute('aAngle',  new THREE.BufferAttribute(angle, 1));
  geo.setAttribute('aY',      new THREE.BufferAttribute(ys, 1));
  geo.setAttribute('aColor',  new THREE.BufferAttribute(color, 3));
  geo.setAttribute('aSize',   new THREE.BufferAttribute(size, 1));
  geo.setAttribute('aPhase',  new THREE.BufferAttribute(phase, 1));
  geo.setAttribute('aTw',     new THREE.BufferAttribute(tws, 1));
  const points = new THREE.Points(geo, material);
  points.frustumCulled = false;
  return points;
}

/* ============================== 星系生成 ============================== */
function armAngle(r, shrink = 1) {
  const arm = (Math.random() * CFG.arms) | 0;
  const sigma = (0.5 / (r * 0.35 + 1.1) + 0.04) * shrink;
  return arm * (Math.PI * 2 / CFG.arms) + r * CFG.windRate + gauss() * sigma;
}

function diskStar() {
  const field = Math.random() < 0.22;
  let r = Math.pow(Math.random(), 0.62) * CFG.radius + gauss() * 0.35;
  r = Math.max(0.15, r);
  const a = field ? Math.random() * Math.PI * 2 : armAngle(r);
  const sigY = 0.16 + 0.5 * Math.exp(-r / 2.2);
  const y = gauss() * sigY;
  const t = Math.min(r / CFG.radius, 1);
  const u = Math.random();
  let c;
  if (!field && u < 0.28 + 0.25 * t) c = jitter(pick(PAL.hot));
  else if (u < 0.74) c = jitter(pick(PAL.white));
  else if (u < 0.92) c = jitter(pick(PAL.warm));
  else c = jitter(pick(PAL.cool));
  let size = 0.030 + Math.abs(gauss()) * 0.016;
  let tw = 0.12 + Math.random() * 0.22;
  if (Math.random() < 0.015) {
    size *= 2.6 + Math.random() * 1.5;
    tw = 0.35 + Math.random() * 0.25;
  }
  return { r, a, y, c, size, tw };
}

function bulgeStar() {
  const rad = Math.abs(gauss()) * 0.85 + Math.abs(gauss()) * 0.35;
  const th = Math.random() * Math.PI * 2;
  const ph = Math.acos(2 * Math.random() - 1);
  const x = Math.sin(ph) * Math.cos(th) * rad;
  const z = Math.sin(ph) * Math.sin(th) * rad;
  const y = Math.cos(ph) * rad * 0.55;
  const r = Math.max(Math.sqrt(x * x + z * z), 0.02);
  const a = Math.atan2(z, x);
  const u = Math.random();
  const c = u < 0.55 ? jitter(pick(PAL.warm)) : u < 0.8 ? jitter(pick(PAL.white)) : jitter(pick(PAL.cool));
  return { r, a, y, c, size: 0.026 + Math.abs(gauss()) * 0.012, tw: 0.08 + Math.random() * 0.15 };
}

/* 年轻星团：沿旋臂分布的致密蓝星群，旋臂示踪更清晰 */
const clusterCenters = [];
for (let i = 0; i < CFG.clusterCount; i++) {
  const r = 2.2 + Math.pow(Math.random(), 0.8) * (CFG.radius - 3);
  clusterCenters.push({ r, a: armAngle(r, 0.4), y: gauss() * 0.08 });
}
function clusterStar(i) {
  const c0 = clusterCenters[(i / CFG.clusterStars) | 0];
  const r = Math.max(0.3, c0.r + gauss() * 0.12);
  const a = c0.a + gauss() * 0.10 / Math.max(r * 0.3, 1);
  const y = c0.y + gauss() * 0.08;
  const c = jitter(pick(PAL.hot));
  return { r, a, y, c, size: 0.040 + Math.abs(gauss()) * 0.025, tw: 0.25 + Math.random() * 0.3 };
}

function hazeBlob() {
  let r = 0.4 + Math.pow(Math.random(), 0.7) * (CFG.radius - 0.5) + gauss() * 0.3;
  r = Math.max(0.3, r);
  const a = armAngle(r, 0.7);
  const y = gauss() * (0.10 + 0.3 * Math.exp(-r / 2.2));
  const t = Math.min(r / CFG.radius, 1);
  const u = Math.random();
  let c;
  if (r > 2.6 && r < 11.5 && u < 0.16) c = [1.0, 0.42, 0.55];
  else if (u < 0.45 + 0.3 * t) c = [0.30 + 0.1 * Math.random(), 0.45, 0.95];
  else if (u < 0.8) c = [0.55, 0.40, 0.95];
  else c = [1.0, 0.78, 0.55];
  if (r < 2.0) c = [1.0, 0.80, 0.60];
  return { r, a, y, c, size: 0.9 + Math.random() * 1.8, tw: 0.05 + Math.random() * 0.1 };
}

function dustBlob() {
  const r = 1.5 + Math.pow(Math.random(), 0.8) * (CFG.radius - 2.5);
  const a = armAngle(r, 0.55) - 0.18 / (r * 0.12 + 0.5);
  const y = gauss() * 0.08;
  const k = 0.5 + Math.random() * 0.5;
  return { r, a, y, c: [0.035 * k, 0.025 * k, 0.02 * k], size: 0.8 + Math.random() * 1.7, tw: 0 };
}

function bgStar() {
  const th = Math.random() * Math.PI * 2;
  const ph = Math.acos(2 * Math.random() - 1);
  const R = 550 + Math.random() * 350;
  const x = Math.sin(ph) * Math.cos(th) * R;
  const z = Math.sin(ph) * Math.sin(th) * R;
  const y = Math.cos(ph) * R;
  const u = Math.random();
  let c = u < 0.12 ? pick(PAL.hot) : u < 0.78 ? pick(PAL.white) : u < 0.92 ? pick(PAL.warm) : pick(PAL.cool);
  const dim = 0.3 + Math.random() * 0.7;
  c = [c[0] * dim, c[1] * dim, c[2] * dim];
  return {
    r: Math.max(Math.sqrt(x * x + z * z), 1), a: Math.atan2(z, x), y, c,
    size: 0.5 + Math.pow(Math.random(), 2.5) * 1.6, tw: 0.15 + Math.random() * 0.45,
  };
}

/* 伴星系（麦哲伦云式的不规则矮星系）：小型恒星云团，整体偏移摆放 */
function companionFill(coreColors) {
  return () => {
    const x = gauss() * 2.2, z = gauss() * 1.8, y = gauss() * 1.2;
    const r = Math.max(Math.sqrt(x * x + z * z), 0.05);
    const u = Math.random();
    const c = u < 0.4 ? jitter(pick(coreColors)) : jitter(pick(PAL.white));
    const dim = 0.35 + Math.random() * 0.5;
    return {
      r, a: Math.atan2(z, x), y,
      c: [c[0] * dim, c[1] * dim, c[2] * dim],
      size: 0.020 + Math.abs(gauss()) * 0.012, tw: 0.1 + Math.random() * 0.2,
    };
  };
}

/* ---------- 组装场景 ---------- */
const galaxyStars = buildPoints(
  CFG.diskStars + CFG.bulgeStars,
  () => (Math.random() * (CFG.diskStars + CFG.bulgeStars) < CFG.bulgeStars ? bulgeStar() : diskStar()),
  starMaterial({ alpha: 1.0 })
);
const clusters  = buildPoints(CFG.clusterCount * CFG.clusterStars, clusterStar, starMaterial({ alpha: 0.9 }));
const haze = buildPoints(CFG.hazeCount, hazeBlob, starMaterial({ alpha: 0.024 }));
const dust = buildPoints(CFG.dustCount, dustBlob, starMaterial({ alpha: 0.28, blending: THREE.NormalBlending }));
const background = buildPoints(CFG.bgStars, bgStar, starMaterial({ alpha: 0.9, spinA: 0.002, spinB: 1.0 }));

const companion1 = buildPoints(2200, companionFill(PAL.hot),  starMaterial({ alpha: 0.55, spinA: 0.05, spinB: 1.0 }));
companion1.position.set(46, 17, -38);
const companion2 = buildPoints(1500, companionFill(PAL.warm), starMaterial({ alpha: 0.5, spinA: 0.04, spinB: 1.0 }));
companion2.position.set(-58, -12, 30);

galaxyStars.renderOrder = 0;
clusters.renderOrder = 0;
haze.renderOrder = 1;
dust.renderOrder = 2;
background.renderOrder = -1;
companion1.renderOrder = -1;
companion2.renderOrder = -1;
scene.add(background, companion1, companion2, galaxyStars, clusters, haze, dust);

/* 银心辉光 */
function glowTexture() {
  const cv = document.createElement('canvas');
  cv.width = cv.height = 256;
  const ctx = cv.getContext('2d');
  const g = ctx.createRadialGradient(128, 128, 0, 128, 128, 128);
  g.addColorStop(0.0, 'rgba(255,246,230,1)');
  g.addColorStop(0.18, 'rgba(255,222,170,0.55)');
  g.addColorStop(0.45, 'rgba(255,180,120,0.13)');
  g.addColorStop(1.0, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  return new THREE.CanvasTexture(cv);
}
const glowTex = glowTexture();
function addGlow(scale, opacity) {
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, opacity,
  }));
  sp.scale.set(scale, scale, 1);
  sp.renderOrder = 3;
  scene.add(sp);
}
addGlow(4.2, 0.9);
addGlow(13, 0.32);

/* 深空背景星系：远处倾斜的暗淡椭圆光斑 */
function deepGalaxyTexture() {
  const cv = document.createElement('canvas');
  cv.width = 256; cv.height = 128;
  const ctx = cv.getContext('2d');
  ctx.translate(128, 64);
  ctx.scale(1, 0.42);
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 120);
  g.addColorStop(0.0, 'rgba(255,240,220,0.9)');
  g.addColorStop(0.25, 'rgba(200,200,255,0.35)');
  g.addColorStop(0.6, 'rgba(150,160,255,0.10)');
  g.addColorStop(1.0, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(0, 0, 120, 0, Math.PI * 2);
  ctx.fill();
  return new THREE.CanvasTexture(cv);
}
const deepTex = deepGalaxyTexture();
for (let i = 0; i < 5; i++) {
  const th = Math.random() * Math.PI * 2;
  const ph = Math.acos(2 * Math.random() - 1);
  const R = 420 + Math.random() * 320;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: deepTex, blending: THREE.AdditiveBlending, depthWrite: false,
    opacity: 0.08 + Math.random() * 0.14,
    rotation: Math.random() * Math.PI,
  }));
  sp.position.set(
    Math.sin(ph) * Math.cos(th) * R,
    Math.cos(ph) * R * 0.7,
    Math.sin(ph) * Math.sin(th) * R
  );
  const s = 26 + Math.random() * 50;
  sp.scale.set(s, s * (0.35 + Math.random() * 0.4), 1);
  sp.renderOrder = -1;
  scene.add(sp);
}

/* ============================== 流星 ============================== */
const meteors = [];
function spawnMeteor(t) {
  const th = Math.random() * Math.PI * 2;
  const ph = Math.acos(2 * Math.random() - 1) * 0.7 + 0.3;
  const R = 240 + Math.random() * 160;
  const p0 = new THREE.Vector3(
    Math.sin(ph) * Math.cos(th) * R,
    Math.cos(ph) * R * 0.6,
    Math.sin(ph) * Math.sin(th) * R
  );
  const dir = new THREE.Vector3(gauss(), gauss() * 0.4, gauss()).normalize();
  const speed = 90 + Math.random() * 80;
  const geo = new THREE.BufferGeometry().setFromPoints([p0, p0]);
  const mat = new THREE.LineBasicMaterial({
    color: 0xcfdfff, transparent: true, opacity: 0,
    blending: THREE.AdditiveBlending, depthWrite: false,
  });
  const line = new THREE.Line(geo, mat);
  line.frustumCulled = false;
  scene.add(line);
  meteors.push({ line, p0, dir, speed, t0: t, life: 1.4 + Math.random() * 0.8 });
}
function updateMeteors(t) {
  for (let i = meteors.length - 1; i >= 0; i--) {
    const m = meteors[i];
    const k = (t - m.t0) / m.life;
    if (k >= 1) {
      scene.remove(m.line);
      m.line.geometry.dispose(); m.line.material.dispose();
      meteors.splice(i, 1);
      continue;
    }
    const head = m.p0.clone().addScaledVector(m.dir, m.speed * (t - m.t0));
    const tail = head.clone().addScaledVector(m.dir, -m.speed * 0.22);
    m.line.geometry.setFromPoints([tail, head]);
    m.line.material.opacity = Math.sin(Math.PI * k) * 0.55;
  }
}
let nextMeteor = 6 + Math.random() * 10;

/* ============================== 超新星闪耀 ============================== */
const novas = [];
function spawnNova(t) {
  const r = 3 + Math.random() * 10;
  const a0 = Math.random() * Math.PI * 2;
  const y = gauss() * 0.3;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({
    map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0,
    color: new THREE.Color(0.8 + Math.random() * 0.2, 0.85, 1.0),
  }));
  sp.renderOrder = 3;
  scene.add(sp);
  novas.push({ sp, r, a0, y, t0: t, life: 4.5 + Math.random() * 2 });
}
function updateNovas(t) {
  for (let i = novas.length - 1; i >= 0; i--) {
    const n = novas[i];
    const k = (t - n.t0) / n.life;
    if (k >= 1) {
      scene.remove(n.sp);
      n.sp.material.dispose();
      novas.splice(i, 1);
      continue;
    }
    const omega = CFG.spinA / (n.r + CFG.spinB);
    const ang = n.a0 + t * omega;
    n.sp.position.set(Math.cos(ang) * n.r, n.y, Math.sin(ang) * n.r);
    const env = k < 0.08 ? k / 0.08 : Math.exp(-(k - 0.08) * 5);
    n.sp.material.opacity = env * 0.85;
    const s = 0.5 + k * 2.2;
    n.sp.scale.set(s, s, 1);
  }
}
let nextNova = 4 + Math.random() * 8;

/* ============================== 自动运镜 ============================== */
/* 多机位缓慢巡航：环绕方位角持续推进，俯仰角/距离在多个机位间平滑过渡 */
const VIEWS = [
  { el: 0.42, dist: 23, spin: 0.040 },   // 经典斜侧
  { el: 1.20, dist: 33, spin: 0.030 },   // 高空俯瞰旋臂
  { el: 0.08, dist: 18, spin: 0.048 },   // 贴盘掠过（侧视银道面）
  { el: 0.55, dist: 10.5, spin: 0.055 }, // 银心特写
  { el: 0.30, dist: 46, spin: 0.026 },   // 远景全貌
  { el: 0.80, dist: 16, spin: 0.045 },   // 中高角巡视
];
const HOLD = 20, TRANS = 14;             // 每机位停留/过渡秒数
const easeInOutCubic = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);

let viewIdx = 0;
let nextIdx = 1 + ((Math.random() * (VIEWS.length - 1)) | 0);
let segStart = 0;
let azimuth = Math.random() * Math.PI * 2;
const camState = { el: VIEWS[0].el, dist: VIEWS[0].dist, spin: VIEWS[0].spin };

function updateCamera(t, dt) {
  if (RECORD) {
    // 全周期运镜：方位角 2 圈/循环，俯仰 3 个周期，距离 1 个周期——
    // 整数谐波保证 t=0 与 t=T_LOOP 相机状态完全一致
    const ph = (t % T_LOOP) / T_LOOP * Math.PI * 2;
    const el = 0.62 + 0.50 * Math.sin(ph * 3 + 1.0);
    const dist = 26 + 13 * Math.sin(ph + 4.2);
    const az = ph * 2;
    const ty = 0.5 * Math.sin(ph * 2 + 2.0);
    camera.position.set(
      Math.cos(el) * Math.cos(az) * dist,
      Math.sin(el) * dist + ty * 0.3,
      Math.cos(el) * Math.sin(az) * dist
    );
    camera.lookAt(0, ty, 0);
    return;
  }
  const seg = t - segStart;
  if (seg > HOLD + TRANS) {
    segStart = t;
    viewIdx = nextIdx;
    do { nextIdx = (Math.random() * VIEWS.length) | 0; } while (nextIdx === viewIdx);
  }
  const k = seg <= HOLD ? 0 : easeInOutCubic((seg - HOLD) / TRANS);
  const A = VIEWS[viewIdx], B = VIEWS[nextIdx];
  camState.el   = A.el   + (B.el   - A.el)   * k;
  camState.dist = A.dist + (B.dist - A.dist) * k;
  camState.spin = A.spin + (B.spin - A.spin) * k;
  azimuth += camState.spin * dt;

  // 轻微呼吸感：俯仰与距离的低频微摆
  const el = camState.el + Math.sin(t * 0.071) * 0.03;
  const dist = camState.dist * (1 + Math.sin(t * 0.043) * 0.03);
  const ty = Math.sin(t * 0.05) * 0.5;     // 注视点缓慢上下漂移

  camera.position.set(
    Math.cos(el) * Math.cos(azimuth) * dist,
    Math.sin(el) * dist + ty * 0.3,
    Math.cos(el) * Math.sin(azimuth) * dist
  );
  camera.lookAt(0, ty, 0);
}

/* ============================== 后期：泛光 ============================== */
const composer = new EffectComposer(renderer);
composer.setPixelRatio(PR);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth / 2, window.innerHeight / 2), 0.55, 0.55, 0.05
);
composer.addPass(bloom);
composer.addPass(new OutputPass());

/* ============================== 尺寸与主循环 ============================== */
function setPointScale() {
  const h = renderer.domElement.height;
  const s = h / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov * 0.5)));
  for (const m of materials) m.uniforms.uScale.value = s;
}
function onResize() {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  composer.setSize(window.innerWidth, window.innerHeight);
  setPointScale();
}
window.addEventListener('resize', onResize);
setPointScale();

const clock = new THREE.Clock();
let lastT = 0;
let firstFrame = true;
let lastFrameAt = 0;

function renderFrame(tOverride) {
  lastFrameAt = performance.now();
  window.__galaxyFrames = (window.__galaxyFrames || 0) + 1;

  const t = tOverride !== undefined ? tOverride : clock.getElapsedTime();
  const dt = Math.min(t - lastT, 0.1);
  lastT = t;

  for (const m of materials) m.uniforms.uTime.value = t;
  updateCamera(t, dt);

  // 录制模式：循环末尾 8 秒禁止新流星/超新星，保证首尾交叉淡化区间无事件穿越
  const canSpawn = !RECORD || t < T_LOOP - 8;
  if (canSpawn && t > nextMeteor) { spawnMeteor(t); nextMeteor = t + 9 + Math.random() * 16; }
  updateMeteors(t);
  if (canSpawn && t > nextNova) { spawnNova(t); nextNova = t + 7 + Math.random() * 12; }
  updateNovas(t);

  composer.render();

  if (firstFrame) {
    firstFrame = false;
    const el = document.getElementById('fade');
    if (el) el.classList.add('done');
  }
}

/* 双驱动：可见时走 rAF（垂直同步最顺滑）；
   屏保沙箱把页面判成 hidden 导致 rAF 停摆时，由原生 animateOneFrame
   经 window.__galaxyTick 驱动（120ms 去重防止双渲染）。
   帧率锁 30fps：屏保场景足够顺滑，GPU 负载减半，避免多屏多实例时打满 GPU */
const FRAME_MS = 1000 / 30 - 2;
let paused = false;
function tick() {
  if (!paused && performance.now() - lastFrameAt >= FRAME_MS) renderFrame();
  requestAnimationFrame(tick);
}
if (RECORD) {
  // 录制：外部逐帧驱动，关闭自驱动与淡入
  const f = document.getElementById('fade');
  if (f) f.style.display = 'none';
  window.__renderAt = (t) => { renderFrame(t); return true; };
  window.__recordReady = true;
} else {
  tick();
}

window.__galaxyTick = () => {
  if (!paused && performance.now() - lastFrameAt > 120) renderFrame();
};
/* 原生侧的暂停/恢复：视图脱离屏幕时停渲染省 GPU，被新视图接管时无缝恢复 */
window.__galaxyPause = () => { paused = true; };
window.__galaxyResume = () => { paused = false; };
