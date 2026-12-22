# Coroutines: Lifetime and Suspension Points

A C++20 coroutine is a function whose execution can suspend and later resume.
The standard defines the coroutine state, promise object, suspension and
resumption rules; implementations usually lower this to a state machine and a
frame. The central correctness question is not the syntax of `co_await`, but
which objects survive a suspension and who is responsible for destroying the
coroutine state.

## What a coroutine actually owns

A coroutine has a **coroutine state** containing the promise object, the
parameter copies, and the local state that must survive suspension. The
standard allows an implementation to allocate this state on the heap or
optimize it away when it can prove that no suspension escapes; source-level
reasoning should treat the state as potentially outliving the caller's stack
frame.

The promise type controls the coroutine's lifecycle. It must provide a
`get_return_object()` function and suspend points such as `initial_suspend`,
`final_suspend`, and `unhandled_exception`; the exact contract is in
`[dcl.fct.def.coroutine]`. A `std::coroutine_handle` is a non-owning handle to
that state. It does not destroy the state automatically.

A minimal lazy task makes the ownership visible:

```cpp
#include <coroutine>
#include <iostream>
#include <string>
#include <string_view>

struct Task {
    struct promise_type {
        Task get_return_object() {
            return Task{std::coroutine_handle<promise_type>::from_promise(*this)};
        }
        std::suspend_always initial_suspend() noexcept { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        void return_void() {}
        void unhandled_exception() { std::terminate(); }
    };

    std::coroutine_handle<promise_type> handle;
    explicit Task(std::coroutine_handle<promise_type> h) : handle(h) {}
    Task(Task&& other) noexcept : handle(other.handle) { other.handle = nullptr; }
    Task(const Task&) = delete;
    Task& operator=(const Task&) = delete;
    ~Task() { if (handle) handle.destroy(); }
    void resume() { handle.resume(); }
};

Task bad(std::string_view view) {
    co_await std::suspend_always{};
    std::cout << view << '\n';
}

Task good(std::string value) {
    co_await std::suspend_always{};
    std::cout << value << '\n';
}

int main() {
    Task t = good(std::string("this string is longer than SSO"));
    t.resume();  // start; suspends at co_await
    t.resume();  // resume; prints the owned string
}
```

`good` takes ownership of its parameter by value, so the string survives the
suspension. `bad` is deliberately not called: passing it a temporary
`std::string` would leave `view` pointing at storage destroyed at the end of
the full-expression, and the second resume would read invalid memory.

## Suspension is not a scope boundary

`co_await expr` is not guaranteed to suspend. The awaitable may be ready, or
`await_suspend` may return `false` to continue immediately. It may also resume
on a different thread later. Correct code must work on both paths. "This await
is usually fast" is not a lifetime argument.

A suspendable call also changes the meaning of ordinary local scope. A local
whose lifetime crosses `co_await` is part of the coroutine state; a reference
parameter, iterator, pointer, or view is still only a reference to something
else. The coroutine state does not extend the lifetime of objects outside it.

## Parameters and borrowed views

A by-value parameter is a copy inside the coroutine state (moved when
possible), so it remains alive until the coroutine state is destroyed. A
reference parameter and a view type such as `std::string_view`, `std::span`,
or an iterator are borrowing abstractions. They are safe only when the
underlying storage is guaranteed to outlive every resumption that accesses it.

The failure is easy to reproduce with AddressSanitizer. If `bad` is called as
`bad(std::string("a long temporary string"))`, the temporary string is
destroyed after the call expression; resuming the coroutine later accesses
freed storage and ASan reports `heap-use-after-free` inside the output
operation. The same issue occurs with a view over a stack buffer or a
container element that is erased while the coroutine is suspended.

Prefer by-value ownership for data needed after an await. If a borrowing API
is important for performance, make the precondition explicit and provide an
owning alternative rather than silently accepting temporary-backed views.

## Coroutine lambdas: captures are not frame copies

A lambda whose call operator is a coroutine has an implicit `this` pointer to
the closure object. Captures live in that closure object; they are not
automatically copied into the coroutine frame. Even a by-value capture can
dangle if the closure is a temporary: an expression such as
`[x = 42]() -> Task { co_await ...; use(x); }()` leaves the coroutine with an
implicit `this` pointer to a closure that is destroyed at the end of the
surrounding full-expression.

The exact await and return mechanics depend on the task's promise type, but
the lifetime point does not. With a minimal lazy task that prints `x` after
the await, constructing the task from a temporary closure and resuming it
after the factory returns produces an ASan `stack-use-after-return` at the
capture access. The coroutine frame contains the implicit `this` pointer, not
the captured value itself.

Keep the closure object alive for at least as long as the coroutine state, or
avoid coroutine lambdas that outlive their enclosing scope. A named closure
whose lifetime encloses the task can be safe; a temporary closure returned
from a function is not made safe merely by using `[x = 42]`.

## Handles, final_suspend, and destruction

A `coroutine_handle` is a non-owning pointer-like handle. Resuming a handle
after its coroutine state has been destroyed is undefined behavior; destroying
a state twice is also undefined behavior. Choose one owner. The task object
above owns the handle and destroys it in its destructor; observers must not
destroy it independently.

```cpp
#include <coroutine>

class HandleOwner {
public:
    explicit HandleOwner(std::coroutine_handle<> h = {}) : handle_(h) {}
    ~HandleOwner() {
        if (handle_) handle_.destroy();
    }

    HandleOwner(const HandleOwner&) = delete;
    HandleOwner& operator=(const HandleOwner&) = delete;

    HandleOwner(HandleOwner&& other) noexcept : handle_(other.handle_) {
        other.handle_ = nullptr;
    }

    HandleOwner& operator=(HandleOwner&& other) noexcept {
        if (this != &other) {
            if (handle_) handle_.destroy();
            handle_ = other.handle_;
            other.handle_ = nullptr;
        }
        return *this;
    }

    std::coroutine_handle<> get() const { return handle_; }

private:
    std::coroutine_handle<> handle_;
};

int main() {
    HandleOwner owner;
    return owner.get() ? 1 : 0;
}
```

`final_suspend` decides what happens after the coroutine body completes. If it
returns `suspend_always` (or another suspending awaitable), the state remains
alive and its owner must eventually destroy it; the task above follows this
rule. If it returns `suspend_never`, the state is destroyed automatically at
completion, so a still-held external handle must not be resumed or destroyed.
Document this choice as part of the task's API. `initial_suspend` similarly
decides whether the body starts eagerly or waits for the first resume.

## Cancellation, executors, and testing

Coroutines do not attach a thread or executor to a continuation. The awaitable
or runtime chooses where `resume()` runs, so a coroutine can resume on a
different thread. Shared state still needs synchronization; the coroutine
machinery is not a lock. Do not hold a mutex or lock guard across a suspension
unless the design explicitly proves that the lock remains owned by the correct
execution context and cannot deadlock.

Cancellation is a library-level protocol, not a language feature. At a
cancellation point, in-flight operations may still complete and resumption may
already be queued. Release resources exactly once, unregister callbacks before
destroying their context, and test cancellation injected at every await point.
Likewise, a coroutine body that throws is handled by the promise's
`unhandled_exception`; decide whether the task stores `std::exception_ptr`,
terminates, or reports an error. `co_await` can throw, and normal exception
unwinding still destroys constructed locals in the coroutine state.

Use ASan/UBSan for lifetime errors, TSan for data races, and a deterministic
test scheduler when possible. Schedule-sensitive lifetime bugs may disappear
under a debugger; a stress test with random delays is useful but is not a
replacement for an explicit ownership contract.

## Review checklist and references

- [ ] Does every borrowed parameter, view, iterator, or pointer outlive every
      resumption that uses it?
- [ ] Does a coroutine lambda's closure outlive the coroutine state?
- [ ] Is there exactly one owner of the coroutine handle?
- [ ] Are `initial_suspend` and `final_suspend` policies documented?
- [ ] Does the code avoid locks across suspension unless proven safe?
- [ ] Are cancellation and exception paths tested at each await point?
- [ ] Are thread and executor assumptions stated in the API contract?
- [ ] Are lifetime tests run under ASan/UBSan and TSan where applicable?

References:

- [Coroutines](https://en.cppreference.com/w/cpp/language/coroutines)
- [coroutine_handle](https://en.cppreference.com/w/cpp/coroutine/coroutine_handle)
- [co_await](https://en.cppreference.com/w/cpp/language/co_await)
- Standard clauses: `[dcl.fct.def.coroutine]`, `[expr.await]`, `[expr.yield]`,
  `[stmt.return.coroutine]`, `[coroutine.handle]`, `[class.temporary]`

## Example

A runnable version of coroutine basics is available in:

- [cpp20-coroutines.cpp](../../examples/cpp20-coroutines.cpp)
- [coroutine-basics.cpp](../../examples/coroutine-basics.cpp)

## Summary

A coroutine extends a function's lifetime across suspension points. The
coroutine state owns its promise, parameter copies, and surviving locals, but
it does not own borrowed references, views, or a coroutine lambda's closure.
Keep ownership explicit, make handle destruction unique, and test the lifetime
boundaries with sanitizers rather than relying on scheduling luck.
