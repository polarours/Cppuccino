# C++ 内存模型与原子操作基础

C++ 并发由语言层的内存模型约束，而不是由某个 CPU 的民间经验决定。内存模型定义了：哪些动作会冲突、何时构成数据竞争、一个动作何时 happens-before 另一个动作，以及原子读取被允许观察到什么值。正确的代码必须用这些术语论证；“在 x86 上能跑”不是证明。

## 内存模型到底规定了什么

如果两个动作访问同一个内存位置，其中一个修改该位置，另一个读取或修改它，那么这两个动作**冲突**（conflict）。当程序包含两个**可能并发**的冲突动作，至少一个不是原子操作，并且两者之间没有 happens-before 关系时，就存在**数据竞争**（data race）。数据竞争意味着程序行为未定义；不存在“通常没事”的执行。

内存模型包含几个不同的关系：

- **sequenced-before**：对同一线程内求值顺序进行约束。
- **synchronizes-with**：把 release 操作和读取其值的 acquire 操作连接起来。
- **happens-before**：用于证明一次读和一次冲突写不可能并发的传递关系。release 存储与读取该值的 acquire 加载之间会建立同步边。
- **modification order**：对每个原子对象各自的修改形成一个全序，而不是所有原子共享一个全局全序。

`[intro.races]` 定义了竞争与可见性规则；`[atomics.order]` 定义了原子操作的顺序约束。标准规定的是要求，而不是某个编译器栅栏或某条 CPU 指令。

## 数据竞争与 happens-before 证明

`std::atomic<T>` 让针对单个对象的操作不可分割，但它不会把无关的普通变量自动变成同步数据。原子性保护的是原子对象；其他内存的可见性需要排序边。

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

这是安全的发布模式：

1. `payload = 42` 在 release 存储之前 sequenced-before。
2. 消费者用 acquire 加载读到 `ready == true`，与该 release 存储 synchronizes-with。
3. 因此对 `payload` 的写 happens-before 消费者的读；读和写不构成数据竞争。

如果生产者与消费者改用 `memory_order_relaxed` 访问 `ready`，编译器和 CPU 可能让存储可见，却没有让 `payload` 可见。因为没有 release/acquire 边，`payload` 不受保护。某台机器上程序可能连续多次打印 `42`，仍然是错的；换架构、编译器或优化级别后，它可能打印 `0`，甚至出现更糟的行为。

原子性不等于无锁。对于太大或没有原生原子指令的类型，`std::atomic<T>` 可能使用内部锁。若设计依赖“无锁”，先用 `std::atomic<T>::is_always_lock_free` 做编译期检查，并用 `is_lock_free()` 确认运行时属性。

## 内存序总览

| 内存序 | 含义 | 典型用途 |
|---|---|---|
| `relaxed` | 仅保证原子性与单对象修改顺序；不建立跨线程同步边 | 独立统计计数、允许观察到旧值的序号 |
| `release` | 存储（或 RMW）让先前副作用对读取该值的 acquire 可见 | 发布者发布已完成对象 |
| `acquire` | 读取 release 值的加载（或 RMW）把后续操作排在同步之后 | 订阅者读取已发布对象 |
| `acq_rel` | RMW 同时具有 acquire 与 release 语义 | 既要消费又要发布状态的队列/栈操作 |
| `seq_cst` | acquire/release 以及所有顺序一致操作上的单一全序，并与 happens-before 一致 | 正确性基线与需要全局顺序的算法 |

这些内存序不是“指令有多慢”的标签。`release` 和 `acquire` 只有在原子对象上成对匹配才有意义（或通过合法但更难审查的 fence）。`seq_cst` 是最容易建立正确性基线的起点，但它在所有架构上都不一定更慢；放松之前先测量。

`memory_order_relaxed` 仍然有原子对象的修改顺序，所以原子 `fetch_add` 不会被撕裂成读改写三步。它只是不为周围的普通内存建立同步边。只关心最终原子值的计数器适合 relaxed；把 relaxed 标志当作发布信号则不合适。

## 发布与对象生命周期

上面的 release/acquire 例子发布的是一个 `int`，它具有静态存储期。发布指针还多一个危险：指针并不拥有它指向的对象。生产者销毁对象后，消费者仍可能观察到该指针，即使指针加载本身是原子的，解引用也会造成 use-after-free。

使用以下某一种生命周期设计：

- 让对象在所有读者存活期间都保持存活（例如静态存储或带明确关闭边界的 arena）；
- 通过带引用计数的共享所有权转移，并用同步机制发布它（C++20 还提供 `std::atomic<std::shared_ptr<T>>`）；
- 使用 epoch/回收协议；当所有权协议复杂到无法局部证明时，使用互斥锁。

原子指针操作不会自动提供引用计数。如果 API 没有明确生命周期规则，这个发布就是不完整的。普通 `shared_ptr` 的赋值也不是线程安全的；当指针槽本身会被并发改写时，需要原子共享指针操作或额外的同步。

## RMW、CAS 与复合不变式

读改写操作（`fetch_add`、`fetch_sub`、`exchange`、`compare_exchange_weak/strong`）相对于同一原子对象上的竞争操作是不可分割的。compare-exchange 循环必须容忍伪失败和竞争更新：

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

要点：

1. 即使值仍然等于 `expected`，`compare_exchange_weak` 也可能伪失败；循环是契约的一部分。
2. 失败内存序不能强于成功内存序（也不能是 `release` 或 `acq_rel`）。
3. 循环必须在竞争下终止，并且不能拿过期的 `expected` 重试。

原子操作保护的是一个内存位置，而不是包含多个字段的不变式。如果两个字段必须一起变化，只用每个字段各自原子并不能替代锁或严格证明的无锁协议。版本计数可以帮助检测并发修改，但不会让任意一对更新自动具有原子性。对很多程序来说，互斥锁才是正确的工程选择：更易审查、更易测试，在真实争用下通常也足够快。

## Fence、volatile 与架构神话

`std::atomic_thread_fence` 可以在不把内存序绑定到某次 store/load 的情况下施加顺序约束，但基于 fence 的证明必须仔细说明哪些原子操作与 fence 同步。除非测量结果要求，优先使用与操作绑定的内存序（`store(..., release)`、`load(..., acquire)`）。

`volatile` 用于内存映射 I/O 等特殊内存语义。它不是同步原语，不会让数据竞争变成有定义行为，也不能替代 `std::atomic` 或互斥锁。类似地，“x86 是强序”只是某一种实现的描述，不是 C++ 内存模型。编译器重排和架构变化会让只在偶然条件下正确的设计暴露问题。

第一次实现协议时，用 `memory_order_seq_cst` 建立正确性基线。写下 happens-before 论证并完成测试后，再放松内存序；然后在真实负载上测量。更弱的内存序是优化，不是补同步的捷径。

## 测试、评审清单与参考资料

ThreadSanitizer 对实际执行到的调度中的竞态很有用，但一次干净的 TSan 运行不能证明内存序论证成立，压力测试通过同样不是证明。证据应当分层：模型级推理、小而集中的测试、在可行时使用确定性或压力调度器，以及 sanitizer。如果设计依赖无锁属性，还应确认目标类型确实无锁。

合并并发代码前，检查：

- [ ] 每一次共享非原子访问是否都有 happens-before 边排序？
- [ ] 每个 release 是否有真正读取其值的 acquire 与之匹配？
- [ ] `relaxed` 是否只用于不需要跨线程顺序的场景？
- [ ] 发布指针时是否定义了对象生命周期，而不只是指针原子性？
- [ ] CAS 失败路径、伪失败和 ABA 风险是否处理？
- [ ] 是否避免了把 `volatile` 当同步工具？
- [ ] 是否存在更简单、更清晰的 mutex 设计？
- [ ] 结论是否经过编译器、sanitizer 和真实负载验证，而不是架构传说？

参考资料：

- [Memory model](https://en.cppreference.com/w/cpp/language/memory_model)
- [memory_order](https://en.cppreference.com/w/cpp/atomic/memory_order)
- [std::atomic](https://en.cppreference.com/w/cpp/atomic/atomic)
- [Thread support library](https://en.cppreference.com/w/cpp/thread)
- 标准条款：`[intro.races]`、`[atomics.order]`、
  `[atomics.types.operations]`、`[atomics.fences]`、`[thread.threads]`、
  `[thread.mutex]`

## 总结

C++ 内存模型是一套证明系统：冲突与数据竞争定义、sequenced-before、synchronizes-with、happens-before 以及单对象修改顺序。原子操作为单个对象提供不可分割性和排序钩子，不会自动保护周围数据。写出证明，选择满足证明的最弱内存序，把对象生命周期与指针原子性分开处理；当协议无法局部证明时，优先使用互斥锁。
