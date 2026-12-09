// parallel-histogram, one goroutine per CPU in the affinity mask (runtime.NumCPU reads it).
package main

import (
	"fmt"
	"os"
	"runtime"
	"strconv"
	"sync"
)

func histogram(start, end int64, count *[1024]int64) {
	for i := start; i < end; i++ {
		h := i + 1
		for k := 0; k < 8; k++ {
			h = ((h ^ (h >> 7)) * 48271) % 2147483647
		}
		count[h&1023]++
	}
}

// The module targets Go 1.17, before the min builtin.
func clamp(v, limit int64) int64 {
	if v > limit {
		return limit
	}
	return v
}

func main() {
	n, _ := strconv.ParseInt(os.Args[1], 10, 64)
	workers := runtime.NumCPU()
	parts := make([][1024]int64, workers)
	step := (n + int64(workers) - 1) / int64(workers)
	var wg sync.WaitGroup
	for t := 0; t < workers; t++ {
		start, end := clamp(int64(t)*step, n), clamp(int64(t+1)*step, n)
		wg.Add(1)
		go func(part *[1024]int64) {
			defer wg.Done()
			histogram(start, end, part)
		}(&parts[t])
	}
	wg.Wait()
	var count [1024]int64
	for t := range parts {
		for b := range count {
			count[b] += parts[t][b]
		}
	}

	top, low := 0, 0
	var checksum int64
	for b := 0; b < 1024; b++ {
		if count[b] > count[top] {
			top = b
		}
		if count[b] < count[low] {
			low = b
		}
		checksum = (checksum*31 + count[b]) % 1000000007
	}
	fmt.Printf("items %d\nmax %d %d\nmin %d %d\nchecksum %d\n", n, top, count[top], low, count[low], checksum)
}
