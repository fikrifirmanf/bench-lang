// bytecode-vm: assemble program.vm into a slice of decoded instructions, then a switch dispatch loop.
package main

import (
	"bufio"
	"fmt"
	"os"
	"strconv"
	"strings"
)

const (
	opMov = iota
	opAdd
	opSub
	opMul
	opDiv
	opMod
	opAnd
	opXor
	opShr
	opLd
	opSt
	opAlloc
	opJmp
	opJlt
	opJge
	opJeq
	opJne
	opArg
	opOut
	opHalt
)

var names = map[string]int{
	"mov": opMov, "add": opAdd, "sub": opSub, "mul": opMul, "div": opDiv, "mod": opMod, "and": opAnd,
	"xor": opXor, "shr": opShr, "ld": opLd, "st": opSt, "alloc": opAlloc, "jmp": opJmp, "jlt": opJlt,
	"jge": opJge, "jeq": opJeq, "jne": opJne, "arg": opArg, "out": opOut, "halt": opHalt,
}

type ins struct {
	op         int
	a, b, c    int64
	ra, rb, rc bool
}

func assemble(text string) []ins {
	var lines [][]string
	labels := map[string]int64{}
	for _, raw := range strings.Split(text, "\n") {
		if i := strings.IndexByte(raw, '#'); i >= 0 {
			raw = raw[:i]
		}
		words := strings.Fields(raw)
		if len(words) == 0 {
			continue
		}
		if len(words) == 1 && strings.HasSuffix(words[0], ":") {
			labels[strings.TrimSuffix(words[0], ":")] = int64(len(lines))
			continue
		}
		lines = append(lines, words)
	}
	prog := make([]ins, len(lines))
	for i, words := range lines {
		in := &prog[i]
		in.op = names[words[0]]
		vals := []*int64{&in.a, &in.b, &in.c}
		regs := []*bool{&in.ra, &in.rb, &in.rc}
		jump := in.op >= opJmp && in.op <= opJne
		for k, w := range words[1:] {
			switch {
			case jump && k == len(words)-2:
				*vals[k] = labels[w]
			case len(w) > 1 && w[0] == 'r' && w[1] >= '0' && w[1] <= '9':
				*vals[k], _ = strconv.ParseInt(w[1:], 10, 64)
				*regs[k] = true
			default:
				*vals[k], _ = strconv.ParseInt(w, 10, 64)
			}
		}
	}
	return prog
}

func main() {
	n, _ := strconv.ParseInt(os.Args[1], 10, 64)
	text, err := os.ReadFile("program.vm")
	if err != nil {
		panic(err)
	}
	prog := assemble(string(text))
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()

	var r [16]int64
	var mem []int64
	for pc := 0; ; {
		in := &prog[pc]
		pc++
		b, c := in.b, in.c
		if in.rb {
			b = r[b]
		}
		if in.rc {
			c = r[c]
		}
		switch in.op {
		case opMov:
			r[in.a] = b
		case opAdd:
			r[in.a] = r[in.b] + c
		case opSub:
			r[in.a] = r[in.b] - c
		case opMul:
			r[in.a] = r[in.b] * c
		case opDiv:
			r[in.a] = r[in.b] / c
		case opMod:
			r[in.a] = r[in.b] % c
		case opAnd:
			r[in.a] = r[in.b] & c
		case opXor:
			r[in.a] = r[in.b] ^ c
		case opShr:
			r[in.a] = r[in.b] >> uint64(c)
		case opLd:
			r[in.a] = mem[r[in.b]]
		case opSt:
			mem[r[in.a]] = b
		case opAlloc:
			size := in.a
			if in.ra {
				size = r[size]
			}
			mem = make([]int64, size)
		case opJmp:
			pc = int(in.a)
		case opJlt:
			if r[in.a] < b {
				pc = int(c)
			}
		case opJge:
			if r[in.a] >= b {
				pc = int(c)
			}
		case opJeq:
			if r[in.a] == b {
				pc = int(c)
			}
		case opJne:
			if r[in.a] != b {
				pc = int(c)
			}
		case opArg:
			r[in.a] = n
		case opOut:
			v := in.a
			if in.ra {
				v = r[v]
			}
			fmt.Fprintln(out, v)
		case opHalt:
			return
		}
	}
}
