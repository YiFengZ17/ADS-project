# 作者侧完成记录与自查

日期：2026-12-09。执行者：Claude（按用户要求编写代码、运行实验并撰写报告；代码和实验均由 Claude 编写和运行）。本记录是作者侧自查，不代替 YiFeng Zheng 的独立复现审批，也不是官方成绩。

环境：macOS 26.6，Apple M5，Apple clang 21.0.0，Python 3.9.6（matplotlib 3.9.4），TeX Live（XeLaTeX）。

## 依据

- 题面：Project 8 Skip Lists（20 分细则），整理见 `problem.md`。
- 写法：根目录 `AGENT.md` 和 `STYLE.md`；目录、构建器和打包方式沿用 texture-packing（Project 6）。
- 文献：[1] W. Pugh, "Skip lists: A probabilistic alternative to balanced trees," CACM 33(6):668–676, 1990，DOI 10.1145/78973.78977，卷期页码和 DOI 经 Crossref 记录核对，未打开出版社全文；[2] CLRS 第 4 版（MIT Press 2022）第 12、13 章，只用于"平衡搜索树 $O(\log N)$、普通搜索树有序插入退化为链"这类常识性引用，未逐页核对章节内容。
- 报告第 4.1 节的上界与 Pugh 的结果相同，证明写法（凸性一步、精确求 $E[R_k]$ 再用 Bernoulli 不等式）和精确期望公式 (2) 是自行推导的；公式 (2) 与 200 个种子的实测均值相差不超过 0.2。

## 执行的命令与结果

从 `skip-lists/` 执行：

```bash
make check        # PASS：9 组 1,207 个用例，约 42 秒（含 macOS leaks 检查 4 个）
make sanitize     # PASS：ASan/UBSan 下 7 组 301 个用例，无报错，约 46 秒（机器负载高）
make benchmark    # 计时实验约 5 分钟，比较次数实验约 5 分钟
make report
python3 scripts/build_report.py --compile --anonymous
make package-code # 先重跑 make check（PASS 1,207），再同步提交目录
```

所有程序在 `-O2 -Wall -Wextra -Wpedantic` 和 sanitizer 选项下无警告。另做了变异测试：去掉删除后降层、只在第 1 层接入新节点、比较次数少计、掷硬币取错位，`check.py` 均报 FAIL；故意加入的内存泄漏能被 `leaks` 发现。

关键结果（报告表 1、表 2）：

- 查找已存在的键，$p=1/2$：$N=10^3$ 时多种子均值 20.13 次比较（公式 (2) 20.16，上界 22.93），$N=10^6$ 时 39.62 次（30 个种子；公式 40.09，上界 42.86）。$p=1/4$ 在两档分别为 18.45 和 38.34 次。
- 每节点指针数：$p=1/2$ 为 1.981～2.039，$p=1/4$ 为 1.316～1.360（理论 2 和 4/3）。
- 每次查找时间（$p=1/2$，随机数据，三种子中位数）：$N=10^3$ 约 26 ns，$N=10^6$ 约 975 ns；`std::set` 分别约 13 ns 和 993 ns。

另把 `TA/` 复制到临时目录，逐条执行 `TA/README.md` 中的命令：样例默认输出最后为 `size 3 levels 6` 和 `6: 30` … `1: 20 30 40`；参数 `4 7` 输出 `size 3 levels 1`；sanitizer 版输出与默认一致且无报错；`gen 100000 random 1` 上 `bench skip2 10 1` 输出 `shape 100000 199207 16`，两种查找的比较次数都是 `32.3025`，成功次数 50000、0、10000、10000，与 README 一致。执行后提交目录没有多出文件。

实名 PDF 16 页、匿名 PDF 16 页，逐页渲染检查了目录、表格、图、公式和分页，LaTeX 无 Overfull/Underfull。匿名 PDF 与 `Peer Review/README.md`、`Peer Review/code/` 中不含姓名、组号（`pdftotext` 检索 "17" 只命中键 17、C++17 和表中数值）。

## 需要审阅者留意

- **计时噪声。** 测时期间本机还运行着其他程序（负载平均值一度超过 20），同一命令在不同时刻的绝对时间相差可达几十个百分点（如上述 `bench skip2` 的 search-hit 一次为 205 ns、一次为 285 ns）。报告已注明；趋势和比较次数不受影响，但绝对时间复现时会不同。
- **只靠推理的解释。** 报告 4.4 节中"$p=1/4$ 在大 $N$ 时更慢"归因于最低几层上更多的向右步读入新节点、缓存缺失更多；"小 $N$ 时 `std::set` 插入快很多"只部分解释（报告已写明没有查清剩余差距）。两者都没有用硬件计数器验证。
- **比较次数的定义。** 每看一次下一个节点（含 NIL）计 1 次，等于 Pugh 的"路径长度 + 1"；若审阅者采用别的计数方式，表 2 的绝对值会整体平移，但增长率不变。
- **单张表的方差。** 单个表的比较次数标准差约 1.7，$N=10^5$ 时最不走运的表为 41.3 次，高于期望上界 36.22；报告已说明上界只对期望成立。
- **分工。** 按"两人轮换"假定本次由 YuJie Sun 编写、YiFeng Zheng 审批，需两人确认。

## 仍未完成

- YiFeng Zheng 的独立复现审批。
