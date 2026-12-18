"""将一份已编写的几何与统计试卷排版为 A4 PDF。"""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import pymupdf
from multiplication_grade4 import FONT, MM, PAGE_WIDTH, new_page as base_new_page

CM = 10 * MM
QUESTION_TOP, QUESTION_CAPACITY = 42, 750
ANSWER_TOP, ANSWER_CAPACITY = 80, 710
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
    topic: str
    level: str
    section: int
    content: Content

# 分节顺序与每节难度计数。
BLUEPRINT = (
    {"基础": 4, "应用": 1},
    {"基础": 5},
    {"基础": 2},
    {"应用": 4},
    {"拓展": 1},
)


def table(headers, *rows):
    if not headers or any(len(row) != len(headers) for row in rows):
        raise ValueError("统计表每行的列数必须与表头一致")
    return Figure("table", (headers, rows))


def bars(title, labels, series, names, unit="人", step=5, horizontal=False, blank=False,
         hide_scale=False, show_values=False):
    if not 1 <= len(series) <= 3 or len(names) != len(series) or not labels:
        raise ValueError("统计图必须有类别及一至三个带名称的数据系列")
    if type(step) is not int or step < 1 or any(
        len(row) != len(labels) or any(type(value) is not int or value < 0 for value in row)
        for row in series
    ):
        raise ValueError("每组数据须与类别对应，数据为非负整数，刻度间隔为正整数")
    ticks = max(5, (max(map(max, series)) + step - 1)//step)
    if ticks > 10:
        raise ValueError("统计图最多显示10格，请增大刻度间隔")
    return Figure("bars", (title, labels, series, names, unit, step, step*ticks,
                           horizontal, blank, hide_scale, show_values))


def diagram(height, *, paths=(), dashed=(), labels=(), dots=()):
    """图内坐标以厘米计，原点在左上角；闭合路径须重复起点。"""
    points = [point for path in (*paths, *dashed) for point in path]
    points.extend(dots)
    points.extend((x, y) for x, y, _ in labels)
    if not 0 < height <= 15 or any(not 0 <= x <= 7.8 or not 0 <= y <= height
                                   for x, y in points):
        raise ValueError("图形坐标须在 7.8 厘米宽和所声明的图高内")
    if any(len(path) < 2 for path in (*paths, *dashed)):
        raise ValueError("一条线至少需要两个点")
    return Figure("diagram", (height, paths, dashed, labels, dots))


def label(page, x, y, value, size=9):
    if page is not None:
        page.insert_text((x, y), str(value), fontname="worksheet", fontsize=size)

def line(page, points, dashed=False, width=.8):
    if page is None:
        return
    shape = page.new_shape()
    shape.draw_polyline(points)
    # Phase is mandatory: Edge stops rendering after a malformed dash operator.
    shape.finish(color=(0, 0, 0), width=width, closePath=False,
                 dashes="[3 2] 0" if dashed else None)
    shape.commit()

class Column:
    """Measured text/drawing flow; page=None performs layout without writing."""
    def __init__(self, page, x=0, y=0, width=251):
        self.page, self.x, self.y, self.width = page, x, y, width

    def text(self, value, size=10.5, gap=4):
        # 中文嵌入字体缺少 U+2212，算式使用有字形的减号。
        value = re.sub(r"（ {3,}）", "（　　　）", str(value).replace("−", "-"))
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
    title, labels, series, names, unit, step, maximum, horizontal, blank, hide_scale, show_values = data
    c.text(title, 9.5, 3)
    x, y = c.x+29, c.y+11
    width, height = c.width-48, 82 if answer else 105
    gray = (1, .77, .45)
    n, m = len(labels), len(series)
    label(c.page, c.x+2, y-8, unit, 8)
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
                if show_values:
                    label(c.page, bx, by-3, values[i], 7)
    else:
        for tick in range(0, maximum+1, step):
            px = x+tick/maximum*width
            line(c.page, [(px, y), (px, y+height)], width=.35)
            label(c.page, px-4, y+height+13, "(  )" if hide_scale else tick, 7)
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
                if show_values:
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
    if kind != "diagram":
        raise ValueError(f"未知绘图类型：{kind}")
    height, paths, dashed, labels, dots = data
    x, y = c.x+14, c.y+10

    def point(px, py):
        return x+px*CM, y+py*CM

    for path in paths:
        line(c.page, [point(*p) for p in path])
    for path in dashed:
        line(c.page, [point(*p) for p in path], dashed=True)
    for px, py, value in labels:
        label(c.page, *point(px, py), value, 8)
    if c.page is not None:
        for p in dots:
            c.page.draw_circle(point(*p), 1.2, color=(0, 0, 0), fill=(0, 0, 0))
    c.space(height*CM+24)


def draw_choice(c, number, prompt):
    stem, *parts = re.split(r"(?:\n[ \t]*|[ \t]{2,})([A-D])[.．、][ \t]*", prompt)
    if parts[::2] != list("ABCD") or any(not value.strip() for value in parts[1::2]):
        raise ValueError(f"第 {number} 题须按 A、B、C、D 顺序给出四个选项")
    options = [f"{letter}. {' '.join(value.split())}"
               for letter, value in zip(parts[::2], parts[1::2])]
    c.text(f"{number}. {stem}", 10.5, 5)

    required = max(FONT.text_length(option, fontsize=10.5) for option in options) + 8
    columns = next((n for n in (4, 2) if required <= c.width/n), 1)
    cell_width = c.width/columns
    for start in range(0, len(options), columns):
        row_end = c.y
        for offset, option in enumerate(options[start:start+columns]):
            cell = Column(c.page, c.x+offset*cell_width, c.y, cell_width)
            cell.text(option, gap=0)
            row_end = max(row_end, cell.y)
        c.y = row_end
    c.space(4)


def render_question(c, q, number, answer=False):
    if answer:
        c.text(f"{number}. 【{TOPICS[q.topic][0]}】{q.content.answer}", 9.5, 5)
        for figure in q.content.answer_figures:
            draw_figure(c, figure, True)
        c.space(7)
    else:
        if q.section == 1:
            draw_choice(c, number, q.content.prompt)
        else:
            c.text(f"{number}. {q.content.prompt}", 10.5, 5)
        for figure in q.content.figures:
            draw_figure(c, figure)
        if q.content.followup:
            c.text(q.content.followup, 10.5, 5)
        c.space(q.content.workspace+10)

def partition_columns(questions, count, capacity, answer=False, column_ends=None):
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
            if column_ends and k in column_ends and end != column_ends[k]:
                continue
            options = []
            for start in range(k-1, end):
                previous, height = states.get((k-1, start)), heights[start, end]
                if previous and height <= capacity:
                    options.append((previous[0]+height*height, previous[1]+((start, end, height),)))
            if options:
                states[k, end] = min(options, key=lambda item: item[0])
    if (count, n) not in states:
        raise ValueError("题目无法在指定页数内保留完整作答空间")
    return states[count, n][1]

def make_page(doc, title, page_number):
    page = base_new_page(doc, None, page_number, None)
    if title:
        x = (PAGE_WIDTH-FONT.text_length(title, fontsize=19))/2
        label(page, x, 45, title, 19)
    line(page, [(PAGE_WIDTH/2, 82 if title else 27), (PAGE_WIDTH/2, 796)], width=.35)
    return page

def render_columns(pages, questions, parts, answer=False):
    start_y = ANSWER_TOP if answer else QUESTION_TOP
    for col, (start, end, height) in enumerate(parts):
        c, previous = Column(pages[col//2], 32 if col%2==0 else 313, start_y), None
        extra_space = 0 if answer else (QUESTION_CAPACITY-height)/(end-start)
        for i in range(start, end):
            q = questions[i]
            if q.section != previous:
                title = f"{'一二三四五'[q.section]}、{SECTIONS[q.section]}"
                if i == start and i and questions[i-1].section == q.section:
                    title += "（续）"
                c.text(title, 11 if answer else 12, 7)
                previous = q.section
            render_question(c, q, i+1, answer)
            c.space(extra_space)
        if c.y > 796:
            raise ValueError("排版测量与实际输出不一致")

def write_pdf(output: Path, questions: tuple[Question, ...]):
    if output.suffix.lower() != ".pdf":
        raise ValueError("输出路径须以 .pdf 结尾")
    expected_sections = [section for section, levels in enumerate(BLUEPRINT)
                         for _ in range(sum(levels.values()))]
    if [q.section for q in questions] != expected_sections:
        raise ValueError("题型顺序或题量不符合组卷规格")
    for section, levels in enumerate(BLUEPRINT):
        if Counter(q.level for q in questions if q.section == section) != levels:
            raise ValueError(f"{SECTIONS[section]}的难度分配不符合组卷规格")
    if any(q.topic not in TOPICS for q in questions):
        raise ValueError("题目使用了未知的知识点")
    blocks = [TOPICS[q.topic][1] for q in questions]
    if set(blocks) != set(range(6)):
        raise ValueError("组卷缺少主干知识板块")
    operations = {TOPICS[q.topic][1] for q in questions if q.section == 2}
    applications = {TOPICS[q.topic][1] for q in questions if q.section == 3}
    if operations != {0, 2} or len(applications) != 4 or not {3, 4, 5} <= applications:
        raise ValueError("操作题须各考查线与距离、图形构造；解决问题须覆盖统计三板块及几何")
    if any(not q.content.prompt.strip() or not q.content.answer.strip()
           or not 0 <= q.content.workspace <= QUESTION_CAPACITY for q in questions):
        raise ValueError("每道题须提供题干和答案，留白高度须在有效范围内")
    first_page_end = expected_sections.index(3) + 1
    question_layout = partition_columns(
        questions, 4, QUESTION_CAPACITY, column_ends={2: first_page_end, 3: first_page_end+2},
    )
    answer_layout = partition_columns(questions, 2, ANSWER_CAPACITY, True)

    output.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        doc.set_metadata({"title": "四年级上册几何与统计综合练习", "author": "homework"})
        make_page(doc, None, 1)
        make_page(doc, None, 2)
        render_columns([doc[0], doc[1]], questions, question_layout)
        page = make_page(doc, "参考答案", 3)
        render_columns([page], questions, answer_layout, True)
        doc.subset_fonts()
        doc.save(output, garbage=4, deflate=True)
