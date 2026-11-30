// Coordinates are in a 1000 × 625 composition. Rendering and playback use the same clock.
export const W = 1000, H = 625, TAU = Math.PI * 2;
export const { sin, cos, abs, sqrt, min, max, floor, PI } = Math;
export const wrap = (x, n = 1) => ((x % n) + n) % n;
export const lerp = (a, b, t) => a + (b - a) * t;

export function randomSeed(seed) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}
export function linear(c, x, y, x2, y2, stops) {
  const g = c.createLinearGradient(x, y, x2, y2);
  for (const [t, color] of stops) g.addColorStop(t, color);
  return g;
}
export function radial(c, x, y, r, stops) {
  const g = c.createRadialGradient(x, y, 0, x, y, r);
  for (const [t, color] of stops) g.addColorStop(t, color);
  return g;
}
export function rect(c, x, y, w, h, paint) {
  c.fillStyle = paint; c.fillRect(x, y, w, h);
}
export function ellipse(c, x, y, rx, ry, fill, rotation = 0, stroke, width = 1) {
  c.beginPath(); c.ellipse(x, y, rx, ry, rotation, 0, TAU);
  finish(c, fill, stroke, width);
}
function finish(c, fill, stroke, width) {
  if (fill) { c.fillStyle = fill; c.fill(); }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = width; c.stroke(); }
}
export function path(c, data, fill, stroke, width = 1) {
  const p = typeof data === "string" ? new Path2D(data) : data;
  if (fill) { c.fillStyle = fill; c.fill(p); }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = width; c.stroke(p); }
}
export function line(c, points, color, width = 1) {
  c.beginPath(); c.moveTo(...points[0]);
  for (const point of points.slice(1)) c.lineTo(...point);
  finish(c, null, color, width);
}
export function placed(c, x, y, scaleX, scaleY, angle, fn) {
  c.save(); c.translate(x, y); c.rotate(angle); c.scale(scaleX, scaleY); fn(); c.restore();
}
export function engravedPaper(c, strength, seed = 17) {
  const tile = document.createElement("canvas"); tile.width = tile.height = 150;
  const ctx = tile.getContext("2d"), data = ctx.createImageData(150, 150), rnd = randomSeed(seed);
  for (let i = 0; i < data.data.length; i += 4) {
    const v = rnd() < .48 ? 0 : 255;
    data.data.set([v,v,v,Math.round(rnd() * strength)], i);
  }
  ctx.putImageData(data, 0, 0); return c.createPattern(tile, "repeat");
}

export function mount({seconds, base, frame, grain = 12}) {
  const canvas = document.querySelector("canvas"), c = canvas.getContext("2d", {alpha:false});
  const record = new URLSearchParams(location.search).has("record");
  let backing, texture, scale, dx, dy;
  function resize() {
    const dpr = record ? 1 : Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(innerWidth * dpr); canvas.height = Math.round(innerHeight * dpr);
    scale = Math.max(canvas.width / W, canvas.height / H);
    dx = (canvas.width - W * scale) * .5; dy = (canvas.height - H * scale) * .5;
    backing = document.createElement("canvas");
    backing.width = canvas.width; backing.height = canvas.height;
    const b = backing.getContext("2d");
    b.setTransform(scale,0,0,scale,dx,dy); base(b);
    texture = engravedPaper(c, grain);
  }
  function draw(t) {
    const phase = wrap(t, seconds) / seconds;
    c.setTransform(1,0,0,1,0,0); c.drawImage(backing,0,0);
    c.save(); c.setTransform(scale,0,0,scale,dx,dy); c.lineJoin = c.lineCap = "round";
    frame(c, phase, phase * TAU); c.restore();
    c.fillStyle = texture; c.fillRect(0,0,canvas.width,canvas.height);
  }
  resize(); draw(0); window.__renderAt = draw; window.__recordReady = true;
  addEventListener("resize", () => {resize(); draw(0);});
  if (!record) {
    const start = performance.now();
    function tick(now) {draw((now-start)/1000); requestAnimationFrame(tick);}
    requestAnimationFrame(tick);
  }
}
