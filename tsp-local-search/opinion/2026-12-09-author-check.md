# 作者侧完成记录与自查

日期：2026-12-09。作者：YiFeng Zheng（按本机协作分工完成 Project 7 代码、测试、实验与报告）。本记录是作者侧自查，不代替 YuJie Sun 的独立复现审批，也不是官方成绩。

环境：Ubuntu 24.04.4 LTS，AMD Ryzen 7 H 255，GCC 13.3.0，Python 3.12.3（虚拟环境 `.venv` 安装 matplotlib 与 markdown-it-py），TeX Live（XeLaTeX）。

## 依据

- 题面：8-1 Traveling Salesman Problem（20 分细则），整理见 `problem.md`。
- 写法：根目录 `AGENT.md` 和 `STYLE.md`；目录结构、报告构建器和打包脚本沿用 Project 6。
- 文献：[1] CLRS 第 4 版第 34 章（TSP 的 NP-完全性）；[2] Croes 1958（2-opt 翻转）；[3] Kirkpatrick、Gelatt、Vecchi 1983（模拟退火）；[4] Metropolis 等 1953（Metropolis 接受准则）；[5] Englert、Röglin、Vöcking 2014（欧氏 2-opt 最坏指数步数）。各条目的卷期页码与 DOI 已通过网络文献索引核对。

## 执行的命令与结果

从 `tsp-local-search/` 执行：

```bash
make check        # PASS：6 组 493 个用例，约 50 秒（含 n <= 8 暴力最优与 Python 逐步骤对照）
make sanitize     # PASS：ASan/UBSan 下 111 个用例，零报错
MPLCONFIGDIR=/tmp/matplotlib ../.venv/bin/python scripts/benchmark.py   # 三组实验约 3 分 48 秒
../.venv/bin/python scripts/build_report.py --compile
../.venv/bin/python scripts/build_report.py --compile --anonymous
python3 scripts/package_code.py
```

另从 `TA/` 逐条执行 `TA/README.md` 中的全部命令（输出均写入外部临时目录）：样例 `hc` 与 `sa` 首行均为 `60.000`，sanitizer 版 `sa` 输出 `60.000` 且无报错；`gen 200 grid 1` 上 `hc`、`hc-restart`、`sa` 长度分别为 `21283.405`、`20911.270`、`20331.371`（最优 `20000.000`）。执行后 `TA/` 与 `Peer Review/` 均无白名单之外的文件。

实名 PDF 15 页、匿名 PDF 14 页，LaTeX 零 Overfull，已逐页渲染检查目录、公式、表格、图与分页；匿名 PDF 与 `Peer Review/README.md` 已核查无姓名、组号或身份占位词。按 `STYLE.md` 简化了报告措辞与段落结构，去掉生僻专业表达，保持实验数值、图表与理论依据不变。

## 需要审阅者留意

- **邻域与对照设置。** 为只比较搜索策略，Hill Climbing 与 Simulated Annealing 共用同一套 2-opt 邻域；同时增加同等评估次数的随机重启版 `hc-restart`，避免“单次爬山早停 vs 长时间退火”的不公平比较。
- **质量参照。** `grid` 布局的最短回路确切为 $100n$；`uniform` 与 `cluster` 在 $n \ge 50$ 时最优值未知，采用全部常规运行加上每组两次 $500n^2$ 步长退火所找到的最短回路作参照，报告第 3.3 与 4.6 节已说明。
- **cluster 布局下 SA 终点。** 实测在 `cluster` $n = 500$ 上 SA 结束时 0% 为严格 2-opt 局部最优（因簇间长边抬高了 $T_0$ 与 $T_{\text{end}}$），但平均差距仍仅 1.42%（优于 `hc-restart` 的 5.17%），报告 4.2 与 4.6 节已讨论此现象及“末尾补一次 HC 精修”的改进方向。

## 仍未完成

- YuJie Sun 的独立复现与审批。
