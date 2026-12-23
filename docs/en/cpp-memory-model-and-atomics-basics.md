# C++ Memory Model and Atomics Basics

C++ concurrency is governed by a language-level memory model, not by a
particular CPU's folklore. The model defines when two actions conflict, when
they form a data race, when one action happens before another, and what an
atomic load is allowed to observe. Correct code must be justified in those
terms; "it works on x86" is not a proof.

## What the memory model actually specifies

Two actions **conflict** when one modifies a memory location and the other
reads or modifies that same location. A program contains a **data race** when
it has two potentially concurrent conflicting actions, at least one is not
atomic, and neither happens before the other. A data race means the program's
behavior is undefined; there is no "usually fine" execution.

The model has several distinct relations:

- **sequenced-before** orders evaluations within one thread.
- **synchronizes-with** connects a release operation to an acquire operation
  that observes its value.
- **happens-before** is the transitive ordering used to prove that a read and
  a conflicting write cannot be concurrent. A release store and an acquire load
  that reads it create a synchronization edge.
- **modification order** is a total order over the modifications of each
  individual atomic object. It is not one global order for all atomics.

`[intro.races]` defines the race and visibility rules; `[atomics.order]` defines
the ordering constraints for atomic operations. The standard describes
requirements, not a particular compiler fence or CPU instruction.

## Data races and the happens-before proof

`std::atomic<T>` makes operations on one object indivisible, but it does not
turn unrelated ordinary variables into synchronized data. Atomicity protects
the atomic object; visibility of other memory needs an ordering edge.

```cpp
#include <atomic>
#include <iostream>
#include <thread>

std::atomic<bool> ready{false};
int payload = 0;

void producer() {
    payload = 42;
    ready.store(true, std::memory_order_release);
}

void consumer() {
    while (!ready.load(std::memory_order_acquire)) {
        std::this_thread::yield();
    }
    std::cout << payload << '\n';
}

int main() {
    std::thread p(producer);
    std::thread c(consumer);
    p.join();
    c.join();
}
```

This is a safe publication pattern:

1. `payload = 42` is sequenced-before the release store.
2. A consumer that reads `true` from `ready` with an acquire load synchronizes
   with that release store.
3. The write to `payload` therefore happens before the consumer's read; the
   read and write are not a data race.

If the producer and consumer use `memory_order_relaxed` for `ready` instead,
the compiler and CPU may make the store visible without making `payload`
visible. There is no release/acquire edge, so `payload` is not protected. On a
particular machine the program may print `42` many times and still be wrong;
on another architecture, compiler, or optimization level it may print `0` or
do worse.

Atomicity is not the same as being lock-free. `std::atomic<T>` may use an
internal lock for a type that is too large or not available as a native atomic.
Use `std::atomic<T>::is_always_lock_free` for a compile-time check and
`is_lock_free()` for the runtime property before calling a path "lock-free".

## Memory orders without folklore

| Order | Meaning | Typical use |
|---|---|---|
| `relaxed` | Atomicity and per-object modification order; no cross-thread synchronization edge | Independent statistics, sequence numbers where stale observations are allowed |
| `release` | A store (or RMW) makes earlier side effects visible to an acquire that reads its value | Publisher releasing a completed object |
| `acquire` | A load (or RMW) that reads a release value orders later operations after the synchronization | Subscriber reading the published object |
| `acq_rel` | Both acquire and release on an RMW operation | A queue/stack operation that consumes and publishes |
| `seq_cst` | Acquire/release plus a single total order over all sequentially consistent operations, consistent with happens-before | Correctness baseline and algorithms needing a global order |

These orders are not interchangeable labels for "how slow the instruction
is". `release` and `acquire` are meaningful only as a matching pair on an
atomic object (or through a valid fence, which is harder to review).
`seq_cst` is the easiest starting point, but it is not automatically slower on
every architecture; measure before relaxing it.

`memory_order_relaxed` still has a modification order for the atomic object,
so an atomic `fetch_add` is not a torn read-modify-write. It merely provides no
synchronization edge for surrounding ordinary memory. A relaxed counter is a
good example when only its final atomic value matters; a relaxed flag used as
a publication signal is not.

## Publication and object lifetime

The release/acquire example above publishes an `int`, which has static storage
duration. Publishing a pointer has an additional hazard: the pointer does not
own the pointed-to object. A consumer may observe the pointer after the
producer has destroyed the object, producing use-after-free even though the
pointer load itself is atomic.

Use one of these lifetime designs:

- keep the object alive for the lifetime of every reader (for example, static
  or arena storage with an explicit shutdown boundary);
- transfer shared ownership with a reference-counted object and publish it
  through a synchronized mechanism (C++20 also provides
  `std::atomic<std::shared_ptr<T>>`);
- use an epoch/reclamation protocol, or a mutex, when the ownership protocol
  is more complex than a local proof can support.

Atomic pointer operations do not provide automatic reference counting. If the
lifetime rule is not explicit in the API, the publication is incomplete.
`std::shared_ptr` also needs synchronization for the pointer slot itself when
it can be reassigned concurrently; atomic shared-pointer operations handle that
case, while ordinary `shared_ptr` assignment does not.

## RMW, CAS, and composite invariants

Read-modify-write operations (`fetch_add`, `fetch_sub`, `exchange`,
`compare_exchange_weak/strong`) are indivisible with respect to competing
operations on the same atomic object. A compare-exchange loop must be written
for spurious failure and competing updates:

```cpp
#include <atomic>
#include <iostream>
#include <thread>
#include <vector>

std::atomic<int> value{0};

void increment_if_even() {
    int expected = value.load(std::memory_order_relaxed);
    while ((expected % 2) == 0) {
        if (value.compare_exchange_weak(
                expected, expected + 1,
                std::memory_order_acq_rel,
                std::memory_order_relaxed)) {
            return;
        }
        // On failure, compare_exchange_weak writes the observed value to expected.
    }
}

int main() {
    std::vector<std::thread> threads;
    for (int i = 0; i < 8; ++i) {
        threads.emplace_back(increment_if_even);
    }
    for (auto& thread : threads) {
        thread.join();
    }
    std::cout << value.load(std::memory_order_relaxed) << '\n';
}
```

Key points:

1. `compare_exchange_weak` may fail even when the value still equals
   `expected`; a loop is part of the contract.
2. The failure memory order must not be stronger than the success order (and
   cannot be `release` or `acq_rel`).
3. The loop must terminate under contention and must not retry with a stale
   `expected`.

An atomic operation protects one memory location, not a multi-field
invariant. If two fields must change together, an atomic per-field counter is
not a substitute for a lock or a carefully specified lock-free protocol. A
version counter can help detect concurrent changes, but it does not make an
arbitrary pair of updates atomic. For many programs a mutex is the correct
engineering choice: it is easier to review, easier to test, and often fast
enough under real contention.

## Fences, volatile, and architecture myths

`std::atomic_thread_fence` can impose ordering without attaching an order to a
particular store or load, but fence-based proofs require care about which
atomic operations synchronize with the fence. Prefer operation-associated
orders (`store(..., release)`, `load(..., acquire)`) unless a fence is
required by a measured design.

`volatile` is for special memory semantics such as memory-mapped I/O. It is
not a synchronization primitive, does not make a data race defined, and must
not replace `std::atomic` or a mutex. Likewise, "x86 is strongly ordered" is a
statement about one implementation, not the C++ memory model. Compiler
reordering and a change of architecture can expose a design that was only
accidentally correct.

Use `memory_order_seq_cst` as a correctness baseline when first implementing
a protocol. Relax only after writing down the happens-before argument and
testing the result; then benchmark the actual workload. A weaker order is an
optimization, not a shortcut for missing synchronization.

## Testing, review checklist, and references

ThreadSanitizer is useful for finding data races in exercised schedules, but a
clean TSan run is not a proof of the memory-order proof, and a stress test that
passes is not a proof either. Layer the evidence: model-level reasoning,
small focused tests, a deterministic or stress scheduler where practical, and
sanitizers. For C++ atomics, also check that the target type is lock-free if
the design depends on that property.

Before merging concurrent code, verify:

- [ ] Is every shared non-atomic access ordered by a happens-before edge?
- [ ] Does every release have a matching acquire that actually reads its value?
- [ ] Is `relaxed` used only where no cross-thread ordering is required?
- [ ] Does pointer publication define object lifetime, not just pointer atomicity?
- [ ] Are CAS failure paths, spurious failures, and ABA hazards handled?
- [ ] Is `volatile` absent as a synchronization substitute?
- [ ] Is there a simpler mutex-based design that would be clearer?
- [ ] Have the claims been checked with a compiler, a sanitizer, and a
      realistic workload rather than architecture folklore?

References:

- [Memory model](https://en.cppreference.com/w/cpp/language/memory_model)
- [memory_order](https://en.cppreference.com/w/cpp/atomic/memory_order)
- [std::atomic](https://en.cppreference.com/w/cpp/atomic/atomic)
- [Thread support library](https://en.cppreference.com/w/cpp/thread)
- Standard clauses: `[intro.races]`, `[atomics.order]`,
  `[atomics.types.operations]`, `[atomics.fences]`, `[thread.threads]`,
  `[thread.mutex]`

## Summary

The C++ memory model is a proof system: conflict and data-race definitions,
sequenced-before, synchronizes-with, happens-before, and per-object
modification order. Atomics provide indivisibility and ordering hooks, not
automatic safety for surrounding data. State the proof, choose the weakest
order that satisfies it, account for object lifetime separately from pointer
atomicity, and prefer a mutex when the protocol is not locally provable.
