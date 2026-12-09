// raytrace: shapes behind a Go interface. Go only fuses multiply-adds on some architectures (not amd64 at the
// default GOAMD64=v1), and an explicit float64() conversion forbids it anywhere, so the hot sums use one.
package main

import (
	"fmt"
	"math"
	"os"
	"strconv"
)

const eps = 0.000001

type vec struct{ x, y, z float64 }

func add(a, b vec) vec            { return vec{a.x + b.x, a.y + b.y, a.z + b.z} }
func sub(a, b vec) vec            { return vec{a.x - b.x, a.y - b.y, a.z - b.z} }
func scale(v vec, s float64) vec  { return vec{v.x * s, v.y * s, v.z * s} }
func dot(a, b vec) float64        { return float64(float64(a.x*b.x)+float64(a.y*b.y)) + float64(a.z*b.z) }
func norm(v vec) vec              { return scale(v, 1.0/math.Sqrt(dot(v, v))) }

type shape interface {
	intersect(o, d vec) (float64, bool)
	normal(p vec) vec
	color(p vec) vec
	reflectivity() float64
}

type sphere struct {
	center, col  vec
	radius, refl float64
}

func (s *sphere) intersect(o, d vec) (float64, bool) {
	oc := sub(o, s.center)
	b := dot(oc, d)
	k := dot(oc, oc) - float64(s.radius*s.radius)
	disc := float64(b*b) - k
	if disc < 0 {
		return 0, false
	}
	sq := math.Sqrt(disc)
	if t := -b - sq; t > eps {
		return t, true
	}
	if t := -b + sq; t > eps {
		return t, true
	}
	return 0, false
}
func (s *sphere) normal(p vec) vec       { return scale(sub(p, s.center), 1.0/s.radius) }
func (s *sphere) color(p vec) vec        { return s.col }
func (s *sphere) reflectivity() float64 { return s.refl }

type plane struct{}

func (plane) intersect(o, d vec) (float64, bool) {
	if math.Abs(d.y) < 0.000000001 {
		return 0, false
	}
	t := -o.y / d.y
	if t > eps && t < 10000 {
		return t, true
	}
	return 0, false
}
func (plane) normal(p vec) vec { return vec{0, 1, 0} }
func (plane) color(p vec) vec {
	if (int64(math.Floor(p.x))+int64(math.Floor(p.z)))%2 == 0 {
		return vec{0.9, 0.9, 0.9}
	}
	return vec{0.15, 0.15, 0.15}
}
func (plane) reflectivity() float64 { return 0.25 }

var lightPos = [2]vec{{-5, 8, -4}, {6, 5, -3}}
var lightPower = [2]float64{0.8, 0.5}

func trace(shapes []shape, o, d vec, depth int) vec {
	var hit shape
	best := 0.0
	for _, s := range shapes {
		if t, ok := s.intersect(o, d); ok && (hit == nil || t < best) {
			hit, best = s, t
		}
	}
	if hit == nil {
		k := 0.5 + float64(0.5*d.y)
		return vec{0.25 * k, 0.35 * k, 0.6 * k}
	}
	p := add(o, scale(d, best))
	n := hit.normal(p)
	col := hit.color(p)
	p2 := add(p, scale(n, 0.0001))
	light := 0.12
	for li := range lightPos {
		lv := sub(lightPos[li], p2)
		dist := math.Sqrt(dot(lv, lv))
		l := scale(lv, 1.0/dist)
		diff := dot(n, l)
		if diff > 0 {
			shadowed := false
			for _, s := range shapes {
				if t, ok := s.intersect(p2, l); ok && t < dist {
					shadowed = true
					break
				}
			}
			if !shadowed {
				light = light + float64(lightPower[li]*diff)
			}
		}
	}
	c := scale(col, light)
	if refl := hit.reflectivity(); refl > 0 && depth < 3 {
		r := norm(sub(d, scale(n, 2.0*dot(d, n))))
		rc := trace(shapes, p2, r, depth+1)
		c = add(scale(c, 1.0-refl), scale(rc, refl))
	}
	return c
}

func channel(v float64) int64 { return int64(math.Floor(float64(math.Min(1.0, math.Max(0.0, v))*255.0) + 0.5)) }

func main() {
	w, _ := strconv.Atoi(os.Args[1])
	shapes := []shape{plane{}, &sphere{vec{0, 1.25, 4}, vec{0.95, 0.95, 0.95}, 1.25, 0.7}}
	state := int64(7)
	next := func() int64 { state = state * 48271 % 2147483647; return state }
	for k := 0; k < 24; k++ {
		x := float64(next()%2000)/100.0 - 10.0
		z := float64(next()%1600)/100.0 + 1.0
		r := 0.25 + float64(next()%50)/100.0
		red := 0.2 + float64(next()%80)/100.0
		green := 0.2 + float64(next()%80)/100.0
		blue := 0.2 + float64(next()%80)/100.0
		refl := float64(next()%4) / 10.0
		shapes = append(shapes, &sphere{vec{x, r, z}, vec{red, green, blue}, r, refl})
	}

	eye := vec{0, 1.6, -5}
	var sr, sg, sb, h int64
	fw := float64(w)
	for y := 0; y < w; y++ {
		v := 1.0 - float64((float64(y)+0.5)*2.0)/fw
		for x := 0; x < w; x++ {
			u := float64((float64(x)+0.5)*2.0)/fw - 1.0
			c := trace(shapes, eye, norm(vec{u, v, 1.5}), 0)
			r, g, b := channel(c.x), channel(c.y), channel(c.z)
			sr += r
			sg += g
			sb += b
			h = (h*31 + (r*65536 + g*256 + b)) % 1000000007
		}
	}
	fmt.Printf("sum %d %d %d\nhash %d\n", sr, sg, sb, h)
}
