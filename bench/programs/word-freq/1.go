// word-freq: a map keyed by string, fed byte slices of the whole file.
package main

import (
	"bufio"
	"fmt"
	"os"
	"sort"
)

func isSpace(c byte) bool { return c == ' ' || c == '\t' || c == '\n' || c == '\r' }

func isStrip(c byte) bool {
	switch c {
	case '.', ',', ';', ':', '!', '?', '"', '(', ')':
		return true
	}
	return false
}

func main() {
	data, err := os.ReadFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	counts := make(map[string]int, 1<<16)
	total := 0
	for i := 0; i < len(data); {
		for i < len(data) && isSpace(data[i]) {
			i++
		}
		start := i
		for i < len(data) && !isSpace(data[i]) {
			i++
		}
		end := i
		for start < end && isStrip(data[start]) {
			start++
		}
		for end > start && isStrip(data[end-1]) {
			end--
		}
		if start == end {
			continue
		}
		word := data[start:end]
		for k, c := range word {
			if c >= 'A' && c <= 'Z' {
				word[k] = c + 32
			}
		}
		counts[string(word)]++ // the compiler avoids allocating for this lookup
		total++
	}

	type entry struct {
		word  string
		count int
	}
	entries := make([]entry, 0, len(counts))
	for w, c := range counts {
		entries = append(entries, entry{w, c})
	}
	sort.Slice(entries, func(a, b int) bool {
		if entries[a].count != entries[b].count {
			return entries[a].count > entries[b].count
		}
		return entries[a].word < entries[b].word // Go compares strings bytewise
	})
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	fmt.Fprintf(out, "words %d\nunique %d\n", total, len(entries))
	for k := 0; k < len(entries) && k < 20; k++ {
		fmt.Fprintf(out, "%d %s\n", entries[k].count, entries[k].word)
	}
}
