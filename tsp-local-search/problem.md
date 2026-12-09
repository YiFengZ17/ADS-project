# Project 7 题面：Traveling Salesman Problem（20 分）

> 题面整理，只留在开发目录，不进入提交包。

The Traveling Salesman Problem (TSP) is a classic NP-hard optimization problem. Local Search can provide a heuristic framework for solving such problems. By defining neighborhood structures, evaluation functions and iterative strategies, it can output high-quality near-optimal solutions within acceptable time, and is widely applied in industrial scenarios like path planning and logistics scheduling.

This project requires you to implement 2 classic algorithms: Hill Climbing and Simulated Annealing. You are supposed to analyze the differences between the 2 algorithms: neighborhood exploration strategies, mechanisms to escape local optima, and differences in convergence speed. Try to explain the behavioral differences of the algorithms.

## Grading Policy

- Programming: Implement the 2 algorithms (6 pts.). All the codes must be sufficiently commented.
- Testing: Generate the test cases with 50 to 500 cities, and give the run time and solution quality table (2 pts.). Plot results for illustration (1 pt.). Write analysis and comments (5 pts.) on the differences between the 2 algorithms.
- Documentation: Chapter 1 (1 pt.), Chapter 2 (4 pts.), and finally a complete report (1 pt. for overall style of documentation).

## 本项目对题意的理解

- 平面欧氏 TSP：城市为整数坐标点，距离为欧氏距离（浮点），回路经过每个城市恰好一次并回到起点。
- 输入：第一行 `n`，之后 `n` 行 `x y`。输出：回路长度，以及按访问顺序排列的城市编号（0 起，按输入顺序编号）。
- 两种算法使用同一个 2-opt 邻域（翻转回路中的一段），便于只比较搜索策略：
  - Hill Climbing：从随机回路出发，按固定顺序扫描邻域，遇到第一个变短的移动就接受（first improvement），直到没有变短的移动（2-opt 局部最优）。另有同等计算量下的随机重启版本作对照。
  - Simulated Annealing：每步随机取一个 2-opt 移动，变短必接受，变长按 Metropolis 概率 $e^{-\Delta/T}$ 接受，温度按几何级数下降。
- 质量参照：grid 类数据最优长度已知（$100n$）；其余数据用所有运行中找到的最短回路作参照。
