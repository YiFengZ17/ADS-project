# Project 7 — Traveling Salesman Problem

Group 17。编写：YiFeng Zheng（YifengZheng）；审批：YuJie Sun（YujieSun）。实现为 C++17：在同一个 2-opt 邻域上实现 Hill Climbing（`hc`，单次爬山）、同等评估次数的随机重启 Hill Climbing（`hc-restart`）以及 Simulated Annealing（`sa`，Metropolis 准则与几何降温）。题面整理和本项目对题意的理解见 [problem.md](problem.md)。

## 文件

- `code/main.cpp`：全部算法以及 `tour` / `stats` / `trace` 三种模式。`./tsp hc|hc-restart|sa SEED [tour|stats|trace [FACTOR]] < input`，默认 `FACTOR = 50`（SA 尝试 $50n^2$ 次随机移动，`hc-restart` 使用相同总评估次数）。
- `code/gen.cpp`：测试数据生成器（`uniform` / `cluster` / `grid` 三类，坐标在 $[0, 10000]^2$；`grid` 间距 100 且至少一边为偶数，最优回路长度恰为 $100n$），不同编译器生成同一份数据。
- `scripts/check.py`：正确性测试（手工用例、随机小用例与 Python 逐步骤对照、$n \le 8$ 暴力最优检查、生成数据、大规模输入、非法输入、生成器可移植性）。
- `scripts/benchmark.py`：三组实验（3 类布局 × 7 档规模 $n \in \{50, 100, 150, 200, 300, 400, 500\}$ 的计时与质量；$n = 200$ 的预算扫描；单次运行收敛轨迹），数据写入 `data/*.json`，图写入 `figures/`。
- `tests/sample.in`：手工小样例（$2 \times 3$ 网格，间距 10，最优长度 `60.000`）。
- `figures/`：报告使用的四张图，提交 Git。
- `report/report.md`：报告正文的唯一权威来源。
- `scripts/build_report.py`、`scripts/report-style.tex`：沿用仓库模板样式，支持单独生成匿名版。
- `TA/`：实名报告 `yds_2026G17_P7.pdf`、`code/` 和 `README.md`。
- `Peer Review/`：匿名报告 `tsp-local-search.pdf`、`code/` 和 `README.md`。
- `opinion/`：复现记录和审批意见。
- `problem.md`：题面整理，只留在开发目录。
- `build/`、`data/`：本地输出，不提交。

## 编译、验证和实验

以下命令从 `tsp-local-search/` 执行，需要 GCC 或 Clang（C++17）、make 和 Python 3；测试脚本仅使用标准库，画图需要 matplotlib，构建报告需要 `requirements.txt` 中的 markdown-it-py。

```bash
make
./build/tsp hc 1 < tests/sample.in
./build/tsp sa 1 < tests/sample.in
make check
make sanitize
make benchmark
python3 scripts/benchmark.py --plot-only
```

`make` 输出 `build/tsp` 和 `build/gen`。样例第一行应为 `60.000`。`check` 在终端报告 6 组共 493 个用例（约 50 秒）；`sanitize` 输出 `build/tsp-san`（ASan/UBSan），并运行其中 111 个较小用例。

`benchmark` 是报告表格和图的来源：`size`（3 类布局 × 7 档规模 × 3 个输入 × 3 个算法，每个输入预热 1 次、正式运行 10 个种子，单线程顺序计时）、`reference`（`uniform` 和 `cluster` 每个输入跑 2 次 10 倍长度的 SA 作为质量参照）、`budget`（$n = 200$ `uniform`，6 档预算因子 `1, 3, 10, 25, 50, 150`）和 `trace`（$n = 200$ `uniform` 单次运行轨迹）。输入文件缓存在 `data/instances/`，结果写入 `data/{size,reference,budget,trace}.json`，图写入 `figures/{time,quality,convergence,tours}.{png,pdf}`，终端同时打印报告用的表格数据。全部实验约需 4 分钟。`--plot-only` 只从已有 JSON 重画图和表。新运行不会改写报告中的数值。

## 报告构建与打包

报告另需 XeLaTeX、TeX Live 的 ctex 等宏包、Latin Modern / TeX Gyre / Fandol 字体，以及 `requirements.txt` 中的 markdown-it-py。

```bash
make report
python3 scripts/build_report.py --compile --anonymous
make package-code
```

实名和匿名 PDF 分别生成在 `build/tsp-local-search.pdf`、`build/tsp-local-search-anonymous.pdf`；LaTeX 和编译日志在 `build/md-report/`。构建器不修改 Markdown，也不覆盖提交 PDF。检查 PDF 内容、目录、分页及匿名信息后，才更新 `TA/yds_2026G17_P7.pdf` 与 `Peer Review/tsp-local-search.pdf`。

`make package-code` 先运行正确性检查，再仅同步 `code/` 中的两个源文件和提交目录 README，保留现有 PDF，并拒绝白名单之外的文件。报告中出现的 `scripts/` 路径指开发目录，不是提交包内容。

YuJie Sun 的审批流程及记录要求见 [opinion/README.md](opinion/README.md)。
