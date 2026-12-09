# Project 8 — Skip Lists

Group 17。编写：YuJie Sun（YujieSun）；审批：YiFeng Zheng（YifengZheng）。实现为 C++17：跳表的查找、插入、删除（$p=1/2$，可选 $p=1/4$；MaxLevel 分别为 32、16；带头结点；层数由 `std::mt19937_64` 原始输出掷硬币决定，任何编译器同一种子得到同样的层数）。报告第 4 章证明一次查找的期望比较次数不超过 $L(N)/p+1/(1-p)+1$（$L(N)=\log_{1/p}N$），插入、删除只多期望 $O(1)$ 次指针修改，期望空间 $O(N)$，并给出自行推导的精确期望公式，与实测比较次数对照。题面整理和本项目对题意的理解见 [problem.md](problem.md)。

## 文件

- `code/skiplist.h`：跳表本身（`SkipList` 类：`search`、`insert`、`remove`、`locate`、`random_level`），并统计比较次数；被下面两个程序包含。
- `code/main.cpp`：命令程序。逐行读 `I key` / `D key` / `S key` / `P`，每条命令输出一行（`inserted`/`exists`、`deleted`/`missing`、`found`/`missing`），`P` 按层打印结构；`./skiplist [2|4] [SEED] < input`。
- `code/bench.cpp`：性能测试程序（题目要求的 test of performance program）。读取 `gen` 生成的操作文件，建表阶段只跑一次且不计时，其余阶段预热 1 次、正式 10 次，输出每阶段每次操作的中位数/最小/最大时间（ns）、每次操作的比较次数和成功次数；`./bench skip2|skip4|set|list RUNS [SEED] < file`。`set` 为 `std::set`（红黑树）、`list` 为有序单链表，作为对照。
- `code/gen.cpp`：测试数据生成器，`./gen N random|sorted|mixed seed`，按 `# build`、`# search-hit` 等分阶段输出；只用 mt19937_64 原始输出、自写拒绝采样和洗牌，任何编译器生成同一份数据。
- `scripts/check.py`：正确性测试（手工用例、随机命令序列与同一随机数的 Python 跳表逐行逐层对照、层数统计、生成数据、性能测试程序的阶段/成功次数/比较次数、非法输入、生成器可移植性、大规模输入、macOS `leaks` 泄漏检查）。
- `scripts/benchmark.py`：两组实验（计时：4 种结构 × 3 类数据 × N 从 10^3 到 2×10^6 共 11 档 × 3 个种子；比较次数：同一键集合用 200 个（N≤10^5）或 30 个（N=10^6）层数种子建表），数据写入 `data/results.json`、`data/steps.json`，图写入 `figures/`。
- `tests/sample.in`：README 和提交包中使用的手工小样例。
- `figures/`：报告使用的四张图（`example`、`time`、`list`、`steps`，PNG 与 PDF），提交 Git。
- `report/report.md`：报告正文的唯一权威来源。
- `scripts/build_report.py`、`scripts/report-style.tex`：沿用 Project 6 的构建器和仓库模板样式（含双引号转 TeX 引号、8 列表格宽度修正；本项目另加 7 列表格列宽），支持单独生成匿名版。
- `scripts/package_code.py`、`scripts/submission-readme.md`：同步提交包代码和提交包 README。
- `TA/`：实名报告 `yds_2026G17_P8.pdf`、`code/` 和 `README.md`。
- `Peer Review/`：匿名报告 `skip-lists.pdf`、`code/` 和 `README.md`。
- `opinion/`：复现记录和审批意见。
- `problem.md`：题面整理，只留在开发目录。
- `build/`、`data/`：本地输出，不提交（仓库根目录 `.gitignore` 的 `**/build/`、`**/data/` 已覆盖）。

## 编译、验证和计时

以下命令从 `skip-lists/` 执行，需要 GCC 或 Clang（C++17）、make 和 Python 3；测试脚本仅使用标准库，画图需要 matplotlib。

```bash
make
./build/skiplist < tests/sample.in
make check
make sanitize
make benchmark
python3 scripts/benchmark.py --plot-only
python3 scripts/benchmark.py --steps-only
```

`make` 输出 `build/skiplist`、`build/bench` 和 `build/gen`。样例前五行为 4 个 `inserted` 和 1 个 `exists`，最后打印 `size 3 levels 6` 及各层。`check` 在终端报告 9 组共 1,207 个用例（约 40 秒；在 macOS 上包括用 `leaks` 检查内存泄漏的 4 个用例，其他系统没有 `leaks` 时该组为 0 个）；`sanitize` 输出 `build/skiplist-san`、`build/bench-san`（ASan/UBSan），并运行其中 301 个较小用例。macOS 不支持 LeakSanitizer，因此泄漏检查用系统 `leaks` 工具。

`benchmark` 是报告表格和图的来源，约 10 分钟：计时实验约 5 分钟（每个输入建表一次、预热 1 次、正式 10 次取中位数，短于 2 ms 的回放重复后平均；不计程序启动、读入和建表），比较次数实验约 5 分钟（只计数，不计时）。输入文件缓存在 `data/instances/`（N=2×10^6 的单个文件约 21 MB，全部约 380 MB），结果写入 `data/results.json`、`data/steps.json`，图写入 `figures/{example,time,list,steps}.{png,pdf}`，终端同时打印报告用的表格数据。`--plot-only` 只从已有 JSON 重画图和表；`--steps-only` 只重跑比较次数实验，不动计时数据。新运行不会改写报告中的数值；计时受机器负载影响（作者测时机器上同时有其他程序运行），比较次数与机器无关。

## 报告构建与打包

报告另需 XeLaTeX、TeX Live 的 ctex 等宏包、Latin Modern / TeX Gyre / Fandol 字体，以及 `requirements.txt` 中的 markdown-it-py。

```bash
make report
python3 scripts/build_report.py --compile --anonymous
make package-code
```

实名和匿名 PDF 分别生成在 `build/skip-lists.pdf`、`build/skip-lists-anonymous.pdf`；LaTeX 和编译日志在 `build/md-report/`。构建器不修改 Markdown，也不覆盖提交 PDF。检查 PDF 内容、目录、分页及匿名信息后，才更新 `TA/yds_2026G17_P8.pdf` 与 `Peer Review/skip-lists.pdf`。

`make package-code` 先运行正确性检查，再仅同步 `code/` 中的四个源文件和提交目录 README，保留现有 PDF，并拒绝白名单之外的文件。报告中出现的 `scripts/` 路径指开发目录，不是提交包内容。

YiFeng Zheng 的审批流程及记录要求见 [opinion/README.md](opinion/README.md)。
