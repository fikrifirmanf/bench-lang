// parallel-histogram, single goroutine.
package main

import (
	"fmt"
	"os"
	"strconv"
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

func report(n int64, count *[1024]int64) {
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

func main() {
	n, _ := strconv.ParseInt(os.Args[1], 10, 64)
	var count [1024]int64
	histogram(0, n, &count)
	report(n, &count)
}
