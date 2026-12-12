# Lifetime and UB Checklist

Use this as a pre-edit or pre-review checklist. It is not a standard citation
database; the project's concept articles and Failure Atlas remain the source
of teaching material.

## Lifetime

- [ ] Every object has an owner with a named destruction point.
- [ ] Every reference, pointer, iterator, `string_view` and `span` is a borrow,
      not an ownership transfer.
- [ ] The referent outlives every borrow, including callbacks, captures and
      async work.
- [ ] Destruction order is explicit enough for members and locals.
- [ ] A container operation that can reallocate happens before handles are
      taken, not after.
- [ ] A moved-from object is not read unless its type documents the state.

## Ownership APIs

- [ ] `unique_ptr` expresses exclusive ownership; avoid copying it.
- [ ] `shared_ptr` expresses shared lifetime; do not use it to hide an unclear
      owner.
- [ ] `weak_ptr` is used for observation, not for keeping an object alive.
- [ ] Raw pointers and references are non-owning; the API says so.
- [ ] A C ABI has an explicit allocate/free protocol and matching allocator.

## Undefined behavior

- [ ] Bounds are checked or provably valid.
- [ ] Signed overflow, shifts and division by zero are ruled out.
- [ ] Uninitialized reads are ruled out (including members).
- [ ] Aliasing and alignment assumptions are valid.
- [ ] All non-void paths return a value.
- [ ] No object is used outside its lifetime.
- [ ] No conflicting accesses occur without happens-before.
- [ ] `delete`/`free` forms match allocation forms.

## Verification

- [ ] A compiler diagnostic or sanitizer result supports the claim.
- [ ] The executed path is stated; a sanitizer does not prove all paths.
- [ ] An unreviewed article is not presented as verified evidence.
- [ ] Any remaining uncertainty is reported as `inconclusive`, not “safe.”
