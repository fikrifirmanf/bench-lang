import math
import sys

EPS = 0.000001


class Vec:
    __slots__ = ("x", "y", "z")

    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

    def add(self, o):
        return Vec(self.x + o.x, self.y + o.y, self.z + o.z)

    def sub(self, o):
        return Vec(self.x - o.x, self.y - o.y, self.z - o.z)

    def scale(self, s):
        return Vec(self.x * s, self.y * s, self.z * s)

    def dot(self, o):
        return self.x * o.x + self.y * o.y + self.z * o.z

    def norm(self):
        return self.scale(1.0 / math.sqrt(self.dot(self)))


class Sphere:
    def __init__(self, center, radius, color, refl):
        self.center = center
        self.radius = radius
        self.r2 = radius * radius
        self.col = color
        self.refl = refl

    def intersect(self, o, d):
        oc = o.sub(self.center)
        b = oc.dot(d)
        disc = b * b - (oc.dot(oc) - self.r2)
        if disc < 0:
            return None
        s = math.sqrt(disc)
        t = -b - s
        if t > EPS:
            return t
        t = -b + s
        if t > EPS:
            return t
        return None

    def normal(self, p):
        return p.sub(self.center).scale(1.0 / self.radius)

    def color(self, p):
        return self.col


UP = Vec(0.0, 1.0, 0.0)
LIGHT = Vec(0.9, 0.9, 0.9)
DARK = Vec(0.15, 0.15, 0.15)


class Plane:
    refl = 0.25

    def intersect(self, o, d):
        if abs(d.y) < 0.000000001:
            return None
        t = -o.y / d.y
        if EPS < t < 10000:
            return t
        return None

    def normal(self, p):
        return UP

    def color(self, p):
        return LIGHT if (math.floor(p.x) + math.floor(p.z)) % 2 == 0 else DARK


def scene():
    shapes = [Plane(), Sphere(Vec(0.0, 1.25, 4.0), 1.25, Vec(0.95, 0.95, 0.95), 0.7)]
    state = 7

    def rnd():
        nonlocal state
        state = state * 48271 % 2147483647
        return state

    for _ in range(24):
        x = (rnd() % 2000) / 100.0 - 10.0
        z = (rnd() % 1600) / 100.0 + 1.0
        r = 0.25 + (rnd() % 50) / 100.0
        red = 0.2 + (rnd() % 80) / 100.0
        green = 0.2 + (rnd() % 80) / 100.0
        blue = 0.2 + (rnd() % 80) / 100.0
        refl = (rnd() % 4) / 10.0
        shapes.append(Sphere(Vec(x, r, z), r, Vec(red, green, blue), refl))
    return shapes


LIGHTS = [(Vec(-5.0, 8.0, -4.0), 0.8), (Vec(6.0, 5.0, -3.0), 0.5)]


def trace(shapes, o, d, depth):
    hit = None
    best = 0.0
    for shape in shapes:
        t = shape.intersect(o, d)
        if t is not None and (hit is None or t < best):
            hit = shape
            best = t
    if hit is None:
        k = 0.5 + 0.5 * d.y
        return Vec(0.25 * k, 0.35 * k, 0.6 * k)
    p = o.add(d.scale(best))
    n = hit.normal(p)
    col = hit.color(p)
    p2 = p.add(n.scale(0.0001))
    light = 0.12
    for pos, intensity in LIGHTS:
        lv = pos.sub(p2)
        dist = math.sqrt(lv.dot(lv))
        l = lv.scale(1.0 / dist)
        diff = n.dot(l)
        if diff > 0:
            for shape in shapes:
                t = shape.intersect(p2, l)
                if t is not None and t < dist:
                    break
            else:
                light = light + intensity * diff
    c = col.scale(light)
    if hit.refl > 0 and depth < 3:
        r = d.sub(n.scale(2.0 * d.dot(n))).norm()
        rc = trace(shapes, p2, r, depth + 1)
        c = c.scale(1.0 - hit.refl).add(rc.scale(hit.refl))
    return c


def channel(v):
    return math.floor(min(1.0, max(0.0, v)) * 255.0 + 0.5)


def main():
    w = int(sys.argv[1])
    shapes = scene()
    eye = Vec(0.0, 1.6, -5.0)
    sr = sg = sb = h = 0
    for y in range(w):
        v = 1.0 - ((y + 0.5) * 2.0) / w
        for x in range(w):
            u = ((x + 0.5) * 2.0) / w - 1.0
            c = trace(shapes, eye, Vec(u, v, 1.5).norm(), 0)
            r, g, b = channel(c.x), channel(c.y), channel(c.z)
            sr += r
            sg += g
            sb += b
            h = (h * 31 + (r * 65536 + g * 256 + b)) % 1000000007
    print(f"sum {sr} {sg} {sb}\nhash {h}")


if __name__ == "__main__":
    main()
