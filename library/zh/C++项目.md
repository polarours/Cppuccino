# C++ 生态地图

一张小型、带观点的 C++ 项目地图，列出值得打开来看的常用项目。这不是 star 排行榜，也不是“必须使用”清单。每个项目入选，都是因为它能教一个具体的工程问题：API 设计、测试、网络、性能、编译器，或者大型工程的维护方式。

[English version](../en/cpp-projects.md) · [书架](书籍.md) · [书架首页](../README_zh-CN.md)

## 怎么读一个项目

不需要从第一行读到最后一个字符。用这个循环：

1. 读 README 和一个示例。
2. 找到你能理解的最小公共 API。
3. 从公共 API 沿着一条调用路径追到实现。
4. 读这条路径对应的测试；测试往往比散文更能说明行为。
5. 写下你会复用的一个设计决定，以及一个你不会复用的。

面对大项目，选一个 **接缝（seam）**，不要试图“读完整个代码库”。一个好的接缝比一周的漫游更有价值。

每个项目有自己的许可证。复制代码或内嵌依赖前先检查对应仓库；本页只链接上游项目。

## 快速清单

仓库 README 中展示的八个项目在这里标记为 **核心**；其余是在你有明确理由时再打开的项目。

| 项目 | 方向 | 难度 |
|---|---|---|
| [fmt](https://github.com/fmtlib/fmt) | 格式化、API 设计 | 核心 · 低 |
| [nlohmann/json](https://github.com/nlohmann/json) | JSON、header-only 设计 | 核心 · 低 |
| [spdlog](https://github.com/gabime/spdlog) | 日志、sink | 核心 · 中 |
| [GoogleTest](https://github.com/google/googletest) | 测试 | 核心 · 中 |
| [protobuf](https://github.com/protocolbuffers/protobuf) | schema、代码生成 | 核心 · 中 |
| [cpp-httplib](https://github.com/yhirose/cpp-httplib) | HTTP 服务端/客户端 | 核心 · 低 |
| [simdjson](https://github.com/simdjson/simdjson) | SIMD 解析、性能 | 核心 · 高 |
| [LLVM](https://github.com/llvm/llvm-project) | 编译器基础设施 | 核心 · 高 |
| [Abseil](https://github.com/abseil/abseil-cpp) | 基础 C++ 库 | 进阶 · 中 |
| [Catch2](https://github.com/catchorg/Catch2) | 测试、BDD 风格 | 进阶 · 低 |
| [CLI11](https://github.com/CLIUtils/CLI11) | 命令行解析 | 进阶 · 低 |
| [Drogon](https://github.com/drogonframework/drogon) | 异步 HTTP 框架 | 进阶 · 高 |
| [gRPC](https://github.com/grpc/grpc) | RPC、流式、代码生成 | 进阶 · 高 |
| [OpenCV](https://github.com/opencv/opencv) | 计算机视觉 | 进阶 · 高 |
| [Taskflow](https://github.com/taskflow/taskflow) | 任务图、并行 | 进阶 · 中 |
| [PyTorch](https://github.com/pytorch/pytorch) | Tensor 运行时、自动微分 | 进阶 · 极高 |
| [Chromium](https://github.com/chromium/chromium) | 浏览器架构 | 进阶 · 极高 |

## 核心项目

### fmt

**方向：** 格式化与 API 设计 · **难度：** 低

现代格式化库，目标是替代 `printf` 风格的格式串，同时提供类型安全和可读的调用点。它适合作为第一个阅读项目：公共 API 小，实现离接口很近。

- **为什么打开：** 看一个库怎样同时做到好用和编译期检查，以及格式串怎样被解析。
- **从哪里开始：** `include/fmt/format.h`、`src/format.cc`，然后看 `test/` 下的测试。
- **可以带走什么：** 先设计调用点，再设计实现的习惯。

### nlohmann/json

**方向：** JSON 与 header-only C++ · **难度：** 低

一个单头文件 JSON 库，API 刻意保持易读。它展示了模板、迭代器和 STL 风格容器怎样让一种复杂格式看起来像普通类型。

- **为什么打开：** 研究 API 的易用性、header-only 的打包方式，以及这种便利的代价。
- **从哪里开始：** `single_include/nlohmann/json.hpp`，然后看单元测试和 README 示例。
- **可以带走什么：** 让复杂类型在调用点看起来简单的纪律。

### spdlog

**方向：** 日志与 sink · **难度：** 中

一个快速的日志库，围绕 sink、formatter 和线程安全的核心组织。它是“把热路径和策略分开”的一个紧凑例子。

- **为什么打开：** 看一个库怎样既适合 header-only 使用，又能保持可配置，而不把每次调用变成分支。
- **从哪里开始：** `include/spdlog/spdlog.h`、`include/spdlog/sinks/`，然后看测试。
- **可以带走什么：** sink 抽象，以及格式化、投递、刷新三者的分离。

### GoogleTest

**方向：** 测试 · **难度：** 中

很多 C++ 项目背后的 xUnit 风格测试框架。读它是为了 fixture、断言、matcher，以及让失败信息可读的基础设施。

- **为什么打开：** 测试是可执行文档；这个项目展示了要让这份文档可信，需要多少工程投入。
- **从哪里开始：** `googletest/include/gtest/gtest.h`、`googletest/src/`，然后看 `googletest/test/`。
- **可以带走什么：** fixture 设计，以及能说明观察值而不只是行号的失败信息。

### protobuf

**方向：** schema、线格式、代码生成 · **难度：** 中

Protocol Buffers 把 IDL 变成生成的 C++ 类型和紧凑的线格式。它很适合作为理解兼容性规则和“人不直接编辑的生成代码”的入口。

- **为什么打开：** 理解 schema 演进为什么是设计问题，而不只是解析器问题。
- **从哪里开始：** `src/google/protobuf/`、`src/google/protobuf/compiler/`，以及 examples。
- **可以带走什么：** schema、生成 API 和运行时三者的分层。

### cpp-httplib

**方向：** HTTP 服务端和客户端 · **难度：** 低

一个紧凑的 header-only HTTP 实现。它小到可以跟着一次请求从 socket 走到 handler，因此很适合作为第一个网络项目。

- **为什么打开：** 看一个 HTTP 服务器在没有大型框架时怎样拼起来，以及它的简化从哪里开始变得不安全。
- **从哪里开始：** `httplib.h`，然后看 `test/` 里那些容易写错的行为。
- **可以带走什么：** 窄范围和清晰公共接口的价值。

### simdjson

**方向：** SIMD 解析与性能 · **难度：** 高

围绕 SIMD 指令和分阶段解析流水线构建的 JSON 解析器。想理解性能声明和测量方法之间的关系时读它。

- **为什么打开：** 学习怎样不用民间传说讨论性能：阶段、分支行为、可复现的 benchmark。
- **从哪里开始：** `include/simdjson.h`、`src/`，然后看 benchmark 和测试。
- **可以带走什么：** “benchmark 里快”和“生产里可预测”之间的区别。

### LLVM

**方向：** 编译器基础设施 · **难度：** 高

Clang 和许多其他工具背后的编译器与工具链基础设施。代码库很大；读一个 pass 或一个 IR 工具，不要读整棵树。

- **为什么打开：** 理解 IR 设计、pass 结构，以及一个大型 C++ 项目怎样保持模块化。
- **从哪里开始：** `llvm/include/llvm/`、`llvm/lib/`，或 `llvm/tools/` 下的一个工具。
- **可以带走什么：** 接口纪律，以及让变换保持小而可测试的习惯。

## 进阶项目

### Abseil

**方向：** 基础 C++ 库 · **难度：** 中

Abseil 提供标准库和完整框架之间的积木：字符串、容器、同步和工具。需要理解生产级抽象、又不想自己发明一套时读它。

- **从哪里开始：** `absl/strings/`、`absl/container/`，以及对应测试。
- **可以带走什么：** 怎样让内部工具默认就是安全的。

### Catch2

**方向：** 测试、BDD 风格 · **难度：** 低

现代测试框架，带表达力强的断言和单头文件分发。和 GoogleTest 对比着读：重点不是谁“更好”，而是各自做了什么权衡。

- **从哪里开始：** `src/catch2/`，然后看 `tests/`。
- **可以带走什么：** 让测试名称和断言读起来像行为描述。

### CLI11

**方向：** 命令行解析 · **难度：** 低

header-only 的命令行解析器，支持子命令、选项和校验。它小到可以作为一套完整的 API 设计练习来读。

- **从哪里开始：** `include/CLI/`，然后看 `tests/`。
- **可以带走什么：** 怎样让解析器对用户友好，同时不隐藏失败模式。

### Drogon

**方向：** 异步 HTTP 框架 · **难度：** 高

围绕非阻塞 I/O 和 controller 构建的 C++ Web 框架。先理解基本 HTTP 请求生命周期，否则框架抽象没有可附着的地方。

- **从哪里开始：** `lib/src/`，然后看 `examples/`。
- **可以带走什么：** 框架怎样把传输、路由和应用代码分开。

### gRPC

**方向：** RPC、流式、代码生成 · **难度：** 高

建立在 Protocol Buffers 之上的服务框架，带生成 stub 和流式支持。需要理解 schema、生成客户端和运行时 channel 的边界时读它。

- **从哪里开始：** `include/grpcpp/`、`src/core/`，然后看 `examples/cpp/`。
- **可以带走什么：** 让生成代码和传输代码不互相坍缩的分层。

### OpenCV

**方向：** 计算机视觉 · **难度：** 高

大型计算机视觉库，包含核心数学、图像处理和上层算法模块。读一个模块和一个示例，不要读整个仓库。

- **从哪里开始：** `modules/core/`、`modules/imgproc/`，然后看 `samples/`。
- **可以带走什么：** 大库怎样在保持公共 API 稳定的同时容纳多种实现。

### Taskflow

**方向：** 任务图与并行 · **难度：** 中

基于依赖图的并行编程模型。它和裸线程形成有用的对比：有趣的设计问题是怎样表达依赖，而不让调用者自己搭建调度器。

- **从哪里开始：** `taskflow/`，然后看 `unittests/`。
- **可以带走什么：** 图抽象怎样向用户隐藏 work-stealing 细节。

### PyTorch

**方向：** Tensor 运行时、自动微分 · **难度：** 极高

PyTorch 的 C++ 核心包含 tensor 存储、dispatch、kernel 和 autograd。它不是“全读”项目；选一个算子或一条 dispatch 路径跟下去。

- **从哪里开始：** `c10/`、`aten/`、`torch/csrc/`。
- **可以带走什么：** 大型系统怎样在 C++ 后端演进时保持面向 Python 的 API 稳定。

### Chromium

**方向：** 浏览器架构 · **难度：** 极高

规模巨大的浏览器引擎和应用平台。只读 `base/` 下的一个组件或 `content/` 的一小部分；把架构文档当地图。

- **从哪里开始：** `base/`、`content/` 或 `third_party/blink/` —— 选一个目录，不要选整棵树。
- **可以带走什么：** 进程边界、所有权约定，以及让巨大代码库保持可构建的代价。

## 接下来读什么

- 喜欢 **fmt** 和 **nlohmann/json**，就再读一个小型 header-only 库，比较它的 API 决策。
- 喜欢 **GoogleTest**，先给自己的项目写测试，再考虑加另一个框架。
- 喜欢 **LLVM**，就读一个 pass，写下它的输入、输出和不变式。
- 喜欢 **simdjson**，先测量再优化；无法复现的 benchmark 只是一个故事。

想回到同一门手艺更慢、更非代码的一面，去看 [书架](书籍.md)。
