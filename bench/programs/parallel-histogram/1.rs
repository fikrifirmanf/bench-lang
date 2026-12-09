// parallel-histogram, single thread.
fn histogram(start: u64, end: u64, count: &mut [u64; 1024]) {
    for i in start..end {
        let mut h = i + 1;
        for _ in 0..8 {
            h = ((h ^ (h >> 7)) * 48271) % 2147483647;
        }
        count[(h & 1023) as usize] += 1;
    }
}

fn main() {
    let n: u64 = std::env::args().nth(1).expect("N").parse().expect("N is a number");
    let mut count = [0u64; 1024];
    histogram(0, n, &mut count);
    let (mut top, mut low, mut checksum) = (0usize, 0usize, 0u64);
    for b in 0..1024 {
        if count[b] > count[top] {
            top = b;
        }
        if count[b] < count[low] {
            low = b;
        }
        checksum = (checksum * 31 + count[b]) % 1000000007;
    }
    println!("items {}\nmax {} {}\nmin {} {}\nchecksum {}", n, top, count[top], low, count[low], checksum);
}
