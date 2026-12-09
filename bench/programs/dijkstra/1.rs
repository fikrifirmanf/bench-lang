// dijkstra: fixed out-degree 5 adjacency arrays and std's BinaryHeap with lazy deletion.
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    let n: usize = std::env::args().nth(1).expect("n").parse().expect("n is a number");
    let mut target = vec![0u32; 5 * n];
    let mut weight = vec![0u32; 5 * n];
    let mut state: u64 = 42;
    let mut next = || {
        state = state * 48271 % 2147483647;
        state
    };
    let mut e = 0;
    for i in 0..n {
        target[e] = ((i + 1) % n) as u32;
        weight[e] = (1 + next() % 1000) as u32;
        e += 1;
        for _ in 0..4 {
            let t = (next() % n as u64) as u32;
            target[e] = t;
            weight[e] = (1 + next() % 1000) as u32;
            e += 1;
        }
    }

    let mut dist = vec![u64::MAX; n];
    let mut heap = BinaryHeap::new();
    dist[0] = 0;
    heap.push(Reverse((0u64, 0u32)));
    while let Some(Reverse((d, v))) = heap.pop() {
        if d > dist[v as usize] {
            continue;
        }
        let base = 5 * v as usize;
        for k in base..base + 5 {
            let nd = d + weight[k] as u64;
            let t = target[k] as usize;
            if nd < dist[t] {
                dist[t] = nd;
                heap.push(Reverse((nd, t as u32)));
            }
        }
    }

    let (mut reachable, mut total, mut longest, mut checksum) = (0u64, 0u64, 0u64, 0u64);
    for (v, &d) in dist.iter().enumerate() {
        if d == u64::MAX {
            continue;
        }
        reachable += 1;
        total += d;
        longest = longest.max(d);
        checksum = (checksum + d * (v as u64 % 1000 + 1)) % 1000000007;
    }
    println!("reachable {}\ntotal {}\nmax {}\nchecksum {}", reachable, total, longest, checksum);
}
