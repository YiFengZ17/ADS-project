# Project 8 题面：Skip Lists（20 分）

> 题面整理，只留在开发目录，不进入提交包。

Skip list is a data structure that supports both searching and insertion in $O(\log N)$ expected time. This project requires you to introduce the skip lists, and to implement insertion, deletion, and searching in skip lists. A formal proof is expected to show that the expected time for the skip list operations is $O(\log N)$. You must generate test cases of different sizes to illustrate the time bound.

## Grading Policy

- Programming: Implement the functions (6 pts.). Write a test of performance program (1 pt.). All the codes must be sufficiently commented.
- Testing: Generate the test cases and give the run time table (2 pts.). Plot the run times vs. input sizes for illustration (2 pts.). Write analysis and comments with the proofs (5 pts.). The analysis must be based on your testing results.
- Documentation: Chapter 1 (1 pt.), Chapter 2 (2 pts.), and finally a complete report (1 point for overall style of documentation).

## 本项目对题意的理解

- 题面没有给输入输出格式，本项目自定：`code/main.cpp` 从标准输入逐行读取 `I key`（插入）、`D key`（删除）、`S key`（查找）和 `P`（按层打印结构），每条命令输出一行结果；键为 64 位有符号整数，集合中不存重复键（重复插入输出 `exists`）。
- "introduce the skip lists" 对应报告第 1 章（用自己的话介绍跳表，与有序链表、平衡树的关系）和第 2 章（结构、查找、插入、删除、随机层数、正确性）。
- "formal proof" 对应报告第 4.1～4.3 节：证明一次查找的期望比较次数不超过 $L(N)/p+1/(1-p)+1$（$L(N)=\log_{1/p}N$），插入、删除在此基础上只多期望 $O(1)$ 次指针修改，期望空间 $O(N)$；并给出本项目自行推导的精确期望公式，与实测比较次数对照。
- "test of performance program" 是 `code/bench.cpp`：读取 `code/gen.cpp` 生成的操作文件，建表一次（不计时），其余阶段预热 1 次、正式 10 次取中位数，输出每阶段每次操作的时间与比较次数。
- "test cases of different sizes"：$N$ 取 $10^3$～$2\times10^6$ 共 11 档，三类数据（随机顺序建表、升序建表、混合操作），每档 3 个种子；对照 $p=1/4$ 的跳表、`std::set` 和有序链表（仅 $N\le10^4$）。
