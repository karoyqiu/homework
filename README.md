# homework

生成可打印的中文 A4 数学练习试卷。一般将答案单独排在末尾；四则混合运算练习每份题答同页。

## 安装

需要 Python 3.10 或更高版本。

```bash
python -m pip install -r requirements.txt
```

## 组卷入口

| 入口 | 生成内容 |
| --- | --- |
| `multiplication_grade4.py` | 四年级上册乘法练习：10 道口算，一个因数含 2 位“有效数字”且不超过四位数，另一个因数含 1 位“有效数字”且不超过三位数（此处指非零数字个数，如 `2800×40`、`304×50`）；10 道竖式计算，其中 8 道三位数乘两位数、2 道两位数乘两位数。两个因数均不为 1（允许 10、100、101 等），每题以 50% 概率交换因数位置；全卷题目不重复，交换因数仍视为同一道题；竖式题不限制末尾是否为零，给横式并留出列竖式空间。题目一页，乘积答案一页。 |
| `set_square_arithmetic_grade4.py` | 四年级上册三角尺拼角与四则混合运算填空：10 道三角尺拼角填空（5 道正向看拼接图求拼成角、3 道逆向拆分、2 道借平角/直角求差，拼接图与正向题干均不含度数）+ 10 道 1000 以内四则混合运算填空（7 道直接算结果、3 道缺数填空，约半数含小括号，除数为一位数且整除）。题目一页，答案一页。 |
| `arithmetic_grade4.py` | 四年级 1000 以内四则混合运算填空：14 道填结果、6 道缺数填空，10 道带小括号，除数为一位数且整除。每份题答同页。 |
| `count_shapes_arithmetic_grade4.py` | 四年级图形计数与四则混合运算：6 道“条带计数图”填空（之字形折线把大四边形分成 5—7 个小三角形，数平行四边形与梯形；每份结构不重复且答案形式互不相同，答案由几何核对图中全部连续小三角形并集自动分类得出）+ 10 道 1000 以内四则混合运算（直接写出得数，约三成含小括号，除数为一位数且整除）。因答案较少，参考答案与题目同页，每份一页。 |
| `$geometry-statistics-grade4` | 人教版四年级上册第五、六单元综合练习。每次原创一份，17 题（含 5 道选择题）覆盖六个主干板块，两页题目、一页答案。 |

### 多位数乘两位数

无必填参数；默认每次随机生成试卷。

```bash
python multiplication_grade4.py
```

| 参数 | 用途 | 必填 | 默认值 |
| --- | --- | --- | --- |
| `--output` | 输出 PDF 路径，必须以 `.pdf` 结尾；自动创建父目录，同路径文件会被覆盖 | 否 | `output/multiplication_grade4.pdf` |
| `--seed` | 整数随机种子，相同种子生成相同题目 | 否 | 不固定，每次随机 |
| `--copies` / `-n` | 一次生成的份数，仅接受正整数；每份重新随机出题，同一份内题目不重复，份与份之间允许重复；相同种子和份数复现整批题目 | 否 | `1` |

指定输出位置和随机种子：

```bash
python multiplication_grade4.py --output output/example.pdf --seed 42
```

一次生成 3 份题目及对应答案，写入同一个 PDF（前 3 页为题目，后 3 页为对应答案）：

```bash
python multiplication_grade4.py --copies 3 --output output/batch.pdf --seed 42
python multiplication_grade4.py -n 3 --output output/batch.pdf --seed 42
```

中文字体随 PDF 内嵌，无需另外安装字体。

教材依据：已核对用户提供的《数学 四年级上册》PDF（人民教育出版社，封面带有“2024”教材审核标识）第三单元“多位数乘两位数”。以下均为教材印刷页码，PDF 阅读器页码需加 3：

- 第 40 页有 `120×30` 等口算练习；第 48 页有 `160×60` 及因数中间、末尾有零的乘法练习。
- 第 43—44 页讲解乘两位数的竖式计算；第 51 页列有 `3700×35`、`3070×35`，确认包含四位数乘两位数练习。

本脚本按当前要求编排：口算为含 2 位非零数字的数乘以含 1 位非零数字的数，分别不超过四位数、三位数，允许中间或末尾有零；两个因数均不为 1，口算和竖式题均以 50% 概率交换因数位置，交换后仍按同一道题去重；竖式计算含 8 道三位数乘两位数、2 道两位数乘两位数。题目页从题型分节开始，不显示主标题、副标题及姓名、班级、日期栏；答案页保留标题。

### 三角尺拼角与四则混合运算填空

无必填参数；默认每次随机生成试卷。

```bash
python set_square_arithmetic_grade4.py
```

| 参数 | 用途 | 必填 | 默认值 |
| --- | --- | --- | --- |
| `--output` | 输出 PDF 路径，必须以 `.pdf` 结尾；自动创建父目录，同路径文件会被覆盖 | 否 | `output/set_square_arithmetic_grade4.pdf` |
| `--seed` | 整数随机种子，相同种子生成相同题目 | 否 | 不固定，每次随机 |
| `--copies` / `-n` | 一次生成的份数，仅接受正整数；每份重新随机出题，同一份内题目不重复，份与份之间允许重复；相同种子和份数复现整批题目 | 否 | `1` |

指定输出位置和随机种子：

```bash
python set_square_arithmetic_grade4.py --output output/example.pdf --seed 42
```

一次生成 3 份题目及对应答案，写入同一个 PDF（前 3 页为题目，后 3 页为对应答案）：

```bash
python set_square_arithmetic_grade4.py --copies 3 --output output/batch.pdf --seed 42
python set_square_arithmetic_grade4.py -n 3 --output output/batch.pdf --seed 42
```

正向拼角题给出一副三角尺按真实形状拼接的图形（一把浅灰填充、一把白色，两把尺朝向随机），图与题干均不出现度数，学生须回忆三角尺各角度数后计算；可拼组合为 30+45、45+60、30+90、45+90、60+90、90+90，同一份内不重复。逆向拆分与求差题为纯文字，题面中的角度值不属于三角尺标注。四则混合运算各运算数与结果均不超过 1000，除数为一位数，除法整除无余数，缺数填空反推空格也不需要以两位数为除数的除法，第二部分双栏排版。若排版超页，两节按 1:1 同步减量（最低 6+6，仍超则报错）。中文字体随 PDF 内嵌，无需另外安装字体。

### 图形计数与四则混合运算

无必填参数；默认每次随机生成试卷。

```bash
python count_shapes_arithmetic_grade4.py
```

| 参数 | 用途 | 必填 | 默认值 |
| --- | --- | --- | --- |
| `--output` | 输出 PDF 路径，必须以 `.pdf` 结尾；自动创建父目录，同路径文件会被覆盖 | 否 | `output/count_shapes_arithmetic_grade4.pdf` |
| `--seed` | 整数随机种子，相同种子生成相同题目 | 否 | 不固定，每次随机 |
| `--copies` / `-n` | 一次生成的份数，仅接受正整数；每份重新随机出题并各占一页（题目与对应参考答案同页），份与份之间允许重复；相同种子和份数复现整批题目 | 否 | `1` |

指定输出位置和随机种子：

```bash
python count_shapes_arithmetic_grade4.py --output output/example.pdf --seed 42
```

一次生成 3 份，每份一页、页脚标注份号，写入同一个 PDF：

```bash
python count_shapes_arithmetic_grade4.py --copies 3 --output output/batch.pdf --seed 42
python count_shapes_arithmetic_grade4.py -n 3 --output output/batch.pdf --seed 42
```

图形计数题给出之字形折线分割的条带计数图，图内不标数字，每份固定 5+5+6+6+6+7 结构且互不重复，部分图形右下角带直角标记，部分整体为平行四边形；作答空位为下划线。平行四边形与梯形的个数由程序对图中全部连续小三角形并集分类得出（两组对边平行计平行四边形，仅一组对边平行计梯形），保证答案正确；同份六图的答案形式互不重复。四则混合运算直接写出得数，各运算数与结果不超过 1000，除数为一位数，除法整除无余数。中文字体随 PDF 内嵌，无需另外安装字体。

### 四则混合运算填空

无必填参数。每份占一页 A4，题目双栏，参考答案排成两行放在同页底部。生成多份时，页脚标明份号。

```bash
python arithmetic_grade4.py
python arithmetic_grade4.py --copies 3 --seed 42 --output output/arithmetic_batch.pdf
```

| 参数 | 用途 | 必填 | 默认值 |
| --- | --- | --- | --- |
| `--output` | 输出 PDF 路径，必须以 `.pdf` 结尾；自动创建父目录，同路径文件会被覆盖 | 否 | `output/arithmetic_grade4.pdf` |
| `--seed` | 整数随机种子；相同种子和份数复现整批题目 | 否 | 不固定，每次随机 |
| `--copies` / `-n` | 生成份数，仅接受正整数；每份独立随机出题 | 否 | `1` |

### 几何与统计综合练习

在本仓库的 Codex 对话中输入：

```text
$geometry-statistics-grade4
```

技能仅接受显式调用，每次按教材范围原创一份 PDF，写入 `output/`。每份验收后，在本地 `output/geometry-statistics-history.md` 保存变式摘要；下次参考最新五份。`geometry_statistics_layout.py` 是技能使用的排版库。

详见[组卷与排版规格](docs/geometry-statistics-grade4.md)和[教材知识点清单](docs/geometry-statistics-curriculum.md)。需要测距时按 100% 实际大小打印。

## 检查

```bash
python -m unittest discover -s tests
```
