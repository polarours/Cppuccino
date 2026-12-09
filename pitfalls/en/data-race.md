# Data Race

## 1. What a Data Race Is

A **data race** is a specific violation of the C++ memory model, not a vague
description of "threads doing things at the same time". It occurs when two
actions from different threads access the same memory location, at least one of
them is a write, and neither action happens-before the other. The program then
has **undefined behavior**.

The "at the same time" wording is misleading. The accesses do not need to
overlap in wall-clock time; they only need to be unordered by the memory model.
Two threads can touch the same variable seconds apart and still race if there is
no synchronization that establishes an order.

<div data-inline-lab data-src="../../../lab/race/" data-lang="en" data-camp-boss="challenge-en-boss-data-race" data-label="INTERACTIVE · DATA RACE"></div>

This is one of the most dangerous concurrency bugs because it can disappear
under a debugger, appear only on one CPU, or be introduced by an optimization
that was valid for the single-threaded program you thought you wrote.

## 2. The Broken Counter

```cpp
#include <thread>
#include <vector>

int counter = 0;

void worker() {
    for (int i = 0; i < 100'000; ++i) {
        ++counter;  // read-modify-write on a shared variable, no synchronization
    }
}

int main() {
    std::vector<std::thread> threads;
    for (int t = 0; t < 10; ++t)
        threads.emplace_back(worker);
    for (auto& th : threads)
        th.join();

    // Expected: counter == 1'000'000
    // Reality: often a smaller number, and formally undefined behavior
}
```

`++counter` is not one operation at the language level. It reads `counter`, adds
one, and writes the result back. Two threads can interleave those steps:

| Step | Thread A | Thread B | `counter` |
|---|---|---|---|
| 1 | read 5 | | 5 |
| 2 | | read 5 | 5 |
| 3 | write 6 | | 6 |
| 4 | | write 6 | 6 |

Both increments happened, but one update was lost. That explanation is useful
for intuition, but it is not the whole story. Because the program has a data
race, the compiler is allowed to assume that no other thread observes or
modifies `counter` in a conflicting way. It may keep the counter in a register,
merge iterations, or remove loads and stores. The standard does not promise a
"mostly correct" value; it imposes no requirements on the program's behavior.

That is why "it works on my machine" is not evidence for a racy program. The
program is already outside the language's guarantees.

## 3. Data Race Is Not the Same as Race Condition

The terms are related but not interchangeable.

| Term | Meaning | Example |
|---|---|---|
| Data race | A memory-model violation: conflicting accesses, at least one write, no happens-before | Two threads increment a plain `int` |
| Race condition | A timing-dependent correctness bug; the result depends on scheduling | Check-then-act on a queue, even if every individual operation is atomic |
| Benign data race | Not a thing in standard C++ | A racy flag that "seems to work" on one CPU |

A race condition can exist without a data race: two threads can use atomics
correctly and still make a logical mistake because the sequence of operations is
not atomic as a whole. Conversely, a data race is always undefined behavior,
even if the value that appears in a test looks plausible.

`volatile` does not fix a data race. It tells the compiler that a value may
change outside the program's visible control; it does not provide atomicity or
inter-thread ordering.

## 4. Fixes

### 4.1 `std::atomic` for one location

If the shared state is a single counter, flag, or pointer, an atomic object can
make each operation indivisible:

```cpp
#include <atomic>
#include <thread>
#include <vector>

std::atomic<int> counter{0};

void worker() {
    for (int i = 0; i < 100'000; ++i) {
        ++counter;  // atomic read-modify-write, well-defined
    }
}
```

`std::atomic<int>::operator++` is a read-modify-write with sequentially
consistent ordering by default. That is the easiest default to reason about. If
the counter is only a statistic and no other memory depends on its ordering,
`counter.fetch_add(1, std::memory_order_relaxed)` is sufficient for atomicity;
relaxed does **not** order surrounding memory operations, so do not use it to
publish data to another thread.

An atomic protects one object. It does not make a multi-object invariant
atomic.

### 4.2 A mutex for a compound invariant

Use a mutex when the operation must protect more than one value, or when the
invariant spans several steps:

```cpp
#include <mutex>

int counter = 0;
std::mutex mtx;

void worker() {
    for (int i = 0; i < 100'000; ++i) {
        std::lock_guard<std::mutex> lock(mtx);
        ++counter;
    }
}
```

The lock makes the read-modify-write a critical section. The unlock of one
`lock_guard` synchronizes with the next lock of the same mutex, so the protected
operations are ordered. This is slower than an atomic in the uncontended case,
but it is the right tool when two balances, a counter and a timestamp, or a
queue's size and storage must change together.

`std::shared_mutex` can help when readers vastly outnumber writers, but it is
not automatically faster; measure it and keep the critical section small.

### 4.3 Publish data with release/acquire

Atomicity alone is not enough when one thread publishes data for another. The
consumer must also see the writes that happened before the publication:

```cpp
#include <atomic>
#include <cassert>

std::atomic<bool> ready{false};
int data = 0;

void producer() {
    data = 42;
    ready.store(true, std::memory_order_release);
}

void consumer() {
    while (!ready.load(std::memory_order_acquire)) {
        // spin until the publication is visible
    }
    assert(data == 42);
}
```

The release store and the acquire load establish a happens-before edge: every
write before the release is visible to code after the acquire. The `data`
variable itself does not need to be atomic **if** all accesses are ordered by
this edge; the atomic flag is the synchronization point.

This pattern is easy to get subtly wrong. Prefer a mutex or a well-tested
concurrent container unless you have measured the need and can explain the
ordering.

## 5. Detecting Data Races

Run the relevant tests under ThreadSanitizer (TSan):

```bash
g++ -fsanitize=thread -g -O1 main.cpp -o main
./main
```

TSan instruments memory accesses and synchronization, then reports races it
observes, with stack traces for both accesses. It is much more reliable than
trying to reproduce a race by hand.

It is not a proof of absence. TSan only sees the executions it actually runs, so
a passing test can miss a rare schedule. It also cannot be combined with some
other sanitizers in the same build; use a separate TSan configuration. A clean
TSan run means "no race was observed in these executions", not "this code is
race-free".

The repository's [Failure Atlas](../../docs/en/failure-atlas.md) keeps a data
race example that is compiled and run under TSan in CI. The [Data Race
boss](/arcade/boss/data-race/) is the practice version.

## 6. Best Practices

1. **Minimize shared mutable state** — pass data by value or use thread-local
   storage where possible.
2. **Prefer `std::atomic`** for a single counter, flag, or pointer.
3. **Use `std::mutex`** for compound invariants and multi-step updates.
4. **Use release/acquire only when you can explain the happens-before edge**;
   default to sequentially consistent operations while learning.
5. **Run concurrency tests under TSan in CI**, and treat a clean run as evidence,
   not proof.
6. **Document ownership and sharing** — which thread owns which data, which
   objects are shared, and which lock protects them.
7. **Do not use `volatile` as a synchronization primitive**.

## 7. Review Checklist

- Do two threads access the same non-atomic object without a happens-before
  edge?
- Is at least one access a write?
- Does an atomic protect only one value while the real invariant spans several?
- Is a release/acquire edge actually established, or is only the flag atomic?
- Does a "fix" rely on a data race being benign on the current CPU?
- Is the test run under TSan, and does it exercise the concurrent path?

## Example

A runnable version of this topic:

- [pitfall-data-race.cpp](../../examples/pitfall-data-race.cpp)

## 8. Summary

- A data race is unordered conflicting access with at least one writer; it is
  undefined behavior, not an occasional wrong answer.
- A race condition is broader: it can exist even when every individual operation
  is atomic.
- Use `std::atomic` for one location and a mutex for a compound invariant.
- Release/acquire can publish data, but only with a correctly explained
  happens-before edge.
- TSan finds races in the executions it observes; it does not prove their
  absence.

## Standard references

- `[intro.races]` — data races, conflict, and happens-before
- `[atomics.order]` — memory order and atomic operations
- `[thread.mutex]` — mutex and lock semantics
- `[thread.thread.member]` — `join()` and thread completion
- [cppreference: data race](https://en.cppreference.com/w/cpp/language/memory_model)
- [cppreference: `std::atomic`](https://en.cppreference.com/w/cpp/atomic/atomic)
- [cppreference: memory order](https://en.cppreference.com/w/cpp/atomic/memory_order)
