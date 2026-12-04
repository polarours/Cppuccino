# Lambda 捕获悬垂引用

## 1. 问题描述

Lambda 可以按值捕获、按引用捕获，也可以使用 init-capture。如果一个按引用捕获的 lambda 活得比被引用对象更久，闭包中就留下了悬垂引用。调用它是未定义行为。

这个问题很隐蔽，因为闭包对象本身仍然有效，失效的只是捕获的绑定。代码可能在本地测试中看起来正常，然后在优化、栈布局变化或调度变化后失败。

---

## 2. 讨论边界

### 2.1 本文覆盖

1. 悬垂捕获为何发生；
2. 常见逃逸场景；
3. 异步/线程环境下的风险放大；
4. 安全捕获与所有权策略；
5. 实用评审检查。

### 2.2 本文不覆盖

本文不否定 lambda。目标是显式生命周期推理，而不是风格限制。

---

## 3. 最小失败示例

```cpp
#include <functional>

std::function<int()> make_bad() {
    int x = 7;
    return [&x]() { return x; };  // x dies when make_bad returns
}
```

`make_bad` 返回后，局部变量 `x` 被销毁。返回的闭包仍然保存着指向这个死对象的引用。调用它是未定义行为。

---

## 4. 引用捕获为什么会悬垂

闭包会保存捕获状态：

- 按值捕获：保存成员副本；
- 按引用捕获：保存到外部对象的绑定；
- init-capture：可以保存值、引用或移动进来的对象。

语言不会因为 lambda 按引用捕获了某个对象，就自动延长它的生命周期。闭包的生命周期和被引用对象的生命周期是彼此独立的。

引用捕获只有在被引用对象活得覆盖闭包的每一次使用时才安全。这是生命周期合同，不是语法保证。

---

## 5. “看起来没问题”不是证据

当旧栈槽或堆块还没被复用时，悬垂引用可能产生看似合理的值。同一份程序在以下情况下可能失败：

1. 优化改变了寄存器分配或栈复用；
2. 另一条调用路径覆盖了这块存储；
3. 负载变化改变了时序；
4. 编译器或标准库版本变化。

正确性必须来自生命周期推理，而不是观察一次运行。

---

## 6. 常见逃逸场景

### 6.1 返回 lambda

返回一个捕获局部引用的 lambda，会让这些引用指向调用者已经消失的栈帧。

### 6.2 存入更长寿的对象

把 lambda 赋给类成员、全局回调表、事件总线或延迟任务队列，会把闭包生命周期延长到捕获作用域之外。

### 6.3 异步执行

把 lambda 交给线程池、定时器、协程 continuation 或 executor，意味着调用可能发生在捕获作用域结束之后。

### 6.4 分离线程

分离线程的工作 lambda 如果引用捕获局部对象，风险尤其高，因为父作用域可能先结束。

---

## 7. 安全基线：逃逸 lambda 默认值捕获

```cpp
#include <functional>

std::function<int()> make_good() {
    int x = 7;
    return [x]() { return x; };  // the closure owns a copy
}
```

闭包拥有自己的 `x` 副本，因此函数返回后调用它仍然有效。当 lambda 需要逃逸时，这是默认的安全选择。

---

## 8. 捕获默认方式的风险

### 8.1 `[&]`

把所有被 odr-use 的外部变量按引用捕获。它对原地算法很方便，但 lambda 一旦逃逸就风险很高。

### 8.2 `[=]`

按值捕获。C++20 之前，`[=]` 还可能隐式按指针捕获 `this`；C++20 弃用了这种隐式捕获。现代代码应显式写出 `this` 捕获。需要对象快照时使用 `[*this]`。

### 8.3 建议

非平凡回调中避免宽泛的默认捕获。显式捕获列表能记录所有权意图：`[x]` 拥有副本，`[&x]` 借用，`[p = std::move(p)]` 转移所有权。

---

## 9. `this` 捕获陷阱

捕获 `this` 复制的是指针，不是对象。如果对象在回调运行前被销毁，闭包里就留下悬垂的 `this`。

```cpp
class Worker {
public:
    void schedule();
private:
    int value_ = 0;
};

void Worker::schedule() {
    submit([this] { use(value_); });  // unsafe if *this may die first
}
```

`[*this]` 不同：它捕获对象副本。只有当快照就是预期语义时才使用；复制后的指针或 view 成员仍然遵守各自的所有权规则。

---

## 10. `this` 的安全策略

### 10.1 按值捕获快照

```cpp
submit([v = value_] { use(v); });
```

当回调只需要不可变快照时，这很合适。

### 10.2 共享所有权延长生命周期

```cpp
class Worker : public std::enable_shared_from_this<Worker> {
public:
    void schedule() {
        auto self = shared_from_this();
        submit([self] { self->do_work(); });
    }
    void do_work();
};
```

闭包会让对象继续存活。这会改变所有权图；要避免对象拥有回调、回调又拥有对象的循环。

### 10.3 观察者使用弱所有权

```cpp
class Worker : public std::enable_shared_from_this<Worker> {
public:
    void schedule() {
        auto weak = weak_from_this();
        submit([weak] {
            if (auto self = weak.lock()) {
                self->do_work();
            }
        });
    }
    void do_work();
};
```

这能同时避免悬垂和强制延寿。它要求对象由 `std::shared_ptr` 拥有；对栈对象调用 `weak_from_this()` 不能用于这个目的。

---

## 11. `std::reference_wrapper` 不是修复

`std::ref(x)` 显式保存引用语义，但不会延长 `x` 的生命周期。

```cpp
#include <functional>

std::function<int()> make_bad_with_ref() {
    int x = 5;
    return [r = std::ref(x)] { return r.get(); };  // still borrows x
}
```

`x` 销毁后，wrapper 仍然指向死存储。只有当外部生命周期合同已经保证被引用对象活得比可调用对象更久时，才使用 `reference_wrapper`。

---

## 12. 移动捕获

带 `std::move` 的 init-capture 会把所有权转移进闭包：

```cpp
#include <memory>

auto make_owner() {
    auto p = std::make_unique<int>(99);
    return [p = std::move(p)] { return *p; };  // closure owns the pointee
}
```

得到的闭包是 move-only 的。它不能存进要求可复制可调用对象的 `std::function`；应保存在 `auto` 中，使用 move-only 包装，或在 C++23 中使用 `std::move_only_function`。

---

## 13. 值捕获不总是拥有

复制指针或视图并不会复制被指向的对象：

```cpp
#include <functional>

std::function<int()> capture_pointer() {
    int value = 42;
    int* p = &value;
    return [p] { return *p; };  // p points to a dead local
}
```

闭包拥有指针值，但不拥有它指向的 `int`。`std::string_view`、`std::span`、迭代器和引用也是如此。只有当被捕获的值本身拥有数据时，值捕获才等于所有权。

---

## 14. 异步与线程回调

在异步框架中，执行可能延后，并发生在另一个线程上。这会扩大生命周期窗口，并增加同步要求。

`shared_ptr` 捕获能让对象继续存活，但不会同步对对象可变状态的访问。要单独保护这些状态，或传递不可变快照。

除非 API 明确保证同步调用，否则“这个回调通常会立刻执行”不能作为安全前提。

---

## 15. 协程与 lambda 捕获

本身是协程的 lambda 可以挂起。它的闭包对象必须在挂起点之间保持存活；当外围作用域退出时，引用捕获可能失效。

如果协程 continuation 可能在调用者作用域结束后运行，应按值捕获或使用显式所有权。不要假设挂起的协程会让被引用的局部变量继续存活。

---

## 16. 性能考量

值捕获可能拷贝数据，但引用捕获 bug 的代价通常高于一次小拷贝。

优化顺序：

1. 先保证生命周期安全；
2. 再做性能测量；
3. 再用移动、智能指针或不可变共享状态优化重型捕获。

不要为了推测性的微优化牺牲正确性。

---

## 17. 检测与工具

有用的检查层：

1. AddressSanitizer 检测许多 use-after-free 表现；
2. UBSan 提供更广的未定义行为信号；
3. ThreadSanitizer 检查异步路径中的数据竞争；
4. 静态分析检查逃逸 lambda 引用；
5. 代码评审配合显式捕获清单。

对栈上局部捕获，ASan 可能需要 `detect_stack_use_after_return=1` 才能抓住无效访问。没有单一工具能证明生命周期 bug 不存在。

```bash
g++ -std=c++20 -fsanitize=address,undefined -g -O1 main.cpp -o main
ASAN_OPTIONS=detect_stack_use_after_return=1 ./main
```

在本项目工具链上，最小示例会在 lambda 的 `return x` 处报告
`stack-use-after-return`。

---

## 18. 代码异味

1. 逃逸 lambda 使用 `[&]`；
2. 回调引用捕获局部对象，却被保存到作用域之外；
3. 成员异步回调直接捕获裸 `this`；
4. 大型 API 使用默认捕获，所有权语义不清；
5. 生命周期假设只写在注释里，没有进入类型或合同。

---

## 19. 安全设计准则

1. lambda 可能逃逸时，默认按值捕获；
2. 对象回调明确选择 `shared_ptr` 或 `weak_ptr` 策略；
3. 捕获列表显式且最小化；
4. 能用不可变快照时，减少共享可变引用；
5. 在 API 中记录回调生命周期合同。

---

## 20. API 合同示例

接收回调的 API 至少应说明：

1. 回调是否可能异步执行；
2. 回调是否可能在调用者作用域返回后触发；
3. 被引用参数需要活多久；
4. 回调运行在哪个线程或 executor 上。

明确的合同能显著降低 API 使用者意外制造悬垂的概率。

---

## 21. 评审清单

- [ ] 该 lambda 是否会逃逸当前作用域？
- [ ] 逃逸 lambda 中是否存在引用捕获？
- [ ] 是否在延迟或异步路径中捕获了 `this`？
- [ ] 所有权模型是否显式（值 / shared / weak）？
- [ ] 非平凡回调是否避免了宽泛默认捕获？
- [ ] API 合同中是否记录了生命周期假设？
- [ ] 如果 lambda 是 move-only 的，存储类型是否兼容？

任一项不清晰时，应重新设计捕获策略。

---

## 22. 旧代码迁移建议

对现有代码库：

1. 在回调密集模块中检索 `[&]`；
2. 区分逃逸与非逃逸 lambda；
3. 把逃逸捕获改为值捕获或拥有型形式；
4. 需要时引入 shared/weak 所有权；
5. 增加带 sanitizer 的异步测试。

这个过程能消除一大类难以定位的线上偶发问题。

---

## 标准参考

- `[expr.prim.lambda]`——lambda 表达式与闭包类型
- `[expr.prim.lambda.capture]`——捕获语义
- `[func.wrap.func]`——`std::function` 要求
- `[func.wrap.move.only]`——`std::move_only_function`（C++23）
- `[util.smartptr.shared]`——`std::shared_ptr`
- `[util.smartptr.weak]`——`std::weak_ptr`
- [cppreference: lambda capture](https://en.cppreference.com/w/cpp/language/lambda)
- [cppreference: `std::function`](https://en.cppreference.com/w/cpp/utility/functional/function)
- [cppreference: `std::enable_shared_from_this`](https://en.cppreference.com/w/cpp/memory/enable_shared_from_this)
- [cppreference: `std::weak_ptr`](https://en.cppreference.com/w/cpp/memory/weak_ptr)

---

## 示例

这个主题的可运行版本：

- [pitfall-dangling-lambda-captures.cpp](../../examples/pitfall-dangling-lambda-captures.cpp)

---

## 23. 总结

Lambda 捕获悬垂引用本质上是生命周期合同失败。模式很简单，但后果严重且不确定。

实务基线：

1. 逃逸 lambda 不隐式引用捕获；
2. 异步回调必须有显式所有权策略；
3. `this` 捕获按指针生命周期问题处理；
4. 指针或 view 的值捕获仍然是非拥有的；
5. 用工具和评审清单验证。

当捕获语义与生命周期被显式化，lambda 才是可靠的抽象。当它们依赖隐含假设时，风险几乎不可避免。
