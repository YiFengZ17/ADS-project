# ADS 小组项目

YiFeng Zheng、YuJie Sun，Group 17。这里放 ADS 各次实验的代码、报告和提交版本。

## 怎么合作

每次实验一人写代码、运行实验并写报告，另一人拉取后复现、审阅，把结果和建议放进 `opinion/`。角色可以互换，两人都可以直接提交到 `main`。

开始前 `git pull --ff-only`，完成后检查 `git diff`，再 `git add <本次修改的文件>`、`git commit`、`git push`。尽量别同时改同一文件；推送冲突先整合更新，不强制推送。复现意见写明环境、命令和对应 commit，作者处理后在意见文件里回复。

如果自己已经提交、但 `git push` 被拒：工作区干净后执行 `git pull --rebase`；有冲突时保留双方有效修改，`git add <冲突文件>` 后 `git rebase --continue`，重新检查再 `git push`。开始前有未提交修改时先提交或 stash。

## 文件在哪

```text
ADS/
├── AGENTS.md / AGENT.md    # AI 入口与项目工作约定
├── templates/report/      # 打包好的课程报告排版模板
├── compare-trees/          # 第一次实验
├── shortest-path-heaps/    # 第二次实验：Dijkstra + 二叉堆 / Fibonacci 堆
│   ├── code/              # 日常开发代码
│   ├── report/report.md    # 报告正文
│   ├── figures/           # 报告使用的图
│   ├── TA/                # 实名提交版
│   ├── Peer Review/       # 匿名提交版
│   ├── opinion/           # 复现记录、意见和处理结果
│   ├── scripts/           # 构建与分析入口
│   ├── Makefile
│   └── build/、data/       # 本地生成，不上传 Git
├── recover-design/        # 第三次实验：Recover the Design
├── knapsack-dp/           # 第四次实验：Improving Dynamic Programming for Knapsack
├── shopping-coupons/      # 第五次实验：Shopping With Coupons
├── texture-packing/       # 第六次实验：Texture Packing
├── tsp-local-search/      # 第七次实验：Traveling Salesman Problem
└── skip-lists/            # 第八次实验：Skip Lists
```

Project 3 位于 `recover-design/`（Recover the Design），沿用上述子目录；YiFeng Zheng 编写，YuJie Sun 复现审批，已修复本地搜索性能问题，并按 20 分评分细则修订了代码注释、测试和报告，待独立复现审批。具体命令见 [Project 3 README](recover-design/README.md)。

Project 4 位于 `knapsack-dp/`（Improving Dynamic Programming for Knapsack），沿用上述子目录；YuJie Sun 编写，YiFeng Zheng 复现审批。实现 DP-1、教材 3.4/3.5 节的列表 DP 与上界剪枝，以及 Bonus 的 $O(n+w^3)$ 算法，待独立复现审批。具体命令见 [Project 4 README](knapsack-dp/README.md)。

Project 5 位于 `shopping-coupons/`（Shopping With Coupons），沿用上述子目录；YiFeng Zheng 编写，YuJie Sun 复现审批。贪心地从最便宜的“商品 + 优惠券”组合买起，实现了暴力排序、最小堆和二分阈值三种方法，待独立复现审批和在线评测。具体命令见 [Project 5 README](shopping-coupons/README.md)。

Project 6 位于 `texture-packing/`（Texture Packing），沿用上述子目录；YuJie Sun 编写，YiFeng Zheng 复现审批。主算法为 FFDH（用线段树找最低可放的层，$O(n\log n)$），Bonus 对比 NFDH、BFDH 和 Sleator 算法，待独立复现审批。具体命令见 [Project 6 README](texture-packing/README.md)。

Project 7 位于 `tsp-local-search/`（Traveling Salesman Problem），沿用上述子目录；YiFeng Zheng 编写，YuJie Sun 复现审批。在统一 2-opt 邻域上实现 Hill Climbing（含同等评估次数的随机重启对照）与 Simulated Annealing，在 uniform、cluster、grid 三类 50～500 城市规模上对比探索策略、跳出局部最优机制与收敛速度，待独立复现审批。具体命令见 [Project 7 README](tsp-local-search/README.md)。

Project 8 位于 `skip-lists/`（Skip Lists），沿用上述子目录；YuJie Sun 编写，YiFeng Zheng 复现审批。实现查找、插入、删除及性能测试程序 `bench.cpp`，证明期望比较次数不超过 $L(N)/p+1/(1-p)+1$，并与实测比较次数对照，待独立复现审批。具体命令见 [Project 8 README](skip-lists/README.md)。

新实验沿用上面的子目录。模板用法见 `templates/report/README.md`；现有实验的依赖、运行和报告生成方法见 `compare-trees/README.md` 与 `shortest-path-heaps/README.md`。

本地输入、计时数据、构建缓存和 Claude 配置不上传。正式提交 PDF 和报告图保留在仓库，方便互相审阅。
