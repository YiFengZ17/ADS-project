# Project 7 — Local Search for the Traveling Salesman Problem

Group 17。编写：YiFeng Zheng（YifengZheng）；审批：YuJie Sun（YujieSun）。实现为 C++17：平面欧氏 TSP 上的爬山法（Hill Climbing）与模拟退火（Simulated Annealing），邻域均为 2-opt，单个移动的长度变化 $O(1)$ 计算。爬山法主版本为最优改进，另有首次改进版本和"与 SA 相同 CPU 时间的随机重启"版本，所有方法从同一随机起始路线出发。题面整理、评分细则和本项目对题意的理解见 [problem.md](problem.md)。

## 文件

- `code/main.cpp`：全部算法和计时模式。`./tsp hc|hc-first|hc-restart|sa|random [--seed S] [--alpha A] [--steps K] [--budget MS] < input` 输出路线长度和路线（城市编号 1..n，从城市 1 开始）；`--trace` 输出收敛轨迹；`--runs R` 为计时模式（性能测试程序）。
- `code/gen.cpp`：测试数据生成器（uniform / cluster / grid 三类，坐标为 [0, 10000] 内整数；grid 要求 n 为偶数，最优路线长度恰为 100n），任何编译器生成同一份数据。
- `scripts/check.py`：正确性测试（手工用例、n ≤ 10 与动态规划精确最优对照、生成数据、增量求和与真实长度一致、种子与计时模式、非法输入、生成器可移植性、下界与精确最优），并逐一枚举检查爬山法结果是 2-opt 局部最优。
- `scripts/bounds.py`：质量基准。子回路 LP（Held–Karp 下界，SciPy/HiGHS，割平面 + 按约化费用加边）；`--exact` 另用整数规划求精确最优（仅适合 n ≤ 100 左右）。
- `scripts/benchmark.py`：三组实验（规模 × 数据类型的时间与质量；n = 200 时 SA 降温参数的影响；n = 500 一个输入上的收敛轨迹），数据写入 `data/*.json`，图写入 `figures/`。
- `tests/sample.in`：手工小样例（2 × 3 网格，最优长度 600）。
- `figures/`：报告使用的五张图，提交 Git。
- `report/report.md`：报告正文的唯一权威来源。
- `scripts/build_report.py`、`scripts/report-style.tex`：沿用 Project 6 的构建器和仓库模板样式，支持单独生成匿名版。
- `TA/`：实名报告 `yds_2026G17_P7.pdf`、`code/` 和 `README.md`。
- `Peer Review/`：匿名报告 `tsp-local-search.pdf`、`code/` 和 `README.md`。
- `opinion/`：复现记录和审批意见。
- `problem.md`：题面整理，只留在开发目录。
- `build/`、`data/`：本地输出，不提交。

## 编译、验证和计时

以下命令从 `tsp-local-search/` 执行，需要 GCC 或 Clang（C++17）、make 和 Python 3；检查器与实验脚本另需 numpy、scipy（下界与精确最优），画图需要 matplotlib（见 `requirements.txt`）。

```bash
make
./build/tsp hc < tests/sample.in
make check
make sanitize
make benchmark
python3 scripts/benchmark.py --plot-only
```

`make` 输出 `build/tsp` 和 `build/gen`。样例第一行应为 `600.000000`。`check` 在终端报告 8 组共 1,135 个用例（约 25 秒）；`sanitize` 输出 `build/tsp-san`、`build/gen-san`（ASan/UBSan），并运行其中 380 个较小用例（约 1 分钟）。

`benchmark` 是报告表格和图的来源：`main`（uniform / cluster / grid × n = 50, 100, 200, 300, 400, 500 × 3 个生成种子；每个输入 1 次预热 + 5 次运行，种子 1～5；`hc-restart` 的预算取同一输入上 SA 的中位 CPU 时间）、`cooling`（n = 200 的 3 个 uniform 输入，α 取 0.8～0.99、每级移动数取 10n～1000n，各 3 次运行）和 `trace`（uniform n = 500 种子 1 上四种方法的收敛轨迹）。计时为 CPU 时间（`std::clock`），不含读入和建距离表。输入文件缓存在 `data/instances/`，下界与精确最优缓存在 `data/reference.json`，结果写入 `data/main.json`、`data/cooling.json`、`data/trace.json`，图写入 `figures/{time,gap,convergence,cooling,tours}.{png,pdf}`，终端同时打印报告用的表格数据。全部实验约 6.5 分钟。`--plot-only` 只从已有 JSON 重画图和表。新运行不会改写报告中的数值。

## 报告构建与打包

报告另需 XeLaTeX、TeX Live 的 ctex 等宏包、Latin Modern / TeX Gyre / Fandol 字体，以及 `requirements.txt` 中的 markdown-it-py。

```bash
make report
python3 scripts/build_report.py --compile --anonymous
make package-code
```

实名和匿名 PDF 分别生成在 `build/tsp-local-search.pdf`、`build/tsp-local-search-anonymous.pdf`；LaTeX 和编译日志在 `build/md-report/`。构建器不修改 Markdown，也不覆盖提交 PDF。检查 PDF 内容、目录、分页及匿名信息后，才更新 `TA/yds_2026G17_P7.pdf` 与 `Peer Review/tsp-local-search.pdf`。

`make package-code` 先运行正确性检查，再仅同步 `code/` 中的两个源文件和提交目录 README（来自 `scripts/submission-readme.md`），保留现有 PDF，并拒绝白名单之外的文件。报告中提到的下界脚本和 `scripts/` 路径指开发目录，不是提交包内容。

YuJie Sun 的审批流程及记录要求见 [opinion/README.md](opinion/README.md)。
