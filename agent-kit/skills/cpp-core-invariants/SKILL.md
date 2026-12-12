---
name: cpp-core-invariants
description: C++ lifetime, ownership, UB and ABI rules for agents.
version: 0.1.0
author: polarours (polarours), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [cpp, lifetime, ownership, undefined-behavior, abi]
    related_skills: [cpp-code-health, cpp-language-bridges, cpp-build-and-test]
---

# C++ Core Invariants

A decision checklist for writing or reviewing C++. It targets the parts that
are easy to get wrong when moving from another language: deterministic
lifetime, value semantics, move states, undefined behavior, template/ABI
boundaries and object identity.

This skill does not replace the standard or cppreference. It tells an agent
what to inspect before making a claim.

## When to Use

- Adding, changing or reviewing C++ classes, containers, callbacks or APIs.
- A design uses ownership, references, `unique_ptr`, `shared_ptr` or views.
- A change involves `std::move`, forwarding, copy elision or moved-from state.
- A failure could be UB, lifetime or ABI rather than a normal logic error.
- C++ code crosses into C or another language, or uses templates in a public
  header.

Don't use for:

- General syntax lookup; use cppreference.
- Pure performance tuning without a measured benchmark.
- A review that has no code or no stated ownership model.

## The invariants

### 1. Ownership and lifetime

Before changing a pointer, reference or handle, answer:

- Who owns the object?
- Which scope or owner destroys it?
- Who may borrow it, and for how long?
- Can the owner be reset, moved or destroyed while a borrow exists?
- Is the borrow `T&`, `const T&`, `T*`, `string_view`, `span` or an iterator?

A reference is a lifetime contract, not a non-null pointer. A view is not an
owner. A `shared_ptr` does not make every aliased raw pointer safe.

Destruction order matters: members are destroyed in reverse declaration order,
and local objects in reverse construction order. A callback that outlives its
captured state is a dangling reference even if the code compiles.

### 2. Copy, move and value categories

Distinguish:

- **lvalue**: has identity and can be named;
- **prvalue/xvalue**: value categories that describe expressions, not object
  lifetime;
- `std::move(x)` produces an xvalue; it does not destroy `x` and does not
  guarantee a move;
- a moved-from object is valid but its state is unspecified unless the type
  says otherwise.

For a resource-owning type, choose Rule of Zero, Five or an explicit deleted
copy. Do not add a destructor without considering copy/move operations.
Check self-move, moved-from reuse and exception paths.

### 3. Undefined behavior

When a claim says “this is safe,” identify the exact standard rule or the
compiler/sanitizer evidence. Common sources:

- reading an object outside its lifetime (UAF, dangling reference);
- out-of-bounds access, invalid iterator use or container invalidation;
- signed integer overflow and invalid shifts;
- strict aliasing and alignment violations;
- uninitialized reads (including uninitialized members);
- data races: two conflicting accesses without happens-before;
- missing return paths in non-void functions;
- `delete`/`free` mismatches and double destruction.

UB is not “works on my compiler.” A compiler may optimize based on the
assumption that UB never occurs. Treat sanitizer output as evidence for the
executed path, not a proof for every path.

### 4. References, views and containers

Check invalidation rules before storing an address:

- `vector`: reallocation invalidates all references, pointers and iterators;
  `reserve` must happen before taking a handle.
- `deque`: insertion at either end can invalidate iterators while references
  to existing elements may remain valid; arbitrary insert/erase invalidates
  more.
- `unordered_*`: rehash invalidates iterators, but references/pointers to
  elements generally remain valid.
- `string`/`string_view`: a view does not extend the owner's lifetime, and
  `data()` is not a promise of a trailing `'\0'`.

### 5. Polymorphism and object model

- Polymorphic deletion through a base pointer requires a virtual destructor.
- Copying a derived object into a base value slices it.
- Multiple inheritance and `dynamic_cast` need an explicit pointer/reference
  target; `dynamic_cast` on a value is not a thing.
- Public headers expose ABI: layout, inline functions, templates and standard
  library types across a binary boundary are compatibility decisions.

### 6. Exceptions and failure paths

- A destructor must not let an exception escape.
- `noexcept` is part of the function type and affects move selection.
- RAII should make partial construction and early return safe.
- When crossing a C ABI, exceptions must be translated into an explicit error
  channel; do not unwind through foreign frames.

### 7. Templates and ODR

- Template definitions needed at instantiation must be visible.
- Two-phase lookup separates dependent and non-dependent names.
- ODR violations (different definitions in different translation units) are
  undefined behavior, often without a diagnostic.
- `constexpr`, inline variables and explicit instantiations are ABI and
  linkage decisions, not decoration.

## Procedure

1. **State the ownership model.** Completion: every resource has an owner and
   a destruction point.
2. **Check the borrows.** Completion: every reference/view has a lifetime no
   longer than its owner.
3. **Check copy/move.** Completion: copy and move operations are intentional;
   moved-from use is not assumed.
4. **Check UB-sensitive operations.** Completion: bounds, arithmetic, shifts,
   aliasing, initialization and races have been considered.
5. **Check the boundary.** Completion: headers, ABI and cross-language
   exceptions are explicit.
6. **Verify with code.** Use [`cpp-code-health`](../cpp-code-health/SKILL.md)
   for compile/warning/sanitizer evidence. Completion: a claim of safety has
   a tool result or a standard citation behind it.

## Quick decision table

| Question | Wrong shortcut | Correct move |
|---|---|---|
| Who destroys this? | “It is a pointer, so it is fine.” | Name the owner and its scope. |
| Can I return a reference? | “The caller will be quick.” | Prove the referent outlives the return. |
| Is `std::move` a move? | “It moves the object.” | It casts to xvalue; check the type's move operation. |
| Is a data race just a stale read? | “It usually works.” | Conflicting accesses with no happens-before are UB. |
| Is `vector::reserve` safe? | “Capacity is reserved, so handles are stable.” | Reserve before taking handles; reallocation invalidates them. |
| Is a base-pointer delete safe? | “The destructor is obvious.” | Require a virtual destructor. |
| Is a C boundary just a function call? | “C is simple.” | ABI, ownership and exceptions are explicit contracts. |

## Pitfalls

- **Compile success is not lifetime safety.** A dangling reference compiles
  cleanly.
- **`const` is not immutability of the referent's lifetime.** A `const T&` can
  still dangle.
- **A moved-from object is not destroyed.** Do not read it unless the type's
  contract permits it.
- **`shared_ptr` is not a universal boundary type.** Ownership across a C ABI
  still needs an explicit protocol.
- **A sanitizer run is not a proof.** It only observes executed paths.
- **Do not “fix” UB by adding a null check.** A dangling pointer is not made
  valid by comparing it to null.

## References

- [Lifetime and UB checklist](references/lifetime-and-ub.md)
- Project articles: `docs/en/ownership-and-lifetime.md`,
  `docs/en/undefined-behavior.md`, `docs/en/rvalue-references.md`,
  `pitfalls/en/data-race.md`, `pitfalls/en/iterator-invalidation.md`.
