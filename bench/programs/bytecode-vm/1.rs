// bytecode-vm: assemble program.vm into a Vec of decoded instructions, then a match dispatch loop.
use std::collections::HashMap;
use std::io::Write;

#[derive(Clone, Copy, PartialEq)]
enum Op {
    Mov, Add, Sub, Mul, Div, Mod, And, Xor, Shr, Ld, St, Alloc, Jmp, Jlt, Jge, Jeq, Jne, Arg, Out, Halt,
}

#[derive(Clone, Copy)]
enum Val {
    Reg(usize),
    Imm(i64),
}

#[derive(Clone, Copy)]
struct Ins {
    op: Op,
    a: Val,
    b: Val,
    c: Val,
}

fn op_of(name: &str) -> Op {
    match name {
        "mov" => Op::Mov, "add" => Op::Add, "sub" => Op::Sub, "mul" => Op::Mul, "div" => Op::Div,
        "mod" => Op::Mod, "and" => Op::And, "xor" => Op::Xor, "shr" => Op::Shr, "ld" => Op::Ld,
        "st" => Op::St, "alloc" => Op::Alloc, "jmp" => Op::Jmp, "jlt" => Op::Jlt, "jge" => Op::Jge,
        "jeq" => Op::Jeq, "jne" => Op::Jne, "arg" => Op::Arg, "out" => Op::Out, "halt" => Op::Halt,
        other => panic!("unknown instruction {other}"),
    }
}

fn assemble(text: &str) -> Vec<Ins> {
    let mut lines: Vec<Vec<&str>> = Vec::new();
    let mut labels: HashMap<&str, i64> = HashMap::new();
    for raw in text.lines() {
        let code = raw.split('#').next().unwrap_or("");
        let words: Vec<&str> = code.split_whitespace().collect();
        if words.is_empty() {
            continue;
        }
        if words.len() == 1 && words[0].ends_with(':') {
            labels.insert(&words[0][..words[0].len() - 1], lines.len() as i64);
            continue;
        }
        lines.push(words);
    }
    lines
        .iter()
        .map(|words| {
            let op = op_of(words[0]);
            let jump = matches!(op, Op::Jmp | Op::Jlt | Op::Jge | Op::Jeq | Op::Jne);
            let mut vals = [Val::Imm(0); 3];
            for (k, w) in words[1..].iter().enumerate() {
                vals[k] = if jump && k == words.len() - 2 {
                    Val::Imm(labels[w])
                } else if w.len() > 1 && w.starts_with('r') && w.as_bytes()[1].is_ascii_digit() {
                    Val::Reg(w[1..].parse().unwrap())
                } else {
                    Val::Imm(w.parse().unwrap())
                };
            }
            Ins { op, a: vals[0], b: vals[1], c: vals[2] }
        })
        .collect()
}

fn reg(v: Val) -> usize {
    match v {
        Val::Reg(r) => r,
        Val::Imm(_) => panic!("expected a register"),
    }
}

fn main() {
    let n: i64 = std::env::args().nth(1).expect("N").parse().expect("N is a number");
    let text = std::fs::read_to_string("program.vm").expect("program.vm");
    let prog = assemble(&text);
    let stdout = std::io::stdout();
    let mut out = std::io::BufWriter::new(stdout.lock());

    let mut r = [0i64; 16];
    let mut mem: Vec<i64> = Vec::new();
    let mut pc = 0usize;
    loop {
        let ins = prog[pc];
        pc += 1;
        let get = |v: Val, r: &[i64; 16]| match v {
            Val::Reg(i) => r[i],
            Val::Imm(x) => x,
        };
        match ins.op {
            Op::Mov => r[reg(ins.a)] = get(ins.b, &r),
            Op::Add => r[reg(ins.a)] = r[reg(ins.b)] + get(ins.c, &r),
            Op::Sub => r[reg(ins.a)] = r[reg(ins.b)] - get(ins.c, &r),
            Op::Mul => r[reg(ins.a)] = r[reg(ins.b)] * get(ins.c, &r),
            Op::Div => r[reg(ins.a)] = r[reg(ins.b)] / get(ins.c, &r),
            Op::Mod => r[reg(ins.a)] = r[reg(ins.b)] % get(ins.c, &r),
            Op::And => r[reg(ins.a)] = r[reg(ins.b)] & get(ins.c, &r),
            Op::Xor => r[reg(ins.a)] = r[reg(ins.b)] ^ get(ins.c, &r),
            Op::Shr => r[reg(ins.a)] = r[reg(ins.b)] >> get(ins.c, &r),
            Op::Ld => r[reg(ins.a)] = mem[r[reg(ins.b)] as usize],
            Op::St => mem[r[reg(ins.a)] as usize] = get(ins.b, &r),
            Op::Alloc => mem = vec![0; get(ins.a, &r) as usize],
            Op::Jmp => pc = get(ins.a, &r) as usize,
            Op::Jlt => if r[reg(ins.a)] < get(ins.b, &r) { pc = get(ins.c, &r) as usize },
            Op::Jge => if r[reg(ins.a)] >= get(ins.b, &r) { pc = get(ins.c, &r) as usize },
            Op::Jeq => if r[reg(ins.a)] == get(ins.b, &r) { pc = get(ins.c, &r) as usize },
            Op::Jne => if r[reg(ins.a)] != get(ins.b, &r) { pc = get(ins.c, &r) as usize },
            Op::Arg => r[reg(ins.a)] = n,
            Op::Out => writeln!(out, "{}", get(ins.a, &r)).unwrap(),
            Op::Halt => return,
        }
    }
}
