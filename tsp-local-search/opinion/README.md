# 复现与审批

- 编写负责人：YiFeng Zheng（YifengZheng），负责代码、测试、报告及意见处理。
- 审批负责人：YuJie Sun（YujieSun），负责独立复现和审阅。
- 当前状态：作者侧已完成代码、测试、实验和报告，并通过 `make check`、`make sanitize`；代码与实验由 Claude 按用户要求编写和运行。分工沿用"两人轮换"（Project 6 由 YuJie Sun 编写，本次由 YiFeng Zheng 编写），如需调整请在此说明。尚待 YuJie Sun 独立复现审批。

在本目录新建 `日期-YujieSun.md`，记录：姓名、日期、`git rev-parse HEAD`、环境、执行命令、关键输出、代码与报告问题、审批结论。作者在同一记录的"作者处理"部分回复，注明修复 commit。

建议从 `tsp-local-search/` 执行 `make check`、`make sanitize`、`make benchmark`（需要 numpy、scipy、matplotlib），另按 `TA/README.md` 在提交目录中编译运行。重点检查：

- 2-opt 移动 $(i,j)$ 的 $O(1)$ 增量公式 `move_delta`，以及 SA 中"翻转较短一段"`reverse_shorter` 是否与翻转 $i+1..j$ 得到同一回路；
- `hc` 结束时是否真是 2-opt 局部最优（检查器逐一枚举全部移动核对）；`hc-first` 在应用一步后继续扫描的写法是否合理；
- SA 的初温（起始路线上上坡增量均值，使接受概率为 0.5）、降温（$\alpha=0.95$，每级 $300n$ 个移动）和停止规则（连续 5 级接受且改变长度的移动少于 0.1%、且没有新最优）；网格数据上长度为 0 的移动不计入接受率，否则会永不停止；
- `hc-restart` 的时间预算取同一输入上 SA 的中位 CPU 时间，这是"相同时间"比较的依据；
- 质量基准：`scripts/bounds.py` 求子回路 LP 的最优值（Held–Karp 下界），带列生成（约化费用为负的边才加入）与割平面（最小割 < 2 的子集）；$n\le100$ 另用整数规划求精确最优；grid 数据最优值为 $100n$（报告 2.5 节给出证明）；
- 计时使用 CPU 时间（`std::clock`），而不是墙钟时间：作者运行时机器上有其他程序占用多个核心（见作者自查记录），换机器后绝对时间会变，相对快慢和路线长度应一致（同一种子的长度与机器无关）。

2026-12-09：作者侧完成与自查记录见 [2026-12-09-author-check.md](2026-12-09-author-check.md)。
