"""生成四年级四则混合运算填空练习及答案，输出 A4 PDF。

所有除法（含填入答案后）的除数均为一位数，反推空格也不需要以两位数为除数的除法。
"""

import argparse
import ast
from pathlib import Path
import random

import pymupdf

from multiplication_grade4 import MM, PAGE_HEIGHT, PAGE_WIDTH, new_page, text
from set_square_arithmetic_grade4 import direct_expressions, missing_expressions

BLANK = "________"
MARGIN = 17 * MM
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN
Problem = tuple[str, int]


def _has_two_digit_divisor(expression: str, answer: int) -> bool:
    """填入答案后，判断表达式中是否存在以两位数为除数的除法。"""
    left = expression.split("=")[0].replace("____", str(answer))
    tree = ast.parse(left.replace("×", "*").replace("÷", "/"), mode="eval")
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            divisor = eval(compile(ast.Expression(node.right), "<divisor>", "eval"))
            if not 2 <= divisor <= 9:
                return True
    return False


def generate_problems(rng: random.Random) -> list[Problem]:
    direct = direct_expressions(rng, 12, paren_count=6)

    divisor, quotient = rng.randint(3, 9), rng.randint(12, 29)
    right, factor = rng.randint(11, 29), rng.randint(2, 9)
    direct.append((f"({divisor * quotient - right}+{right})÷{divisor}×{factor}",
                   quotient * factor))

    divisor, quotient = rng.randint(4, 9), rng.randint(15, 40)
    start, left = rng.randint(300, 700), rng.randint(15, 35)
    direct.append((f"{start}-({left}+{divisor * quotient - left})÷{divisor}",
                   start - quotient))
    rng.shuffle(direct)

    missing = missing_expressions(rng, 5)
    # 括号内结果与等号后结果均为一位数，保证填入答案后的除法、
    # 以及反推空格时的除法（先算 d÷q 再加 offset）除数都不超过一位数。
    divisor, quotient = rng.randint(3, 9), rng.randint(3, 9)
    offset = rng.randint(11, 99)
    missing.append((f"{divisor * quotient}÷(____-{offset})={quotient}", divisor + offset))
    rng.shuffle(missing)

    for expression, answer in (*direct, *missing):
        assert not _has_two_digit_divisor(expression, answer), expression

    problems = [(f"{expression}={BLANK}", answer) for expression, answer in direct]
    problems.extend((equation.replace("____", BLANK), answer) for equation, answer in missing)
    spacing = str.maketrans({symbol: f" {symbol} " for symbol in "+-×÷="})
    return [(prompt.translate(spacing), answer) for prompt, answer in problems]


def render_questions(page: pymupdf.Page, problems: list[Problem]) -> None:
    text(page, MARGIN, 62, "四则混合运算填空", 19)
    for index, (prompt, _) in enumerate(problems):
        column, row = divmod(index, 10)
        x = MARGIN + column * CONTENT_WIDTH / 2
        y = 108 + row * 65
        text(page, x, y, f"{index + 1}.", 12)
        text(page, x + 29, y, prompt, 15)


def render_answers(page: pymupdf.Page, problems: list[Problem], y: float) -> None:
    text(page, MARGIN, y, "参考答案", 10)
    for index, (_, answer) in enumerate(problems):
        row, column = divmod(index, 10)
        text(page, MARGIN + column * CONTENT_WIDTH / 10, y + 15 + row * 14,
             f"{index + 1}. {answer}", 9)


def write_pdf(output: Path, sheets: list[list[Problem]]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as document:
        y = PAGE_HEIGHT - 98
        for number, problems in enumerate(sheets, 1):
            page = new_page(document, None, number, number if len(sheets) > 1 else None)
            render_questions(page, problems)
            page.draw_line((MARGIN, y), (PAGE_WIDTH - MARGIN, y), width=0.55)
            render_answers(page, problems, y + 15)
        document.subset_fonts()
        document.save(output, garbage=4, deflate=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output/arithmetic_grade4.pdf"),
                        help="输出 PDF 路径（默认：output/arithmetic_grade4.pdf）")
    parser.add_argument("--seed", type=int,
                        help="随机种子；相同种子生成相同题目（默认：每次随机）")
    parser.add_argument("--copies", "-n", type=int, default=1,
                        help="生成份数，须为正整数（默认：1）；每份题答同页")
    args = parser.parse_args()
    if args.copies < 1:
        parser.error("--copies 必须是正整数")
    if args.output.suffix.lower() != ".pdf":
        parser.error("--output 必须是以 .pdf 结尾的文件路径")
    rng = random.Random(args.seed)
    write_pdf(args.output, [generate_problems(rng) for _ in range(args.copies)])
    print(f"已生成：{args.output.resolve()}")


if __name__ == "__main__":
    main()
