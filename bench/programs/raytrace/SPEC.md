# raytrace

Render a small scene with shadows and reflections, and print a checksum of the image.

**Measures:** double-precision arithmetic on small value types (3-vectors), recursion, and calls through a
language's dynamic dispatch: every ray asks a mixed list of shapes to intersect it. nbody and spectral-norm are
float-heavy too, but they are flat loops over arrays with no polymorphism.

## Input

`argv[1]` is `w`. The image is `w × w` pixels.

## Rules that keep every language's output identical

- Doubles (IEEE 754 binary64) everywhere. Use only `+ - * /`, `sqrt`, `floor`, `abs`, `min` and `max`. No
  `pow`, trigonometry or `exp`: their results differ between math libraries.
- Evaluate every expression as written below, left to right: `dot(a, b) = (a.x*b.x + a.y*b.y) + a.z*b.z`. Do not
  let the compiler fuse multiplies and adds (in C and C++, build with `-ffp-contract=off`).
- Store the shapes in one list of mixed types and call `intersect`, `normal` and `color` through the language's
  dynamic dispatch: an interface, virtual method, trait object, protocol, or closures where there are none. No
  `switch` on a shape tag.
- Single-threaded.

## Vectors

`add`, `sub` componentwise; `scale(v, s) = (v.x*s, v.y*s, v.z*s)`; `dot` as above;
`norm(v) = scale(v, 1.0 / sqrt(dot(v, v)))`.

## Shapes

`EPS = 0.000001`. `d` is always a unit vector.

**Sphere** (center `c`, radius `r`, color, reflectivity):

```
intersect(o, d):  oc = sub(o, c); b = dot(oc, d); k = dot(oc, oc) - r*r; disc = b*b - k
                  if disc < 0: miss
                  s = sqrt(disc); t = -b - s; if t > EPS: return t
                  t = -b + s;     if t > EPS: return t
                  miss
normal(p):        scale(sub(p, c), 1.0 / r)
color(p):         the sphere's color
```

**Plane** `y = 0`, reflectivity `0.25`:

```
intersect(o, d):  if abs(d.y) < 0.000000001: miss
                  t = -o.y / d.y; if t > EPS and t < 10000: return t
                  miss
normal(p):        (0, 1, 0)
color(p):         fx = floor(p.x); fz = floor(p.z)
                  if fx + fz is even: (0.9, 0.9, 0.9) else (0.15, 0.15, 0.15)
```

## Scene, in list order

1. The plane.
2. A large sphere: center `(0, 1.25, 4)`, radius `1.25`, color `(0.95, 0.95, 0.95)`, reflectivity `0.7`.
3. 24 small spheres from MINSTD (`state = state * 48271 mod 2147483647`, seed `7`). For each, in this order:
   ```
   x = (next() mod 2000) / 100.0 - 10.0
   z = (next() mod 1600) / 100.0 + 1.0
   r = 0.25 + (next() mod 50) / 100.0
   red = 0.2 + (next() mod 80) / 100.0;  green = the same;  blue = the same    (three more calls)
   refl = (next() mod 4) / 10.0
   center = (x, r, z)
   ```

Lights, in order: position `(-5, 8, -4)` with intensity `0.8`, and `(6, 5, -3)` with intensity `0.5`.

## Tracing

The nearest hit is the shape with the smallest `t`, scanning the list in order (on a tie, the earlier shape).

```
trace(o, d, depth):
    no hit:  k = 0.5 + 0.5 * d.y;  return (0.25 * k, 0.35 * k, 0.6 * k)
    p  = add(o, scale(d, t));  n = shape.normal(p);  col = shape.color(p)
    p2 = add(p, scale(n, 0.0001))
    light = 0.12
    for each light:
        lv = sub(light.pos, p2);  dist = sqrt(dot(lv, lv));  l = scale(lv, 1.0 / dist)
        diff = dot(n, l)
        if diff > 0 and no shape has an intersect(p2, l) result t_s with t_s < dist:
            light = light + light.intensity * diff
    c = scale(col, light)
    if shape.refl > 0 and depth < 3:
        r  = norm(sub(d, scale(n, 2.0 * dot(d, n))))
        rc = trace(p2, r, depth + 1)
        c  = add(scale(c, 1.0 - shape.refl), scale(rc, shape.refl))
    return c
```

## Camera and pixels

The eye is at `(0, 1.6, -5)`. For each row `y` from `0` to `w - 1`, and each column `x` from `0` to `w - 1`:

```
u = ((x + 0.5) * 2.0) / w - 1.0
v = 1.0 - ((y + 0.5) * 2.0) / w
c = trace(eye, norm((u, v, 1.5)), 0)
each channel q = floor(min(1.0, max(0.0, channel)) * 255.0 + 0.5)    (an integer 0..255)
```

## Output

```
sum <sum of all red values> <sum of all green values> <sum of all blue values>
hash <H>
```

`H` starts at 0; for each pixel in the order above: `H = (H * 31 + (red * 65536 + green * 256 + blue)) mod 1000000007`.
