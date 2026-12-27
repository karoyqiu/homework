"""生成四年级图形计数与四则混合运算练习及答案，输出 A4 PDF。

第一部分为图形计数：之字形折线把一个大四边形条带分成若干小三角形
（条带计数图），数一数图中一共有多少个平行四边形、多少个梯形。每份从结构池
中分层抽出不重复的六个图形（5、6、7 个小三角形，腰的倾斜方向、直角标记、
整体是否为平行四边形各不相同），答案由几何核对“连续小三角形的并集”自动
分类得出：合并共线顶点后按对边平行关系判为平行四边形（两组对边平行）或
梯形（仅一组对边平行）。第二部分为 10 道 1000 以内四则混合运算，直接写出
得数，约三成含小括号，除法整除。因答案较少，参考答案与题目同页；每份一页，
多份时页脚标注份号。
"""

import argparse
import math
import random
from pathlib import Path

import pymupdf

from geometry_statistics_layout import CM
from multiplication_grade4 import PAGE_HEIGHT, PAGE_WIDTH, new_page
from set_square_arithmetic_grade4 import direct_expressions

MARGIN = 42
TEXT_WIDTH = PAGE_WIDTH - MARGIN * 2
TOP_Y = 42
HEADER_SIZE = 12.5
TEXT_SIZE = 10.5
BLANK = "______"
FIG_X = 256                     # 计数题图形栏左缘
FIG_MAX_W, FIG_MAX_H = 7.0, 1.7  # 图形最大宽、高（厘米）
ROW_PAD_TOP, ROW_PAD_BOTTOM = 4, 10
ARITH_ROW = 29
ANS_ROW = 16
U, D, H = 1.0, 0.9, 1.5         # 上斜段水平位移、下斜段水平位移、条带高（厘米）
# 结构池：n -> ((左腰水平位移 dx_left，-D 时与下斜段平行), 右腰水平位移 e，
# 0 为竖直并标直角，D 为与下斜段平行，其余须大于 D 且不等于 U)
POOL = {
    5: ((0.3, 1.6), (0.5, 2.0), (-0.9, 1.6), (0.65, 2.0), (-0.9, 2.1)),
    6: ((0.3, 0.0), (0.5, 0.0), (-0.9, 0.0), (0.3, 0.9), (-0.9, 0.9), (0.65, 1.4)),
    7: ((0.3, 1.6), (-0.9, 1.9), (0.55, 1.6)),
}
MIX = ((5, 2), (6, 3), (7, 1))   # 每份各取的小三角形个数，共六图


# ---------- 条带计数图构造与计数（数学坐标，y 向上，单位厘米） ----------

def build_shape(n, dx_left, e):
    """之字形条带：返回 (外框, 内部折线, 各小三角形, 右下角)。"""
    m = n // 2
    tops = [dx_left]          # T0 的 x，其余逐段生成
    bottoms = [0.0]           # B0 = 原点
    for j in range(1, m + 1):
        tops.append(bottoms[-1] + U)          # T_j = B_{j-1} + U
        if j < m or n % 2 == 1:
            bottoms.append(tops[-1] + D)      # 折线上的 B_j
    corner = tops[-1] + e                     # 右下角 x
    top_pts = [(x, H) for x in tops]
    zig_pts = [(x, 0.0) for x in bottoms]
    regions = [(top_pts[0], top_pts[1], zig_pts[0])]
    for j in range(1, m):
        regions += [(zig_pts[j - 1], top_pts[j], zig_pts[j]),
                    (top_pts[j], top_pts[j + 1], zig_pts[j])]
    if n % 2 == 0:
        regions.append((zig_pts[m - 1], top_pts[m], (corner, 0.0)))
    else:
        regions += [(zig_pts[m - 1], top_pts[m], zig_pts[m]),
                    (top_pts[m], zig_pts[m], (corner, 0.0))]
    chain = []                              # B0, T1, B1, …, T_m, (B_m)
    for j, bottom in enumerate(zig_pts):
        chain.append(bottom)
        if j + 1 < len(top_pts):
            chain.append(top_pts[j + 1])
    outline = [top_pts[0], top_pts[-1], (corner, 0.0), (0.0, 0.0)]
    return outline, chain, regions, (corner, 0.0)


def _key(point):
    return (round(point[0] * 1000), round(point[1] * 1000))


def _union_polygon(triangles):
    """连续三角并集的外边界：有向边两两抵消后按序连接。"""
    edges = []
    for points in triangles:
        # 统一逆时针
        area = sum(points[i][0] * points[(i + 1) % 3][1]
                   - points[(i + 1) % 3][0] * points[i][1] for i in range(3))
        order = points if area > 0 else points[::-1]
        for i in range(3):
            a, b = _key(order[i]), _key(order[(i + 1) % 3])
            if (b, a) in edges:        # 共享边双向出现，抵消
                edges.remove((b, a))
            else:
                edges.append((a, b))
    walk = dict(edges)
    start = edges[0][0]
    loop, cur = [start], walk[start]
    while cur != start:
        loop.append(cur)
        cur = walk[cur]
    return [(x / 1000, y / 1000) for x, y in loop]


def _merge_collinear(loop):
    pts = loop[:]
    changed = True
    while changed and len(pts) > 3:
        changed = False
        for i in range(len(pts)):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if abs(cross) < 1e-9:
                pts.pop(i)
                changed = True
                break
    return pts


def _parallel(v, w):
    cross = v[0] * w[1] - v[1] * w[0]
    return abs(cross) < 1e-6 * math.hypot(*v) * math.hypot(*w)


def classify(regions):
    """枚举连续并集，数出 (平行四边形, 梯形)。"""
    para = trapezoid = 0
    n = len(regions)
    for size in range(2, n + 1):
        for start in range(n - size + 1):
            poly = _merge_collinear(_union_polygon(regions[start:start + size]))
            if len(poly) != 4:
                continue        # 三个顶点仍是三角形，多于四个则非四边形
            sides = [(poly[(i + 1) % 4][0] - poly[i][0],
                      poly[(i + 1) % 4][1] - poly[i][1]) for i in range(4)]
            p02, p13 = _parallel(sides[0], sides[2]), _parallel(sides[1], sides[3])
            if p02 and p13:
                para += 1
            elif p02 != p13:
                trapezoid += 1
    return para, trapezoid


# ---------- 出题 ----------

def _pool_forms():
    """预计算结构池中各图形的 (参数, 答案)，供抽样时避免同份答案重复。"""
    index = {}
    for n, configs in POOL.items():
        entries = []
        for config in configs:
            entries.append((config, classify(build_shape(n, *config)[2])))
        index[n] = entries
    return index


FORMS = _pool_forms()

def generate_sheet(rng: random.Random) -> dict:
    """按份数生成一份试卷：六个不重复计数图形 + 十道四则混合运算。"""
    picked = []
    for n, count in MIX:
        entries = FORMS[n][:]
        rng.shuffle(entries)
        chosen, seen = [], set()
        for entry in entries:            # 答案形式互不相同
            if entry[1] not in seen:
                chosen.append(entry)
                seen.add(entry[1])
        for entry in entries:            # 形式不足时按洗牌顺序补齐
            if len(chosen) >= count:
                break
            if entry not in chosen:
                chosen.append(entry)
        picked += [(n, config) for config, _ in chosen[:count]]
    figures = []
    for n, (dx_left, e) in sorted(picked, key=lambda item: item[0]):
        outline, chain, regions, corner = build_shape(n, dx_left, e)
        assert corner[0] > max(point[0] for point in chain[::2]), \
            f"右下角越过折线：n={n}, dx_left={dx_left}, e={e}"
        para, trapezoid = classify(regions)
        figures.append({"shape": (n, dx_left, e), "para": para, "trapezoid": trapezoid})
    return {"figures": figures, "expressions": direct_expressions(rng, 10)}


# ---------- 排版 ----------

def text(page: pymupdf.Page, x: float, y: float, value: str,
         size: float = TEXT_SIZE) -> None:
    page.insert_text((x, y), value, fontname="worksheet", fontsize=size)


def draw_header(page: pymupdf.Page, y: float, title: str) -> float:
    text(page, MARGIN, y + HEADER_SIZE, title, HEADER_SIZE)
    return y + HEADER_SIZE * 1.5 + 6


def draw_zigzag(page: pymupdf.Page, question: dict, x_center: float,
                y_top: float) -> float:
    """在 y_top 起的图框内居中绘制条带计数图，返回占用高度（磅）。"""
    n, dx_left, e = question["shape"]
    outline, chain, regions, corner = build_shape(n, dx_left, e)
    width = corner[0] - min(0.0, dx_left)
    scale = min(FIG_MAX_W / width, FIG_MAX_H / H)
    x0 = x_center - (width * scale * CM) / 2 - min(0.0, dx_left) * scale * CM

    def to_page(point):
        return (x0 + (point[0] - min(0.0, dx_left)) * scale * CM,
                y_top + ROW_PAD_TOP + (H - point[1]) * scale * CM)

    shape = page.new_shape()
    shape.draw_polyline([to_page(p) for p in outline] + [to_page(outline[0])])
    shape.finish(color=(0, 0, 0), width=.9, closePath=False)
    shape.draw_polyline([to_page(p) for p in chain])
    shape.finish(color=(0, 0, 0), width=.9, closePath=False)
    if e == 0:  # 右下角直角标记
        cx = corner[0]
        mark = [(cx - .22, 0), (cx - .22, .22), (cx, .22)]
        shape.draw_polyline([to_page(p) for p in mark])
        shape.finish(color=(0, 0, 0), width=.7, closePath=False)
    shape.commit()
    return ROW_PAD_TOP + H * scale * CM + ROW_PAD_BOTTOM


def render_sheet(page: pymupdf.Page, sheet: dict) -> None:
    figures = sheet["figures"]
    expressions = sheet["expressions"]
    y = draw_header(page, TOP_Y, "一、图形计数")
    for number, question in enumerate(figures, 1):
        row_h = draw_zigzag(page, question, (FIG_X + MARGIN + TEXT_WIDTH) / 2, y)
        text(page, MARGIN, y + 16, f"{number}. 右图中一共有{BLANK}个平行四边形，")
        text(page, MARGIN + 14, y + 33, f"{BLANK}个梯形。")
        y += max(row_h, 40)
    y = draw_header(page, y + 8, "二、四则混合运算（直接写出得数）")
    for index, (expr, _) in enumerate(expressions):
        column, row = divmod(index, 5)
        text(page, MARGIN + column * (TEXT_WIDTH / 2),
             y + row * ARITH_ROW + TEXT_SIZE, f"{index + 7}. {expr}=")
    y += 5 * ARITH_ROW
    y = draw_header(page, y + 10, "参考答案")
    for number, question in enumerate(figures, 1):
        column, row = divmod(number - 1, 3)
        text(page, MARGIN + column * (TEXT_WIDTH / 2),
             y + row * ANS_ROW + TEXT_SIZE,
             f"{number}. 平行四边形 {question['para']} 个，梯形 {question['trapezoid']} 个")
    base = y + 3 * ANS_ROW
    for index, (expr, value) in enumerate(expressions):
        column, row = divmod(index, 5)
        text(page, MARGIN + column * (TEXT_WIDTH / 2),
             base + row * ANS_ROW + TEXT_SIZE, f"{index + 7}. {expr}={value}")
    if base + 5 * ANS_ROW > PAGE_HEIGHT - 42:
        raise ValueError("排版超出页面")


def write_pdf(output: Path, sheets: list[dict]) -> None:
    """每份一页：题目在上、参考答案在下，页脚标注页码与份号。"""
    if not sheets:
        raise ValueError("至少需要一份试卷")
    output.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as document:
        document.set_metadata({"title": "图形计数与四则混合运算", "author": "homework"})
        for copy_number, sheet in enumerate(sheets, 1):
            label_copy = copy_number if len(sheets) > 1 else None
            page = new_page(document, None, copy_number, label_copy)
            render_sheet(page, sheet)
        document.subset_fonts()
        document.save(str(output), garbage=4, deflate=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path("output/count_shapes_arithmetic_grade4.pdf"),
                        help="输出 PDF 路径（默认：output/count_shapes_arithmetic_grade4.pdf）")
    parser.add_argument("--seed", type=int, default=None,
                        help="随机种子；相同种子生成相同题目（默认：每次随机）")
    parser.add_argument("--copies", "-n", type=int, default=1,
                        help="生成份数，须为正整数；每份一页，题目与参考答案同页（默认：1）")
    args = parser.parse_args()
    if args.copies < 1:
        parser.error("--copies 必须是正整数")
    if args.output.suffix.lower() != ".pdf":
        parser.error("--output 必须是以 .pdf 结尾的文件路径")
    rng = random.Random(args.seed)
    sheets = [generate_sheet(rng) for _ in range(args.copies)]
    write_pdf(args.output, sheets)
    print(f"已生成：{args.output.resolve()}")


if __name__ == "__main__":
    main()
