// parallel-histogram, one scoped thread per CPU; available_parallelism reads the affinity mask on Linux.
fn histogram(start: u64, end: u64) -> [u64; 1024] {
    let mut count = [0u64; 1024];
    for i in start..end {
        let mut h = i + 1;
        for _ in 0..8 {
            h = ((h ^ (h >> 7)) * 48271) % 2147483647;
        }
        count[(h & 1023) as usize] += 1;
    }
    count
}

fn main() {
    let n: u64 = std::env::args().nth(1).expect("N").parse().expect("N is a number");
    let workers = std::thread::available_parallelism().map_or(1, |w| w.get()) as u64;
    let step = n.div_ceil(workers).max(1);
    let parts: Vec<[u64; 1024]> = std::thread::scope(|s| {
        let handles: Vec<_> = (0..workers)
            .map(|t| s.spawn(move || histogram((t * step).min(n), ((t + 1) * step).min(n))))
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).collect()
    });
    let mut count = [0u64; 1024];
    for part in &parts {
        for b in 0..1024 {
            count[b] += part[b];
        }
    }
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
