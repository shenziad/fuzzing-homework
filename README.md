# 三地址码优化器的模糊测试

## 计算机安全课程作业

**[实验报告（5 页 PDF）](submission/report.pdf)** · [两人分工与个人贡献（1 页 PDF）](submission/contributions.pdf) · [LaTeX 源码、附件索引与复核说明](submission/README.md)

本项目用自编的直线三地址码优化器，检验程序优化前后的返回值是否一致。四种输入生成方法各完成 8 轮正式实验。语法组和优化感知组每轮的行与条件出口覆盖率均达 100%，其中语法组在 2 轮中检出人工植入的 M4 错误，优化感知组在 8 轮中全部检出。两次语法组检出都发生在全覆盖之后，详见报告第 4 页的逐轮对照图。

报告和分工表位于 `submission/`。项目源码、输入和实验归档保留在下列原始目录。主程序只依赖 Python 标准库，归档运行环境使用 Python 3.12.3。

## 实验归档与补充材料

[Stage 1–11 整合记录（16 页，历史资料）](extension/report.pdf) · [13 张实验图表](extension/figures/) · [扩展实验复现说明](extension/README.md)

| 实验 | 内容 | 数据 |
| --- | --- | --- |
| Stage 1–6 | 实现六类优化，比较四种输入生成方法，复现并修复教学缺陷 | [原报告](docs/report.pdf) · [逐轮记录](results/full/trials.csv) |
| Stage 7–10 | 回放 52,500 条候选记录，分析输入质量、结构多样性、覆盖饱和和离线反馈 | [语料统计](extension/data/full/quality.csv) · [反馈分析](extension/data/full/signals.csv) |
| Stage 11 | 7 个配置、20 个新种子、3 种预算，合计 2,213,522 个候选程序 | [统计汇总](extension/data/summary.csv) · [配对对比](extension/data/contrasts.csv) |

原实验中，语法组达到行与分支全覆盖后，每轮平均仍新增 17.88 种优化组合。在扩展实验中，每轮同取 500 个合法程序，优化感知组的返回依赖链平均比语法组长 1.645 层，优化组合少 5.15 种。本文的检出率针对人工植入的教学缺陷。

[语义规范与判定依据](docs/specification.md) · [扩展实验审计结果](extension/data/audit.json) · [回归用例](tests/regression/)

## 快速运行

在项目根目录执行。第一条命令应输出 `return 16`，第二条运行全部 17 个测试。

```bash
python3 -m lab examples/demo.tac
python3 -m unittest -v
python3 -m lab tests/regression/M4.tac --x 1 --y -1
```

下面的命令特意选择 M4 教学错误版本，将显示原程序返回 0、错误版本返回 9，并以状态 1 退出。省略 `--version` 即使用修复版。

```bash
python3 -m lab tests/regression/M4.tac --version M4 --x 1 --y -1
```

## 复现 Stage 1–6

保留原始归档，另选尚不存在的实验子目录。脚本拒绝覆盖已有试验目录。先运行预实验并阅读其结果，再做四组比较。每组轮换次序，使用相同尝试预算。

```bash
python3 -m lab.run pilot rerun/pilot
python3 -m lab.run full rerun/full
python3 -m lab.analyze rerun/full
python3 -m lab.run replay rerun/pilot
python3 -m lab.run replay rerun/full
python3 -m lab.repair rerun
python3 -m lab.audit rerun/pilot rerun/full
```

默认预实验使用 3 × 500 次，正式实验使用 8 × 1,500 次，均为每组预算。快速检查可运行 `python3 -m lab.run full smoke --repeats 2 --budget 100`。较小预算下某轮可能没有合法输入或没有检出，相关比率或时间留空。计时与机器负载有关。为复现输入顺序，使用相同 Python 版本，保持 `examples/` 的文件名与内容不变。

仅验证归档时运行 `python3 -m lab.audit`。它会用种子逐例重建输入，比较无插桩和插桩结果，复核所有教学缺陷的逐例判定、规则统计、行与分支覆盖，不要求耗时一致。运行 `python3 -m lab.repair` 会重建 [M4 的修复补丁](docs/M4.patch)，对归档中每个合法程序分别执行错误版和修复版，输出 [修复前后计数](results/repair.json)。

## Stage 1–6 对应的文件

| 阶段 | 实现或证据 |
| --- | --- |
| 1 语义建模 | [规范](docs/specification.md) 定义语言、变换条件、测试边界与判定方法 |
| 2 实验对象 | [解释器](lab/ir.py)、[优化器](lab/optimizer.py)、[判定器](lab/oracle.py)、[记录器](lab/run.py)、[独立手算测试](tests/test_core.py) |
| 3 基线观察 | [三种生成方法](lab/generators.py)、[预实验](results/pilot/trials.csv) |
| 4 改进 | [优化感知生成](lab/aware.py)，对复用与失效条件构造正反例 |
| 5 对照 | [八轮汇总](results/full/summary.csv)、[触发频率](results/full/rule_rates.csv)、[预算与口径复核](results/full/prefix.csv) |
| 6 修复与回归 | [教学版本](lab/versions.py)、[修复](lab/repair.py)、[真实生成的回归程序](tests/regression/)、[回归测试](tests/test_regression.py) |

## 如何读数据

- `config.json` 保存平台、种子、预算和 12 组输入。每个候选程序都记入 `cases.jsonl.gz`，按运行顺序存放。每行含组别、种子、序号、源码、静态检查状态、轮内累计秒数。合法记录另有赋值条数、变换次数和触发的教学缺陷。重复样本照计，`unique_valid` 按轮内合法源码文本去重。
- `trials.csv` 每行一轮。`summary.csv` 给出非空轮数 n、算术均值与样本标准差。比率存为 0 到 1 的小数。六个规则列是触发过该规则的程序数。M1 至 M6 列是该轮是否检出相应版本。
- `coverage.csv` 在首条、覆盖变化及末条记录累计命中数和静态分母，时间按完成候选时计。`firsts.json` 保留每轮每个缺陷的首个反例。正常版的差异单独写在 `clean_issues.json`。无插桩重放结果见 `replay.json`。
- 正式实验中 `size.csv` 按赋值条数统计，`differing` 为至少区别一个缺陷版的合法程序数。`kinds.csv` 分开统计返回值差异与非法输出，未命中的组合省略。`prefix.csv` 为事后等时、等次数前缀和仅比较数值的敏感性分析。等时前缀仅计已完成的程序。`rule_rates.csv` 为逐轮规则触发率的均值和波动。
- D 对 M4 的检出由 2/8 轮（C）增至 8/8 轮。只看返回值差异时 D 的 M5 全部被排除。请勿把人工缺陷的检出率理解为发现真实编译器缺陷的概率。

## Stage 1–6 历史报告与图表

7 页的阶段报告已随项目归档。若要重排这份历史报告，运行 `python3 docs/report.py`。仅排版需要 ReportLab 4.4.9、Poppler 的 pdftoppm 以及 Linux 下的 Droid Sans Fallback 和 DejaVu 字体。排版脚本读取归档表格，包含为本次固定种子撰写的分析文字与表格，不能直接当作任意新实验的自动报告。五张图都提供 PNG 和矢量 PDF。

理论背景参见 Cornell CS 4120 的 [数据流分析讲义](https://www.cs.cornell.edu/courses/cs4120/2026sp/notes/) 和 [冗余消除讲义](https://www.cs.cornell.edu/courses/cs4120/2026sp/notes.html?id=redund_elim)。文法、实验参数、测试程序、植入缺陷、图表与结果均来自本项目。
