# 复现与审批

- 编写负责人：YuJie Sun（YujieSun），负责代码、测试、报告及意见处理。
- 审批负责人：YiFeng Zheng（YifengZheng），负责独立复现和审阅。
- 当前状态：作者侧已完成代码、测试、实验和报告，并通过 `make check`、`make sanitize`；代码与实验由 Claude 按用户要求编写和运行。尚待 YiFeng Zheng 独立复现审批。

在本目录新建 `日期-YifengZheng.md`，记录：姓名、日期、`git rev-parse HEAD`、环境、执行命令、关键输出、代码与报告问题、审批结论。作者在同一记录的"作者处理"部分回复，注明修复 commit。

建议从 `skip-lists/` 执行 `make check`、`make sanitize`、`make benchmark`，另按 `TA/README.md` 在提交目录中编译运行。重点检查：

- `code/skiplist.h` 的 `insert`、`remove` 是否在所有层上正确接入、摘除节点，删除后最高层 `level` 是否正确下降；析构是否释放所有节点（macOS 上 LeakSanitizer 不可用，`check.py` 改用系统 `leaks` 工具）；
- 一个内存块同时存放节点和它的前向指针数组（`Node::next()`，仿照 Pugh 的 C 代码），写法是否清楚、是否有对齐或未定义行为问题；
- 比较次数的计数方式（每看一次下一个节点或 NIL 计 1 次）是否与报告第 2.2 节、第 4.1 节的证明一致；`check.py` 用同一随机数序列的 Python 跳表逐层、逐次核对了结构和比较次数；
- 报告第 4.1 节的证明：上界 $L(N)/p+1/(1-p)+1$ 的推导（并集界、Bernoulli 不等式、凸性一步），以及自行推导的精确期望公式；
- 计时方法：`bench.cpp` 只建表一次（不计时），各计时阶段结束后表中键集合复原，重复回放取中位数；插入、删除阶段的规模在 $N$ 到 $1.1N$ 之间；
- 报告中的计时与比较次数结论是否有实测数据支持。计时来自作者本机（Apple M5、macOS 26.6、Apple clang 21.0.0），测时机器上同时有其他程序在运行，换机器后绝对时间会变；比较次数与机器无关，应完全一致。

2026-12-09：作者侧完成与自查记录见 [2026-12-09-author-check.md](2026-12-09-author-check.md)。
