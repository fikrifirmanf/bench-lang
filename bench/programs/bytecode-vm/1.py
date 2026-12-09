import sys

# Opcodes, numbered so the commonest come first in the dispatch chain below.
(JMP, ADD, JGE, LD, JNE, JEQ, JLT, MOV, ST, AND, MUL, MOD, SHR, XOR, SUB, DIV, OUT, ALLOC, ARG, HALT) = range(20)
NAMES = {
    "jmp": JMP, "add": ADD, "jge": JGE, "ld": LD, "jne": JNE, "jeq": JEQ, "jlt": JLT, "mov": MOV, "st": ST,
    "and": AND, "mul": MUL, "mod": MOD, "shr": SHR, "xor": XOR, "sub": SUB, "div": DIV, "out": OUT,
    "alloc": ALLOC, "arg": ARG, "halt": HALT,
}
JUMPS = {JMP, JGE, JNE, JEQ, JLT}


def assemble(text):
    """Text to a list of [op, a, a_is_reg, b, b_is_reg, c, c_is_reg]; labels become instruction indexes."""
    lines = []
    labels = {}
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].split()
        if not line:
            continue
        if len(line) == 1 and line[0].endswith(":"):
            labels[line[0][:-1]] = len(lines)
            continue
        lines.append(line)
    program = []
    for words in lines:
        op = NAMES[words[0]]
        fields = [op]
        for k, word in enumerate(words[1:]):
            is_last = k == len(words) - 2
            if op in JUMPS and is_last:
                fields += [labels[word], False]
            elif word[0] == "r" and word[1:].isdigit():
                fields += [int(word[1:]), True]
            else:
                fields += [int(word), False]
        fields += [0, False] * ((7 - len(fields)) // 2)
        program.append(fields)
    return program


def run(program, n):
    regs = [0] * 16
    mem = []
    out = []
    pc = 0
    while True:
        op, a, ar, b, br, c, cr = program[pc]
        pc += 1
        if op == JMP:
            pc = a
        elif op == ADD:
            regs[a] = regs[b] + (regs[c] if cr else c)
        elif op == JGE:
            if regs[a] >= (regs[b] if br else b):
                pc = c
        elif op == LD:
            regs[a] = mem[regs[b]]
        elif op == JNE:
            if regs[a] != (regs[b] if br else b):
                pc = c
        elif op == JEQ:
            if regs[a] == (regs[b] if br else b):
                pc = c
        elif op == JLT:
            if regs[a] < (regs[b] if br else b):
                pc = c
        elif op == MOV:
            regs[a] = regs[b] if br else b
        elif op == ST:
            mem[regs[a]] = regs[b] if br else b
        elif op == AND:
            regs[a] = regs[b] & (regs[c] if cr else c)
        elif op == MUL:
            regs[a] = regs[b] * (regs[c] if cr else c)
        elif op == MOD:
            regs[a] = regs[b] % (regs[c] if cr else c)
        elif op == SHR:
            regs[a] = regs[b] >> (regs[c] if cr else c)
        elif op == XOR:
            regs[a] = regs[b] ^ (regs[c] if cr else c)
        elif op == SUB:
            regs[a] = regs[b] - (regs[c] if cr else c)
        elif op == DIV:
            regs[a] = regs[b] // (regs[c] if cr else c)
        elif op == OUT:
            out.append(str(regs[a] if ar else a))
        elif op == ALLOC:
            mem = [0] * (regs[a] if ar else a)
        elif op == ARG:
            regs[a] = n
        else:
            return out


def main():
    with open("program.vm") as f:
        program = assemble(f.read())
    print("\n".join(run(program, int(sys.argv[1]))))


if __name__ == "__main__":
    main()
