// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
// hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

//! Benchmarks of `analyze` on a short and a long text (`mise run rust:bench`).

use std::hint::black_box;

use criterion::{Criterion, criterion_group, criterion_main};

fn analyze(c: &mut Criterion) {
    let short = "It was the best of times, it was the worst of times.";
    let long = short.repeat(1_000);
    c.bench_function("analyze short", |b| {
        b.iter(|| hello_agentic_polyglot_core::analyze(black_box(short), 10));
    });
    c.bench_function("analyze long", |b| {
        b.iter(|| hello_agentic_polyglot_core::analyze(black_box(&long), 10));
    });
}

criterion_group!(benches, analyze);
criterion_main!(benches);
