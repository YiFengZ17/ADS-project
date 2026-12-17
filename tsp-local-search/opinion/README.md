# 复现与审批

- 编写负责人：YiFeng Zheng（YifengZheng），负责代码、测试、实验、报告及意见处理。
- 审批负责人：YuJie Sun（YujieSun），负责独立复现和审阅。
- 当前状态：YuJie Sun 已于 2026-12-17 完成独立复现审阅，所提问题已在 `ffe1d5e` 中修改，见 [2026-12-17-YujieSun.md](2026-12-17-YujieSun.md)；待 YiFeng Zheng 确认改动。

在本目录新建 `日期-YujieSun.md`，记录：姓名、日期、`git rev-parse HEAD`、环境、执行命令、关键输出、代码与报告问题、审批结论。作者在同一记录的"作者处理"部分回复，注明修复 commit。

建议从 `tsp-local-search/` 执行 `make check`、`make sanitize`、`make benchmark`，另按 `TA/README.md` 在提交目录中编译运行。重点检查：

- 所有算法输出的回路合法（`0..n-1` 排列）、打印长度准确、`hc` 结束时满足 2-opt 局部最优；
- `move_delta` 与 `apply_move`（包括翻转较短一侧环段的逻辑）是否正确处理边界情况；
- `gen.cpp` 在不同编译器下是否生成逐字节一致的输入，`grid` 类数据的最短回路长度是否确为 $100n$；
- 报告中对邻域探索策略、跳出局部最优机制、收敛速度与算法行为差异的分析是否有实测数据支持；
- 计时来自作者本机（Ubuntu 24.04.4 LTS、AMD Ryzen 7 H 255、GCC 13.3.0），换机器后绝对时间会变，但相对快慢趋势和同种子下的回路长度应一致。

2026-12-09：作者侧完成与自查记录见 [2026-12-09-author-check.md](2026-12-09-author-check.md)。
