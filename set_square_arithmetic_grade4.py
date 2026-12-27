"""生成四年级上册三角尺拼角与 1000 以内四则混合运算填空练习及答案，输出 A4 PDF。

第一部分为三角尺拼角填空：正向题给出一副三角尺按真实形状拼接的图形，
图中与题干均不出现度数，学生须凭对三角尺各角度数的记忆计算拼成的角；
逆向题与求差题为纯文字。第二部分为 1000 以内四则混合运算填空。
两节题量默认 10+10，题目一页放不下时两节同步减量，最低 6+6，仍放不下则报错。
"""

import argparse
import math
import random
import re
from pathlib import Path

import pymupdf

from multiplication_grade4 import FONT, MM, PAGE_HEIGHT, PAGE_WIDTH, new_page

MARGIN = 42
TEXT_WIDTH = PAGE_WIDTH - MARGIN * 2
TOP_Y = 42
BOTTOM_Y = 798
TEXT_SIZE = 10.5
LINE_HEIGHT = TEXT_SIZE * 1.5
ROW_GAP = 3.5
HEADER_SIZE = 12.5
HEADER_GAP = 5
UNIT = 9 * MM                 # 三角尺绘制单位长度（点），斜边为 2 个单位
FIG_BOX_HEIGHT = 21 * MM      # 拼接图行高
FIG_ROW_BEFORE, FIG_ROW_AFTER = 3, 5
ARC_BIG = 16                 # “？”拼成角弧半径（点）
GRAY = (.88, .88, .88)
LINE_WIDTH = .9

SQUARE_LONG, SQUARE_ISO = "long", "iso"   # 30-60-90 与 45-45-90
VERTICES = {
    SQUARE_LONG: ((0, 0), (math.sqrt(3), 0), (0, 1)),          # 顶角：90、30、60
    SQUARE_ISO: ((0, 0), (math.sqrt(2), 0), (0, math.sqrt(2))),  # 顶角：90、45、45
}
# 每把三角尺各贡献一个顶点角；30 与 60 在同一把尺上，不能拼合。
COMBOS = (
    ((SQUARE_LONG, 30), (SQUARE_ISO, 45), 75),
    ((SQUARE_LONG, 60), (SQUARE_ISO, 45), 105),
    ((SQUARE_LONG, 30), (SQUARE_ISO, 90), 120),
    ((SQUARE_LONG, 90), (SQUARE_ISO, 45), 135),
    ((SQUARE_LONG, 60), (SQUARE_ISO, 90), 150),
    ((SQUARE_LONG, 90), (SQUARE_ISO, 90), 180),
)
# 一节题量 -> (正向图题, 逆向拆分, 求差)；题目页放不下时两节同步减量。
COMPOSITION = {10: (5, 3, 2), 9: (5, 2, 2), 8: (4, 2, 2), 7: (4, 1, 2), 6: (2, 2, 2)}
BLANK = "______"


# ---------- 出题 ----------

def diff_options() -> list[tuple[str, int]]:
    options = []
    for x in (30, 45, 60, 75, 120, 135, 150):
        options.append((f"一个平角比一个{x}°的角大{BLANK}度。", 180 - x))
        options.append((f"从平角中去掉一个{x}°的角，剩下的角是{BLANK}度。", 180 - x))
    for x in (105, 120, 135, 150):
        options.append((f"一个{x}°的角比一个直角大{BLANK}度。", x - 90))
    for x in (30, 45, 60):
        options.append((f"一个直角比一个{x}°的角大{BLANK}度。", 90 - x))
    return options


def direct_expressions(rng: random.Random, count: int, *,
                       paren_count: int | None = None) -> list[tuple[str, int]]:
    """两级运算可直接算结果的表达式；各数与结果均不超过 1000，除法整除。"""
    exprs: list[tuple[str, int]] = []
    seen: set[str] = set()
    patterns = ("a+b*c", "a*b-c", "a-b*c", "a+b/c", "a-b/c",
                "(a+b)*c", "(a-b)*c", "(a+b)/c", "(a-b)/c", "a*(b-c)", "a*(b+c)")
    paren = {"(a+b)*c", "(a-b)*c", "(a+b)/c", "(a-b)/c", "a*(b-c)", "a*(b+c)"}
    if paren_count is None:
        paren_count = min(3, count // 2)
    chosen = (rng.sample(patterns[5:], paren_count)
              + rng.choices(patterns[:5], k=count - paren_count))
    rng.shuffle(chosen)
    for pattern in chosen:
        if len(exprs) >= count:
            break
        for _ in range(200):
            if pattern == "a+b*c":
                c, b = rng.randint(2, 9), rng.randint(11, 99)
                a = rng.randint(11, 1000 - b * c)
                expr, value = f"{a}+{b}×{c}", a + b * c
            elif pattern == "a*b-c":
                b = rng.randint(11, 90)
                a = rng.randint(11, 1000 // b)
                c = rng.randint(2, a * b - 11)
                expr, value = f"{a}×{b}-{c}", a * b - c
            elif pattern == "a-b*c":
                b, c = rng.randint(11, 99), rng.randint(2, 9)
                a = rng.randint(b * c + 11, min(b * c + 400, 999))
                expr, value = f"{a}-{b}×{c}", a - b * c
            elif pattern == "a+b/c":
                c, q = rng.randint(2, 9), rng.randint(4, 99)
                a = rng.randint(11, 1000 - q)
                expr, value = f"{a}+{c * q}÷{c}", a + q
            elif pattern == "a-b/c":
                c, q = rng.randint(2, 9), rng.randint(4, 99)
                a = rng.randint(q + 11, min(q + 400, 999))
                expr, value = f"{a}-{c * q}÷{c}", a - q
            elif pattern == "(a+b)*c":
                c = rng.randint(2, 9)
                s = rng.randint(12, 1000 // c)
                a = rng.randint(2, s - 10)
                expr, value = f"({a}+{s - a})×{c}", s * c
            elif pattern == "(a-b)*c":
                c = rng.randint(2, 9)
                d = rng.randint(12, 1000 // c)
                b = rng.randint(11, 999 - d)
                expr, value = f"({b + d}-{b})×{c}", d * c
            elif pattern == "(a+b)/c":
                c, q = rng.randint(2, 9), rng.randint(12, 99)
                s = q * c
                a = rng.randint(2, s - 10)
                expr, value = f"({a}+{s - a})÷{c}", q
            elif pattern == "(a-b)/c":
                c, q = rng.randint(2, 9), rng.randint(12, 99)
                b = rng.randint(11, 999 - q * c)
                expr, value = f"({b + q * c}-{b})÷{c}", q
            elif pattern == "a*(b-c)":
                a = rng.randint(11, 80)
                g = rng.randint(11, 1000 // a)
                d = rng.randint(12, 200)
                b = d + g
                expr, value = f"{a}×({b}-{d})", a * g
            else:  # a*(b+c)
                a = rng.randint(11, 47)
                s = rng.randint(21, 1000 // a)
                b = rng.randint(11, s - 10)
                expr, value = f"{a}×({b}+{s - b})", a * s
            if expr not in seen:
                seen.add(expr)
                exprs.append((expr, value))
                break
        else:
            raise ValueError(f"无法生成不重复的表达式：{pattern}")
    return exprs


def missing_expressions(rng: random.Random, count: int) -> list[tuple[str, int]]:
    """缺数填空：横线处填入未知数后等式成立，各数不超过 1000；
    除法算式中的除数为一位数，反推空格也不需要以两位数为除数的除法。"""
    blanks = rng.sample(range(5), count)
    exprs: list[tuple[str, int]] = []
    for kind in blanks:
        if kind == 0:
            c, q = rng.randint(2, 9), rng.randint(12, 99)
            d = rng.randint(11, 300)
            exprs.append((f"____÷{c}+{d}={q + d}", q * c))
        elif kind == 1:
            c, b = rng.randint(2, 9), rng.randint(12, 99)
            a = rng.randint(11, 1000 - b * c)
            exprs.append((f"{a}+____×{c}={a + b * c}", b))
        elif kind == 2:
            a, c = rng.randint(11, 99), rng.randint(2, 9)
            e = rng.randint(11, a * c - 11)
            exprs.append((f"{a}×{c}-____={e}", a * c - e))
        elif kind == 3:
            c, q = rng.randint(2, 9), rng.randint(12, 99)
            e = rng.randint(11, 500)
            exprs.append((f"{e + q}-____÷{c}={e}", q * c))
        else:
            c = rng.randint(2, 9)
            q = rng.randint(12, 1000 // c)
            a = rng.randint(2, q - 2)
            exprs.append((f"({a}+____)×{c}={q * c}", q - a))
    for expr, _ in exprs:
        # 求解空格所需的除法，除数（空格紧邻的已知乘数、除数）不得为两位数。
        assert not re.search(r"____[×÷]\d{2}", expr) \
            and not re.search(r"\d{2}÷____", expr), expr
    return exprs


def generate_section1(rng: random.Random, n_forward: int, n_reverse: int,
                      n_diff: int) -> list[dict]:
    questions: list[dict] = []
    for combo in rng.sample(COMBOS, n_forward):
        ranked = sorted(all_variants(combo), key=variant_fitness)
        questions.append({
            "kind": "forward", "combo": combo,
            "answer": str(combo[2]),
            "prompt": "如图，把一副三角尺中的两个角拼在一起，标“？”的角是______度。",
            "variant": rng.choice(ranked[:6]),
        })
    for combo in rng.sample(COMBOS, n_reverse):
        angles = [combo[0][1], combo[1][1]]
        rng.shuffle(angles)
        questions.append({
            "kind": "reverse",
            "prompt": f"拼成的角是{combo[2]}°，它是用一副三角尺中的____度和____度的两个角拼成的。",
            "answer": f"{angles[0]} 和 {angles[1]}",
        })
    options = diff_options()
    picked = rng.sample(range(len(options)), n_diff)
    while len({options[i][0] for i in picked}) < n_diff:
        picked = rng.sample(range(len(options)), n_diff)
    for i in picked:
        prompt, value = options[i]
        questions.append({"kind": "diff", "prompt": prompt, "answer": str(value)})
    return questions


def generate_worksheet(rng: random.Random, n1: int = 10, n2: int = 10) -> dict:
    """按题量生成一份试卷；题号从 1 起连续编号。"""
    n_forward, n_reverse, n_diff = COMPOSITION[n1]
    section1 = generate_section1(rng, n_forward, n_reverse, n_diff)
    section2 = [{"kind": "calc", "prompt": f"{expr}={BLANK}", "answer": str(value)}
                for expr, value in direct_expressions(rng, n2 - 3)]
    section2 += [{"kind": "missing", "prompt": expr, "answer": str(value)}
                 for expr, value in missing_expressions(rng, 3)]
    questions = []
    for number, question in enumerate(section1 + section2, 1):
        question["number"] = number
        questions.append(question)
    return {"questions": questions, "n_forward": n_forward}


def fit_worksheet(rng: random.Random) -> dict:
    """默认 10+10；题目页放不下时两节同步减量，最低 6+6。"""
    for n in (10, 9, 8, 7, 6):
        sheet = generate_worksheet(rng, n, n)
        if page_height_needed(sheet) <= BOTTOM_Y:
            return sheet
    raise ValueError("题目排版超页，已达 6+6 题量下限")


def page_height_needed(sheet: dict) -> float:
    n_forward = sheet["n_forward"]
    n2 = sum(question["kind"] in ("calc", "missing") for question in sheet["questions"])
    n_rest = len(sheet["questions"]) - n_forward - n2
    y = TOP_Y + HEADER_SIZE * 1.5 + HEADER_GAP
    y += (n_forward + n_rest) * (LINE_HEIGHT + ROW_GAP)
    y += (n_forward + 1) // 2 * (FIG_ROW_BEFORE + FIG_BOX_HEIGHT + FIG_ROW_AFTER)
    y += HEADER_SIZE * 1.5 + HEADER_GAP
    return y + ((n2 + 1) // 2) * (LINE_HEIGHT + ROW_GAP)


# ---------- 排版 ----------

def text(page: pymupdf.Page, x: float, y: float, value: str, size: float = TEXT_SIZE) -> None:
    page.insert_text((x, y), value, fontname="worksheet", fontsize=size)


def draw_header(page: pymupdf.Page, y: float, title: str) -> float:
    text(page, MARGIN, y + HEADER_SIZE, title, HEADER_SIZE)
    return y + HEADER_SIZE * 1.5 + HEADER_GAP


def angle_at(points: tuple, index: int) -> float:
    others = [points[j] for j in range(3) if j != index]
    vectors = [(x - points[index][0], y - points[index][1]) for x, y in others]
    cosine = (vectors[0][0] * vectors[1][0] + vectors[0][1] * vectors[1][1]) / (
        math.hypot(*vectors[0]) * math.hypot(*vectors[1]))
    return math.degrees(math.acos(max(-1, min(1, cosine))))


def square_layout(kind: str, angle: int, edge_pick: int, vertex_pick: int,
                  below: bool = False) -> tuple[list, float]:
    """把一把尺变换到：所选角的顶点在原点、一条邻边沿 +x 轴、三角形在轴上方。"""
    points = VERTICES[kind]
    candidates = [i for i in range(3) if abs(angle_at(points, i) - angle) < 1e-6]
    vi = candidates[vertex_pick % len(candidates)]
    neighbors = [j for j in range(3) if j != vi]
    ui = neighbors[edge_pick % 2]
    vx, vy = points[vi]
    theta = math.atan2(points[ui][1] - vy, points[ui][0] - vx)
    cosine, sine = math.cos(-theta), math.sin(-theta)
    placed = [((x - vx) * cosine - (y - vy) * sine,
               (x - vx) * sine + (y - vy) * cosine) for x, y in points]
    wi = [j for j in range(3) if j not in (vi, ui)][0]
    if placed[wi][1] < 0:
        placed = [(x, -y) for x, y in placed]
    placed = [((x - placed[vi][0]) * UNIT, (y - placed[vi][1]) * UNIT) for x, y in placed]
    ordered = [placed[vi], placed[ui], placed[wi]]   # 顶点、公共边远端、第三顶点
    edge = math.dist(points[vi], points[ui]) * UNIT
    if below:
        ordered = [(x, -y) for x, y in ordered]
    return ordered, edge


def arc_points(radius: float, start_deg: float, end_deg: float) -> list:
    steps = max(2, int(abs(end_deg - start_deg) / 6) + 2)
    return [(radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a)))
            for a in [start_deg + (end_deg - start_deg) * i / steps
                      for i in range(steps + 1)]]


def all_variants(combo: tuple) -> list[dict]:
    """枚举一副拼接图的全部朝向：上下互换、灰尺选择与各尺的贴边、顶点选择。"""
    (kind_a, angle_a), (kind_b, angle_b), _ = combo
    variants = []
    for gray_top in (False, True):
        for top, bottom in (((kind_a, angle_a), (kind_b, angle_b)),
                            ((kind_b, angle_b), (kind_a, angle_a))):
            for edge_top in (0, 1):
                for edge_bot in (0, 1):
                    for vertex_top in (0, 1):
                        for vertex_bot in (0, 1):
                            variants.append({
                                "gray_top": gray_top,
                                "top": (*top, edge_top, vertex_top),
                                "bottom": (*bottom, edge_bot, vertex_bot),
                            })
    return variants


def ray_exit(triangles: list, direction: tuple) -> float | None:
    """从公共顶点沿 direction 的射线穿出两把尺边缘的最小距离。"""
    best = None
    for points in triangles:
        for index in range(3):
            p, q = points[index], points[(index + 1) % 3]
            edge = (q[0] - p[0], q[1] - p[1])
            denom = direction[0] * edge[1] - direction[1] * edge[0]
            if abs(denom) < 1e-9:
                continue
            t = (p[0] * edge[1] - p[1] * edge[0]) / denom
            s = (p[0] * direction[1] - p[1] * direction[0]) / denom
            if t > 1e-6 and -1e-6 <= s <= 1 + 1e-6:
                best = t if best is None else min(best, t)
    return best


def assembly_geometry(variant: dict) -> dict:
    """按变式计算拼接图几何：两把尺顶点、公共边长、大角弧与“？”位置。"""
    kind, angle, edge_pick, vertex_pick = variant["top"]
    top_pts, _ = square_layout(kind, angle, edge_pick, vertex_pick)
    kind, angle, edge_pick, vertex_pick = variant["bottom"]
    bot_pts, _ = square_layout(kind, angle, edge_pick, vertex_pick, below=True)
    angle_top, angle_bot = variant["top"][1], variant["bottom"][1]
    shared = max(math.dist(top_pts[0], top_pts[1]), math.dist(bot_pts[0], bot_pts[1]))
    mid = math.radians((angle_top - angle_bot) / 2)
    direction = (math.cos(mid), math.sin(mid))
    radius = (ray_exit([top_pts, bot_pts], direction) or shared) + 12
    label = (radius * direction[0], radius * direction[1])
    return {"top_pts": top_pts, "bot_pts": bot_pts, "shared": shared,
            "label": label, "big_arc": arc_points(ARC_BIG, -angle_bot, angle_top)}


def variant_fitness(variant: dict) -> float:
    """变式紧凑度：包围盒越矮越优，宽度作次级权重。"""
    geometry = assembly_geometry(variant)
    points = list(geometry["top_pts"]) + list(geometry["bot_pts"]) + \
        [geometry["label"], (geometry["shared"], 0)]
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (max(ys) - min(ys)) + 0.15 * (max(xs) - min(xs))


def draw_combo_figure(page: pymupdf.Page, question: dict, slot: int, row_top: float) -> None:
    geometry = assembly_geometry(question["variant"])
    top_pts, bot_pts = geometry["top_pts"], geometry["bot_pts"]
    shared = geometry["shared"]
    polygons = [top_pts, bot_pts]
    lines = [[(0, 0), (shared, 0)],
             [top_pts[1], top_pts[2]], [top_pts[2], top_pts[0]],
             [bot_pts[1], bot_pts[2]], [bot_pts[2], bot_pts[0]]]
    arcs = [geometry["big_arc"]]
    label = geometry["label"]
    points = top_pts + bot_pts + [label, (shared, 0),
                                  (label[0] + 7, label[1] + 7),
                                  (label[0] - 7, label[1] - 7)]
    for arc in arcs:
        points += arc
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    slot_width = TEXT_WIDTH / 2
    scale = min(1.0, (FIG_BOX_HEIGHT - 6) / (ymax - ymin),
                (slot_width - 12) / (xmax - xmin))
    cx = MARGIN + slot * slot_width + slot_width / 2
    row_bottom = row_top + FIG_BOX_HEIGHT

    def to_pdf(point):
        return (cx + (point[0] - (xmin + xmax) / 2) * scale,
                row_bottom - (point[1] - ymin) * scale)

    shape = page.new_shape()
    filled = polygons[0] if question["variant"]["gray_top"] else polygons[1]
    shape.draw_polyline([to_pdf(p) for p in filled])
    shape.finish(color=(0, 0, 0), width=LINE_WIDTH, fill=GRAY, closePath=True)
    for points in lines:
        shape.draw_polyline([to_pdf(p) for p in points])
    for points in arcs:
        shape.draw_polyline([to_pdf(p) for p in points])
    shape.finish(color=(0, 0, 0), width=.7, closePath=False)
    shape.commit()
    lx, ly = to_pdf(label)
    text(page, lx - 4.5, ly + 4, "？", 11)


def render_questions(page: pymupdf.Page, sheet: dict) -> None:
    questions = sheet["questions"]
    n_forward = sheet["n_forward"]
    n2 = sum(question["kind"] in ("calc", "missing") for question in questions)
    y = draw_header(page, TOP_Y, "一、三角尺拼角填空")
    forward = questions[:n_forward]
    rest = questions[n_forward:len(questions) - n2]
    for start in range(0, n_forward, 2):
        for slot in (0, 1):
            if start + slot >= n_forward:
                break
            question = forward[start + slot]
            where = "下方左图" if slot == 0 else "上方右图"
            text(page, MARGIN, y + TEXT_SIZE,
                 f"{question['number']}. {question['prompt']}（见{where}）")
            y += LINE_HEIGHT + ROW_GAP
        y += FIG_ROW_BEFORE
        for slot in (0, 1):
            if start + slot < n_forward:
                draw_combo_figure(page, forward[start + slot], slot, y)
        y += FIG_BOX_HEIGHT + FIG_ROW_AFTER
    for question in rest:
        text(page, MARGIN, y + TEXT_SIZE, f"{question['number']}. {question['prompt']}")
        y += LINE_HEIGHT + ROW_GAP
    y = draw_header(page, y + ROW_GAP, "二、四则混合运算填空")
    arithmetic = questions[len(forward) + len(rest):]
    rows = (len(arithmetic) + 1) // 2
    for index, question in enumerate(arithmetic):
        column, row = divmod(index, rows)
        text(page, MARGIN + column * (TEXT_WIDTH / 2),
             y + row * (LINE_HEIGHT + ROW_GAP) + TEXT_SIZE,
             f"{question['number']}. {question['prompt']}")
    y += rows * (LINE_HEIGHT + ROW_GAP)


def render_answers(page: pymupdf.Page, sheet: dict) -> None:
    for index, question in enumerate(sheet["questions"]):
        column, row = divmod(index, 10)
        text(page, MARGIN + column * (TEXT_WIDTH / 2), 84 + row * 26,
             f"{question['number']}. {question['answer']}")


def answer_page(document: pymupdf.Document, number: int,
                copy_number: int | None) -> pymupdf.Page:
    """答案页：无副标题，仅居中主标题与页脚。"""
    page = new_page(document, None, number, copy_number)
    title = "参考答案"
    title_x = (PAGE_WIDTH - FONT.text_length(title, fontsize=19)) / 2
    text(page, title_x, 45, title, 19)
    return page


def write_pdf(output: Path, sheets: list[dict]) -> None:
    """各份题目在前、对应答案页按份号集中排在末尾。"""
    if not sheets:
        raise ValueError("至少需要一份试卷")
    output.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as document:
        document.set_metadata({"title": "三角尺拼角与四则混合运算填空", "author": "homework"})
        page_number = 1
        for copy_number, sheet in enumerate(sheets, 1):
            label = copy_number if len(sheets) > 1 else None
            page = new_page(document, None, page_number, label)
            render_questions(page, sheet)
            page_number += 1
        for copy_number, sheet in enumerate(sheets, 1):
            label = copy_number if len(sheets) > 1 else None
            page = answer_page(document, page_number, label)
            render_answers(page, sheet)
            page_number += 1
        document.subset_fonts()
        document.save(str(output), garbage=4, deflate=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path("output/set_square_arithmetic_grade4.pdf"),
                        help="输出 PDF 路径（默认：output/set_square_arithmetic_grade4.pdf）")
    parser.add_argument("--seed", type=int, default=None,
                        help="随机种子；相同种子生成相同题目（默认：每次随机）")
    parser.add_argument("--copies", "-n", type=int, default=1,
                        help="生成份数，须为正整数；各份题目在前、答案在后（默认：1）")
    args = parser.parse_args()
    if args.copies < 1:
        parser.error("--copies 必须是正整数")
    if args.output.suffix.lower() != ".pdf":
        parser.error("--output 必须是以 .pdf 结尾的文件路径")
    rng = random.Random(args.seed)
    sheets = [fit_worksheet(rng) for _ in range(args.copies)]
    write_pdf(args.output, sheets)
    print(f"已生成：{args.output.resolve()}")


if __name__ == "__main__":
    main()
