# RAII and Exception Safety

RAII (Resource Acquisition Is Initialization) binds a resource's lifetime to
the lifetime of an object. It is a language-level ownership technique, not a
naming convention and not merely a way to avoid leaks. A constructor acquires
or takes ownership; the destructor releases it on every normal scope exit and
during stack unwinding. Exception safety then becomes a property of types and
invariants instead of a collection of cleanup branches.

## What the language guarantees

RAII rests on deterministic destruction rules:

- An object with automatic storage duration is destroyed when its scope exits,
  including when the exit is caused by an exception.
- Objects in one scope are destroyed in reverse order of construction.
- If a constructor throws, already-constructed subobjects are destroyed
  automatically; the object itself is not considered constructed.
- Destruction during stack unwinding must not let another exception escape.
  If a destructor throws while another exception is active, `std::terminate`
  is called. Destructors are implicitly `noexcept(true)` unless a member's
  destructor can throw.

These rules do not promise cleanup on every kind of program termination.
`std::exit`, `std::abort`, and `_Exit` do not unwind automatic objects the way
a normal return or an exception does. RAII covers scope-based lifetime, not
process-kill semantics.

## The shape of a RAII owner

An owning type should acquire in its constructor, release in its destructor,
and make copy/move ownership explicit. A typical move-only file handle looks
like this:

```cpp
#include <cstdio>
#include <stdexcept>

class FileHandle {
public:
    explicit FileHandle(const char* path)
        : fp_(std::fopen(path, "w")) {
        if (!fp_) {
            throw std::runtime_error("fopen failed");
        }
    }

    ~FileHandle() noexcept {
        if (fp_) {
            std::fclose(fp_);
        }
    }

    FileHandle(const FileHandle&) = delete;
    FileHandle& operator=(const FileHandle&) = delete;

    FileHandle(FileHandle&& other) noexcept : fp_(other.fp_) {
        other.fp_ = nullptr;
    }

    FileHandle& operator=(FileHandle&& other) noexcept {
        if (this == &other) {
            return *this;
        }
        if (fp_) {
            std::fclose(fp_);
        }
        fp_ = other.fp_;
        other.fp_ = nullptr;
        return *this;
    }

    std::FILE* get() const noexcept { return fp_; }

private:
    std::FILE* fp_{};
};
```

The class is move-only because two owners must not both `fclose` the same
stream. The moved-from object remains valid and destructible, with a null
`fp_`. The destructor is best-effort: it ignores `std::fclose`'s return value.
If the caller needs to know whether flushing or closing failed, the type should
provide an explicit `close()` operation that reports the error before the
destructor performs the final cleanup.

Prefer a standard owner such as `std::unique_ptr` when it expresses the
ownership rule directly. Custom RAII is justified when the resource protocol
has extra semantics, not merely to avoid typing a deleter.

## Exception safety levels

Exception safety describes what an operation guarantees when it throws:

| Guarantee | After an exception | Typical consequence |
|---|---|---|
| Basic | No leaks; every object remains valid and satisfies its invariants | State may have changed, but the program can continue |
| Strong | The operation has no observable effect: it either succeeds fully or rolls back | Transactional update |
| No-throw | The operation does not throw | Destructors, swaps, low-level primitives |

RAII makes the basic guarantee structural: if acquisition succeeds, destruction
runs on every scope exit. It does **not** automatically provide the strong
guarantee. A partially applied mutation still needs a commit protocol.

The standard commit pattern builds the new state separately, then replaces the
old state with a non-throwing swap:

```cpp
#include <utility>
#include <vector>

class Buffer {
public:
    void replace_all(const std::vector<int>& src) {
        std::vector<int> tmp = src; // may throw; data_ is untouched
        data_.swap(tmp);             // no-throw with std::allocator
    }

private:
    std::vector<int> data_;
};
```

If copying into `tmp` throws, `data_` is unchanged. If the swap is
non-throwing, the replacement commits atomically with respect to
`replace_all`. The guarantee is conditional on the operations actually being
non-throwing; a custom allocator whose `swap` can throw would break this
argument. `std::vector::swap` is noexcept for the default allocator, but do not
assume that for every allocator-aware type.

## Ownership, borrowing, and standard RAII types

Use the narrowest ownership model that expresses the design:

- **Unique ownership:** `std::unique_ptr`, file-handle wrappers, and
  `std::lock_guard`/`std::scoped_lock`.
- **Shared ownership:** `std::shared_ptr` when lifetime is genuinely shared;
  use `std::weak_ptr` to break cycles and avoid retaining objects accidentally.
- **Borrowing:** references and non-owning pointers do not release anything.
  Borrowed values must not outlive their owner.

For C resources, wrap the raw handle immediately after acquisition with a
custom deleter. The wrapper must not leave a window in which an exception can
leak the raw handle:

```cpp
#include <memory>
#include <stdexcept>

extern "C" {
    struct CHandle { int fd; };
    // Stubs keep this snippet self-contained; a real project links its C library.
    CHandle* c_open() { return new CHandle{0}; }
    void c_close(CHandle* handle) { delete handle; }
}

using CHandlePtr = std::unique_ptr<CHandle, void (*)(CHandle*)>;

CHandlePtr make_handle() {
    CHandle* raw = c_open();
    if (!raw) {
        throw std::runtime_error("c_open failed");
    }
    return CHandlePtr(raw, &c_close);
}
```

Multiple resources should be acquired into independent RAII objects one after
another. If the Nth acquisition throws, the already-constructed objects are
destroyed and release resources 1 through N-1. This is safer than a handwritten
cleanup ladder with one `goto` or `if` per failure point.

## Destructors, `noexcept`, and failure reporting

A destructor is the last chance to release a resource. Throwing from it is
dangerous because another exception may already be unwinding the stack; two
simultaneously active exceptions call `std::terminate`. Keep destructors
effectively `noexcept` and move fallible reporting into an explicit API:

```cpp
class Socket {
public:
    // Explicit close can report a failure to the caller.
    void close() noexcept;
    // Destructor performs a best-effort cleanup only.
    ~Socket() noexcept;
};
```

This does not mean ignoring resource-release failures. It means deciding who
can handle them. A destructor can log or record a diagnostic, but a caller that
needs to react to `close` failure must call `close()` while the object is still
alive.

The same reasoning applies to locks and other scoped guards. A guard makes
unlock happen on normal return, early return, and exception paths. RAII does
not design the synchronization protocol; it guarantees that the release
operation is not skipped:

```cpp
#include <mutex>

std::mutex mutex;
int shared_value = 0;

void update() {
    std::lock_guard<std::mutex> guard(mutex);
    ++shared_value;
}
```

## Anti-patterns, testing, and review

Common ways to lose the guarantees:

- allocating with raw `new` in one function and deleting in another;
- manual `lock()`/`unlock()` around code that can throw;
- throwing destructors or destructors that silently swallow failures;
- two-phase initialization (`T obj; obj.init();`) that leaves a usable-looking
  object without its invariant;
- hidden shared ownership that keeps objects alive longer than intended.

A constructor should establish the class invariant by the time it returns
successfully, or throw. When construction is complex, use a static factory that
returns a fully formed object (or an explicit error wrapper) rather than a
separate `init()` step.

Test the contract, not just the happy path:

- force constructor and resource-acquisition failures;
- inject an exception after acquisition and before normal release;
- verify destructors run and resources are released on unwinding;
- run sanitizers for leaks and lifetime errors;
- check invariants after a failed strong-guarantee operation;
- verify moved-from owners are destructible and empty.

Use `std::unique_ptr`, `std::shared_ptr`, `std::lock_guard`,
`std::scoped_lock`, `std::vector`, `std::string`, and `std::jthread` (C++20)
before writing a custom wrapper. `std::jthread` requests cooperative stop and
joins on destruction; it is a good example of extending RAII to a lifetime
that requires a protocol.

## References and example

- [RAII — cppreference](https://en.cppreference.com/w/cpp/language/raii)
- [Destructors](https://en.cppreference.com/w/cpp/language/destructor)
- [Exceptions](https://en.cppreference.com/w/cpp/language/exceptions)
- [std::unique_ptr](https://en.cppreference.com/w/cpp/memory/unique_ptr)
- [std::lock_guard](https://en.cppreference.com/w/cpp/thread/lock_guard)
- [std::jthread](https://en.cppreference.com/w/cpp/thread/jthread)
- Standard clauses: `[basic.stc.auto]`, `[class.dtor]`, `[except.ctor]`,
  `[except.terminate]`, `[res.on.exception.handling]`, `[thread.jthread]`
- Runnable example:
  [raii-and-exception-safety.cpp](../../examples/raii-and-exception-safety.cpp)
- Related: [Ownership and Lifetime](ownership-and-lifetime.md),
  [Noexcept and Move Operations](noexcept-and-move-operations.md),
  [Undefined Behavior](undefined-behavior.md)

## Summary

RAII turns cleanup into a type-level guarantee: acquisition in a constructor,
release in a destructor, and explicit ownership transfer. It secures the basic
guarantee even when control flow leaves by exception, but the strong guarantee
still requires a commit/rollback design. Keep destructors non-throwing, report
recoverable failures through explicit APIs, and test failure paths rather than
assuming that "no crash" means "exception safe".
