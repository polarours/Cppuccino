# Content Audit

This is an inventory of the English concept and pitfall articles. It is
not a claim that every unreviewed article is wrong; it is a queue for
the depth pass.

## How to read it

- `verified` — has a reproducible check. The Failure Atlas is the first
  verified set; a normal article reaches this state only when its code
  and claims are covered by `tools/verify_failure_claims.py` or another
  CI check.
- `needs-fix` — a known contradiction or misleading explanation.
- `unreviewed` — not yet checked against the standard, a compiler, and
  a sanitizer.
- `short` — under 300 prose words.
- `no-std-ref` — no cppreference or standard-clause reference.
- `few-code` — fewer than two C++ blocks.
- `catalog` — a design-pattern entry, useful as a catalogue but not by
  itself a deep article.

## Snapshot

- 108 English documents
- 1 verified, 35 priority P0
- 21 short, 106 without a standard reference

## Inventory

| Document | Kind | Status | Words | Code | Refs | Gaps | Priority |
|---|---|---|---:|---:|---:|---|---|
| `docs/en/abstract-factory-pattern.md` | concept | unreviewed | 374 | 15 | 0 | no-std-ref, catalog | P1 |
| `docs/en/active-record-pattern.md` | concept | unreviewed | 257 | 2 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/adapter-pattern.md` | concept | unreviewed | 289 | 15 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/auto-decltype-and-decltype-auto.md` | concept | unreviewed | 857 | 16 | 0 | no-std-ref | P2 |
| `docs/en/balking-pattern.md` | concept | unreviewed | 315 | 3 | 0 | no-std-ref, catalog | P1 |
| `docs/en/bridge-pattern.md` | concept | unreviewed | 319 | 14 | 0 | no-std-ref, catalog | P1 |
| `docs/en/builder-pattern.md` | concept | unreviewed | 340 | 15 | 0 | no-std-ref, catalog | P1 |
| `docs/en/chain-of-responsibility-pattern.md` | concept | unreviewed | 325 | 14 | 0 | no-std-ref, catalog | P1 |
| `docs/en/chat-server-api.md` | concept | unreviewed | 553 | 2 | 0 | no-std-ref | P2 |
| `docs/en/cmake-and-build-systems.md` | concept | unreviewed | 334 | 0 | 0 | no-std-ref, few-code | P2 |
| `docs/en/command-pattern.md` | concept | unreviewed | 377 | 19 | 0 | no-std-ref, catalog | P1 |
| `docs/en/composite-pattern.md` | concept | unreviewed | 305 | 14 | 0 | no-std-ref, catalog | P1 |
| `docs/en/connection-pool-api.md` | concept | unreviewed | 426 | 1 | 0 | no-std-ref, few-code | P2 |
| `docs/en/copy-elision-and-prvalue-materialization.md` | concept | unreviewed | 1001 | 6 | 0 | no-std-ref | P0 |
| `docs/en/coroutines-lifetime-and-suspension-points.md` | concept | unreviewed | 1162 | 4 | 0 | no-std-ref | P0 |
| `docs/en/cpp-memory-model-and-atomics-basics.md` | concept | unreviewed | 1033 | 7 | 0 | no-std-ref | P0 |
| `docs/en/cpp20-concepts.md` | concept | unreviewed | 370 | 9 | 0 | no-std-ref | P2 |
| `docs/en/cqrs-pattern.md` | concept | unreviewed | 536 | 3 | 0 | no-std-ref, catalog | P1 |
| `docs/en/decorator-pattern.md` | concept | unreviewed | 282 | 15 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/delegation-pattern.md` | concept | unreviewed | 332 | 2 | 0 | no-std-ref, catalog | P1 |
| `docs/en/double-dispatch.md` | concept | unreviewed | 533 | 16 | 0 | no-std-ref | P2 |
| `docs/en/event-sourcing-pattern.md` | concept | unreviewed | 305 | 3 | 0 | no-std-ref, catalog | P1 |
| `docs/en/facade-pattern.md` | concept | unreviewed | 288 | 13 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/factory-method-pattern.md` | concept | unreviewed | 291 | 3 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/failure-atlas.md` | concept | verified | 1010 | 16 | 0 | no-std-ref | P2 |
| `docs/en/flyweight-pattern.md` | concept | unreviewed | 376 | 15 | 0 | no-std-ref, catalog | P1 |
| `docs/en/from-value-categories-to-reference-binding.md` | concept | unreviewed | 1938 | 29 | 0 | no-std-ref | P0 |
| `docs/en/glossary.md` | concept | unreviewed | 1735 | 0 | 0 | no-std-ref, few-code | P2 |
| `docs/en/interpreter-pattern.md` | concept | unreviewed | 483 | 15 | 0 | no-std-ref, catalog | P1 |
| `docs/en/iterator-pattern.md` | concept | unreviewed | 329 | 16 | 0 | no-std-ref, catalog | P0 |
| `docs/en/lvalue-and-rvalue-references.md` | concept | unreviewed | 2240 | 19 | 0 | no-std-ref | P0 |
| `docs/en/lvalue-references.md` | concept | reviewed | 989 | 6 | 11 | — | P0 |
| `docs/en/mediator-pattern.md` | concept | unreviewed | 364 | 16 | 0 | no-std-ref, catalog | P1 |
| `docs/en/memento-pattern.md` | concept | unreviewed | 307 | 14 | 0 | no-std-ref, catalog | P1 |
| `docs/en/memory-pool-and-allocators.md` | concept | unreviewed | 320 | 3 | 0 | no-std-ref | P0 |
| `docs/en/mvc-pattern.md` | concept | unreviewed | 146 | 2 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/noexcept-and-move-operations.md` | concept | unreviewed | 993 | 7 | 0 | no-std-ref | P0 |
| `docs/en/null-object-pattern.md` | concept | unreviewed | 947 | 16 | 0 | no-std-ref, catalog | P1 |
| `docs/en/observer-pattern.md` | concept | unreviewed | 350 | 2 | 0 | no-std-ref, catalog | P1 |
| `docs/en/ownership-and-lifetime.md` | concept | unreviewed | 1426 | 10 | 0 | no-std-ref | P0 |
| `docs/en/ownership-starts-here.md` | concept | unreviewed | 855 | 7 | 0 | no-std-ref | P0 |
| `docs/en/pimpl-and-abi-stability.md` | concept | unreviewed | 978 | 7 | 0 | no-std-ref | P2 |
| `docs/en/prototype-pattern.md` | concept | unreviewed | 300 | 15 | 0 | no-std-ref, catalog | P1 |
| `docs/en/proxy-pattern.md` | concept | unreviewed | 315 | 17 | 0 | no-std-ref, catalog | P1 |
| `docs/en/raii-and-exception-safety.md` | concept | unreviewed | 1064 | 7 | 0 | no-std-ref | P0 |
| `docs/en/ranges-pattern.md` | concept | unreviewed | 453 | 2 | 0 | no-std-ref, catalog | P1 |
| `docs/en/reference-binding-rules.md` | concept | unreviewed | 300 | 13 | 0 | no-std-ref | P0 |
| `docs/en/repository-pattern.md` | concept | unreviewed | 107 | 3 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/rule-of-zero-three-five.md` | concept | unreviewed | 1048 | 4 | 0 | no-std-ref | P2 |
| `docs/en/rvalue-references.md` | concept | unreviewed | 268 | 13 | 0 | short, no-std-ref | P0 |
| `docs/en/service-locator-pattern.md` | concept | unreviewed | 342 | 4 | 0 | no-std-ref, catalog | P1 |
| `docs/en/simd-and-performance-optimization.md` | concept | unreviewed | 363 | 5 | 0 | no-std-ref | P2 |
| `docs/en/simple-db-api.md` | concept | unreviewed | 391 | 4 | 0 | no-std-ref | P2 |
| `docs/en/singleton-pattern.md` | concept | unreviewed | 361 | 2 | 0 | no-std-ref, catalog | P1 |
| `docs/en/specification-pattern.md` | concept | unreviewed | 297 | 14 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/state-pattern.md` | concept | unreviewed | 329 | 15 | 0 | no-std-ref, catalog | P1 |
| `docs/en/std-expected.md` | concept | unreviewed | 378 | 3 | 0 | no-std-ref | P2 |
| `docs/en/strategy-pattern.md` | concept | unreviewed | 344 | 2 | 0 | no-std-ref, catalog | P1 |
| `docs/en/task-scheduler-api.md` | concept | unreviewed | 453 | 4 | 0 | no-std-ref | P2 |
| `docs/en/template-instantiation-and-two-phase-lookup.md` | concept | unreviewed | 888 | 9 | 0 | no-std-ref | P2 |
| `docs/en/template-method-pattern.md` | concept | unreviewed | 364 | 13 | 0 | no-std-ref, catalog | P1 |
| `docs/en/testing-patterns.md` | concept | unreviewed | 425 | 6 | 0 | no-std-ref, catalog | P1 |
| `docs/en/the-true-semantics-of-const.md` | concept | unreviewed | 778 | 3 | 0 | no-std-ref | P0 |
| `docs/en/type-object-pattern.md` | concept | unreviewed | 329 | 2 | 0 | no-std-ref, catalog | P1 |
| `docs/en/undefined-behavior.md` | concept | unreviewed | 1503 | 7 | 0 | no-std-ref | P0 |
| `docs/en/understanding-forwarding-references-and-perfect-forwarding.md` | concept | unreviewed | 1113 | 10 | 0 | no-std-ref | P0 |
| `docs/en/understanding-the-cpp-object-model.md` | concept | unreviewed | 207 | 13 | 0 | short, no-std-ref | P0 |
| `docs/en/understanding-the-semantics-of-std::move.md` | concept | unreviewed | 626 | 4 | 0 | no-std-ref | P0 |
| `docs/en/unit-of-work-pattern.md` | concept | unreviewed | 235 | 4 | 0 | short, no-std-ref, catalog | P1 |
| `docs/en/virtual-dispatch-and-object-model.md` | concept | unreviewed | 1087 | 10 | 0 | no-std-ref | P0 |
| `docs/en/visitor-pattern.md` | concept | unreviewed | 325 | 15 | 0 | no-std-ref, catalog | P1 |
| `pitfalls/en/broken-double-checked-locking.md` | pitfall | unreviewed | 930 | 3 | 0 | no-std-ref | P2 |
| `pitfalls/en/const-correctness-pitfalls.md` | pitfall | reviewed | 676 | 3 | 9 | — | P0 |
| `pitfalls/en/const-object-move-trap.md` | pitfall | unreviewed | 355 | 7 | 0 | no-std-ref | P0 |
| `pitfalls/en/dangling-lambda-captures.md` | pitfall | unreviewed | 947 | 7 | 0 | no-std-ref | P2 |
| `pitfalls/en/dangling-pointer.md` | pitfall | unreviewed | 1588 | 9 | 0 | no-std-ref | P2 |
| `pitfalls/en/dangling-string-view.md` | pitfall | unreviewed | 1006 | 7 | 0 | no-std-ref | P0 |
| `pitfalls/en/data-race.md` | pitfall | unreviewed | 410 | 3 | 0 | no-std-ref | P0 |
| `pitfalls/en/deadlock.md` | pitfall | unreviewed | 338 | 2 | 0 | no-std-ref | P2 |
| `pitfalls/en/deleting-through-non-virtual-base.md` | pitfall | unreviewed | 941 | 5 | 0 | no-std-ref | P0 |
| `pitfalls/en/double-free.md` | pitfall | unreviewed | 489 | 3 | 0 | no-std-ref | P0 |
| `pitfalls/en/fold-expression-errors.md` | pitfall | unreviewed | 397 | 5 | 0 | no-std-ref | P2 |
| `pitfalls/en/implicit-conversions.md` | pitfall | unreviewed | 1283 | 20 | 0 | no-std-ref | P2 |
| `pitfalls/en/iterator-invalidation-pitfalls.md` | pitfall | unreviewed | 271 | 4 | 0 | short, no-std-ref | P0 |
| `pitfalls/en/iterator-invalidation.md` | pitfall | unreviewed | 1041 | 9 | 0 | no-std-ref | P0 |
| `pitfalls/en/livelock.md` | pitfall | unreviewed | 275 | 2 | 0 | short, no-std-ref | P1 |
| `pitfalls/en/macro-pitfalls.md` | pitfall | unreviewed | 84 | 4 | 0 | short, no-std-ref | P1 |
| `pitfalls/en/memory-fragmentation.md` | pitfall | unreviewed | 427 | 2 | 0 | no-std-ref | P2 |
| `pitfalls/en/memory-leak.md` | pitfall | unreviewed | 463 | 3 | 0 | no-std-ref | P2 |
| `pitfalls/en/memory-order-pitfalls.md` | pitfall | unreviewed | 97 | 2 | 0 | short, no-std-ref | P1 |
| `pitfalls/en/moving-from-const-object.md` | pitfall | unreviewed | 967 | 8 | 0 | no-std-ref | P0 |
| `pitfalls/en/narrowing-conversions.md` | pitfall | unreviewed | 77 | 2 | 0 | short, no-std-ref | P1 |
| `pitfalls/en/object-lifetime-and-destruction-order-pitfalls.md` | pitfall | unreviewed | 362 | 13 | 0 | no-std-ref | P0 |
| `pitfalls/en/object-slicing.md` | pitfall | unreviewed | 861 | 11 | 0 | no-std-ref | P2 |
| `pitfalls/en/priority-inversion.md` | pitfall | unreviewed | 348 | 2 | 0 | no-std-ref | P2 |
| `pitfalls/en/returning-reference-to-local-object.md` | pitfall | unreviewed | 882 | 13 | 0 | no-std-ref | P0 |
| `pitfalls/en/sfinae-misuse.md` | pitfall | unreviewed | 474 | 2 | 0 | no-std-ref | P2 |
| `pitfalls/en/signed-integer-overflow-assumptions.md` | pitfall | unreviewed | 1000 | 10 | 0 | no-std-ref | P2 |
| `pitfalls/en/stack-overflow.md` | pitfall | unreviewed | 505 | 3 | 0 | no-std-ref | P2 |
| `pitfalls/en/static-initialization-order-fiasco.md` | pitfall | unreviewed | 931 | 8 | 0 | no-std-ref | P2 |
| `pitfalls/en/template-deduction-pitfalls.md` | pitfall | unreviewed | 81 | 4 | 0 | short, no-std-ref | P1 |
| `pitfalls/en/template-specialization-pitfalls.md` | pitfall | unreviewed | 444 | 4 | 0 | no-std-ref | P2 |
| `pitfalls/en/the-myth-of-thread-safety.md` | pitfall | unreviewed | 282 | 10 | 0 | short, no-std-ref | P0 |
| `pitfalls/en/thread-leak.md` | pitfall | unreviewed | 308 | 4 | 0 | no-std-ref | P0 |
| `pitfalls/en/thread-safety-composition-fallacy.md` | pitfall | unreviewed | 249 | 7 | 0 | short, no-std-ref | P0 |
| `pitfalls/en/throwing-from-destructor.md` | pitfall | unreviewed | 979 | 5 | 0 | no-std-ref | P2 |
| `pitfalls/en/uninitialized-members.md` | pitfall | unreviewed | 116 | 2 | 0 | short, no-std-ref | P1 |
| `pitfalls/en/use-after-move.md` | pitfall | unreviewed | 104 | 2 | 0 | short, no-std-ref | P0 |

## Next pass

Start with `P0` rows, not with the largest count. For a P0 article,
add a standard clause, a minimal failing/repair example, a measured
sanitizer or compiler result, and an explicit trade-off. The Failure
Atlas is the format to imitate.

Regenerate this inventory with:

```bash
python3 tools/audit_content.py --write
```
