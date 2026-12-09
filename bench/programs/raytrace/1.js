// raytrace: Sphere and Plane classes; trace() calls their methods polymorphically.
"use strict";

const EPS = 0.000001;

class Vec {
  constructor(x, y, z) {
    this.x = x;
    this.y = y;
    this.z = z;
  }
  add(o) { return new Vec(this.x + o.x, this.y + o.y, this.z + o.z); }
  sub(o) { return new Vec(this.x - o.x, this.y - o.y, this.z - o.z); }
  scale(s) { return new Vec(this.x * s, this.y * s, this.z * s); }
  dot(o) { return this.x * o.x + this.y * o.y + this.z * o.z; }
  norm() { return this.scale(1.0 / Math.sqrt(this.dot(this))); }
}

// Returns the hit distance, or -1 for a miss.
class Sphere {
  constructor(center, radius, col, refl) {
    this.center = center;
    this.radius = radius;
    this.col = col;
    this.refl = refl;
  }
  intersect(o, d) {
    const oc = o.sub(this.center);
    const b = oc.dot(d);
    const k = oc.dot(oc) - this.radius * this.radius;
    const disc = b * b - k;
    if (disc < 0) return -1;
    const s = Math.sqrt(disc);
    let t = -b - s;
    if (t > EPS) return t;
    t = -b + s;
    if (t > EPS) return t;
    return -1;
  }
  normal(p) { return p.sub(this.center).scale(1.0 / this.radius); }
  color() { return this.col; }
}

const UP = new Vec(0, 1, 0);
const LIGHT = new Vec(0.9, 0.9, 0.9);
const DARK = new Vec(0.15, 0.15, 0.15);

class Plane {
  constructor() { this.refl = 0.25; }
  intersect(o, d) {
    if (Math.abs(d.y) < 0.000000001) return -1;
    const t = -o.y / d.y;
    return t > EPS && t < 10000 ? t : -1;
  }
  normal() { return UP; }
  color(p) { return (Math.floor(p.x) + Math.floor(p.z)) % 2 === 0 ? LIGHT : DARK; }
}

const LIGHTS = [[new Vec(-5, 8, -4), 0.8], [new Vec(6, 5, -3), 0.5]];

function trace(shapes, o, d, depth) {
  let hit = null;
  let best = 0;
  for (const s of shapes) {
    const t = s.intersect(o, d);
    if (t >= 0 && (hit === null || t < best)) {
      hit = s;
      best = t;
    }
  }
  if (hit === null) {
    const k = 0.5 + 0.5 * d.y;
    return new Vec(0.25 * k, 0.35 * k, 0.6 * k);
  }
  const p = o.add(d.scale(best));
  const n = hit.normal(p);
  const col = hit.color(p);
  const p2 = p.add(n.scale(0.0001));
  let light = 0.12;
  for (const [pos, power] of LIGHTS) {
    const lv = pos.sub(p2);
    const dist = Math.sqrt(lv.dot(lv));
    const l = lv.scale(1.0 / dist);
    const diff = n.dot(l);
    if (diff > 0) {
      let shadowed = false;
      for (const s of shapes) {
        const t = s.intersect(p2, l);
        if (t >= 0 && t < dist) {
          shadowed = true;
          break;
        }
      }
      if (!shadowed) light = light + power * diff;
    }
  }
  let c = col.scale(light);
  if (hit.refl > 0 && depth < 3) {
    const r = d.sub(n.scale(2.0 * d.dot(n))).norm();
    const rc = trace(shapes, p2, r, depth + 1);
    c = c.scale(1.0 - hit.refl).add(rc.scale(hit.refl));
  }
  return c;
}

const channel = (v) => Math.floor(Math.min(1.0, Math.max(0.0, v)) * 255.0 + 0.5);

function main() {
  const w = Number(process.argv[2]);
  const shapes = [new Plane(), new Sphere(new Vec(0, 1.25, 4), 1.25, new Vec(0.95, 0.95, 0.95), 0.7)];
  let state = 7;
  const next = () => (state = (state * 48271) % 2147483647);
  for (let k = 0; k < 24; k++) {
    const x = (next() % 2000) / 100.0 - 10.0;
    const z = (next() % 1600) / 100.0 + 1.0;
    const r = 0.25 + (next() % 50) / 100.0;
    const red = 0.2 + (next() % 80) / 100.0;
    const green = 0.2 + (next() % 80) / 100.0;
    const blue = 0.2 + (next() % 80) / 100.0;
    const refl = (next() % 4) / 10.0;
    shapes.push(new Sphere(new Vec(x, r, z), r, new Vec(red, green, blue), refl));
  }
  const eye = new Vec(0, 1.6, -5);
  let sr = 0, sg = 0, sb = 0, h = 0;
  for (let y = 0; y < w; y++) {
    const v = 1.0 - ((y + 0.5) * 2.0) / w;
    for (let x = 0; x < w; x++) {
      const u = ((x + 0.5) * 2.0) / w - 1.0;
      const c = trace(shapes, eye, new Vec(u, v, 1.5).norm(), 0);
      const r = channel(c.x), g = channel(c.y), b = channel(c.z);
      sr += r;
      sg += g;
      sb += b;
      h = (h * 31 + (r * 65536 + g * 256 + b)) % 1000000007;
    }
  }
  console.log(`sum ${sr} ${sg} ${sb}\nhash ${h}`);
}

main();
