// dijkstra: fixed out-degree 5 adjacency arrays and container/heap-free binary heap.
package main

import (
	"fmt"
	"math"
	"os"
	"strconv"
)

type entry struct {
	dist int64
	node int32
}

type minHeap []entry

func (h *minHeap) push(e entry) {
	*h = append(*h, e)
	s := *h
	i := len(s) - 1
	for i > 0 {
		p := (i - 1) / 2
		if s[p].dist <= e.dist {
			break
		}
		s[i] = s[p]
		i = p
	}
	s[i] = e
}

func (h *minHeap) pop() entry {
	s := *h
	top := s[0]
	last := s[len(s)-1]
	s = s[:len(s)-1]
	i := 0
	for {
		c := 2*i + 1
		if c >= len(s) {
			break
		}
		if c+1 < len(s) && s[c+1].dist < s[c].dist {
			c++
		}
		if s[c].dist >= last.dist {
			break
		}
		s[i] = s[c]
		i = c
	}
	if len(s) > 0 {
		s[i] = last
	}
	*h = s
	return top
}

func main() {
	n, _ := strconv.ParseInt(os.Args[1], 10, 64)
	target := make([]int32, 5*n)
	weight := make([]int32, 5*n)
	state := int64(42)
	next := func() int64 { state = state * 48271 % 2147483647; return state }
	e := 0
	for i := int64(0); i < n; i++ {
		target[e] = int32((i + 1) % n)
		weight[e] = int32(1 + next()%1000)
		e++
		for k := 0; k < 4; k++ {
			t := int32(next() % n)
			target[e] = t
			weight[e] = int32(1 + next()%1000)
			e++
		}
	}

	dist := make([]int64, n)
	for i := range dist {
		dist[i] = math.MaxInt64
	}
	dist[0] = 0
	h := make(minHeap, 0, 1024)
	h.push(entry{0, 0})
	for len(h) > 0 {
		cur := h.pop()
		if cur.dist > dist[cur.node] {
			continue
		}
		base := 5 * int(cur.node)
		for k := base; k < base+5; k++ {
			nd := cur.dist + int64(weight[k])
			t := target[k]
			if nd < dist[t] {
				dist[t] = nd
				h.push(entry{nd, t})
			}
		}
	}

	var reachable, total, longest, checksum int64
	for v := int64(0); v < n; v++ {
		d := dist[v]
		if d == math.MaxInt64 {
			continue
		}
		reachable++
		total += d
		if d > longest {
			longest = d
		}
		checksum = (checksum + d*(v%1000+1)) % 1000000007
	}
	fmt.Printf("reachable %d\ntotal %d\nmax %d\nchecksum %d\n", reachable, total, longest, checksum)
}
