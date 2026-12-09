// word-freq: a HashMap keyed by byte slices that borrow from the file buffer.
use std::collections::HashMap;
use std::io::Write;

fn is_space(c: u8) -> bool {
    matches!(c, b' ' | b'\t' | b'\n' | b'\r')
}

fn is_strip(c: u8) -> bool {
    matches!(c, b'.' | b',' | b';' | b':' | b'!' | b'?' | b'"' | b'(' | b')')
}

fn main() {
    let path = std::env::args().nth(1).expect("input file");
    let mut data = std::fs::read(path).expect("read input");
    data.make_ascii_lowercase(); // only A-Z change, which is exactly what the spec asks for
    let data = data;
    let mut counts: HashMap<&[u8], u64> = HashMap::with_capacity(1 << 16);
    let mut total: u64 = 0;
    for token in data.split(|&c| is_space(c)) {
        let mut start = 0;
        let mut end = token.len();
        while start < end && is_strip(token[start]) {
            start += 1;
        }
        while end > start && is_strip(token[end - 1]) {
            end -= 1;
        }
        if start == end {
            continue;
        }
        *counts.entry(&token[start..end]).or_insert(0) += 1;
        total += 1;
    }
    let mut entries: Vec<(&[u8], u64)> = counts.into_iter().collect();
    entries.sort_unstable_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(b.0)));
    let stdout = std::io::stdout();
    let mut out = std::io::BufWriter::new(stdout.lock());
    writeln!(out, "words {}\nunique {}", total, entries.len()).unwrap();
    for (word, count) in entries.iter().take(20) {
        write!(out, "{} ", count).unwrap();
        out.write_all(word).unwrap();
        out.write_all(b"\n").unwrap();
    }
}
