"""生成四年级上册几何与统计综合练习：每份两页题目、一页答案。"""

import argparse
from dataclasses import dataclass
from itertools import combinations
import math
from pathlib import Path
import random
import re

import pymupdf

from multiplication_grade4 import FONT, MM, PAGE_WIDTH, new_page as base_new_page

CM = 10 * MM


def new_page(document, title, number, copy_number):
    page = base_new_page(document, None, number, copy_number)
    if title:
        x = (PAGE_WIDTH - FONT.text_length(title, fontsize=19)) / 2
        label(page, x, 45, title, 19)
    return page


@dataclass(frozen=True)
class Worksheet:
    bases: int
    leg: int
    angle: int
    upper: int
    multiple: int
    choice_upper: int
    choice_lower: int
    choice_leg: int
    options: tuple[int, ...]
    length: int
    width: int
    sales: tuple[int, ...]
    previous: tuple[int, ...]
    classes: tuple[tuple[int, ...], ...]
    water: tuple[int, ...]
    electricity: tuple[int, ...]
    households: int
    land_base: int
    land_leg: int
    short_side: int
    ratio: int
    shop: str
    month: int
    resident: str
    quick: bool
    variants: tuple[int, ...]


def generate_worksheet(rng: random.Random) -> Worksheet:
    variants = tuple(rng.randrange(3) for _ in range(15))
    upper = rng.randint(4, 8)
    lower = upper + rng.choice((2, 4))
    leg = rng.randint(3, 5)
    answer = (2 * (upper + leg), lower - upper + 2 * leg,
              3 * upper - lower)[variants[7]]
    options = list(rng.sample([n for n in range(max(1, answer - 5), answer + 6)
                               if n != answer], 3)) + [answer]
    rng.shuffle(options)
    # Each class has the same unique modal time band, with different class sizes.
    peak = rng.choice((1, 2))
    while True:
        classes = tuple(tuple(rng.randint(17, 22) if i == peak else
                              rng.randint(8, 14) if i in (1, 2) else
                              rng.randint(2, 6) for i in range(4)) for _ in range(2))
        if sum(classes[0]) != sum(classes[1]):
            break
    previous = tuple(rng.sample(range(5, 16), 4))
    while max(previous) <= 8:
        previous = tuple(rng.sample(range(5, 16), 4))
    return Worksheet(
        rng.randrange(20, 37, 2), rng.randint(5, 9), rng.choice((45, 50, 55, 60, 65)),
        rng.randint(6, 12), rng.randint(3, 5), upper, lower, leg, tuple(options),
        rng.choice((4, 5)), rng.choice((2, 3)),
        tuple(rng.sample(range(4, 16), 4)), previous,
        classes, tuple(rng.sample(range(50, 100), 3)),
        tuple(rng.sample(range(110, 171), 3)), rng.choice((20, 24, 30, 36)),
        rng.choice((60, 66, 72, 75, 80)), rng.randint(20, 28),
        rng.randint(4, 8), rng.randint(2, 4),
        rng.choice(("欣欣超市", "惠民超市", "阳光超市")), rng.randint(2, 12),
        rng.choice(("小林", "小雨", "小宁")), rng.choice((True, False)),
        variants,
    )


def variant(w, number):
    return w.variants[number - 1]


def choice_answer(w):
    return (2 * (w.choice_upper + w.choice_leg),
            w.choice_lower - w.choice_upper + 2 * w.choice_leg,
            3 * w.choice_upper - w.choice_lower)[variant(w, 8)]


def short_question(w, number):
    v = variant(w, number)
    if number == 1:
        return (
            f"等腰梯形上、下底的和是{w.bases}厘米，腰长{w.leg}厘米。围成它需要铁丝（     ）厘米。（接头忽略）",
            f"用长{w.bases+2*w.leg}厘米的铁丝围等腰梯形，两腰各长{w.leg}厘米。上、下底的和是（     ）厘米。",
            f"等腰梯形周长{w.bases+2*w.leg}厘米，上、下底的和是{w.bases}厘米。一条腰长（     ）厘米。",
        )[v]
    if number == 2:
        given = (f"∠D＝{w.angle}°，∠1＝（     ）°。",
                 f"∠1＝{180-w.angle}°，∠D＝（     ）°。",
                 f"∠BAE＝{90-w.angle}°，∠1＝（     ）°。")[v]
        return "平行四边形ABCD沿虚线AE对折，B与F重合。" + given
    if number == 3:
        return (
            "AD∥BC，D沿直线向左移到A。依次填序号：梯形→（  ）→（  ）→（  ）→（  ）。\n①平行四边形 ②三角形 ③等腰梯形 ④直角梯形",
            "AD∥BC，D沿直线移动，填图形名称：\nAD＝BC时：（　　　　　）；\nCD⊥BC时：（　　　　　）；\n仍为梯形且两腰相等时：（　　　　　）；\nD到A时：（　　　　　）。",
            "AD∥BC，D从A出发向右移到图示位置。依次填图形名称：\n三角形→（　　　　　）→（　　　　　）→（　　　　　）→（　　　　　）。",
        )[v]
    if number == 4:
        prefix = f"梯形上底{w.upper}厘米，下底是上底的{w.multiple}倍。"
        return prefix + (
            "上底延长（     ）厘米可变成平行四边形；缩短（     ）厘米可变成三角形。",
            "下底缩短（     ）厘米可变成平行四边形；上底缩短（     ）厘米可变成三角形。",
            "上、下底共长（     ）厘米；将下底保持不变，上底延长到（     ）厘米，图形可变成平行四边形。",
        )[v] + "（高度不变）"
    if number == 5:
        return "数一数：图中有（    ）个平行四边形、（    ）个梯形。"
    if number == 6:
        return (
            "用重垂线检查墙壁是否竖直。墙壁竖直时，重垂线与墙壁上的竖直边线（   ）。\nA.平行 B.垂直 C.相交 D.无法判断",
            "从路外一点到笔直公路，最短路线应与公路（   ）。\nA.平行 B.垂直 C.斜交 D.重合",
            "同一平面内两条直线都与第三条直线垂直，这两条直线（   ）。\nA.垂直 B.平行 C.一定相交 D.无法判断",
        )[v]
    if number == 7:
        return (
            "正确说法的组合是（   ）。\n①四根同长小棒围成的平行四边形形状一定相同；②平行四边形对角相等；③两个全同梯形能拼成平行四边形；④同平面两直线不平行就垂直。\nA.①② B.②③ C.③④ D.②③④",
            "正确说法的组合是（   ）。\n①长方形是特殊的平行四边形；②等腰梯形只有一组对边平行；③任意四边形都有两组对边平行；④平行四边形相邻两边一定相等。\nA.①③ B.②④ C.①② D.③④",
            "正确说法的组合是（   ）。\n①平行四边形的对边相等；②梯形的两腰一定相等；③直角梯形有两个直角；④长方形不是平行四边形。\nA.①③ B.②③ C.①④ D.②④",
        )[v]
    if number == 8:
        target = ("平行四边形的周长", "三角形的周长", "两图形周长之差")[v]
        return f"等腰梯形分成平行四边形和三角形（单位：厘米），{target}是（   ）厘米。"
    if number == 15:
        perimeter = 2*w.short_side*(w.ratio+1)
        given = (f"长边是短边的{w.ratio}倍", f"长边比短边长{w.short_side*(w.ratio-1)}厘米",
                 f"两条短边共长{2*w.short_side}厘米")[v]
        return f"一根{perimeter}厘米铁丝围成平行四边形，{given}。拉成长方形（边长不变）后，面积是多少平方厘米？"
    raise ValueError(number)


def sales_context(w):
    return (
        (f"{w.shop}{w.month}月营业额", "支付方式", ["现金", "扫码", "平台", "会员卡"], "万元"),
        (f"学校{w.month}月图书借阅量", "图书类别", ["童话", "科普", "历史", "文学"], "本"),
        (f"体育室{w.month}月器材借出量", "器材种类", ["篮球", "足球", "排球", "跳绳"], "件"),
    )[variant(w, 11)]


def activity(w):
    return ("书面作业", "课外阅读", "体育锻炼")[variant(w, 12)]


def expense_context(w):
    return (("水费", "电费"), ("文具费", "图书费"), ("燃气费", "电费"))[variant(w, 13)]


def count_segments(kind):
    # End-point x coordinates at heights 0 and 1. Only drawn segments count.
    segments = [(30, 0), (90, 120), (30, 60), (90, 60)]
    if kind == 1:
        segments = [(a, a + (b-a)*0.75) for a, b in segments]
    elif kind == 2:
        segments = segments[:3]
    return segments


def count_figures(kind):
    parallel = trapezoids = 0
    for top, bottom in combinations((0, 0.5, 1), 2):
        for (a, b), (c, d) in combinations(count_segments(kind), 2):
            gap_top = (c + (d-c)*top) - (a + (b-a)*top)
            gap_bottom = (c + (d-c)*bottom) - (a + (b-a)*bottom)
            if gap_top * gap_bottom <= 0:
                continue  # Coincident vertex or crossing sides: not a quadrilateral.
            if b-a == d-c:
                parallel += 1
            else:
                trapezoids += 1
    return parallel, trapezoids


def line(page, points, close=False, dashed=False, width=0.8):
    shape = page.new_shape()
    shape.draw_polyline(points + ([points[0]] if close else []))
    shape.finish(color=(0, 0, 0), width=width, closePath=False,
                 dashes="[3 2] 0" if dashed else None)
    shape.commit()


def label(page, x, y, value, size=9):
    page.insert_text((x, y), str(value), fontname="worksheet", fontsize=size)


class Column:
    """Fixed-width text flow with measured glyph widths and explicit drawing space."""

    def __init__(self, page, x, y=38, width=251):
        self.page, self.x, self.y, self.width = page, x, y, width

    def text(self, value, size=10.5, gap=4):
        value = re.sub(r"（ {3,}）", "（　　　）", str(value))
        for paragraph in value.split("\n"):
            current = ""
            for char in re.findall(r"（[ \u3000]+）|.", paragraph):
                if (FONT.text_length(current + char, fontsize=size) > self.width
                        and char not in "。，；：？！、）】》°."):
                    label(self.page, self.x, self.y, current, size)
                    self.y += size * 1.5
                    current = ""
                current += char
            label(self.page, self.x, self.y, current, size)
            self.y += size * 1.5
        self.y += gap
        if self.y > 798:
            raise ValueError(f"文字超出题目区域：{value}")

    def heading(self, value):
        self.text(value, 12, 7)

    def space(self, height):
        self.y += height
        if self.y > 798:
            raise ValueError("作答区域超出页面")


def fold_diagram(c, angle):
    x, y = c.x + 32, c.y + 3
    h = 43
    dx = h / math.tan(math.radians(angle))
    a, b = (x + dx, y), (x, y + h)
    d, end = (x + dx + 145, y), (x + 145, y + h)
    e, f = (x + dx, y + h), (x + 2 * dx, y + h)
    line(c.page, [a, b, end, d], True)
    line(c.page, [a, e], dashed=True)
    line(c.page, [a, f])
    for p, name, ox, oy in ((a, "A", -4, -4), (b, "B", -10, 10),
                            (end, "C", 3, 10), (d, "D", 3, 0),
                            (e, "E", -3, 11), (f, "F", -3, 11)):
        label(c.page, p[0] + ox, p[1] + oy, name)
    label(c.page, f[0] + 3, f[1] - 5, "1")
    c.space(66)


def moving_diagram(c, reverse=False):
    if reverse:
        c.space(16)
    x, y = c.x + 42, c.y
    line(c.page, [(x - 10, y), (x + 170, y)])
    line(c.page, [(x - 10, y + 34), (x + 170, y + 34)])
    pts = [(x, y), (x + 20, y + 34), (x + 85, y + 34), (x + 150, y)]
    line(c.page, pts, True)
    for p, name in zip(pts, "ABCD"):
        label(c.page, p[0], p[1] - 4 if name in "AD" else p[1] + 11, name)
    label(c.page, x + 105, y - 5, "→" if reverse else "←")
    if reverse:
        label(c.page, x + 3, y - 16, "D从A出发，向右经过图示位置", 8)
    c.space(54)


def counting_diagram(c, kind=0):
    x, y = c.x + 62, c.y
    segments = count_segments(kind)
    for start, end in segments:
        line(c.page, [(x + start, y), (x + end, y + 40)])
    for height in (0, 0.5, 1):
        xs = [a + (b-a)*height for a, b in segments]
        line(c.page, [(x + min(xs), y + height*40), (x + max(xs), y + height*40)])
    c.space(49)


def pipeline(c, solution=False, kind=0):
    x, y = c.x + 16, c.y + 4
    line(c.page, [(x, y + 58), (x + 215, y + 58)])
    for px, py, name in ((x + 12, y + 58, "C"), (x + 170, y + 58, "A"),
                         (x + 76, y + 8, "B")):
        c.page.draw_circle((px, py), 1.5, color=(0, 0, 0), fill=(0, 0, 0))
        label(c.page, px + 4, py - 4, name)
    if solution:
        line(c.page, [(x + 5, y + 8), (x + 215, y + 8)], dashed=True)
        line(c.page, [(x + 76, y + 8), (x + 76, y + 58)], dashed=True)
        line(c.page, [(x + 76, y + 51), (x + 83, y + 51), (x + 83, y + 58)])
    if kind:
        label(c.page, x + 145, y + 74, "公路" if kind == 1 else "河岸", 8)
    c.space(83)


def complete_shape(c, solution=False, kind=0):
    x, y = c.x + 24, c.y
    pts = [(x + 24, y), (x, y + 43), (x + 138, y + 43), (x + 162, y)]
    if kind == 1:
        line(c.page, [pts[0], pts[1]])
        line(c.page, [pts[2], pts[3]])
    elif kind == 2:
        line(c.page, [pts[0], pts[3]])
        line(c.page, [pts[3], pts[2]])
    else:
        line(c.page, pts[:3])
    if solution:
        edges = ((2, 3), (3, 0)) if kind == 0 else ((1, 2), (3, 0)) if kind == 1 else ((0, 1), (1, 2))
        for start, end in edges:
            line(c.page, [pts[start], pts[end]], dashed=True)
    c.space(53)


def table(c, headers, rows):
    cells = [headers] + rows
    h = 23
    w = c.width / len(headers)
    y = c.y - 8
    for i, row in enumerate(cells):
        for j, value in enumerate(row):
            rect = pymupdf.Rect(c.x + j * w, y + i * h, c.x + (j + 1) * w, y + (i + 1) * h)
            c.page.draw_rect(rect, color=(0.3, 0.3, 0.3), width=0.5)
            s = min(9, (w - 4) / max(FONT.text_length(str(value), fontsize=1), 1))
            label(c.page, rect.x0 + 3, rect.y0 + 15, value, s)
    c.space(len(cells) * h + 3)


def vertical_chart(c, title, values, maximum, step, labels, unit, solution=False,
                   blank_scale=False):
    c.text(title, 10, 4)
    x, y, w, h = c.x + 28, c.y + 10, c.width - 40, 115
    label(c.page, x - 21, y - 4, unit, 8)
    for tick in range(0, maximum + 1, step):
        py = y + h - tick / maximum * h
        line(c.page, [(x, py), (x + w, py)], width=0.35)
        label(c.page, x - 25, py + 3, "(   )" if blank_scale else str(tick), 8)
    line(c.page, [(x, y), (x, y + h)])
    groups, series = len(labels), len(values)
    slot = w / groups
    for i, name in enumerate(labels):
        gx = x + i * slot
        line(c.page, [(gx + slot, y), (gx + slot, y + h)], width=0.3)
        label(c.page, gx + 2, y + h + 13, name, 8)
        if solution:
            for j, data in enumerate(values):
                bar_w = slot / (series + 2)
                bx = gx + bar_w * (j + 0.5)
                top = y + h - data[i] / maximum * h
                c.page.draw_rect((bx, top, bx + bar_w, y + h), color=(0, 0, 0),
                                 fill=(0.82, 0.82, 0.82) if j else (1, 1, 1), width=0.6)
                label(c.page, bx, top - 3, data[i], 7)
    if series == 2:
        label(c.page, x + 17, y + h + 29, "白色：四(1)班    灰色：四(2)班", 8)
    c.space(h + (58 if series == 2 else 35))


def horizontal_chart(c, w):
    first, second = expense_context(w)
    c.text(f"{w.resident}家第二季度{first}、{second}统计图", 10, 3)
    x, y = c.x + 24, c.y + 5
    width, height = c.width - 42, 117
    for tick in range(0, 181, 30):
        px = x + tick / 180 * width
        line(c.page, [(px, y), (px, y + height)], width=0.3)
        label(c.page, px - 5, y + height + 11, tick, 7)
    for i in range(3):
        label(c.page, x - 20, y + 19 + i * 38, f"{i + 4}月", 8)
        for j, value in enumerate((w.water[i], w.electricity[i])):
            top = y + i * 38 + j * 13 + 2
            end = x + value / 180 * width
            c.page.draw_rect((x, top, end, top + 9), color=(0, 0, 0),
                             fill=(0.82, 0.82, 0.82) if j else (1, 1, 1), width=0.5)
            label(c.page, end + 2, top + 8, value, 7)
    label(c.page, x + 5, y + height + 25, f"白色：{first}  灰色：{second}  单位：元", 8)
    c.space(height + 43)


def land_diagram(c, w):
    x, y = c.x + 12, c.y + 8
    scale = min(190 / w.land_base, 52 / (w.land_leg * math.sqrt(0.84)))
    base = w.land_base * scale
    offset = w.land_leg * 0.4 * scale
    height = w.land_leg * math.sqrt(0.84) * scale
    pts = [(x + offset, y), (x + offset + base, y),
           (x + base, y + height), (x, y + height)]
    line(c.page, pts, True)
    line(c.page, [(x + base / 2, y), (x + base / 2 + offset, y + height)])
    label(c.page, x + base / 2, y - 4, "？米" if variant(w, 14) == 1 else f"{w.land_base}米")
    label(c.page, x + base + offset / 2 + 2, y + height / 2, f"{w.land_leg}米")
    label(c.page, x + base / 4, y + height / 2 + 3, "黄瓜")
    label(c.page, x + 3 * base / 4, y + height / 2 + 3, "西红柿")
    c.space(70)


def choice_trapezoid(c, w):
    x, y = c.x + 50, c.y + 7
    offset = (w.choice_lower - w.choice_upper) / 2
    height = math.sqrt(w.choice_leg**2 - offset**2)
    scale = min(140 / w.choice_lower, 35 / height)
    pts = [(x + offset * scale, y), (x + (offset + w.choice_upper) * scale, y),
           (x + w.choice_lower * scale, y + height * scale), (x, y + height * scale)]
    line(c.page, pts, True)
    line(c.page, [pts[1], (x + w.choice_upper * scale, y + height * scale)])
    label(c.page, (pts[0][0] + pts[1][0]) / 2, y - 3, w.choice_upper)
    label(c.page, x + w.choice_lower * scale / 2, y + height * scale + 12, w.choice_lower)
    label(c.page, (pts[1][0] + pts[2][0]) / 2 + 3, y + height * scale / 2, w.choice_leg)
    c.space(59)


def question_pages(doc, w, copy, copies):
    label_copy = copy if copies > 1 else None
    p = new_page(doc, None, 2 * copy - 1, label_copy)
    line(p, [(PAGE_WIDTH / 2, 27), (PAGE_WIDTH / 2, 797)], width=0.35)
    a, b = Column(p, 32), Column(p, 313)
    a.heading("一、填空题")
    a.text("1. " + short_question(w, 1))
    a.text("2. " + short_question(w, 2))
    fold_diagram(a, w.angle)
    a.text("3. " + short_question(w, 3), 10)
    moving_diagram(a, variant(w, 3) == 2)
    a.text("4. " + short_question(w, 4))
    a.text("5. " + short_question(w, 5))
    counting_diagram(a, variant(w, 5))
    a.heading("二、选择题")
    a.text("6. " + short_question(w, 6), 10)
    a.text("7. " + short_question(w, 7), 10)
    a.text("8. " + short_question(w, 8), 10)
    choice_trapezoid(a, w)
    a.text("  ".join(f"{chr(65+i)}.{v}" for i, v in enumerate(w.options)), 10)

    b.heading("三、操作题")
    context = ("C为供热点，CA为已有管线，B为住户。", "CA表示笔直公路，B为路外的学校。",
               "CA表示笔直河岸，B为岸边的泵站。")[variant(w, 9)]
    target = ("管线CA", "公路CA", "河岸CA")[variant(w, 9)]
    b.text(f"9. {context}\n（1）过B画CA的平行线。\n（2）画出B到{target}的最短路线。")
    pipeline(b, kind=variant(w, 9))
    b.text("10. （1）补两条线段，围成平行四边形。")
    complete_shape(b, kind=variant(w, 10))
    b.text(f"（2）用尺规画长{w.length}厘米、宽{w.width}厘米的长方形。")
    b.space(108)
    b.heading("四、解决问题")
    title, category, names, unit = sales_context(w)
    b.text(f"11. {title}如下。")
    table(b, [category, *names], [[f"数量/{unit}", *w.sales]])
    b.text(f"（1）在纵轴填数（每格代表2{unit}），并画条形统计图。")
    vertical_chart(b, title + "统计图", [w.sales], 16, 2, names, unit, blank_scale=True)
    goal = (f"本月营业额共（     ）{unit}。", f"{names[0]}和{names[1]}共借出（     ）{unit}。",
            f"借出最多的比最少的多（     ）{unit}。")[variant(w, 11)]
    b.text(f"（2）{goal}\n（3）上月数据如下。纵轴最多8格，每格代表1{unit}或2{unit}，选（   ）{unit}更合适。")
    table(b, [category, *names], [[f"数量/{unit}", *w.previous]])

    p = new_page(doc, None, 2 * copy, label_copy)
    line(p, [(PAGE_WIDTH / 2, 27), (PAGE_WIDTH / 2, 797)], width=0.35)
    a, b = Column(p, 32), Column(p, 313)
    a.heading("四、解决问题（续）")
    event = activity(w)
    a.text(f"12. 下面是四(1)班、四(2)班学生每天{event}时长的统计。")
    table(a, ["班级/时长", "≤20分", "21～40分", "41～60分", "＞60分"],
          [["四(1)班", *w.classes[0]], ["四(2)班", *w.classes[1]]])
    a.text("（1）根据表中数据，完成复式条形统计图。每个时段左边画四(1)班，右边画四(2)班（涂灰或画斜线）。")
    vertical_chart(a, f"两班{event}时长统计图", w.classes, 25, 5,
                   ["≤20分", "21～40分", "41～60分", "＞60分"], "人数")
    a.text(f"（2）两班各自人数最多的{event}时长都是：\n（　　　　　）。")
    a.space(14)
    a.text("（3）四(2)班比四(1)班（多／少）（    ）人。请圈出“多”或“少”，再填人数。")
    a.space(35)
    descriptor = ("特别快" if w.quick else "特别慢") if variant(w, 12) == 0 else ("特别短" if w.quick else "特别长")
    a.text(f"（4）你想对每天{event}时间{descriptor}的同学说些什么？")
    for _ in range(3):
        a.space(26)
        line(p, [(a.x, a.y), (a.x + a.width, a.y)], width=0.4)

    first, second = expense_context(w)
    b.text(f"13. {w.resident}家第二季度{first}、{second}如下图。观察后填空。")
    horizontal_chart(b, w)
    high, low = ("最少", "最多") if variant(w, 13) == 1 else ("最多", "最少")
    month = 4 + variant(w, 13)
    estimate = second if variant(w, 13) == 2 else first
    b.text(f"（1）（    ）月{first}{high}，（    ）月{second}{low}。\n（2）{month}月{second}比{first}多（      ）元。\n（3）共{w.households}户，以该户季度{estimate}估计，这些家庭季度{estimate}约（          ）元。")
    b.space(30)
    task = ("黄瓜地四周铺管道，至少需要多少米？",
            f"黄瓜地周长{w.land_base+2*w.land_leg}米，求原菜地长边的长度。",
            "两块地各自四周围一圈篱笆（公共边两侧分别围），共需要多少米？")[variant(w, 14)]
    b.text("14. 平行四边形菜地分成两个完全相同的等腰梯形。" + task)
    land_diagram(b, w)
    b.space(55)
    b.heading("五、思维拓展")
    b.text("15. " + short_question(w, 15))
    b.space(85)


def short_answer(w, number):
    v = variant(w, number)
    if number == 1:
        return (f"{w.bases}+{w.leg}×2＝{w.bases+2*w.leg}（厘米）。",
                f"{w.bases+2*w.leg}－{w.leg}×2＝{w.bases}（厘米）。",
                f"（{w.bases+2*w.leg}－{w.bases}）÷2＝{w.leg}（厘米）。")[v]
    if number == 2:
        result = w.angle if v == 1 else 180-w.angle
        return f"{result}°。折叠前后对应角相等，∠AFE＝∠B＝∠D，∠1与∠AFE组成平角。" + (f"∠B＝90°－{90-w.angle}°＝{w.angle}°。" if v == 2 else "")
    if number == 3:
        return ("③→④→①→②。", "平行四边形；直角梯形；等腰梯形；三角形。",
                "平行四边形→直角梯形→等腰梯形→梯形。")[v]
    if number == 4:
        return (f"{w.upper*(w.multiple-1)}；{w.upper}（厘米）。上底延长到与下底相等；缩短到0。",
                f"{w.upper*(w.multiple-1)}；{w.upper}（厘米）。下底缩短到与上底相等；上底缩短到0。",
                f"{w.upper*(w.multiple+1)}；{w.upper*w.multiple}（厘米）。两底相等时变为平行四边形。")[v]
    if number == 5:
        parallel, trapezoids = count_figures(v)
        return f"{parallel}；{trapezoids}。分上、中、下三层枚举，须排除三角形；平行四边形不计入梯形。"
    if number == 6:
        return ("A", "B", "B")[v] + "。"
    if number == 7:
        return ("B", "C", "A")[v] + "。"
    if number == 8:
        key = chr(65+w.options.index(choice_answer(w)))
        reason = (f"平行四边形周长＝（{w.choice_upper}＋{w.choice_leg}）×2",
                  f"三角形周长＝{w.choice_lower}－{w.choice_upper}＋{w.choice_leg}×2",
                  f"平行四边形周长{2*(w.choice_upper+w.choice_leg)}，三角形周长{w.choice_lower-w.choice_upper+2*w.choice_leg}，相减")[v]
        return f"{key}。{reason}＝{choice_answer(w)}（厘米）。"
    if number == 15:
        perimeter = 2*w.short_side*(w.ratio+1)
        short = (f"{perimeter}÷2÷（{w.ratio}＋1）",
                 f"（{perimeter}÷2－{w.short_side*(w.ratio-1)}）÷2",
                 f"{2*w.short_side}÷2")[v]
        return f"短边：{short}＝{w.short_side}（厘米）；长边：{perimeter}÷2－{w.short_side}＝{w.short_side*w.ratio}（厘米）；面积：{w.short_side}×{w.short_side*w.ratio}＝{w.short_side**2*w.ratio}（平方厘米）。"
    raise ValueError(number)


def answer_page(doc, w, copy, copies):
    p = new_page(doc, "参考答案", 2 * copies + copy, copy if copies > 1 else None)
    a, b = Column(p, 32, 98), Column(p, 313, 98)
    a.heading("一、填空题")
    for number in range(1, 6):
        a.text(f"{number}. " + short_answer(w, number), 10)
    a.heading("二、选择题")
    a.text("6. " + short_answer(w, 6) + "    7. " + short_answer(w, 7))
    a.text("8. " + short_answer(w, 8), 10)
    a.heading("三、操作题（示例）")
    a.text("9. 过B画平行线；B到CA的垂线段最短。虚线为答案。", 10)
    pipeline(a, True, variant(w, 9))
    a.text("10. （1）虚线补全如下：", 10)
    complete_shape(a, True, variant(w, 10))
    a.text(f"（2）长{w.length}厘米、宽{w.width}厘米；四角均为直角。下图按实际尺寸绘制。", 10)
    x, y = a.x + 12, a.y
    p.draw_rect((x, y, x+w.length*CM, y+w.width*CM), color=(0, 0, 0), width=0.8)
    label(p, x+w.length*CM+4, y+w.width*CM/2, f"{w.width}cm", 8)
    label(p, x+25, y+w.width*CM+13, f"{w.length}cm", 8)
    a.space(w.width*CM+28)

    b.heading("四、解决问题")
    title, category, names, unit = sales_context(w)
    sales_answer = (f"{'+'.join(map(str,w.sales))}＝{sum(w.sales)}",
                    f"{w.sales[0]}＋{w.sales[1]}＝{w.sales[0]+w.sales[1]}",
                    f"{max(w.sales)}－{min(w.sales)}＝{max(w.sales)-min(w.sales)}")[variant(w, 11)]
    b.text(f"11. （1）纵轴从下往上：0、2、4、6、8、10、12、14、16。条高如下。\n（2）{sales_answer}（{unit}）。\n（3）2{unit}；1{unit}一格最多只能表示8{unit}。", 9.5)
    vertical_chart(b, "第11题统计图", [w.sales], 16, 2,
                   names, unit, True)
    b.text("12. （1）统计图如下。", 10)
    vertical_chart(b, "第12题复式统计图", w.classes, 25, 5,
                   ["≤20分", "21～40分", "41～60分", "＞60分"], "人数", True)
    peak = max(range(4), key=lambda i: w.classes[0][i])
    band = ("20分钟以内", "21～40分钟", "41～60分钟", "60分钟以上")[peak]
    diff = sum(w.classes[1])-sum(w.classes[0])
    advice = (
        "完成后认真检查，兼顾速度和质量。" if w.quick else "专心作业，合理安排时间，遇到困难及时求助。",
        "养成每天阅读的习惯，理解所读内容。" if w.quick else "合理安排阅读和休息时间，注意保护视力。",
        "每天坚持适量锻炼，逐步提高体能。" if w.quick else "运动适量，注意休息，避免过度疲劳。",
    )[variant(w, 12)]
    b.text(f"（2）{band}。\n（3）{'多' if diff>0 else '少'}{abs(diff)}人；两班分别{sum(w.classes[0])}人、{sum(w.classes[1])}人。\n（4）示例：{advice}（言之有理即可。）", 9.5)
    first_month = (min if variant(w, 13) == 1 else max)(range(3), key=lambda i: w.water[i])+4
    second_month = (max if variant(w, 13) == 1 else min)(range(3), key=lambda i: w.electricity[i])+4
    index = variant(w, 13)
    costs = w.electricity if index == 2 else w.water
    b.text(f"13. （1）{first_month}；{second_month}。\n（2）{w.electricity[index]}－{w.water[index]}＝{w.electricity[index]-w.water[index]}（元）。\n（3）（{'+'.join(map(str,costs))}）×{w.households}＝{sum(costs)*w.households}（元）。", 9.5)
    land_answer = (f"{w.land_base}＋{w.land_leg}×2＝{w.land_base+2*w.land_leg}",
                   f"{w.land_base+2*w.land_leg}－{w.land_leg}×2＝{w.land_base}",
                   f"（{w.land_base}＋{w.land_leg}×2）×2＝{2*(w.land_base+2*w.land_leg)}")[variant(w, 14)]
    b.text(f"14. 梯形上、下底的和等于原菜地长边。{land_answer}（米）。", 9.5)
    b.text("15. " + short_answer(w, 15), 9.5)


def write_pdf(output: Path, worksheets: list[Worksheet]):
    if not worksheets:
        raise ValueError("至少需要一份试卷")
    output.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        doc.set_metadata({"title": "四年级上册几何与统计综合练习", "author": "homework"})
        for i, worksheet in enumerate(worksheets, 1):
            question_pages(doc, worksheet, i, len(worksheets))
        for i, worksheet in enumerate(worksheets, 1):
            answer_page(doc, worksheet, i, len(worksheets))
        doc.subset_fonts()
        doc.save(output, garbage=4, deflate=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output/geometry_statistics_grade4.pdf"),
                        help="输出PDF路径（默认：output/geometry_statistics_grade4.pdf）")
    parser.add_argument("--seed", type=int, help="整批随机种子（默认：不固定）")
    parser.add_argument("--copies", type=int, default=1, help="生成份数，须为正整数（默认：1）")
    args = parser.parse_args()
    if args.copies < 1:
        parser.error("--copies 必须是正整数")
    if args.output.suffix.lower() != ".pdf":
        parser.error("--output 必须是以 .pdf 结尾的文件路径")
    rng = random.Random(args.seed)
    write_pdf(args.output, [generate_worksheet(rng) for _ in range(args.copies)])
    print(f"已生成：{args.output.resolve()}")


if __name__ == "__main__":
    main()
