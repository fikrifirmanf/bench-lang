// raytrace: shapes behind a table of function pointers (C's dynamic dispatch).
// The spec forbids fusing multiplies and adds, which GCC does by default with -march=broadwell.
#pragma GCC optimize("fp-contract=off")
#pragma STDC FP_CONTRACT OFF
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define EPS 0.000001

typedef struct { double x, y, z; } Vec;

static inline Vec add(Vec a, Vec b) { return (Vec){a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline Vec sub(Vec a, Vec b) { return (Vec){a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline Vec scale(Vec v, double s) { return (Vec){v.x * s, v.y * s, v.z * s}; }
static inline double dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline Vec norm(Vec v) { return scale(v, 1.0 / sqrt(dot(v, v))); }

typedef struct Shape Shape;
typedef struct {
    // Returns the hit distance, or a negative number for a miss.
    double (*intersect)(const Shape *, Vec o, Vec d);
    Vec (*normal)(const Shape *, Vec p);
    Vec (*color)(const Shape *, Vec p);
} ShapeVt;

struct Shape {
    const ShapeVt *vt;
    Vec center, col;
    double radius, refl;
};

static double sphere_intersect(const Shape *s, Vec o, Vec d) {
    Vec oc = sub(o, s->center);
    double b = dot(oc, d);
    double k = dot(oc, oc) - s->radius * s->radius;
    double disc = b * b - k;
    if (disc < 0) return -1;
    double sq = sqrt(disc);
    double t = -b - sq;
    if (t > EPS) return t;
    t = -b + sq;
    if (t > EPS) return t;
    return -1;
}
static Vec sphere_normal(const Shape *s, Vec p) { return scale(sub(p, s->center), 1.0 / s->radius); }
static Vec sphere_color(const Shape *s, Vec p) { (void)p; return s->col; }

static double plane_intersect(const Shape *s, Vec o, Vec d) {
    (void)s;
    if (fabs(d.y) < 0.000000001) return -1;
    double t = -o.y / d.y;
    if (t > EPS && t < 10000) return t;
    return -1;
}
static Vec plane_normal(const Shape *s, Vec p) { (void)s; (void)p; return (Vec){0.0, 1.0, 0.0}; }
static Vec plane_color(const Shape *s, Vec p) {
    (void)s;
    int64_t sum = (int64_t)floor(p.x) + (int64_t)floor(p.z);
    return sum % 2 == 0 ? (Vec){0.9, 0.9, 0.9} : (Vec){0.15, 0.15, 0.15};
}

static const ShapeVt SPHERE = {sphere_intersect, sphere_normal, sphere_color};
static const ShapeVt PLANE = {plane_intersect, plane_normal, plane_color};

#define NSHAPES 26
static Shape shapes[NSHAPES];
static const Vec light_pos[2] = {{-5.0, 8.0, -4.0}, {6.0, 5.0, -3.0}};
static const double light_power[2] = {0.8, 0.5};

static Vec trace(Vec o, Vec d, int depth) {
    const Shape *hit = NULL;
    double best = 0.0;
    for (int i = 0; i < NSHAPES; i++) {
        double t = shapes[i].vt->intersect(&shapes[i], o, d);
        if (t >= 0 && (hit == NULL || t < best)) {
            hit = &shapes[i];
            best = t;
        }
    }
    if (!hit) {
        double k = 0.5 + 0.5 * d.y;
        return (Vec){0.25 * k, 0.35 * k, 0.6 * k};
    }
    Vec p = add(o, scale(d, best));
    Vec n = hit->vt->normal(hit, p);
    Vec col = hit->vt->color(hit, p);
    Vec p2 = add(p, scale(n, 0.0001));
    double light = 0.12;
    for (int li = 0; li < 2; li++) {
        Vec lv = sub(light_pos[li], p2);
        double dist = sqrt(dot(lv, lv));
        Vec l = scale(lv, 1.0 / dist);
        double diff = dot(n, l);
        if (diff > 0) {
            int shadowed = 0;
            for (int i = 0; i < NSHAPES && !shadowed; i++) {
                double t = shapes[i].vt->intersect(&shapes[i], p2, l);
                if (t >= 0 && t < dist) shadowed = 1;
            }
            if (!shadowed) light = light + light_power[li] * diff;
        }
    }
    Vec c = scale(col, light);
    if (hit->refl > 0 && depth < 3) {
        Vec r = norm(sub(d, scale(n, 2.0 * dot(d, n))));
        Vec rc = trace(p2, r, depth + 1);
        c = add(scale(c, 1.0 - hit->refl), scale(rc, hit->refl));
    }
    return c;
}

static int64_t channel(double v) { return (int64_t)floor(fmin(1.0, fmax(0.0, v)) * 255.0 + 0.5); }

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    int w = atoi(argv[1]);
    shapes[0] = (Shape){&PLANE, {0, 0, 0}, {0, 0, 0}, 0, 0.25};
    shapes[1] = (Shape){&SPHERE, {0.0, 1.25, 4.0}, {0.95, 0.95, 0.95}, 1.25, 0.7};
    int64_t state = 7;
#define NEXT() (state = state * 48271 % 2147483647)
    for (int k = 0; k < 24; k++) {
        double x = (double)(NEXT() % 2000) / 100.0 - 10.0;
        double z = (double)(NEXT() % 1600) / 100.0 + 1.0;
        double r = 0.25 + (double)(NEXT() % 50) / 100.0;
        double red = 0.2 + (double)(NEXT() % 80) / 100.0;
        double green = 0.2 + (double)(NEXT() % 80) / 100.0;
        double blue = 0.2 + (double)(NEXT() % 80) / 100.0;
        double refl = (double)(NEXT() % 4) / 10.0;
        shapes[2 + k] = (Shape){&SPHERE, {x, r, z}, {red, green, blue}, r, refl};
    }

    Vec eye = {0.0, 1.6, -5.0};
    int64_t sr = 0, sg = 0, sb = 0, h = 0;
    for (int y = 0; y < w; y++) {
        double v = 1.0 - ((y + 0.5) * 2.0) / w;
        for (int x = 0; x < w; x++) {
            double u = ((x + 0.5) * 2.0) / w - 1.0;
            Vec c = trace(eye, norm((Vec){u, v, 1.5}), 0);
            int64_t r = channel(c.x), g = channel(c.y), b = channel(c.z);
            sr += r;
            sg += g;
            sb += b;
            h = (h * 31 + (r * 65536 + g * 256 + b)) % 1000000007;
        }
    }
    printf("sum %lld %lld %lld\nhash %lld\n", (long long)sr, (long long)sg, (long long)sb, (long long)h);
    return 0;
}
