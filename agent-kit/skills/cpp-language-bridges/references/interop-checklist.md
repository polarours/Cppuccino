# Interop Checklist

Copy this into the design or PR description, then fill it with evidence.

## Contract

- [ ] Consumer language(s): ______
- [ ] Native ABI: `extern "C"` / C++ ABI / generated binding
- [ ] Compiler and standard library versions pinned
- [ ] Struct layout is explicit (`repr(C)`, fixed-width fields, no hidden
      padding assumptions)
- [ ] Ownership: who allocates, who frees, with which allocator
- [ ] Lifetime: can the consumer keep the handle after return?
- [ ] Errors: exception translation or error code; no unwinding through a
      foreign frame
- [ ] Threading: allowed threads, locks, GIL/JVM attach rules
- [ ] Callback context ownership is documented
- [ ] ABI/version check at load time
- [ ] License and redistribution terms checked

## Test matrix

- [ ] Happy path from the consumer
- [ ] Null/invalid handle
- [ ] Empty and maximum-size values
- [ ] Error path translated correctly
- [ ] Repeated create/destroy
- [ ] Teardown while a callback is pending
- [ ] Concurrent calls, if the contract allows them
- [ ] Native ASan/UBSan run, where possible
- [ ] Consumer debug runtime (Python debug allocator, Rust Miri/asan, JNI
      check, browser devtools)

## Evidence to report

```text
toolchain:
consumer:
native check:
contract test:
ABI/version:
remaining uncertainty:
```
