"""按教材第五、六单元知识点组卷：每份两页A4题目、一页答案。"""
import argparse
from collections import Counter
from dataclasses import dataclass
from itertools import combinations, permutations
import math
from pathlib import Path
import random
import re
from typing import Callable
import pymupdf
from multiplication_grade4 import FONT, MM, PAGE_WIDTH, new_page as base_new_page

CM = 10 * MM
QUESTION_TOP, QUESTION_CAPACITY = 42, 750
ANSWER_TOP, ANSWER_CAPACITY = 80, 710
BLOCKS = ("平行、垂直与距离", "四边形性质与分类", "图形构造、拼分与周长角推理",
          "数据收集与整理", "统计图表示、图例与刻度", "数据比较、推断与应用")
SECTIONS = ("填空题", "选择题", "操作题", "解决问题", "思维拓展")
TOPICS = {
    "lines": ("直线位置关系", 0, "70—71"),
    "right": ("垂直与直角", 0, "71—72、76"),
    "distance": ("点到直线的距离", 0, "73"),
    "parallel_distance": ("平行线间距离", 0, "74"),
    "transitivity": ("平行垂直关系推理", 0, "75—77"),
    "classify": ("四边形分类", 1, "78、80—81、84"),
    "sides": ("平行四边形对边", 1, "78—79"),
    "angles": ("四边形角的性质", 1, "79—80"),
    "trapezoid": ("梯形的部位与分类", 1, "80—81"),
    "perimeter": ("周长与边长", 2, "82"),
    "construct": ("图形构造", 2, "75、79、81"),
    "partition": ("图形拼分", 2, "81—83、85"),
    "count": ("图形计数", 2, "81、83、85"),
    "angle_sum": ("四边形内角和", 2, "86"),
    "records": ("分类记录与统计", 3, "88—89、95"),
    "frequency": ("分组整理数据", 3, "88—89、100"),
    "integrity": ("统计数据核对", 3, "88—89"),
    "scale": ("刻度与单位", 4, "90—94"),
    "half": ("非整格条形", 4, "90、94"),
    "single": ("单式条形统计图", 4, "88—94"),
    "double": ("复式图与图例", 4, "96—99"),
    "triple": ("三系列复式图", 4, "101"),
    "horizontal": ("横式条形统计图", 4, "92、94、99"),
    "compare": ("组内与组间比较", 5, "96—101"),
    "interval": ("区间与补充条件", 5, "100"),
    "estimate": ("依据数据估计", 5, "91"),
    "evidence": ("结论、建议与依据", 5, "92—93、97—101"),
    "missing": ("缺失数据推断", 5, "100"),
}

@dataclass(frozen=True)
class Figure:
    kind: str
    data: tuple = ()

@dataclass(frozen=True)
class Content:
    prompt: str
    answer: str
    figures: tuple[Figure, ...] = ()
    followup: str = ""
    answer_figures: tuple[Figure, ...] = ()
    workspace: float = 0

@dataclass(frozen=True)
class Question:
    key: str
    topic: str
    task: str
    level: str
    section: int
    content: Content

@dataclass(frozen=True)
class Template:
    key: str
    topic: str
    task: str
    level: str
    section: int
    build: Callable[[random.Random], Content]

@dataclass(frozen=True)
class Worksheet:
    questions: tuple[Question, ...]

    @property
    def blocks(self):
        return {TOPICS[q.topic][1] for q in self.questions}

BANK: list[Template] = []

def template(key, topic, task, section=0, level="基础"):
    def register(build):
        BANK.append(Template(key, topic, task, level, section, build))
        return build
    return register

def table(headers, *rows):
    return Figure("table", (tuple(headers), tuple(tuple(row) for row in rows)))

def bars(title, labels, series, names, unit="人", step=5, horizontal=False, blank=False,
         hide_scale=False):
    maximum = step * max(5, math.ceil(max(max(row) for row in series) / step))
    return Figure("bars", (title, tuple(labels), tuple(tuple(row) for row in series),
                           tuple(names), unit, step, maximum, horizontal, blank, hide_scale))

def completed(figure):
    return Figure("bars", (*figure.data[:-2], False, False))

def choice(rng, prompt, correct, wrong, reason, figures=()):
    options = [correct, *wrong]
    rng.shuffle(options)
    rows, row = [], ""
    for i, value in enumerate(options):
        option = f"{chr(65+i)}. {value}"
        candidate = row+"  "+option if row else option
        if row and FONT.text_length(candidate, fontsize=10.5) > 251:
            rows.append(row)
            row = option
        else:
            row = candidate
    rows.append(row)
    text = "\n".join(rows)
    return Content(prompt+"（   ）\n"+text,
                   f"{chr(65+options.index(correct))}。{reason}", figures)

@template("F01", "lines", "读写表示")
def fill_lines(r):
    return Content("同一平面内，不相交的两条直线互相（　　　　　）；相交成直角的两条直线互相（　　　　　）。", "平行；垂直。")

@template("F02", "right", "条件推理")
def fill_right(r):
    return Content("两条直线相交形成四个角，其中一个角是90°。其余三个角各是（   ）°，这两条直线互相（　　　　　）。",
                   "90；垂直。相邻角组成平角，对面的角也为90°。")

@template("F03", "distance", "识别测量依据")
def fill_distance(r):
    h = r.randint(3, 8)
    return Content(f"从P到直线上的A、B、C连线，PA＝{h+3}厘米，PB＝{h}厘米，PC＝{h+2}厘米，且PB垂直于直线。P到直线的距离是（   ）厘米。",
                   f"{h}厘米。距离取垂直线段PB的长度，不是任意斜线段的长度。")

@template("F04", "parallel_distance", "性质运用")
def fill_parallel_distance(r):
    h = r.randint(2, 9)
    return Content(f"a∥b，A、B在a上。从A、B向b画垂直线段，A处的长{h}厘米，B处的应长（   ）厘米。因为两条平行线之间的（　　　　　）处处相等。",
                   f"{h}；垂直距离。")

@template("F05", "sides", "读图补条件")
def fill_sides(r):
    a, b = r.randint(7, 12), r.randint(3, 6)
    return Content(f"平行四边形ABCD的顶点按顺序排列。AB＝{a}厘米，BC＝{b}厘米，那么CD＝（   ）厘米，AD＝（   ）厘米。",
                   f"{a}；{b}。平行四边形对边相等。", (Figure("quad", ("parallelogram",)),))

@template("F06", "angles", "性质运用")
def fill_angles(r):
    a = r.choice((45, 55, 65, 75))
    return Content(f"平行四边形ABCD中，∠A＝{a}°；等腰梯形EFGH中，∠E＝{a+10}°，EF为一条底边。∠C＝（   ）°，∠F＝（   ）°。",
                   f"{a}；{a+10}。平行四边形对角相等，等腰梯形同一底边的两个角相等。")

@template("F07", "trapezoid", "识别分类")
def fill_trapezoid(r):
    return Content("梯形中，互相平行的两条边叫作（　　　　　），另两条边叫作（　　　　　）；有两个直角的梯形叫作（　　　　　）。",
                   "上底和下底（或两底）；腰；直角梯形。")

@template("F08", "classify", "分类计数")
def fill_classify(r):
    a, b, c = (r.randint(1, 4) for _ in range(3))
    return Content(f"有{a}个正方形、{b}个长方形（不含正方形）、{c}个没有直角的平行四边形、2个梯形。其中属于平行四边形的共有（   ）个。",
                   f"{a+b+c}个。正方形和长方形也属于平行四边形，梯形不属于。")

@template("F09", "half", "读写表示")
def fill_half(r):
    n = r.randint(3, 9)
    return Content(f"每格表示2人，一根条形高{n}格半，表示（   ）人；表示{2*n+3}人时，条形应比它再高（   ）格。",
                   f"{2*n+1}；1。半格代表1人。")

@template("F10", "records", "分类整理")
def fill_records(r):
    counts = r.sample(range(2, 7), 3)
    records = list("晴"*counts[0]+"阴"*counts[1]+"雨"*counts[2])
    r.shuffle(records)
    return Content("下面是若干天的天气记录：\n"+"、".join(records)+"\n晴天（   ）天，阴天（   ）天，雨天（   ）天。",
                   f"{counts[0]}；{counts[1]}；{counts[2]}。按同类天气计数后核对总天数。")

@template("F11", "scale", "读写表示")
def fill_scale(r):
    step, height = r.choice((5, 10, 50, 100)), r.randint(3, 8)
    return Content(f"条形统计图纵轴依次标0、{step}、{step*2}、{step*3}……，单位是本。每格表示（   ）本，高{height}格的条形表示（   ）本。",
                   f"{step}；{step*height}。数量＝每格代表的数量×格数。")

@template("F12", "frequency", "合并分组")
def fill_frequency(r):
    a, b, c = r.sample(range(3, 12), 3)
    return Content(f"跳绳次数分三档统计：100次以下{a}人，100～119次{b}人，120次及以上{c}人。不足120次共有（   ）人，全组共有（   ）人。",
                   f"{a+b}；{a+b+c}。前两档合并，不重复、不遗漏。")

@template("F13", "perimeter", "条件推理", level="应用")
def fill_perimeter(r):
    a, b = r.randint(8, 14), r.randint(3, 7)
    return Content(f"一个平行四边形周长{2*(a+b)}厘米，一条边长{a}厘米，与它相邻的一条边长（   ）厘米。",
                   f"{2*(a+b)}÷2－{a}＝{b}（厘米）。")

@template("F14", "missing", "补充条件推断", level="应用")
def fill_missing(r):
    a, b, c = r.sample(range(4, 12), 3)
    return Content(f"每人只选一个兴趣小组，共{a+b+c}人。美术组{a}人，合唱组{b}人，其余全是科技组。科技组有（   ）人；若有人同时选两组，还能这样减吗？（   ）",
                   f"{c}；不能。减法成立的条件是每人只选一组且没有遗漏。")

@template("F15", "angle_sum", "条件推理", level="应用")
def fill_angle_sum(r):
    a, b = r.choice((65, 75, 85)), r.choice((95, 105, 115))
    return Content(f"四边形四个内角的和是360°，其中三个角分别为90°、{a}°、{b}°。第四个角是（   ）°。",
                   f"360°－90°－{a}°－{b}°＝{270-a-b}°。")

@template("F16", "evidence", "反例辨析", level="应用")
def fill_counterexample(r):
    return Content("小明说：“条形越高，数量就一定越多。”甲图每格2本，高6格；乙图每格5本，高3格。数量较多的是（   ）图，所以比较条形还要看（　　　　　）。",
                   "乙；每格代表的数量（刻度与单位）。甲12本，乙15本。")

@template("C01", "lines", "概念辨析", section=1)
def choose_lines(r):
    return choice(r, "关于同一平面内两条直线，正确的是", "延长后相交，就不是平行线",
                  ("图上暂未相交，就一定平行", "不平行就一定垂直", "垂直与相交没有关系"),
                  "平行看直线延长后是否相交；垂直是相交的一种情况。")

@template("C02", "distance", "实际应用", section=1)
def choose_distance(r):
    return choice(r, "路外一点到笔直公路，最短路线应", "沿这点到公路的垂直线段走",
                  ("沿任意斜线走", "先沿公路平行方向走", "看起来较短就行，不必判断"), "点到直线，垂直线段最短。")

@template("C03", "classify", "反例辨析", section=1)
def choose_classify(r):
    return choice(r, "下面哪句话一定正确", "长方形是特殊的平行四边形",
                  ("平行四边形一定是长方形", "梯形有两组对边平行", "四条边相等的四边形一定是正方形"),
                  "长方形有两组对边平行；反过来不一定成立。")

@template("C04", "trapezoid", "特殊姿态识别", section=1)
def choose_trapezoid(r):
    return choice(r, "图形已旋转。它只有一组对边平行，且两腰相等，没有直角，属于", "等腰梯形",
                  ("直角梯形", "平行四边形", "长方形"), "旋转不改变平行关系和边长。",
                  (Figure("quad", ("rotated_trapezoid",)),))

@template("C05", "sides", "性质辨析", section=1)
def choose_sides(r):
    return choice(r, "一个平行四边形一定具有的性质是", "对边相等且平行",
                  ("四边都相等", "四个角都是直角", "相邻两边都相等"), "四边相等或四个直角都不是共有性质。")

@template("C06", "scale", "选择刻度", section=1)
def choose_scale(r):
    n = r.randint(27, 39)
    return choice(r, f"最大数据为{n}人，纵轴最多8格。既容得下又使每格单位最小，应选每格", "5人",
                  ("1人", "2人", "10人"), "1和2一格最多表示8人和16人；5一格可表示40人。")

@template("C07", "interval", "判断信息是否充足", section=1)
def choose_interval(r):
    n = r.randint(8, 15)
    return choice(r, f"只知道“21～40分钟完成作业”的有{n}人，能确定其中30分钟以内完成的有多少人吗",
                  "不能，需要区间内部的补充数据", (f"一定有{n}人", "一定有0人", "一定是这一档人数的一半"),
                  "分档数据不能直接拆出档内各部分人数。")

@template("C08", "evidence", "判断依据", section=1)
def choose_evidence(r):
    a, b = r.randint(12, 18), r.randint(3, 9)
    return choice(r, f"本次调查中喜欢户外活动的{a}人，喜欢室内活动的{b}人。能得到的结论是",
                  "本次喜欢户外活动的人更多", ("所有人都只喜欢户外", "下次结果一定相同", "今后每天都应安排户外活动"),
                  "结论只针对已有数据，不能把预测当作必然事实。")

@template("C09", "transitivity", "条件推理", section=1)
def choose_transitivity(r):
    symbol = r.choice(("⊥", "∥"))
    return choice(r, f"同一平面内，a{symbol}c，b{symbol}c，且a、b是不同直线。a与b", "互相平行",
                  ("互相垂直", "一定斜交", "关系无法确定"), "两线都垂直或都平行于同一直线时，它们平行。")

@template("C10", "double", "比较表示方法", section=1)
def choose_representation(r):
    return choice(r, "要直接比较两班在四项活动中的人数，哪种表示最清楚",
                  "共用刻度并带图例的复式条形统计图",
                  ("两班分别用不同刻度画图", "只列两个班的总人数", "只画其中一个班的图"),
                  "统一刻度、分类并列和图例便于同类跨组比较。")

@template("C11", "parallel_distance", "错例辨析", section=1)
def choose_parallel_distance(r):
    return choice(r, "测量两条平行线之间的距离，正确的方法是", "量连接两线的垂直线段",
                  ("任选一条斜线段测量", "量看起来最短的边框", "任意选两点量，结果都相同"),
                  "相等的是两线间的垂直距离，任意斜线段未必等长。")

@template("O01", "distance", "作图测距", section=2)
def operation_distance(r):
    a = r.choice((-18, 0, 18))
    return Content("过直线外一点P画垂线，标垂足H，并描出P到直线的最短路线。",
                   "虚线PH垂直于l，H为垂足；线段PH是最短路线。",
                   (Figure("line_task", (a, "distance")),),
                   answer_figures=(Figure("line_task", (a, "distance", True)),))

@template("O02", "right", "作图验证", section=2)
def operation_on_line(r):
    a = r.choice((-18, 0, 18))
    return Content("P在直线l上。过P画l的垂线，并标出一个直角。", "过P画垂线，与l成90°；图中标出直角。",
                   (Figure("line_task", (a, "on")),), answer_figures=(Figure("line_task", (a, "on", True)),))

@template("O03", "transitivity", "作图比较", section=2)
def operation_parallel(r):
    a = r.choice((-18, 0, 18))
    return Content("过直线外一点P画l的平行线，再过P画l的垂线。",
                   "一条虚线与l平行，另一条与l垂直，两虚线互相垂直。",
                   (Figure("line_task", (a, "both")),), answer_figures=(Figure("line_task", (a, "both", True)),))

@template("O04", "parallel_distance", "测量验证", section=2)
def operation_parallel_measure(r):
    return Content("图中a∥b。从A、B向b画垂直线段。用尺量一量，比较它们的长度。",
                   "两条垂直线段等长。按100%实际大小打印时，每条长2厘米。",
                   (Figure("parallel_measure"),), answer_figures=(Figure("parallel_measure", (True,)),))

@template("O05", "construct", "补画图形", section=2)
def operation_grid_para(r):
    s = r.choice((1, 2))
    return Content("点阵中A、B、C是平行四边形按顺序排列的三个顶点。补出D并连接。",
                   "D满足AD∥BC、CD∥AB；两组对边分别相等。",
                   (Figure("grid", ("parallelogram", s)),), answer_figures=(Figure("grid", ("parallelogram", s, True)),))

@template("O06", "construct", "构造特殊图形", section=2)
def operation_grid_trap(r):
    return Content("以AB为下底、C为一个上底端点，补出D，画等腰梯形ABCD。",
                   "示例两底平行且不等长，两腰相等。合理的其他画法也可。",
                   (Figure("grid", ("trapezoid", 1)),), answer_figures=(Figure("grid", ("trapezoid", 1, True)),))

@template("O07", "partition", "分割构造", section=2)
def operation_partition(r):
    return Content("画一条线段，把平行四边形分成两个直角梯形，并标出直角。",
                   "在两条水平对边之间画垂直线段；它在两条斜边之间，形成两个直角梯形。",
                   (Figure("cut"),), answer_figures=(Figure("cut", (True,)),))

@template("O08", "construct", "尺规作图", section=2)
def operation_rectangle(r):
    a, b = r.choice((4, 5)), r.choice((2, 3))
    if r.choice((False, False, True)):
        a = b = 3
    shape = f"边长{b}厘米的正方形" if a == b else f"长{a}厘米、宽{b}厘米的长方形"
    return Content(f"用尺规画{shape}，标上尺寸和直角。", f"按实际尺寸绘制：长{a}厘米、宽{b}厘米，四角均为直角。",
                   (Figure("drawing_space", (110,)),), answer_figures=(Figure("rectangle", (a, b)),))


@template("A01", "records", "记录转表", section=3, level="应用")
def app_votes(r):
    counts = tuple(r.sample(range(3, 9), 4))
    symbols = ("球", "绳", "棋", "书")
    records = [s for s, n in zip(symbols, counts) for _ in range(n)]
    r.shuffle(records)
    return Content("每人只选一项。球、绳、棋、书表示球类、跳绳、棋类、阅读。记录如下：\n"+" ".join(records),
                   f"各项依次{'、'.join(map(str, counts))}人，共{sum(counts)}人，最多的是{symbols[counts.index(max(counts))]}类。建议优先满足参与较多的项目，同时兼顾其他项目。",
                   (table(("项目", *symbols), ("人数", "", "", "", "")),),
                   "（1）补统计表，核对总人数。\n（2）哪项人数最多？据此给一条活动安排建议。",
                   (table(("项目", *symbols), ("人数", *counts)),), 25)

@template("A02", "frequency", "按区间整理", section=3, level="应用")
def app_group_records(r):
    values = tuple(r.sample(range(120, 160), 12))
    counts = tuple(sum(low <= v <= low+9 for v in values) for low in (120, 130, 140, 150))
    return Content("12名学生身高（厘米）如下：\n"+"、".join(map(str, values)),
                   f"四档人数依次{'、'.join(map(str, counts))}人，共12人。140厘米及以上有{counts[2]+counts[3]}人。按区间端点归类。",
                   (table(("身高/厘米", "120～129", "130～139", "140～149", "150～159"), ("人数", "", "", "", "")),),
                   "（1）补表，核对是否不重不漏。\n（2）140厘米及以上有多少人？",
                   (table(("身高/厘米", "120～129", "130～139", "140～149", "150～159"), ("人数", *counts)),), 25)

@template("A03", "integrity", "核对与说明", section=3, level="应用")
def app_audit(r):
    counts = tuple(r.sample(range(5, 12), 4))
    delta = r.choice((-2, -1, 1, 2))
    total = sum(counts)+delta
    word = "少记" if delta>0 else "多记"
    return Content(f"全班{total}人，每人只选一种奖品，且都参加了调查。汇总表如下：",
                   f"合计{sum(counts)}人，与{total}人不符，净{word}{abs(delta)}人。不能仅凭汇总表认定哪栏错，应核对原始记录，检查重复和遗漏。",
                   (table(("奖品", "彩笔", "跳绳", "本子", "书签"), ("人数", *counts)),),
                   "（1）合计多少人？合理吗？相差多少？\n（2）能认定某一栏错了吗？应怎样核查？", workspace=45)

@template("A04", "records", "补充记录更新", section=3, level="应用")
def app_update(r):
    counts = tuple(r.sample(range(4, 10), 3))
    added = (r.randint(1, 4), r.randint(1, 4))
    return Content(f"兴趣活动原统计如下，后来又有学生加入：美术增加{added[0]}人，科技增加{added[1]}人，合唱不变。",
                   f"更新后美术{counts[0]+added[0]}人、科技{counts[1]+added[1]}人、合唱{counts[2]}人；共{sum(counts)+sum(added)}人。不能把新增人数当成全部人数。",
                   (table(("项目", "美术", "科技", "合唱"), ("原人数", *counts)),),
                   "（1）写出更新后三组人数。\n（2）现在共有多少人？说明怎样核对。", workspace=50)

@template("A05", "single", "表图互转", section=3, level="应用")
def app_single(r):
    values, labels = tuple(r.sample(range(3, 16), 4)), ("童话", "科普", "历史", "文学")
    graph = bars("图书借阅统计图", labels, (values,), ("借阅量",), "本", 2, blank=True)
    return Content("四类图书的借阅情况如下。",
                   f"按表绘图，每格2本，奇数本用半格。共{sum(values)}本，最多的是{labels[values.index(max(values))]}类。",
                   (table(("类别", *labels), ("数量/本", *values)), graph),
                   "（1）补条形图，注意半格。\n（2）共有多少本？哪类最多？", (completed(graph),), 20)

@template("A06", "horizontal", "横式表图互转", section=3, level="应用")
def app_horizontal(r):
    values, labels = tuple(v*5 for v in r.sample(range(2, 9), 4)), ("步行", "公交", "接送", "骑车")
    graph = bars("上学方式统计图", labels, (values,), ("人数",), "人", 5, True, True)
    return Content("某年级上学方式统计如下。",
                   f"按表画横向条形，每格5人。最多比最少多{max(values)-min(values)}人。条形方向改变，数据不变。",
                   (table(("方式", *labels), ("人数", *values)), graph),
                   "（1）补横式条形图。\n（2）最多比最少多多少人？横式与纵式表示的数量是否不同？", (completed(graph),), 20)

@template("A07", "double", "复式图与图例", section=3, level="应用")
def app_double(r):
    labels = ("篮球", "足球", "跳绳", "乒乓球")
    series = (tuple(r.sample(range(6, 24), 4)), tuple(r.sample(range(6, 24), 4)))
    graph = bars("两班参加活动人数统计图", labels, series, ("甲班", "乙班"), step=5, blank=True)
    return Content("两班各项活动的人数如下；同一学生可以参加多项。",
                   "按表画两系列条形，统一刻度并保留图例。各项人数不能相加当作班级人数，因为可能重复参加。",
                   (table(("班级", *labels), ("甲班", *series[0]), ("乙班", *series[1])), graph),
                   "（1）补复式图，乙班条形涂灰或画斜线。\n（2）能把甲班四项相加当作甲班总人数吗？说明理由。", (completed(graph),), 20)

@template("A08", "triple", "多系列读画", section=3, level="应用")
def app_triple(r):
    labels = ("9月", "10月", "11月")
    series = tuple(tuple(v*5 for v in r.sample(range(2, 9), 3)) for _ in range(3))
    graph = bars("各月三类图书借阅统计图", labels, series, ("科普", "文学", "历史"), "本", 5, blank=True)
    return Content("图书室三类图书的借阅量如下。",
                   f"按表绘图，每月三根条形依次为科普、文学、历史。科普三个月合计{sum(series[0])}本。",
                   (table(("类别", *labels), ("科普", *series[0]), ("文学", *series[1]), ("历史", *series[2])), graph),
                   "（1）补三系列条形图，区分图例。\n（2）科普书三个月共借出多少本？", (completed(graph),), 20)

@template("A09", "scale", "刻度选择与解释", section=3, level="应用")
def app_scale(r):
    values = tuple(r.sample(range(18, 40), 4))
    graph = bars("各组捐书统计图", ("一组", "二组", "三组", "四组"), (values,), ("数量",), "本", 5,
                 blank=True, hide_scale=True)
    return Content("各组捐书数量如下。纵轴最多8格，候选刻度为每格1、2、5、10本。",
                   "选每格5本：8格可表示40本，能容纳最大数据；1和2太小，10虽能容纳但条形较短。非整格按位置估画。",
                   (table(("组别", "一", "二", "三", "四"), ("数量/本", *values)), graph),
                   "（1）选能容纳数据的最小候选刻度并说明理由。\n（2）用选定刻度补全坐标并画图。", (completed(graph),), 20)

@template("A10", "compare", "组内组间比较", section=3, level="应用")
def app_compare(r):
    labels = ("4月", "5月", "6月")
    while True:
        a, b = tuple(r.sample(range(8, 25), 3)), tuple(r.sample(range(8, 25), 3))
        gaps = [abs(x-y) for x, y in zip(a, b)]
        if len(set(gaps)) == 3:
            break
    graph = bars("两馆借书数量统计图", labels, (a, b), ("甲馆", "乙馆"), "本", 5, True)
    return Content("观察两馆三个月的借书情况。",
                   f"（1）甲馆{labels[a.index(max(a))]}最多，乙馆{labels[b.index(min(b))]}最少。（2）5月相差{abs(a[1]-b[1])}本。（3）{labels[gaps.index(max(gaps))]}两馆差最大，为{max(gaps)}本。",
                   (graph,), "（1）甲馆哪个月最多？乙馆哪个月最少？\n（2）5月相差多少本？\n（3）哪个月两馆差最多？", workspace=50)

@template("A11", "interval", "补充条件推断", section=3, level="应用")
def app_interval(r):
    values = tuple(r.sample(range(4, 14), 4))
    inside = r.randint(1, values[1]-1)
    return Content("每天书面作业时长统计如下。",
                   f"（1）40分钟以内{values[0]+values[1]}人。（2）不能确定，21～40分钟内的分布未知。（3）有补充条件后，30分钟以内有{values[0]+inside}人。",
                   (table(("时长", "≤20分", "21～40分", "41～60分", "＞60分"), ("人数", *values)),),
                   f"（1）40分钟以内有多少人？\n（2）能确定30分钟以内有多少人吗？为什么？\n（3）补充：21～40分钟这档中，有{inside}人在30分钟以内完成。现在能求出多少人？", workspace=60)

@template("A12", "estimate", "合理估计", section=3, level="应用")
def app_estimate(r):
    values, classes = tuple(r.sample(range(10, 26), 4)), r.randint(6, 10)
    return Content(f"一个班四组捐书如下。全年级{classes}个班，用这个班的捐书数估计全年级。",
                   f"本班{sum(values)}本，全年级约{sum(values)}×{classes}＝{sum(values)*classes}本。只是估计，各班人数、捐书意愿等可能不同，不能当成准确总数。",
                   (table(("组别", "一", "二", "三", "四"), ("数量/本", *values)),),
                   "（1）本班共捐多少本？\n（2）全年级约多少本？\n（3）为什么估计数不一定等于实际数？", workspace=60)

@template("A13", "evidence", "反例与数据依据", section=3, level="应用")
def app_evidence(r):
    b = tuple(r.sample(range(8, 17), 3))
    a, labels = (b[0]+3, b[1]-2, b[2]+4), ("篮球", "跳绳", "乒乓球")
    graph = bars("两班活动参加人次统计图", labels, (a, b), ("甲班", "乙班"), step=5)
    return Content("同一学生可参加多项。小明说：“甲班总人次多，所以甲班每项都比乙班多。”",
                   f"甲共{sum(a)}人次，乙共{sum(b)}人次，甲多5人次。但结论不成立，跳绳甲{a[1]}人、乙{b[1]}人，是反例。建议须引用具体项目数据。",
                   (graph,), "（1）比较两班总人次。\n（2）小明说法对吗？用数据举反例。\n（3）提一条有数据支持的建议。", workspace=50)

@template("A14", "evidence", "决策与预测", section=3, level="应用")
def app_decision(r):
    values, labels = tuple(r.sample(range(6, 20), 4)), ("篮球", "足球", "排球", "跳绳")
    graph = bars("器材借出数量统计图", labels, (values,), ("借出量",), "件", 5)
    best = labels[values.index(max(values))]
    return Content("体育室根据本月借出情况，计划优先补充一种器材。",
                   f"示例：先补充{best}，借出{max(values)}件最多；也可结合库存和损耗说明。不能保证下月数量相同，需求可能变化。",
                   (graph,), "（1）若只根据借出量，应优先补充哪种？写依据。\n（2）下月各项借出量一定相同吗？说明理由。", workspace=65)

@template("A15", "perimeter", "实际应用", section=3, level="应用")
def app_parallelogram(r):
    a, b, gate = r.randint(12, 20), r.randint(6, 10), r.randint(1, 3)
    return Content(f"平行四边形花圃相邻两边为{a}米、{b}米。四周围栏，留{gate}米宽入口，其余都围。",
                   f"周长（{a}＋{b}）×2＝{2*(a+b)}米；围栏长{2*(a+b)}－{gate}＝{2*(a+b)-gate}米。",
                   (Figure("quad", ("parallelogram",)),), "（1）周长多少米？\n（2）需要围栏多少米？", workspace=60)

@template("A16", "perimeter", "反求与核对", section=3, level="应用")
def app_trap(r):
    u, d, leg, gate = r.randint(4, 7), r.randint(9, 12), 5, r.randint(1, 3)
    total = u+d+2*leg
    return Content(f"等腰梯形菜地上底{u}米、下底{d}米，一条腰{leg}米。围栏留{gate}米入口。",
                   f"另一腰也为{leg}米。周长{u}＋{d}＋{leg}×2＝{total}米；围栏长{total-gate}米。不能把两底当相等对边。",
                   (Figure("quad", ("trapezoid",)),), "（1）围栏需要多少米？\n（2）用“（上底＋腰）×2”求周长，哪里错了？", workspace=65)

@template("A17", "distance", "测量方法辨析", section=3, level="应用")
def app_jump(r):
    h = r.randint(120, 160)
    return Content(f"跳远时，落地点P到起跳线的三次测量是{h}、{h+4}、{h+7}厘米。第一条垂直于起跳线，另两条斜着量。",
                   f"应取{h}厘米，即垂直距离。斜量不是规定距离，数值更大也不能当成绩。尺子应垂直起跳线，并从规定落地点量。",
                   followup="（1）应取哪个数？为什么？\n（2）取最大数当成绩，对吗？应怎样规范测量？", workspace=90)

@template("A18", "partition", "选择构造与最优比较", section=3, level="应用")
def app_sticks(r):
    a, b, c = sorted(r.sample(range(3, 9), 3))
    sticks = (a, a, b, b, c, c, 9, 10)
    return Content("8根小棒长度（厘米）如下：\n"+"、".join(map(str, sticks))+"。\n每边用一根，不剪不折，选4根围平行四边形。",
                   f"例如选{a}、{a}、{b}、{b}。周长最大选{b}、{b}、{c}、{c}，周长{2*(b+c)}厘米；需要两对等长边，9和10各一根不能配成对。",
                   followup="（1）写一种选法并说明依据。\n（2）周长最大应选哪4根？周长多少？", workspace=85)

@template("A19", "classify", "找反例与补条件", section=3, level="应用")
def app_rectangle_claim(r):
    return Content("小明说：“这是平行四边形，对边相等，所以它一定是长方形。”",
                   "不对，没有直角的平行四边形是反例。可补充“有一个角是直角”，或“四角都是直角”，使它成为长方形。",
                   (Figure("quad", ("parallelogram",)),), "（1）结论对吗？用图或文字举反例。\n（2）补什么条件能保证是长方形？", workspace=65)

@template("X01", "count", "有序枚举", section=4, level="拓展")
def challenge_count(r):
    kind = r.randrange(3)
    para, trap = count_figures(kind)
    return Content("数出所有平行四边形和梯形，说明怎样避免重复或遗漏。平行四边形不计入梯形。",
                   f"平行四边形{para}个，梯形{trap}个。按上—中、中—下、上—下三组水平边枚举；排除共用顶点构成的三角形。",
                   (Figure("count", (kind,)),), workspace=65)

@template("X02", "missing", "多条件推断", section=4, level="拓展")
def challenge_missing(r):
    a, b, d, diff = r.randint(5, 9), r.randint(8, 12), r.randint(4, 8), r.randint(2, 5)
    c, total = d+diff, a+b+2*d+diff
    return Content(f"全班{total}人，每人只选一组。美术{a}人、合唱{b}人；科技比棋类多{diff}人。",
                   f"科技与棋类共{total-a-b}人；棋类（{total-a-b}－{diff}）÷2＝{d}人，科技{c}人。核对四组和为{total}人。",
                   followup="求科技组和棋类组各多少人，并核对总人数。", workspace=85)

@template("X03", "angle_sum", "测量归纳", section=4, level="拓展")
def challenge_angle_sum(r):
    return Content("把一个四边形沿一条对角线分成两个三角形。已知每个三角形内角和为180°。",
                   "一条对角线把四边形内角分到两个三角形中，没有遗漏重复，和为180°×2＝360°。不能有三个直角而第四角不直：第四角也必须90°。",
                   (Figure("diagonal"),), "（1）说明四边形内角和是多少。\n（2）能有三个直角、第四个不是直角吗？说明理由。", workspace=65)

@template("X04", "evidence", "识别错误比较", section=4, level="拓展")
def challenge_scale(r):
    n = r.randint(4, 8)
    return Content(f"甲图每格2本，乙图每格5本；两图中同一类别的条形都高{n}格。小明说“条形一样高，数量一样多”。",
                   f"甲{2*n}本，乙{5*n}本，相差{3*n}本。比较高度前应统一每格单位；若都用每格1本，应分别高{2*n}格和{5*n}格。",
                   followup="（1）两图各多少，相差多少？\n（2）指出比较中的问题。\n（3）都改为每格1本，条形各高多少格？", workspace=85)

@template("X05", "interval", "判断与补充条件", section=4, level="拓展")
def challenge_interval(r):
    total, low = r.randint(20, 30), r.randint(4, 8)
    return Content(f"共{total}人跳绳，120次以下有{low}人，其余在120～159次。想知道140次及以上有几人。",
                   f"不能直接知道。可补充120～139次人数，用{total-low}减去该人数；也可直接补充140～159次人数。补充条件须明确区间。",
                   followup="（1）现有信息能确定吗？说明原因。\n（2）给出一种足够的补充统计条件，说明怎样算。", workspace=95)

@template("X06", "partition", "构造与解释", section=4, level="拓展")
def challenge_partition(r):
    return Content("在平行四边形内部取点P，过P画两条线，分别平行于两组对边，并延长到四边。",
                   "分成4个小平行四边形；每个小四边形的两组对边分别平行。P在其他内部位置，理由仍成立。",
                   (Figure("inner_parallel"),), "（1）完成作图。\n（2）四个小四边形各是什么图形？说明依据。",
                   (Figure("inner_parallel", (True,)),), 30)

def count_segments(kind):
    segments = [(30, 0), (90, 120), (30, 60), (90, 60)]
    if kind == 1:
        segments = [(a, a+(b-a)*.75) for a, b in segments]
    elif kind == 2:
        segments = segments[:3]
    return segments

def count_figures(kind):
    parallel = trapezoids = 0
    for top, bottom in combinations((0, .5, 1), 2):
        for (a, b), (c, d) in combinations(count_segments(kind), 2):
            gaps = [(c+(d-c)*t)-(a+(b-a)*t) for t in (top, bottom)]
            if gaps[0]*gaps[1] <= 0:
                continue
            if b-a == d-c:
                parallel += 1
            else:
                trapezoids += 1
    return parallel, trapezoids

def generate_worksheet(rng: random.Random, usage=None) -> Worksheet:
    """满足覆盖和难度约束；同批优先轮换知识点、任务与题目。"""
    if usage is None:
        usage = Counter()
    chosen, topics, keys = [], set(), set()
    def pick(section, level, blocks=None):
        candidates = [t for t in BANK if t.section == section and t.level == level
                      and t.key not in keys and (blocks is None or TOPICS[t.topic][1] in blocks)]
        if not candidates:
            raise ValueError("题库无法满足组卷约束")
        def score(t):
            return (t.topic in topics, usage["topic", t.topic],
                    usage["task", t.topic, t.task], usage["key", t.key], rng.random())
        t = min(candidates, key=score)
        chosen.append(Question(t.key, t.topic, t.task, t.level, t.section, t.build(rng)))
        topics.add(t.topic)
        keys.add(t.key)
        usage["topic", t.topic] += 1
        usage["task", t.topic, t.task] += 1
        usage["key", t.key] += 1
    pick(0, "基础", {1})
    for _ in range(3):
        pick(0, "基础")
    pick(0, "应用")
    for _ in range(3):
        pick(1, "基础")
    pick(2, "基础", {0})
    pick(2, "基础", {2})
    for block in (3, 4, 5):
        pick(3, "应用", {block})
    pick(3, "应用", {0, 1, 2})
    pick(4, "拓展")
    ordered = []
    for section in range(5):
        group = [q for q in chosen if q.section == section]
        rng.shuffle(group)
        ordered.extend(group)
    # Keep selected knowledge and tasks. Only reorder within a section when
    # contiguous, unsplit questions cannot fit the initial random order.
    result = None
    for choices in permutations(ordered[5:8]):
        for applications in permutations(ordered[10:14]):
            candidate = tuple(ordered[:5])+choices+tuple(ordered[8:10])+applications+tuple(ordered[14:])
            try:
                partition_columns(candidate, 4, QUESTION_CAPACITY)
                partition_columns(candidate, 2, ANSWER_CAPACITY, True)
            except ValueError:
                continue
            result = Worksheet(candidate)
            break
        if result is not None:
            break
    if result is None:
        raise ValueError("本组题目无法在两页内完整排版")
    if result.blocks != set(range(6)):
        raise ValueError("组卷缺少主干知识板块")
    return result

def generate_batch(rng, copies):
    if copies < 1:
        raise ValueError("份数必须为正整数")
    usage = Counter()
    return [generate_worksheet(rng, usage) for _ in range(copies)]


def label(page, x, y, value, size=9):
    if page is not None:
        page.insert_text((x, y), str(value), fontname="worksheet", fontsize=size)

def line(page, points, close=False, dashed=False, width=.8):
    if page is None:
        return
    shape = page.new_shape()
    shape.draw_polyline(points + ([points[0]] if close else []))
    # Phase is mandatory: Edge stops rendering after a malformed dash operator.
    shape.finish(color=(0, 0, 0), width=width, closePath=False,
                 dashes="[3 2] 0" if dashed else None)
    shape.commit()

class Column:
    """Measured text/drawing flow; page=None performs layout without writing."""
    def __init__(self, page, x=0, y=0, width=251):
        self.page, self.x, self.y, self.width = page, x, y, width

    def text(self, value, size=10.5, gap=4):
        value = re.sub(r"（ {3,}）", "（　　　）", str(value))
        for paragraph in value.split("\n"):
            current = ""
            for token in re.findall(r"（[ \u3000]+）|.", paragraph):
                if (FONT.text_length(current+token, fontsize=size) > self.width
                        and token not in "。，；：？！、）】》°."):
                    label(self.page, self.x, self.y, current, size)
                    self.y += size*1.5
                    current = ""
                current += token
            label(self.page, self.x, self.y, current, size)
            self.y += size*1.5
        self.y += gap

    def space(self, height):
        self.y += height

def draw_table(c, headers, rows):
    y, h, width = c.y, 22, c.width/len(headers)
    for i, row in enumerate((headers, *rows)):
        for j, value in enumerate(row):
            if c.page is not None:
                c.page.draw_rect((c.x+j*width, y+i*h, c.x+(j+1)*width, y+(i+1)*h),
                                 color=(.3, .3, .3), width=.5)
            size = min(9, (width-5)/max(FONT.text_length(str(value), fontsize=1), 1))
            label(c.page, c.x+j*width+2, y+i*h+15, value, size)
    c.space(h*(len(rows)+1)+16)

def draw_bars(c, data, answer=False):
    title, labels, series, names, unit, step, maximum, horizontal, blank, hide_scale = data
    c.text(title, 9.5, 3)
    x, y = c.x+29, c.y+11
    width, height = c.width-48, 82 if answer else 105
    gray = (1, .77, .45)
    n, m = len(labels), len(series)
    label(c.page, c.x+2, y-4, unit, 8)
    if not horizontal:
        for tick in range(0, maximum+1, step):
            py = y+height-tick/maximum*height
            line(c.page, [(x, py), (x+width, py)], width=.35)
            label(c.page, x-24, py+3, "(   )" if hide_scale else tick, 7.5)
        line(c.page, [(x, y), (x, y+height)])
        for i, name in enumerate(labels):
            slot = width/n
            label(c.page, x+i*slot+1, y+height+13, name, 7.5)
            if blank:
                line(c.page, [(x+(i+1)*slot, y), (x+(i+1)*slot, y+height)], width=.3)
                continue
            for j, values in enumerate(series):
                bw = slot/(m+2)
                bx, by = x+i*slot+bw*(j+.5), y+height-values[i]/maximum*height
                if c.page is not None:
                    c.page.draw_rect((bx, by, bx+bw, y+height), color=(0, 0, 0),
                                     fill=(gray[j],)*3, width=.6)
                label(c.page, bx, by-3, values[i], 7)
    else:
        for tick in range(0, maximum+1, step):
            px = x+tick/maximum*width
            line(c.page, [(px, y), (px, y+height)], width=.35)
            label(c.page, px-4, y+height+13, tick, 7)
        for i, name in enumerate(labels):
            slot = height/n
            label(c.page, c.x, y+i*slot+slot/2+3, name, 7.5)
            if blank:
                line(c.page, [(x, y+(i+1)*slot), (x+width, y+(i+1)*slot)], width=.3)
                continue
            for j, values in enumerate(series):
                bh = slot/(m+1.5)
                by, bx = y+i*slot+bh*(j+.3), x+values[i]/maximum*width
                if c.page is not None:
                    c.page.draw_rect((x, by, bx, by+bh), color=(0, 0, 0),
                                     fill=(gray[j],)*3, width=.6)
                label(c.page, bx+2, by+bh-1, values[i], 7)
    c.space(height+45)
    if m > 1:
        c.text("  ".join(f"{('白色','浅灰','深灰')[j]}：{name}" for j, name in enumerate(names)), 8, 7)

def draw_figure(c, figure, answer=False):
    kind, data = figure.kind, figure.data
    if kind == "table":
        draw_table(c, *data)
        return
    if kind == "bars":
        draw_bars(c, data, answer)
        return
    if kind == "drawing_space":
        c.space(data[0])
        return
    x, y = c.x+14, c.y+10
    if kind == "rectangle":
        a, b = data
        if c.page is not None:
            c.page.draw_rect((x, y, x+a*CM, y+b*CM), color=(0, 0, 0), width=.8)
        label(c.page, x+a*CM+4, y+b*CM/2, f"{b}cm", 8)
        label(c.page, x+a*CM/2-8, y+b*CM+13, f"{a}cm", 8)
        line(c.page, [(x+6, y), (x+6, y+6), (x, y+6)])
        c.space(b*CM+35)
    elif kind in ("quad", "cut", "diagonal", "inner_parallel"):
        shape = data[0] if kind == "quad" else "parallelogram"
        pts = [(x+27, y), (x+187, y), (x+160, y+53), (x, y+53)]
        if shape in ("trapezoid", "rotated_trapezoid"):
            pts = [(x+36, y), (x+144, y), (x+180, y+53), (x, y+53)]
        if shape == "rotated_trapezoid":
            a = math.radians(28)
            pts = [(x+95+(px-x-90)*math.cos(a)-(py-y-26)*math.sin(a),
                    y+45+(px-x-90)*math.sin(a)+(py-y-26)*math.cos(a)) for px, py in pts]
        line(c.page, pts, True)
        if kind == "quad":
            label(c.page, x+175, y-4, "示意图", 8)
        if kind == "quad" and shape == "parallelogram":
            for p, name in zip(pts, "ABCD"):
                label(c.page, p[0]-3, p[1]-4 if p[1]<y+30 else p[1]+12, name, 8)
        if kind == "cut" and data:
            line(c.page, [(x+87, y), (x+87, y+53)], dashed=True)
            for py, dy in ((y, 6), (y+53, -6)):
                line(c.page, [(x+87, py+dy), (x+93, py+dy), (x+93, py)])
        if kind == "diagonal":
            line(c.page, [pts[0], pts[2]], dashed=True)
        if kind == "inner_parallel":
            px, py = x+89.5, y+26.5
            label(c.page, px+4, py-3, "P", 8)
            if c.page is not None:
                c.page.draw_circle((px, py), 1.2, color=(0, 0, 0), fill=(0, 0, 0))
            if data:
                line(c.page, [(x+13.5, py), (x+173.5, py)], dashed=True)
                line(c.page, [(x+103, y), (x+76, y+53)], dashed=True)
        c.space(108 if shape=="rotated_trapezoid" else
                95 if kind=="quad" and shape=="parallelogram" else 83)
    elif kind == "grid":
        shape, shift, *solution = data
        spacing, x = 18, x+20
        for row in range(6):
            for col in range(9):
                if c.page is not None:
                    c.page.draw_circle((x+col*spacing, y+row*spacing), .65,
                                       color=(.5, .5, .5), fill=(.5, .5, .5))
        if shape == "parallelogram":
            pts = [(x+spacing, y+4*spacing), (x+5*spacing, y+4*spacing),
                   (x+(5+shift)*spacing, y+spacing), (x+(1+shift)*spacing, y+spacing)]
        else:
            pts = [(x+spacing, y+4*spacing), (x+7*spacing, y+4*spacing),
                   (x+5*spacing, y+spacing), (x+3*spacing, y+spacing)]
        for p, name in zip(pts[:3], "ABC"):
            if c.page is not None:
                c.page.draw_circle(p, 1.5, color=(0, 0, 0), fill=(0, 0, 0))
            label(c.page, p[0]+3, p[1]-3, name, 8)
        line(c.page, pts[:3])
        if solution:
            line(c.page, [pts[2], pts[3], pts[0]], dashed=True)
            label(c.page, pts[3][0]-8, pts[3][1]-4, "D", 8)
        c.space(113)
    elif kind == "line_task":
        angle, task, *solution = data
        theta = math.radians(angle)
        u = (math.cos(theta), math.sin(theta))
        v = (-u[1], u[0])
        center = (c.x+c.width/2, y+68)
        def p(along, normal=0):
            return (center[0]+u[0]*along+v[0]*normal, center[1]+u[1]*along+v[1]*normal)
        point = p(0, 0 if task=="on" else -40)
        line(c.page, [p(-105), p(105)])
        label(c.page, *p(108), "l", 9)
        label(c.page, point[0]+4, point[1]-4, "P", 9)
        if c.page is not None:
            c.page.draw_circle(point, 1.4, color=(0, 0, 0), fill=(0, 0, 0))
        if solution:
            line(c.page, [p(0, -62), p(0, 18)], dashed=True)
            foot = p(0)
            line(c.page, [p(0, -7), p(7, -7), p(7)], width=.6)
            if task != "on":
                label(c.page, foot[0]+3, foot[1]+12, "H", 8)
            if task == "distance":
                line(c.page, [point, foot], width=1.4)
            if task == "both":
                line(c.page, [p(-95, -40), p(95, -40)], dashed=True)
        c.space(126)
    elif kind == "parallel_measure":
        y += 8
        h = 2*CM
        line(c.page, [(x, y), (x+210, y)])
        line(c.page, [(x, y+h), (x+210, y+h)])
        label(c.page, x+215, y+3, "a")
        label(c.page, x+215, y+h+3, "b")
        for dx, name in ((48, "A"), (155, "B")):
            label(c.page, x+dx-3, y-4, name)
            if data:
                line(c.page, [(x+dx, y), (x+dx, y+h)], dashed=True)
        c.space(h+47)
    elif kind == "count":
        segments, x = count_segments(data[0]), x+43
        for a, b in segments:
            line(c.page, [(x+a, y), (x+b, y+48)])
        for h in (0, .5, 1):
            xs = [a+(b-a)*h for a, b in segments]
            line(c.page, [(x+min(xs), y+h*48), (x+max(xs), y+h*48)])
        c.space(75)
    else:
        raise ValueError(f"未知绘图类型：{kind}")

def render_question(c, q, number, answer=False):
    if answer:
        c.text(f"{number}. 【{TOPICS[q.topic][0]}】{q.content.answer}", 9.5, 5)
        for figure in q.content.answer_figures:
            draw_figure(c, figure, True)
        c.space(7)
    else:
        c.text(f"{number}. {q.content.prompt}", 10.5, 5)
        for figure in q.content.figures:
            draw_figure(c, figure)
        if q.content.followup:
            c.text(q.content.followup, 10.5, 5)
        c.space(q.content.workspace+10)

def partition_columns(questions, count, capacity, answer=False):
    """按完整题目划分连续栏，最小化各栏高度平方和以平衡留白。"""
    n, question_heights = len(questions), []
    for i, q in enumerate(questions):
        c = Column(None)
        render_question(c, q, i+1, answer)
        question_heights.append(c.y)
    heights = {}
    for start in range(n):
        height, previous = 0, None
        for end in range(start, n):
            section = questions[end].section
            if section != previous:
                height += (11 if answer else 12)*1.5+7
                previous = section
            height += question_heights[end]
            heights[start, end+1] = height
    states = {(0, 0): (0, ())}
    for k in range(1, count+1):
        for end in range(k, n+1):
            options = []
            for start in range(k-1, end):
                previous, height = states.get((k-1, start)), heights[start, end]
                if previous and height <= capacity:
                    options.append((previous[0]+height*height, previous[1]+((start, end),)))
            if options:
                states[k, end] = min(options, key=lambda item: item[0])
    if (count, n) not in states:
        raise ValueError("题目无法在指定页数内保留完整作答空间")
    return states[count, n][1]

def make_page(doc, title, page_number, copy_number):
    page = base_new_page(doc, None, page_number, copy_number)
    if title:
        x = (PAGE_WIDTH-FONT.text_length(title, fontsize=19))/2
        label(page, x, 45, title, 19)
    line(page, [(PAGE_WIDTH/2, 82 if title else 27), (PAGE_WIDTH/2, 796)], width=.35)
    return page

def render_columns(pages, questions, parts, answer=False):
    start_y = ANSWER_TOP if answer else QUESTION_TOP
    for col, (start, end) in enumerate(parts):
        c, previous = Column(pages[col//2], 32 if col%2==0 else 313, start_y), None
        for i in range(start, end):
            q = questions[i]
            if q.section != previous:
                title = f"{'一二三四五'[q.section]}、{SECTIONS[q.section]}"
                if i == start and i and questions[i-1].section == q.section:
                    title += "（续）"
                c.text(title, 11 if answer else 12, 7)
                previous = q.section
            render_question(c, q, i+1, answer)
        if c.y > 796:
            raise ValueError("排版测量与实际输出不一致")

def write_pdf(output: Path, worksheets: list[Worksheet]):
    if not worksheets:
        raise ValueError("至少需要一份试卷")
    layouts = [(partition_columns(w.questions, 4, QUESTION_CAPACITY),
                partition_columns(w.questions, 2, ANSWER_CAPACITY, True)) for w in worksheets]
    output.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        doc.set_metadata({"title": "四年级上册几何与统计综合练习", "author": "homework"})
        count = len(worksheets)
        for i, (w, layout) in enumerate(zip(worksheets, layouts), 1):
            first = len(doc)
            make_page(doc, None, 2*i-1, i if count>1 else None)
            make_page(doc, None, 2*i, i if count>1 else None)
            # new_page invalidates earlier Page handles; reload after creating both.
            render_columns([doc[first], doc[first+1]], w.questions, layout[0])
        for i, (w, layout) in enumerate(zip(worksheets, layouts), 1):
            p = make_page(doc, "参考答案", 2*count+i, i if count>1 else None)
            render_columns([p], w.questions, layout[1], True)
        doc.subset_fonts()
        doc.save(output, garbage=4, deflate=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output/geometry_statistics_grade4.pdf"),
                        help="输出PDF路径（默认：output/geometry_statistics_grade4.pdf）")
    parser.add_argument("--seed", type=int, help="整批随机种子（默认：不固定）")
    parser.add_argument("--copies", "-n", type=int, default=1, help="份数，须为正整数（默认：1）")
    args = parser.parse_args()
    if args.copies < 1:
        parser.error("--copies 必须是正整数")
    if args.output.suffix.lower() != ".pdf":
        parser.error("--output 必须是以 .pdf 结尾的文件路径")
    write_pdf(args.output, generate_batch(random.Random(args.seed), args.copies))
    print(f"已生成：{args.output.resolve()}")

if __name__ == "__main__":
    main()
