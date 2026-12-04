# Undefined Behavior

Undefined behavior (UB) is not "a wrong answer". It is a program state in which
the C++ standard imposes no requirements on the implementation. The program may
appear to work, crash, print nothing, or be optimized into something that no
longer resembles the source. The standard's definition is deliberately blunt:

> **undefined behavior**: behavior for which this document imposes no
> requirements.

That is stronger than "the result is unspecified". The standard does not merely
leave a value open; it places no obligation on the implementation at all.

## 1. UB, Unspecified, and Implementation-Defined Are Different

These terms are often mixed up, but they describe different contracts.

| Category | Is the program valid? | What the implementation may do | Example |
|---|---|---|---|
| Undefined behavior | No; the standard imposes no requirements | Anything, including a trap, wrong value, or optimization based on the assumption that this path is unreachable | Signed overflow, out-of-bounds access, use after free |
| Unspecified behavior | Yes | Choose any allowed behavior; it need not document the choice and need not be consistent | Some evaluation-order details |
| Implementation-defined behavior | Yes | Choose a behavior and document it | The size of `int`; whether `char` is signed |
| Ill-formed program | No; a diagnostic is required (with limited exceptions) | Reject the program, possibly after a diagnostic | A type error that the compiler can see |

The practical difference matters:

- A program with UB is not a valid program with an unlucky result. The compiler
  is allowed to assume the UB path never executes.
- A program with unspecified behavior is still valid. The implementation may
  choose differently, but it cannot use the choice to break unrelated code.
- A program with implementation-defined behavior is valid and portable only if
  you account for the documented choice.

"UB can do anything" does not mean every UB is optimized into a disaster. Many
UBs are caught by a sanitizer, a warning, or a crash. The danger is that none of
those outcomes is guaranteed, and the behavior can change when the compiler,
flags, or surrounding code changes.

## 2. Why UB Exists

UB is not an accident of C++'s age. It is a trade-off between performance,
portability, and low-level control. Some operations are cheap on one machine and
expensive or impossible to define uniformly on another; some optimizations are
only valid if the compiler may assume the program never enters a broken state.

The important optimization rule is:

> If executing a path would cause UB, the compiler may assume that path is never
> taken.

This is not a license to miscompile a valid program. It is a license to remove
checks that only protect a path the language says cannot happen.

### A measured example: the guard is too late

Consider two functions that try to detect overflow:

```cpp
#include <climits>

int checked_add(int x) {
    int y = x + 1; // UB when x == INT_MAX
    if (y < x) return 0; // too late: the overflow already happened
    return y;
}

int guarded_add(int x) {
    if (x == INT_MAX) return 0;
    return x + 1;
}
```

`checked_add` computes `x + 1` first. When `x == INT_MAX`, that addition is
undefined behavior, so the compiler may assume it never overflows. Under that
assumption, `y < x` is always false, and the guard can be removed. `guarded_add`
checks before the addition, so the check is meaningful and must remain.

On this repository's build machine, GCC 16.2.1 with `-std=c++20 -O2 -S` produces
this for `checked_add`:

```text
leal    1(%rdi), %eax
ret
```

There is no compare and no branch: the overflow guard is gone. `guarded_add`
retains a compare against `INT_MAX`. The exact instructions vary by compiler and
version; the point is the permission, not this particular assembly.

This is why "check after the operation" is not a safety strategy. The check must
happen before the operation that would be UB.

## 3. Common Forms of UB

### 3.1 Use After Free

Accessing an object after its lifetime has ended is undefined:

```cpp
int* p = new int(1024);
delete p;
std::cout << *p << '\n'; // UB: p is an invalid pointer value
```

`delete` does not set the pointer to null. After the delete, `p` is an invalid
pointer value; dereferencing it, passing it to `delete` again, or treating it as
a live object is not allowed. Use `std::unique_ptr` so the release is tied to a
single owner, and do not keep a raw pointer past the owner's lifetime.

AddressSanitizer reports this as `heap-use-after-free`. The repository's
[Failure Atlas](failure-atlas.md) reproduces the failure and the fix with a real
sanitizer run.

### 3.2 Out-of-Bounds Access

The subscript operator on a raw array or `std::vector` does not check bounds:

```cpp
int arr[10]{};
arr[10] = 42; // UB: one past the end
```

For `std::vector`, `operator[]` is also unchecked; `at()` performs a bounds check
and throws `std::out_of_range`. A checked access is not free, but it turns an
undefined memory write into a defined failure.

AddressSanitizer reports this as a stack-buffer-overflow or heap-buffer-overflow,
depending on where the array lives.

### 3.3 Reading an Uninitialized Object

Reading an indeterminate `int` is undefined:

```cpp
int x;
std::cout << x << '\n'; // UB
```

The compiler is allowed to assume that a value read from an object is valid for
its type. Initializing with `int x{};` or `int x = 0;` removes the problem.
UndefinedBehaviorSanitizer may not catch every uninitialized read;
MemorySanitizer (Clang) or Valgrind are better suited to that class of bug.
Compiler warnings such as `-Wuninitialized` and `-Wmaybe-uninitialized` are also
useful, but they are not a proof.

### 3.4 Signed Integer Overflow

Signed overflow is undefined; unsigned arithmetic is defined modulo
2<sup>N</sup>:

```cpp
#include <climits>

int x = INT_MAX;
x = x + 1; // UB
```

The compiler may assume signed arithmetic does not overflow. That assumption
supports transformations such as simplifying comparisons and loop conditions.
Use a wider type, a checked-arithmetic helper, or an explicit precondition; do
not rely on wrap-around for signed integers.

### 3.5 Other Common Cases

The same "no requirements" rule applies to:

- Dereferencing a null pointer.
- Integer division by zero.
- Shifting by a negative count or by a count greater than or equal to the
  width of the promoted left operand.
- A data race on a non-atomic object.
- Accessing an object through a pointer of an unrelated type in violation of
  the aliasing rules.
- Returning a reference or pointer to a local object and using it after the
  function returns.

Each of these has a legitimate alternative: check before the operation, use a
container with checked access, use `std::atomic` or a mutex, use `std::memcpy`
or `std::bit_cast` for object representation, and return by value or transfer
ownership explicitly.

## 4. Finding UB

No single tool proves that a program is free of UB. Use several layers.

### Compiler warnings

Start with a broad warning set:

```bash
g++ -std=c++20 -Wall -Wextra -Wpedantic -Wconversion -Wshadow ...
```

Warnings are cheap and catch real mistakes, but they are not a complete static
analysis. A clean warning build is evidence, not proof.

### Static analysis

Clang-Tidy and Cppcheck can find patterns that a compiler does not diagnose.
They work from source and configuration, and they can produce false positives;
treat their output as a review queue, not as a verdict. Clang-Tidy is not a
replacement for compiler warnings, and a "clean" run does not mean the program
has no UB.

### Sanitizers

AddressSanitizer (ASan), UndefinedBehaviorSanitizer (UBSan), ThreadSanitizer
(TSan), and MemorySanitizer (MSan) instrument the program and check specific
classes of errors at runtime. A typical local run is:

```bash
g++ -std=c++20 -g -O1 \
    -fsanitize=address,undefined \
    -fno-omit-frame-pointer \
    program.cpp -o program
./program
```

Use `-fno-sanitize-recover=all` when you want the first UBSan finding to stop
the process instead of printing and continuing. ASan and UBSan are fast enough
for tests, but they do not cover every UB; TSan is for races, and MSan is for
uninitialized reads. A sanitizer run that passes is not a proof of correctness.

The repository uses this approach in `tools/run_sanitizers.py`, and the
[Failure Atlas](failure-atlas.md) keeps a small set of claims reproducible in
CI. Those checks are deliberately narrow: they prove the specific examples, not
the absence of UB everywhere.

## 5. Designing UB Out

The strongest defense is to make invalid states hard to express.

- Use RAII and smart pointers for ownership; do not manually pair `new` and
  `delete` across branches.
- Prefer `std::vector` and `std::array`; use `at()` at boundaries where the
  index comes from outside.
- Initialize scalars with `{}` unless "uninitialized" is deliberate and proven
  safe.
- Use checked arithmetic or a wider type for sums and sizes.
- Use `std::atomic` or a mutex for shared mutable state; a data race is UB even
  if the value "looks correct" in a test.
- Put `assert` on programmer invariants, and validate external input with
  exceptions or error returns. `assert` is typically compiled out when
  `NDEBUG` is defined, so it must not be the only check on untrusted data.

A small corrected example:

```cpp
#include <cassert>
#include <stdexcept>
#include <vector>

class Buffer {
public:
    explicit Buffer(std::size_t size) : data_(size) {
        // The programmer guarantees a non-empty buffer.
        assert(size > 0);
    }

    void write(std::size_t at, int value) {
        if (at >= data_.size()) {
            // The index may come from outside: check it and say why.
            throw std::out_of_range("the write is past the end of the buffer");
        }
        data_[at] = value;
    }

private:
    std::vector<int> data_;
};
```

The earlier version of this example stored a fixed `int data_[64]` but accepted
any `size`, so a caller could pass `size = 100`, then write at index 80 and pass
the `at >= size_` check while still writing past the real array. Sizing the
vector from the constructor removes that mismatch. The bounds check is still
needed because `at` can come from outside.

## 6. Review Checklist

- Does any operation happen before its precondition is checked?
- Can an index or length come from outside without validation?
- Can a pointer outlive the object or owner it refers to?
- Is any shared mutable state accessed without synchronization?
- Is signed arithmetic allowed to overflow?
- Is an uninitialized scalar read?
- Do the tests run under at least one sanitizer, and do they exercise the
  boundary cases?

## 7. Summary

UB is a contract boundary, not a synonym for "bug". A program that triggers UB
leaves the guarantees of the language; a compiler may assume the UB path is
unreachable and optimize accordingly. The practical response is not to memorize
a list of traps, but to design interfaces that check preconditions before the
operation, keep lifetimes explicit, and use sanitizers and warnings as evidence
rather than as proof.

## Standard references

- `[defns.undefined]` — undefined behavior
- `[defns.unspecified]` — unspecified behavior
- `[defns.impl.defined]` — implementation-defined behavior
- `[basic.life]` — object lifetime
- `[basic.stc.dynamic.deallocation]` — deallocation and invalid pointer values
- `[expr.add]` — pointer arithmetic and array bounds
- `[dcl.init]` — initialization and indeterminate values
- `[expr.pre]` — mathematically undefined results
- `[expr.shift]` — shift constraints
- `[expr.mul]` — division and remainder
- [cppreference: undefined behavior](https://en.cppreference.com/w/cpp/language/ub)
- [cppreference: sanitizers](https://en.cppreference.com/w/cpp/language/sanitizers)

## See Also

- [Ownership and Lifetime](ownership-and-lifetime.md)
- [The True Semantics of `const`](the-true-semantics-of-const.md)
- [C++ Failure Atlas](failure-atlas.md)
- [Use After Move](../../pitfalls/en/use-after-move.md)
- [Uninitialized Members](../../pitfalls/en/uninitialized-members.md)
- [Signed Integer Overflow](../../pitfalls/en/signed-integer-overflow-assumptions.md)
- [undefined-behavior.cpp](../../examples/undefined-behavior.cpp)
