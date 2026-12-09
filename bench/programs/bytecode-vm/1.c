// bytecode-vm: assemble program.vm into an array of decoded instructions, then run a switch dispatch loop.
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MOV, ADD, SUB, MUL, DIV, MOD, AND, XOR, SHR, LD, ST, ALLOC, JMP, JLT, JGE, JEQ, JNE, ARG, OUT, HALT };
static const char *NAMES[] = {"mov", "add", "sub", "mul", "div", "mod", "and", "xor", "shr", "ld",
                              "st",  "alloc", "jmp", "jlt", "jge", "jeq", "jne", "arg", "out", "halt"};

typedef struct {
    int op;
    int64_t a, b, c;   // register number, immediate or jump target
    char ra, rb, rc;   // 1 when the operand is a register
} Ins;

#define MAX_LINES 4096
#define MAX_TOKENS 5

static int is_jump(int op) { return op >= JMP && op <= JNE; }

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    int64_t n = atoll(argv[1]);
    FILE *f = fopen("program.vm", "r");
    if (!f) return 1;

    static char tokens[MAX_LINES][MAX_TOKENS][32];
    static int counts[MAX_LINES];
    static char labels[MAX_LINES][32];
    static int label_at[MAX_LINES];
    int lines = 0, nlabels = 0;
    char line[512];
    while (fgets(line, sizeof line, f)) {
        char *hash = strchr(line, '#');
        if (hash) *hash = 0;
        int count = 0;
        for (char *tok = strtok(line, " \t\r\n"); tok && count < MAX_TOKENS; tok = strtok(NULL, " \t\r\n"))
            snprintf(tokens[lines][count++], 32, "%s", tok);
        if (count == 0) continue;
        size_t len = strlen(tokens[lines][0]);
        if (count == 1 && tokens[lines][0][len - 1] == ':') {
            tokens[lines][0][len - 1] = 0;
            snprintf(labels[nlabels], 32, "%s", tokens[lines][0]);
            label_at[nlabels++] = lines;
            continue;
        }
        counts[lines++] = count;
    }
    fclose(f);

    Ins *prog = calloc(lines, sizeof(Ins));
    for (int i = 0; i < lines; i++) {
        Ins *in = &prog[i];
        in->op = -1;
        for (int k = 0; k <= HALT; k++)
            if (strcmp(tokens[i][0], NAMES[k]) == 0) in->op = k;
        if (in->op < 0) return 2;
        int64_t *val[3] = {&in->a, &in->b, &in->c};
        char *reg[3] = {&in->ra, &in->rb, &in->rc};
        for (int k = 1; k < counts[i]; k++) {
            const char *t = tokens[i][k];
            if (is_jump(in->op) && k == counts[i] - 1) {
                for (int l = 0; l < nlabels; l++)
                    if (strcmp(labels[l], t) == 0) *val[k - 1] = label_at[l];
            } else if (t[0] == 'r' && isdigit((unsigned char)t[1])) {
                *val[k - 1] = atoll(t + 1);
                *reg[k - 1] = 1;
            } else {
                *val[k - 1] = atoll(t);
            }
        }
    }

    int64_t r[16] = {0};
    int64_t *mem = NULL;
#define V(x) (in->r##x ? r[in->x] : in->x)
    for (int64_t pc = 0;;) {
        const Ins *in = &prog[pc++];
        switch (in->op) {
        case MOV: r[in->a] = V(b); break;
        case ADD: r[in->a] = r[in->b] + V(c); break;
        case SUB: r[in->a] = r[in->b] - V(c); break;
        case MUL: r[in->a] = r[in->b] * V(c); break;
        case DIV: r[in->a] = r[in->b] / V(c); break;
        case MOD: r[in->a] = r[in->b] % V(c); break;
        case AND: r[in->a] = r[in->b] & V(c); break;
        case XOR: r[in->a] = r[in->b] ^ V(c); break;
        case SHR: r[in->a] = r[in->b] >> V(c); break;
        case LD: r[in->a] = mem[r[in->b]]; break;
        case ST: mem[r[in->a]] = V(b); break;
        case ALLOC: free(mem); mem = calloc((size_t)V(a), sizeof(int64_t)); break;
        case JMP: pc = in->a; break;
        case JLT: if (r[in->a] < V(b)) pc = in->c; break;
        case JGE: if (r[in->a] >= V(b)) pc = in->c; break;
        case JEQ: if (r[in->a] == V(b)) pc = in->c; break;
        case JNE: if (r[in->a] != V(b)) pc = in->c; break;
        case ARG: r[in->a] = n; break;
        case OUT: printf("%lld\n", (long long)V(a)); break;
        case HALT: return 0;
        }
    }
}
