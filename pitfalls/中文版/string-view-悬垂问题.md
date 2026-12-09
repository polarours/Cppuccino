# `std::string_view` 悬垂问题

## 1. 问题描述

`std::string_view` 是一个非拥有的字符串视图。它保存指针和长度，因此可以避免拷贝和分配，但它不拥有存储，也不会延长所指字符的生命周期。

所以生命周期规则很直接：

> 被引用的字符必须活得至少和视图的使用区间一样久。

如果底层对象被销毁、重分配，或以使视图失效的方式修改，访问视图就是未定义行为或静默的逻辑 bug。这类问题很容易被忽略，因为 `string_view` 参数看起来高效又安全，但生命周期前提常常没有写清。

---

## 2. 讨论边界

### 2.1 本文覆盖

1. `string_view` 悬垂的根因；
2. 高频错误模式；
3. 稳健的替代方案与 API 合同策略；
4. 评审与迁移清单。

### 2.2 本文不覆盖

本文并非否定 `string_view`。当生命周期合同明确时，它是非常好的工具。

---

## 3. 最小错误示例

```cpp
#include <string>
#include <string_view>

std::string_view bad() {
    return std::string("temporary"); // view to destroyed temporary
}
```

返回后视图指向已死内存。任何访问都是未定义行为。

---

## 4. 失效机制

`std::string("temporary")` 创建了一个临时对象。它的生命周期在包含 `return` 语句的完整表达式结束时结束。隐式转换成 `std::string_view` 发生在临时对象还存在时，但视图不会让它继续存活。

`string_view` 只保存指针和长度，没有所有权 token。临时对象销毁后：

1. 指针悬垂；
2. 长度变成失效的元数据；
3. 通过视图读取是未定义行为。

这也是为什么 `std::to_string(42)`、`std::string("x") + "y"` 等产生临时对象的表达式，一旦被捕获成 view 就危险。

---

## 5. `string_view` 是借用类型

要把 `string_view` 当作“借用”，而不是轻量的拥有型字符串值。

借用规则：

> 产生数据的对象必须活得覆盖消费方的使用区间。

如果无法在调用点证明这条关系，就改用拥有型 `std::string`。

---

## 6. 高频悬垂模式

### 6.1 返回局部字符串的视图

```cpp
std::string_view f() {
    std::string s = "abc";
    return s; // dangling
}
```

### 6.2 返回临时表达式结果的视图

```cpp
std::string_view g() {
    return std::string("x") + "y"; // temporary destroyed
}
```

### 6.3 把临时输入存进长生命周期对象

```cpp
struct Holder {
    std::string_view v;
};

Holder make_holder() {
    std::string tmp = "abc";
    return Holder{tmp}; // Holder::v dangles
}
```

### 6.4 在异步回调中捕获视图

回调延后执行，原始存储可能早已销毁。

### 6.5 指向会重分配的字符串

如果底层 `std::string` 发生重分配，之前创建的视图可能悬垂。

---

## 7. “测试里能跑”不是正确性证据

悬垂视图在小测试中可能看起来正常，因为内存还没被复用。优化等级、分配器行为或时序变化都可能让同一份代码不可预测地失败。

正确性必须来自生命周期证明，而不是经验运气。

---

## 8. 区分两类失效

### 8.1 生命周期失效

底层存储已经不存在，访问是未定义行为。

### 8.2 内容或范围失效

存储还在，但视图已经不再描述调用方假设的内容。例如 owner 原地改了字节、长度改变，或编码不变式被破坏。这不一定是内存安全问题，但仍然是正确性 bug。

---

## 9. 返回类型策略

如果返回值需要跨调用继续持有，返回拥有型类型：

```cpp
std::string make_name() {
    return std::string("name");
}
```

只有当视图明确指向调用方拥有并保持存活的存储，或指向字符串字面量等静态存储时，才返回 `string_view`。

---

## 10. 参数层面的合适用法

`std::string_view` 参数通常很合适，只要满足：

1. 被调函数不保存该视图；
2. 被调函数只在本次调用期间使用数据；
3. API 能接受 `std::string`、字符串字面量和子串，而不必先构造临时 `std::string`。

```cpp
void log_line(std::string_view msg);
```

这可以避免重载爆炸，同时所有权仍在调用方。

### 10.1 C API 边界

`string_view` 不保证以 `'\0'` 结尾。有效范围是 `[data(), data() + size())`；`data()[size()]` 不在合同内。如果需要 C 字符串，先拷贝成 `std::string` 再用 `c_str()`。

打印定长序列时，应显式使用长度：

```cpp
#include <cstdio>
#include <string_view>

void print_line(std::string_view text) {
    std::printf("%.*s\n", static_cast<int>(text.size()), text.data());
}
```

把 `text.data()` 交给 `strlen` 并不安全；`size()` 后面的字节不保证是 `'\0'`。

---

## 11. 危险的存储模式

除非 owner 生命周期明确且被强制保证，否则不要在长生命周期对象里保存 `string_view`。

高风险示例：

1. 配置注册表保存指向临时解析缓冲区的视图；
2. 缓存键指向请求级字符串；
3. 事件载荷中的视图跨线程边界；
4. `string_view` 作为 key 指向可变存储，字节内容可能改变。

---

## 12. 类设计规则

如果类要在调用边界之外继续持有文本，默认成员使用 `std::string`。

只有当类明确设计为非拥有型视图类型，且构造函数与文档把生命周期前置条件写清楚时，才使用 `string_view` 成员。

---

## 13. API 合同文档模板

任何涉及 `string_view` 的公开 API，文档应明确：

1. 所有权模型：借用还是拥有；
2. 底层存储寿命要求；
3. 是否会内部保存视图；
4. 线程与异步使用约束；
5. 被调函数是否需要以 `'\0'` 结尾的 C 字符串。

合同不写清，误用几乎必然发生。

---

## 14. `substr` 与链式视图

`std::string_view::substr` 返回的还是视图。它不分配存储，也不延长生命周期。

```cpp
std::string owner = "abcdef";
std::string_view whole = owner;
std::string_view part = whole.substr(1, 3); // still borrows owner
```

链式视图很便宜，但对生命周期没有帮助：每个派生视图都依赖原始存储仍然有效。

---

## 15. 与 `std::string` 修改操作的关系

指向 `std::string` 的视图，可能因为字符串发生重分配而失效，也可能因为字节或长度改变而变成逻辑过期。

```cpp
std::string owner = "enough text to force a heap buffer";
std::string_view view = owner;

owner.reserve(4096);           // may reallocate
// using view here may be UB

std::string_view fresh = owner; // reacquire after mutation
```

规则：

1. 视图使用期间冻结 owner；或
2. owner 变更后重新获取视图。

---

## 16. 并发语境

`string_view` 是 trivially copyable 的，但拷贝视图不是拷贝底层数据。

如果其他线程并发销毁或修改 owner，视图消费者可能观察到数据竞争或未定义行为。同步责任在 owner 的生命周期管理上；视图本身不提供同步。

---

## 17. 异步系统里的风险放大

在异步管线中，回调可能在远离捕获点的地方执行。跨队列边界传递借用视图，是高频故障来源。

异步边界上的安全默认做法：

1. 转换为拥有型 `std::string`；
2. 再向下游传递。

---

## 18. 更安全的转换边界模式

```cpp
void enqueue(std::string s);

void enqueue_view(std::string_view sv) {
    enqueue(std::string(sv)); // ownership boundary explicit
}
```

这会带来一次拷贝成本，但消除了生命周期歧义。

---

## 19. 性能视角

`string_view` 可以减少热路径上的拷贝，但悬垂缺陷在生产环境中的代价通常更高。

优化顺序：

1. 先建立生命周期安全的基线；
2. 再做基准测试；
3. 再局部优化有明确合同的高频路径。

不要为了推测性的微优化牺牲正确性。

---

## 20. 静态分析与工具

可以辅助的检查：

1. 编译器对返回临时引用/视图的警告（实现支持时）；
2. 能建模逃逸和生命周期的静态分析器；
3. AddressSanitizer 对许多悬垂访问的检测。

工具有帮助，但不能推导出所有生命周期合同。仓库的[失败图谱](../../docs/中文版/失败图谱.md)保留了一个 `string_view` 示例，在 CI 中用 ASan 编译运行；broken 变体预期报告 `heap-use-after-free`。

---

## 21. 典型反模式

1. 从构造临时字符串的函数返回 `string_view`；
2. 把参数 `string_view` 直接存进长生命周期成员；
3. 异步任务按值捕获 `string_view`，但 owner 是短命对象；
4. 把指向可变或短命存储的 `string_view` 当作 map key；
5. 假设字符串字面量和临时 `std::string` 生命周期等价；
6. 把 `string_view::data()` 传给期望 C 字符串的接口。

---

## 22. 旧代码迁移建议

1. 检索所有 `string_view` 返回类型；
2. 审查 `string_view` 成员字段；
3. 为 API 明确标注借用/拥有语义；
4. 把高风险存储位置改成 `std::string`；
5. 审查 C API 边界的 `'\0'` 结尾假设；
6. 为异步和频繁修改路径补测试。

这类迁移常能避免难以复现的生产事故。

---

## 23. 代码评审清单

- [ ] 是否有 `string_view` 超过底层存储寿命？
- [ ] 返回视图是否绑定到稳定存储？
- [ ] 保存的视图是否写成借用合同并明确生命周期假设？
- [ ] 异步路径是否在边界转成拥有型字符串？
- [ ] owner 的修改是否可能使活动视图失效？
- [ ] 是否有 C API 依赖未保证的 `'\0'` 结尾？
- [ ] API 是否明确生命周期前置条件？

任一项不确定时，优先改为拥有语义。

---

## 24. 实务策略汇总

1. 所有权需要跨作用域时返回 `std::string`；
2. `string_view` 优先用于只读、不存储的调用路径参数；
3. 把 `string_view` 成员当作需要严格合同的高级借用设计；
4. 在异步或存储边界转成拥有型字符串；
5. 不要假设 `'\0'` 结尾；
6. 在公开 API 中明确生命周期假设。

---

## 标准参考

- `[string.view.general]`——非拥有视图要求
- `[string.view.access]`——`data()` 与 `size()`
- `[string.view.ops]`——`substr`、`remove_prefix` 等操作
- `[string.view.conv]`——从 `std::string` 转换
- `[basic.life]`——对象生命周期规则
- [cppreference: `std::basic_string_view`](https://en.cppreference.com/w/cpp/string/basic_string_view)
- [cppreference: `operator""sv`](https://en.cppreference.com/w/cpp/string/basic_string_view/operator%22%22sv)
- [cppreference: `substr`](https://en.cppreference.com/w/cpp/string/basic_string_view/substr)

---

## 示例

这个主题的可运行版本：

- [pitfall-dangling-string-view.cpp](../../examples/pitfall-dangling-string-view.cpp)

---

## 25. 总结

`std::string_view` 是高性能和 API 易用性都很强的工具，但前提是明确的生命周期纪律。

它的非拥有性既是优势，也是风险来源。

工程准则可以概括为：

> 生命周期明显且有界时，`string_view` 很优秀；
> 生命周期不确定或跨边界时，就拥有字符串。

先保证正确性，再优化。
