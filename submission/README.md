# 计算机安全小组作业 · 三地址码优化器的模糊测试

[实验报告（PDF，5 页）](report.pdf) · [小组分工与个人贡献（PDF，1 页）](contributions.pdf)

洪正扬、杨舒共同完成所有环节，整体贡献各占 50%。实验通过比较优化前后的返回值和输出合法性，评价自编教学优化器上的四种输入生成方法。报告中的 M1 至 M6 都是人为植入的教学错误。

## 报告与附件对照

| 报告位置 | 可复核的内容 | 主要文件 |
| --- | --- | --- |
| 第 1 页 | 目标、整数语义、12 组输入和判定规则 | [语言规范](../docs/specification.md) · [解释器](../lab/ir.py) · [判定器](../lab/oracle.py) · [手算测试](../tests/test_core.py) |
| 第 2 页 | 预实验、四组输入方法、正常版与六个教学版本 | [预实验](../results/pilot/trials.csv) · [手写程序](../examples/) · [三组基线](../lab/generators.py) · [优化感知组](../lab/aware.py) · [优化器](../lab/optimizer.py) · [教学版本](../lab/versions.py) |
| 第 3 页 | 四组各 8 轮的合法数、覆盖和检出率 | [正式配置](../results/full/config.json) · [逐轮记录](../results/full/trials.csv) · [差异分类](../results/full/kinds.csv) · [判定口径比较](../results/full/prefix.csv) |
| 第 4 页 | 全覆盖与首次检出 M4 的顺序，修复回放 | [覆盖轨迹](../results/full/coverage.csv) · [首个差异](../results/full/firsts.json) · [归档样例](../tests/regression/M4.tac) · [修复补丁](../docs/M4.patch) · [修复前后计数](../results/repair.json) |
| 第 5 页 | 全覆盖后的新增组合、独立种子对照和适用范围 | [语料质量](../extension/data/full/quality.csv) · [新种子配置](../extension/data/new/config.json) · [逐轮数据](../extension/data/trials.csv) · [配对比较](../extension/data/contrasts.csv) · [复核摘要](../extension/data/audit.json) |

预实验和正式实验的原始记录分别在 [pilot](../results/pilot/cases.jsonl.gz) 和 [full](../results/full/cases.jsonl.gz)。[扩展实验](../extension/data/new/) 保存 140 条压缩输入流以及各流的实际运行顺序。每条流截取三个重叠前缀，按流汇总候选总数。

## 编译两份 PDF

[实验报告源码](report.tex) 和 [分工表源码](contributions.tex) 共用 [样式文件](course.sty)。请将这三个文件放在同一目录。图表均由 LaTeX 和 TikZ 排版，不依赖外部图片、系统中文字体或实验数据文件。

在项目根目录执行以下命令。Tectonic 0.17.0 首次使用时可能需要联网下载宏包和 Fandol 字体。输出放在单独的目录，保留已交付的 PDF。

```bash
mkdir -p build
cd submission
tectonic --outdir ../build report.tex
tectonic --outdir ../build contributions.tex
cd ..
```

也可在 `submission/` 下用带有 ctex、Fandol 和 TikZ 的 XeLaTeX 编译，每份源文件各运行两次以解析总页数和书签。

## 复核与重算

从项目根目录运行。前两项核对附件的 SHA-256。后面三项使用 Python 标准库，依次执行 17 项测试、核对图 2、重放预实验和正式实验的 52,500 个候选程序。

```bash
sha256sum --quiet -c SHA256SUMS
sha256sum --quiet -c extension/SHA256SUMS
python3 -B -m unittest -v
python3 -B submission/check_figure.py
python3 -B -m lab.audit
```

图 2 的核对脚本从覆盖轨迹和逐例记录分别找出两个首次发生的序号，再与汇总文件及报告中的绘图数据比对。语法组的种子 8101 在第 36 次全覆盖、第 160 次检出 M4，种子 8105 对应第 29 和 1,099 次。其余六轮的短横线表示未检出。

如需重算扩展统计，使用 Python 3.12 和 SciPy 1.11.4。以下命令只改动临时副本。不要用 Python 的 `-O` 选项跳过校验断言。

```bash
check_dir=$(mktemp -d)
cp -R extension/data/new extension/data/trials.csv "$check_dir/"
python3 -B -m extension.audit "$check_dir"
python3 -B -m extension.statistics_lab "$check_dir"
```

归档实验使用 Linux x86-64 和 Python 3.12.3。扩展实验应得到 2,213,522 个候选、963,575 个合法程序、420 个完整前缀。复核使用已经记录的时间戳。重新计时的吞吐量会随机器负载变化。
