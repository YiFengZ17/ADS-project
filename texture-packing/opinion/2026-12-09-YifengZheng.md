# Project 6（Texture Packing）复现、模拟评分与修改意见

- **审阅人**：YiFeng Zheng（YifengZheng）
- **日期**：2026-12-09
- **复现 commit**：`8a762eff176e798ac7c9cdde96baa6d164f46991`
- **审阅对象**：`texture-packing/TA/`（`yds_2026G17_P6.pdf`、`README.md`、`code/main.cpp`、`code/gen.cpp`）
- **环境**：Linux（WSL2, `6.6.87.2-microsoft-standard-WSL2` x86_64）、`g++ 13.3.0`、`Python 3.12.3`

---

## 一、独立复现记录

### 1. 仓库级测试（在 `texture-packing/` 下执行）

```bash
make check
make sanitize
```

关键输出：
- `make check`：全部通过（`PASS all: 1203 cases`，含 10 组手算用例、1000 组小规模随机与 Python 对照、160 组生成用例、9 组非法输入拦截、16 组生成器跨平台一致性检查、8 组大规模用例）。
- `make sanitize`：ASan + UBSan 全部通过（`PASS all: 217 cases`，无任何警告或报错）。

### 2. 提交包独立验证（按 `TA/README.md` 编译 `TA/code/`，产物输出到外部临时目录）

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic TA/code/main.cpp -o /tmp/own_pack
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic TA/code/gen.cpp -o /tmp/own_gen
g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer TA/code/main.cpp -o /tmp/own_pack_san
```

关键输出：
- 编译零警告。
- 示例输入（`5 10`）：FFDH 首行输出 `6 5`，NFDH 首行输出 `7 5`，Sleator（Sanitizer 版）首行输出 `6 5`，与 `TA/README.md` 完全一致。
- `cut` 数据（`n = 10000`, `seed = 1`）：
  - `ffdh 10000 1000 101157 100000 0.814503 0.788147 1.02246`（相对最优解比值约 1.0116）
  - `sleator 10000 1000 115499 100000 0.571942 0.551964 0.834876`（相对最优解比值约 1.1550）

### 3. 代码核查

- `LevelTree::first_fit` 每次优先向左子树下降，确保返回最低的可容纳层；`ffdh` 与 `ffdh-scan` 输出一致。
- `sleator` 对 `2 * w > W` 的宽纹理堆叠处理正确，对奇数 `W` 按 `[0, W/2)` 和 `[W/2, W)` 分裂处理合理。
- `TA/code/main.cpp` 与 `TA/code/gen.cpp` 共 61 行注释，函数与关键步骤注释简明准确，符合 `STYLE.md`。

---

## 二、按助教 Rubric 模拟评分

**模拟总分：19.0 / 20 + Bonus 1.0（合计 20.0 / 20）**

- **Item 1（1.0 / 1.0）**：封面包含标题、作者、审阅人、组号和日期；第一章问题背景、形式化定义与 NP-hard 动机清晰。
- **Item 2（2.0 / 2.0）**：第二章清楚说明了层排布、基于线段树的 FFDH 算法与示例、下界推导、正确性及近似比界（含自行推导的 2 倍上界与 Coffman et al. 的 1.7 界）。
- **Item 3（1.0 / 1.0）**：LaTeX 排版整洁、目录可点击、图表清晰、`TA/` 目录结构纯净合规。
- **Item 4（2.0 / 2.0）**：第三章包含完整的正确性测试汇总表与手算对照表、性能计时表与质量表，且附带跨编译器一致的用例生成器 `code/gen.cpp`，计时通过重复执行至 1 ms 保证精度。
- **Item 5（6.0 / 7.0 + Bonus 1.0）**：图表规范（坐标轴刻度合理、带误差棒），对规模、高度/宽度分布及与 NFDH/BFDH/Sleator 对比的分析扎实，**可得 Bonus 1.0 分**。但存在扣分风险：**实验全程固定条带宽度 W = 1000，仅变化最大纹理宽度 wmax，未显式做“条带宽度 W 与近似比关系”的实验与标题讨论**，严格按 Rubric 可能扣 1～2 分（此处先按扣 1.0 分计）。
- **Item 6（7.0 / 7.0）**：主程序、计时模式、数据生成器代码整洁、无警告、注释充分且全部测试通过。

---

## 三、修改意见（按优先级排序）

1. **【高优先级｜防 Item 5 扣 1～2 分】补齐“条带宽度 W 与近似比关系”的显式实验与分析**
   - Rubric Item 5 明确要求分析 **approximation ratio 与 strip width 的关系**（缺失最多扣 2 分）。
   - 当前虽然通过改变 `wmax`（50 到 1000，固定 `W = 1000`）在无量纲意义上等价于改变 `W / wmax`，但助教快速核对时容易因为没看到显式的“不同条带宽度 W”数据而扣分。
   - **建议**：在 `gen.cpp` 增加可选的条带宽度参数（或直接固定纹理宽度分布如 `[1, 100]`，变化 `W` 如 `100, 200, 500, 1000, 2000, 5000`），补一组小表/附图并在 4.3 节增加显式小节（如 `Strip width W`）讨论其影响（同时说明相对宽度 `wmax / W` 与绝对 `W` 离散化效应的联系）。
2. **【中优先级｜防 Item 2 细节挑刺】在 Chapter 2 显式给出整体时间复杂度小结**
   - 当前总时间复杂度 `O(n log n)` 写在 Abstract 和 4.1 节，第二章 2.2/2.3 节仅提到单次查询/更新为 `O(log n)`。
   - **建议**：在 2.2 或 2.5 节末尾补一两句或一张小表，明确写出 FFDH、NFDH、BFDH、Sleator 的总时间复杂度与近似比界，使 Chapter 2 完整覆盖 Item 2 的要求。
3. **【中优先级｜防 Item 6 误判缺少测试程序】在 README 与报告中更突出 `main.cpp` 的内置性能测试模式**
   - 当前提交包 `TA/code/` 内为 `main.cpp` 和 `gen.cpp`（Python 检查脚本留在了开发目录）。虽然 `main.cpp` 已内置计时测试模式（`pack ALGORITHM RUNS`），建议在 `TA/README.md` 顶部文件说明和报告附录中更醒目地标出其作为性能测试程序（test of performance program）的角色，避免助教按文件数误判缺少测试程序。
4. **【低优先级｜排版细节修复】修复 PDF 中几处细小排版瑕疵**
   - 摘要 `"level"`、表 1 标题 `"scan"` 与参考文献中的英文引号使用了直双引号 `"`，建议改为标准 LaTeX 引号。
   - 第 14 页 Declaration 一句 `titled“Texture Packing,”is` 混用了中文引号且缺少空格，建议改为标准英文引号并加空格。
   - 第 14 页参考文献 `[3]` 末尾多了一个孤立的 `Publisher.`，建议检查并修正链接格式。

---

## 四、审批结论

**有条件通过（建议按意见 1、2、4 补强后再正式提交）**。代码与复现质量很高，全部 1203 项正确性测试与 217 项 Sanitizer 测试均一次通过；补齐条带宽度 W 的显式实验与分析后，整份提交有望稳拿满分。

---

## 五、作者处理

- **日期**：2026-12-09。执行者：Claude（按作者要求修改、运行并重建报告），作者为 YuJie Sun。
- **修复 commit**：`93ef7fc`（生成器、检查器、实验脚本与图）、`bdf5cc5`（报告、构建器、提交包）。
- **环境**：macOS 26.6、Apple M5、Apple clang 21.0.0、Python 3.9.6、XeLaTeX。

1. **条带宽度 W（已处理）。** `code/gen.cpp` 新增可选参数 `n type seed [wmax hmax [W]]`，`W` 默认 1000，默认参数下的输出与修改前逐字节相同。新增 strip 实验（`python3 scripts/benchmark.py --strip-only`）：纹理宽 1～100、高 1～1000，`W` 取 100、200、500、1000、2000、5000，n = 1000 与 10^4，各 10 个种子，只测高度（与机器无关），原有计时数据和数值未改。报告 3.5 节新增 Figure 4 与 Table 4，并新增 4.4 节 “Strip Width and the Approximation Ratio”，讨论两种效应：`wmax/W` 接近 1 时每层右端空隙大（W = 100 时 FFDH 1.059，与 W = 1000、wmax = 1000 的 1.056 相当）；n 固定而 W 很大时层数很少，最后一层占比变大，即界中的 h_max 项（n = 1000、W = 5000 时 FFDH 1.102，n = 10^4 时降到 1.010）。由于这组新数据超过 8%，摘要和结论中 “n ≥ 1000 时 FFDH 在下界 8% 以内” 改为限定 W = 1000。
2. **Chapter 2 复杂度小结（已处理）。** 新增 2.6 节 “Summary of the Algorithms” 和 Table 1，列出 FFDH（树）、逐层扫描 FFDH、NFDH、BFDH、Sleator 的总时间和高度保证及出处；原 Table 1～3 顺延为 Table 2～4。
3. **性能测试程序（已处理）。** `TA/README.md` 与 `Peer Review/README.md`（由 `scripts/submission-readme.md` 同步）在文件树下说明两个源文件覆盖三个程序，计时一节改名为 “Performance test program”，并补充 W 参数和一个 strip 示例命令；报告 3.4 节与 Source Code Appendix 写明计时模式 `pack ALGORITHM RUNS` 是性能测试程序。
4. **排版（已处理）。** 根因是 `ctexart` 把 “ ” 当作中文标点（全角、吞掉前后空格），直双引号则印成直引号。`scripts/build_report.py` 现将所有双引号转换为 TeX 引号，摘要、表格标题、参考文献 [1][2] 和 Declaration 均已修正。参考文献 [3] 去掉孤立的 `Publisher` 链接，改为书名本身可点击。另修复新增 8 列表格的 0.3 mm Overfull。

**复查**：`make check` 1,275 个用例全部 PASS（生成用例 160→224、生成器一致性 16→24，新增 W = 100、5000 等情形）；`make sanitize` 225 个用例 PASS；实名 PDF 17 页、匿名 PDF 16 页，两份 LaTeX 日志均无 Overfull，逐页渲染检查了目录、表格、图和分页，匿名 PDF 不含姓名和组号；`make package-code` 后，`TA/` 与 `Peer Review/` 仍只有 `code/`、`README.md` 和一份 PDF。另将 `TA/` 复制到临时目录，逐条执行其 README 中的命令：样例 FFDH `6 5`、NFDH `7 5`、sanitizer 版 Sleator `6 5`，cut 数据下界 `100000`，strip 示例首行 `1000 5000`；执行后提交目录没有多出文件。

以上为作者侧处理，请 YiFeng Zheng 复核后确认是否可以作为 final 提交。
