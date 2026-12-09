# 作者侧完成记录与自查

日期：2026-12-09。执行者：Claude（按用户要求编写代码、运行实验并撰写报告；作者为 YiFeng Zheng）。本记录是作者侧自查，不代替 YuJie Sun 的独立复现审批，也不是官方成绩。尚未提交 Git，记录中没有 commit 号。

环境：macOS 26.6，Apple M5，Apple clang 21.0.0，Python 3.9.6（numpy 2.0.2、scipy 1.13.1、matplotlib 3.9.4、markdown-it-py 3.0.0），TeX Live（XeLaTeX）。

## 依据

- 题面：Project 7 Local Search for TSP（20 分细则），整理见 `problem.md`。
- 写法：根目录 `AGENT.md` 和 `STYLE.md`；目录、构建器（含双引号转 TeX 引号、8 列表格宽度修正）和打包方式沿用 Project 6，只把标题预留表改为本报告的小节名。
- 文献 [1]–[8] 的作者、题名、刊名、卷期、页码、年份和 DOI 均用 Crossref API 逐条核对。内容核对：[5] Hajek 与 [8] Englert 等的结论按 OpenAlex/Crossref 提供的摘要核对（[8] 摘要明言对每个 $L_p$ 度量构造了 2-opt 需指数步的平面实例）；"Held–Karp 最好的 1-tree 下界等于子回路 LP 最优值"依据 Waterloo TSP 网站对 [7] 的书目说明；"2-opt 源自 Croes [2]"依据二手资料（Wikipedia 2-opt 条目及 Waterloo 书目），未打开 [2] 原文全文。网格最优值 $100n$、平面 2-opt 局部最优无交叉的论证是自行推导的。

## 设计要点

- 爬山法主版本为最优改进；首次改进版本和"相同 CPU 时间的随机重启（首次改进）"作为对照，以回答"跳出局部最优"和公平比较的问题。
- SA：随机 2-opt、Metropolis 准则、$T_0=\bar\Delta/\ln2$（起始上坡平均增量被接受概率 0.5）、每级 $300n$ 次移动、$\alpha=0.95$、连续 5 级"接受且改变长度的移动 < 0.1% 且无新最优"即停止。参数是在一个 n = 500 输入上试了几组后选定的，报告 3.6 节用 n = 200 的 α 与级长实验检验。
- 一开始停止规则按"全部被接受的移动"计数，在 grid 数据上长度为 0 的移动一直被接受，SA 不停止；改为只计改变长度的移动后解决，并在检查器中覆盖了 grid。
- 质量基准：最初用 1-tree 次梯度法估 Held–Karp 下界，在 cluster 数据上收敛很差（n = 500 只到约 42,000–44,000，而 LP 精确值 50,475），改为 `scripts/bounds.py` 直接求子回路 LP（列生成 + 最小割），并在 n ≤ 100 用整数规划求精确最优；n = 100 cluster 上与全边 LP 的值一致（35339.92）。
- 计时：本机运行期间有安卓模拟器（MuMuPlayer）持续高负载，`uptime` 显示 load average 约 32，墙钟时间波动明显，因此改用 CPU 时间（`std::clock`）。报告第 2.4、3.4 节与 Limitations 第 3 条已说明。

## 执行的命令与结果

从 `tsp-local-search/` 执行：

```bash
make              # 无警告
make check        # PASS：8 组 1,135 个用例，约 25 秒
make sanitize     # PASS：ASan/UBSan 下 380 个用例（main 与 gen 都带 sanitizer 编译），无报错
make benchmark    # 约 6.4 分钟（`time` 显示 381 s user，6:24 total）
make report
python3 scripts/build_report.py --compile --anonymous
make package-code # 先跑 make check（1,135 PASS），再同步 TA/ 与 Peer Review/
```

另做了两次检查器变异测试（`check.py --quick`）：把 `move_delta` 的最后一项乘 0.999、让首次改进不接受 j = n−1 的移动，检查器都报出 "hc-first is not a 2-opt local optimum" 并失败。

关键结果（mean gap 为相对下界，grid 为相对最优 100n；时间为 15 次运行 CPU 时间中位数）：

| 数据 | n | HC（最优改进） | 首次改进 | SA | 重启（SA 同时间） |
| --- | --- | --- | --- | --- | --- |
| uniform | 50 | 7.88%，0.116 ms | 10.43%，0.020 ms | 2.11%，53.2 ms | 1.72% |
| uniform | 500 | 11.13%，160 ms | 13.67%，2.10 ms | 4.09%，850 ms | 8.78% |
| cluster | 500 | 6.76%，166 ms | 8.68%，2.09 ms | 2.44%，1,180 ms | 5.59% |
| grid | 500 | 6.78%，132 ms | 7.25%，1.55 ms | 1.71%，774 ms | 4.90% |

n = 50 uniform 的三个输入上下界比精确最优低 1.22%～2.05%，所以小规模的 gap 有一部分来自下界本身（报告 Table 5 已列出）。

PDF：实名 18 页、匿名 18 页（匿名版去掉封面作者/审阅人/组号和 Author List、Declaration、Signatures 三章，目录随之变化），两份 LaTeX 日志均无 Overfull。逐页渲染检查了目录、表格、图和分页；为减少半空页，把两张单列图（cooling、tours）改为较扁的尺寸，并把"图 1、图 2 说明"一段移到 Table 2 之前。`pdftotext` 检查匿名 PDF 不含姓名、组号；PDF 元数据无作者字段。`Peer Review/README.md` 中唯一的 "17" 来自 `C++17`。

把 `TA/` 复制到临时目录，逐条执行其 README 中的全部命令：随机起始路线 `882.842712`，`hc` 与 `sa` 均为 `600.000000`、路线 `1 4 6 2 5 3`；sanitizer 版 `sa --seed 2` 第一行 `600.000000`，无 sanitizer 输出；`gen 500 grid 1` 上 `hc`、`sa`、`hc-restart --budget 500` 的长度与 README 描述的范围一致。执行前后提交目录文件列表相同。

## 需要审阅者留意

- **比较的公平性。** 重启版本使用首次改进（单次爬山比最优改进快约 75 倍），预算取同一输入上 SA 的中位 CPU 时间。若认为应改用最优改进重启或按评估次数而不是时间对齐，需要重跑 `make benchmark` 并修改报告第 3、4 章。
- **运行次数。** 每个输入 1 次预热 + 5 次运行（3 个输入共 15 次取中位数），少于仓库惯例的 10 次；原因是 SA 在 n = 500 单次约 1 s，报告 3.4 节已说明。
- **计时环境。** 计时时机器并不空闲，绝对时间可能偏大或波动；路线长度与机器无关（同一种子、同一编译器下可复现）。
- **SA 的结果不一定是 2-opt 局部最优**（Figure 3 那次运行还有 2 个改进移动，合计不到 4 个长度单位）；检查器只对三个爬山版本检查局部最优。
- **下界脚本不在提交包里。** 报告的 gap 依赖 `scripts/bounds.py`（需要 scipy）；提交 README 只说明它留在开发目录。若希望 TA 能复现 gap，可考虑把它加入 `code/`。
- **分工。** 按"两人轮换"假定本次由 YiFeng Zheng 编写、YuJie Sun 审批，需两人确认。

## 仍未完成

- YuJie Sun 的独立复现审批。
- Git 提交（按要求未提交）。
