// raytrace: shapes as Box<dyn Shape> trait objects. Rust never fuses multiply-adds on its own.
use std::ops::{Add, Mul, Sub};

const EPS: f64 = 0.000001;

#[derive(Clone, Copy)]
struct V3 {
    x: f64,
    y: f64,
    z: f64,
}

impl Add for V3 {
    type Output = V3;
    fn add(self, o: V3) -> V3 {
        V3 { x: self.x + o.x, y: self.y + o.y, z: self.z + o.z }
    }
}

impl Sub for V3 {
    type Output = V3;
    fn sub(self, o: V3) -> V3 {
        V3 { x: self.x - o.x, y: self.y - o.y, z: self.z - o.z }
    }
}

impl Mul<f64> for V3 {
    type Output = V3;
    fn mul(self, s: f64) -> V3 {
        V3 { x: self.x * s, y: self.y * s, z: self.z * s }
    }
}

const fn v3(x: f64, y: f64, z: f64) -> V3 {
    V3 { x, y, z }
}

fn dot(a: V3, b: V3) -> f64 {
    a.x * b.x + a.y * b.y + a.z * b.z
}

fn norm(v: V3) -> V3 {
    v * (1.0 / dot(v, v).sqrt())
}

trait Shape {
    fn intersect(&self, o: V3, d: V3) -> Option<f64>;
    fn normal(&self, p: V3) -> V3;
    fn color(&self, p: V3) -> V3;
    fn refl(&self) -> f64;
}

struct Sphere {
    center: V3,
    col: V3,
    radius: f64,
    refl: f64,
}

impl Shape for Sphere {
    fn intersect(&self, o: V3, d: V3) -> Option<f64> {
        let oc = o - self.center;
        let b = dot(oc, d);
        let k = dot(oc, oc) - self.radius * self.radius;
        let disc = b * b - k;
        if disc < 0.0 {
            return None;
        }
        let s = disc.sqrt();
        let t = -b - s;
        if t > EPS {
            return Some(t);
        }
        let t = -b + s;
        if t > EPS {
            return Some(t);
        }
        None
    }
    fn normal(&self, p: V3) -> V3 {
        (p - self.center) * (1.0 / self.radius)
    }
    fn color(&self, _p: V3) -> V3 {
        self.col
    }
    fn refl(&self) -> f64 {
        self.refl
    }
}

struct Plane;

impl Shape for Plane {
    fn intersect(&self, o: V3, d: V3) -> Option<f64> {
        if d.y.abs() < 0.000000001 {
            return None;
        }
        let t = -o.y / d.y;
        if t > EPS && t < 10000.0 {
            Some(t)
        } else {
            None
        }
    }
    fn normal(&self, _p: V3) -> V3 {
        v3(0.0, 1.0, 0.0)
    }
    fn color(&self, p: V3) -> V3 {
        if (p.x.floor() as i64 + p.z.floor() as i64) % 2 == 0 {
            v3(0.9, 0.9, 0.9)
        } else {
            v3(0.15, 0.15, 0.15)
        }
    }
    fn refl(&self) -> f64 {
        0.25
    }
}

const LIGHTS: [(V3, f64); 2] = [(v3(-5.0, 8.0, -4.0), 0.8), (v3(6.0, 5.0, -3.0), 0.5)];

fn trace(shapes: &[Box<dyn Shape>], o: V3, d: V3, depth: u32) -> V3 {
    let mut hit: Option<&dyn Shape> = None;
    let mut best = 0.0;
    for s in shapes {
        if let Some(t) = s.intersect(o, d) {
            if hit.is_none() || t < best {
                hit = Some(s.as_ref());
                best = t;
            }
        }
    }
    let Some(hit) = hit else {
        let k = 0.5 + 0.5 * d.y;
        return v3(0.25 * k, 0.35 * k, 0.6 * k);
    };
    let p = o + d * best;
    let n = hit.normal(p);
    let col = hit.color(p);
    let p2 = p + n * 0.0001;
    let mut light = 0.12;
    for &(pos, power) in &LIGHTS {
        let lv = pos - p2;
        let dist = dot(lv, lv).sqrt();
        let l = lv * (1.0 / dist);
        let diff = dot(n, l);
        if diff > 0.0 && !shapes.iter().any(|s| matches!(s.intersect(p2, l), Some(t) if t < dist)) {
            light = light + power * diff;
        }
    }
    let mut c = col * light;
    let refl = hit.refl();
    if refl > 0.0 && depth < 3 {
        let r = norm(d - n * (2.0 * dot(d, n)));
        let rc = trace(shapes, p2, r, depth + 1);
        c = c * (1.0 - refl) + rc * refl;
    }
    c
}

fn channel(v: f64) -> i64 {
    (v.max(0.0).min(1.0) * 255.0 + 0.5).floor() as i64
}

fn main() {
    let w: usize = std::env::args().nth(1).expect("w").parse().expect("w is a number");
    let mut shapes: Vec<Box<dyn Shape>> = vec![
        Box::new(Plane),
        Box::new(Sphere { center: v3(0.0, 1.25, 4.0), col: v3(0.95, 0.95, 0.95), radius: 1.25, refl: 0.7 }),
    ];
    let mut state: i64 = 7;
    let mut next = || {
        state = state * 48271 % 2147483647;
        state
    };
    for _ in 0..24 {
        let x = (next() % 2000) as f64 / 100.0 - 10.0;
        let z = (next() % 1600) as f64 / 100.0 + 1.0;
        let r = 0.25 + (next() % 50) as f64 / 100.0;
        let red = 0.2 + (next() % 80) as f64 / 100.0;
        let green = 0.2 + (next() % 80) as f64 / 100.0;
        let blue = 0.2 + (next() % 80) as f64 / 100.0;
        let refl = (next() % 4) as f64 / 10.0;
        shapes.push(Box::new(Sphere { center: v3(x, r, z), col: v3(red, green, blue), radius: r, refl }));
    }

    let eye = v3(0.0, 1.6, -5.0);
    let (mut sr, mut sg, mut sb, mut h) = (0i64, 0i64, 0i64, 0i64);
    let fw = w as f64;
    for y in 0..w {
        let v = 1.0 - ((y as f64 + 0.5) * 2.0) / fw;
        for x in 0..w {
            let u = ((x as f64 + 0.5) * 2.0) / fw - 1.0;
            let c = trace(&shapes, eye, norm(v3(u, v, 1.5)), 0);
            let (r, g, b) = (channel(c.x), channel(c.y), channel(c.z));
            sr += r;
            sg += g;
            sb += b;
            h = (h * 31 + (r * 65536 + g * 256 + b)) % 1000000007;
        }
    }
    println!("sum {} {} {}\nhash {}", sr, sg, sb, h);
}
