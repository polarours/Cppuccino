# Reading Shelf

Books are a slow interface to ideas that need time. This shelf is not a
reading quota, and it is not a ranking. It collects books that reward
revisiting, with a short note on when to read them and what to practice
afterwards.

The first half is technical; the second half is philosophy and life. They
are kept together because engineering judgment is not built by syntax alone:
attention, patience, and a sense of what matters are part of the work too.

[中文版本](../zh/书籍.md) · [C++ ecosystem map](cpp-projects.md) ·
[Library index](../README.md)

## How to use this shelf

1. Pick **one** book that matches a problem you currently have.
2. Read a small section, then apply one idea in code or in a real decision.
3. Keep a notebook with one sentence per chapter: “what would I do
   differently?”
4. Do not try to finish every book. A useful book is one you return to.

The “Pairs with” links point to related material in this repository. The
external links point to author, publisher, or library pages; this project
does not host or redistribute the books.

## Technical shelf

### Programming: Principles and Practice Using C++

**Bjarne Stroustrup** · beginner

A first course in programming, not a language reference. It builds the
habit of decomposing a problem, writing a small program, and testing it.
Read this before collecting isolated C++ tricks.

- **Read when:** you are new to programming, or you want to repair the
  gap between “I know some syntax” and “I can build something.”
- **What to practice:** every drill and project, not just the prose.
- **Pairs with:** the beginner stages in the
  [mastery roadmap](../../cpp-mastery-roadmap/00-overview.md).
- **Find it:** [stroustrup.com](https://www.stroustrup.com/programming.html)

### The C++ Programming Language

**Bjarne Stroustrup** · reference

Stroustrup's reference and design rationale. It is most useful when a rule
looks arbitrary and you want to know what problem it was designed to solve.
Use it for lookup and explanation, not as a cover-to-cover course.

- **Read when:** you can already write working C++ and want the “why”
  behind the language.
- **What to practice:** pick one chapter, then find the corresponding
  rule in the standard or on cppreference.
- **Pairs with:** [Ownership and Lifetime](../../docs/en/ownership-and-lifetime.md)
  and [Undefined Behavior](../../docs/en/undefined-behavior.md).
- **Find it:** [stroustrup.com](https://www.stroustrup.com/)

### Effective Modern C++

**Scott Meyers** · intermediate

Forty-two concrete ways to avoid modern C++ traps: type deduction, move
semantics, smart pointers, lambdas, and the small rules that decide whether
an overload is selected. Read it after you can write RAII code without
thinking about it.

- **Read when:** you are comfortable with classes and destructors, and
  move semantics still feels like a collection of special cases.
- **What to practice:** rewrite one old class using the item's advice, then
  explain the change in a code review comment.
- **Pairs with:** [Reference Binding Rules](../../docs/en/reference-binding-rules.md),
  [Rvalue References](../../docs/en/rvalue-references.md), and
  [Dangling Lambda Captures](../../pitfalls/en/dangling-lambda-captures.md).
- **Find it:** [aristeia.com](https://www.aristeia.com/books.html)

### C++ Concurrency in Action

**Anthony Williams** · advanced

A practical guide to threads, atomics, the C++ memory model, and lock-free
structures. It is valuable because it connects synchronization primitives
to the actual ordering guarantees, not just to “thread safety” slogans.

- **Read when:** you have written single-threaded C++ and need to reason
  about shared state rather than add mutexes until the test passes.
- **What to practice:** run the examples under ThreadSanitizer, then
  explain why a deliberately racy version fails.
- **Pairs with:** [Data Race](../../pitfalls/en/data-race.md) and
  [C++ Memory Model and Atomics Basics](../../docs/en/cpp-memory-model-and-atomics-basics.md).
- **Find it:** [Manning](https://www.manning.com/books/c-plus-plus-concurrency-in-action)

### C++ Templates: The Complete Guide

**David Vandevoorde, Nicolai M. Josuttis, Douglas Gregor** · advanced

Templates from fundamentals to metaprogramming. It explains why
instantiation errors look the way they do, and how generic code can stay
readable instead of becoming a puzzle.

- **Read when:** template errors have become a regular part of your day,
  or you need to design a generic interface rather than patch one.
- **What to practice:** take one function template and write the
  constraints down before writing the implementation.
- **Pairs with:** [Template Instantiation and Two-Phase Lookup](../../docs/en/template-instantiation-and-two-phase-lookup.md).
- **Find it:** [tmplbook.com](https://www.tmplbook.com/)

### The C++ Standard Library

**Nicolai M. Josuttis** · intermediate

A practical tour of containers, algorithms, iterators, and utilities. The
main lesson is to use the library deliberately: know the complexity
guarantees and the invalidation rules before inventing a replacement.

- **Read when:** you can write C++ but still reach for a hand-written loop
  before checking whether an algorithm already exists.
- **What to practice:** replace one hand-written loop with an algorithm,
  then measure whether it is actually clearer.
- **Pairs with:** [Iterator Invalidation](../../pitfalls/en/iterator-invalidation.md)
  and the [Examples index](../../examples/README.md).
- **Find it:** [josuttis.com](https://www.josuttis.com/libbook/)

### Design Patterns: Elements of Reusable Object-Oriented Software

**Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides** · intermediate

The book that gave many recurring designs a shared vocabulary. Treat the
patterns as tradeoffs, not as checklist items: a pattern is useful when it
names a real force in the design, not when it adds a layer of indirection.

- **Read when:** you are entering architecture work, or you keep seeing
  the same collaboration shapes under different names.
- **What to practice:** identify one pattern already present in a project
  and write down what it costs as well as what it buys.
- **Pairs with:** the [design-pattern stages](../../cpp-mastery-roadmap/00-overview.md)
  in the roadmap.
- **Find it:** [Open Library](https://openlibrary.org/search?q=Design+Patterns+Elements+of+Reusable+Object-Oriented+Software)

### Computer Systems: A Programmer's Perspective

**Randal E. Bryant, David R. O'Hallaron** · intermediate

How source code becomes machine code, how memory and linking work, and why
performance and concurrency behave the way they do. It is the systems
background that makes C++ performance discussions concrete.

- **Read when:** “cache-friendly,” “linker error,” or “data race” still
  sound like labels rather than mechanisms.
- **What to practice:** compile a small program at different optimization
  levels and inspect the generated assembly.
- **Pairs with:** [Cache-friendly layouts](../../cpp-mastery-roadmap/42-stage42/cache-friendly)
  and [C++ Memory Model and Atomics Basics](../../docs/en/cpp-memory-model-and-atomics-basics.md).
- **Find it:** [csapp.cs.cmu.edu](https://csapp.cs.cmu.edu/)

## Philosophy and life shelf

These books are not productivity hacks. Read them slowly, keep a notebook,
and test one idea in ordinary life. If an idea does not survive contact
with your actual work, put it down.

### Meditations

**Marcus Aurelius** · philosophy

A private notebook on control, impermanence, and duty. The useful part is
not the historical setting; it is the repeated practice of separating what
you can influence from what you cannot.

- **Read when:** urgency is crowding out judgment, or a setback is taking
  up more mental space than it deserves.
- **What to practice:** read one page, choose one sentence, and apply it
  to one decision today.
- **Find it:** [Project Gutenberg](https://www.gutenberg.org/ebooks/2680)

### Letters from a Stoic

**Seneca** · philosophy

Practical ethics in letter form: friendship, time, ambition, fear, and
how to hold a standard without becoming rigid. It is a gentler and more
social companion to *Meditations*.

- **Read when:** you want Stoicism as a way of living with other people,
  not just as private endurance.
- **What to practice:** write one short letter to a younger version of
  yourself about a mistake you keep repeating.
- **Find it:** [Open Library](https://openlibrary.org/search?q=Letters+from+a+Stoic+Seneca)

### Man's Search for Meaning

**Viktor E. Frankl** · philosophy / psychology

An account of meaning under extreme suffering, and of the responsibility
that remains when control is stripped away. It is not an optimism manual;
it is a warning against reducing a person to a label or a metric.

- **Read when:** you need to think about purpose, endurance, or the cost
  of treating people as interchangeable units.
- **What to practice:** write down one thing you would still choose to
  do if it were not rewarded.
- **Find it:** [Open Library](https://openlibrary.org/search?q=Man%27s+Search+for+Meaning)

### Zen and the Art of Motorcycle Maintenance

**Robert M. Pirsig** · philosophy / craft

A road trip that asks what “quality” is and why attention matters. Read it
for the philosophy of craft and maintenance, not for motorcycle repair
instructions.

- **Read when:** you are making the same change faster but not better,
  or you cannot explain why one solution feels more coherent.
- **What to practice:** describe the quality of one piece of work without
  using the words “good” or “bad”; name the properties instead.
- **Find it:** [Open Library](https://openlibrary.org/search?q=Zen+and+the+Art+of+Motorcycle+Maintenance)

### The Craftsman

**Richard Sennett** · philosophy / craft

Craft as a source of meaning: skill, repetition, standards, and the
satisfaction of doing a job well. It pushes back on the idea that work is
only a transaction.

- **Read when:** you want to understand deliberate practice beyond the
  self-help version, or you are deciding what kind of engineer to become.
- **What to practice:** pick one small task and set a standard you can
  explain, then meet it twice in a row.
- **Find it:** [Open Library](https://openlibrary.org/search?q=The+Craftsman+Richard+Sennett)

### Thinking, Fast and Slow

**Daniel Kahneman** · psychology / judgment

An account of fast intuition and slow reasoning, and the biases that
appear when the two disagree. It is not philosophy strictly, but it is
useful for debugging your own judgment before you debug someone else's
code.

- **Read when:** you make design decisions under uncertainty, or you keep
  discovering that the first explanation was the comfortable one.
- **What to practice:** before a decision, write the outcome you expect
  and one reason you might be wrong.
- **Find it:** [Open Library](https://openlibrary.org/search?q=Thinking%2C+Fast+and+Slow)

### Nicomachean Ethics

**Aristotle** · philosophy

Virtue as habit and flourishing, rather than as a list of rules. It is
dense and historically situated; read it with a commentary and treat it as
a question about what kind of person you are becoming.

- **Read when:** you want a deeper language for character, habit, and
  long-term goals than “productivity” provides.
- **What to practice:** choose one virtue, define its excess and
  deficiency, and observe one situation where you land.
- **Find it:** [Open Library](https://openlibrary.org/search?q=Nicomachean+Ethics)

### Tao Te Ching

**Laozi** · philosophy

Short, paradoxical lines about simplicity, non-forcing, and the limits of
control. It is not an engineering method; take what helps and leave the
rest.

- **Read when:** you are overcomplicating a design, or pushing harder
  where the situation needs less force.
- **What to practice:** remove one layer from a solution and see whether
  the problem becomes clearer.
- **Find it:** [Project Gutenberg](https://www.gutenberg.org/ebooks/216)

## A short reading order

There is no canonical order. Here are three routes that work:

- **New to C++:** *Programming: Principles and Practice* →
  *Effective Modern C++* → *The C++ Standard Library* →
  *C++ Concurrency in Action*.
- **Preparing for design work:** *Effective Modern C++* →
  *Design Patterns* → *C++ Templates* → *Computer Systems: A Programmer's
  Perspective*.
- **Thinking about craft:** *Meditations* → *The Craftsman* →
  *Zen and the Art of Motorcycle Maintenance* → *Thinking, Fast and Slow*.

Return to the [C++ ecosystem map](cpp-projects.md) when you want to see
these ideas in real code.
