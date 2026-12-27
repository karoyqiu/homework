"""检查题型约束、随机复现、排版减量与实际 PDF 中的题号和答案。"""

from pathlib import Path
import math
import random
import re
import subprocess
import sys
import tempfile
import unittest

import pymupdf

import set_square_arithmetic_grade4 as module
from set_square_arithmetic_grade4 import (COMBOS, BOTTOM_Y, fit_worksheet,
                                          generate_worksheet, page_height_needed,
                                          write_pdf)

SCRIPT = Path(__file__).resolve().parents[1] / "set_square_arithmetic_grade4.py"


def parse_entries(text: str) -> dict[str, str]:
    """按“题号. 内容”逐行提取；答案页双栏同行交错时行内切分。"""
    text = re.sub(r"第 \d+ 页", " ", text)
    entries: dict[str, str] = {}
    boundary = re.compile(r"(\d+)\. ")
    for line in text.splitlines():
        position = 0
        while (match := boundary.search(line, position)):
            start = match.end()
            nxt = boundary.search(line, start)
            end = nxt.start() if nxt else len(line)
            entries[match.group(1)] = line[start:end].strip()
            position = end
    return entries


def evaluate(expression: str) -> float:
    return eval(expression.replace("×", "*").replace("÷", "/"))


def numbers_in(expression: str) -> list[int]:
    return [int(value) for value in re.findall(r"\d+", expression)]


class SectionTests(unittest.TestCase):
    def test_layout_counts_across_seeds(self):
        for seed in range(80):
            with self.subTest(seed=seed):
                sheet = generate_worksheet(random.Random(seed))
                questions = sheet["questions"]
                self.assertEqual(len(questions), 20)
                self.assertEqual(sheet["n_forward"], 5)
                kinds = [question["kind"] for question in questions]
                self.assertEqual(kinds.count("forward"), 5)
                self.assertEqual(kinds.count("reverse"), 3)
                self.assertEqual(kinds.count("diff"), 2)
                self.assertEqual(kinds.count("calc"), 7)
                self.assertEqual(kinds.count("missing"), 3)
                self.assertEqual([question["number"] for question in questions],
                                 list(range(1, 21)))

    def test_forward_questions_hide_all_degree_values(self):
        for seed in range(80):
            with self.subTest(seed=seed):
                sheet = generate_worksheet(random.Random(seed))
                forward = sheet["questions"][:sheet["n_forward"]]
                combos = {question["combo"] for question in forward}
                self.assertEqual(len(combos), 5)
                self.assertTrue(combos <= set(COMBOS))
                for question in forward:
                    body = re.sub(r"^\d+\.\s*", "", question["prompt"])
                    self.assertNotIn("°", body)
                    self.assertFalse(re.search(r"\d", body))
                    self.assertIn("？", body)
                    self.assertEqual(question["answer"], str(question["combo"][2]))

    def test_reverse_and_diff_answers_match_prompts(self):
        for seed in range(80):
            with self.subTest(seed=seed):
                sheet = generate_worksheet(random.Random(seed))
                for question in sheet["questions"]:
                    if question["kind"] != "reverse":
                        continue
                    parts = re.findall(r"____", question["prompt"])
                    self.assertEqual(len(parts), 2)
                    values = [int(value) for value in question["answer"].split("和")]
                    self.assertEqual(len(values), 2)
                    total = int(re.search(r"拼成的角是(\d+)°", question["prompt"]).group(1))
                    self.assertEqual(sum(values), total)
                    self.assertTrue(all(value in (30, 45, 60, 90) for value in values))
                    self.assertIn(f"{total}°", question["prompt"])

    def test_arithmetic_within_1000_and_consistent(self):
        for seed in range(80):
            with self.subTest(seed=seed):
                sheet = generate_worksheet(random.Random(seed))
                prompts = [question["prompt"] for question in sheet["questions"]
                           if question["kind"] in ("calc", "missing")]
                self.assertEqual(len(prompts), 10)
                self.assertEqual(len(set(prompts)), 10)
                paren_count = 0
                for question in sheet["questions"]:
                    if question["kind"] == "calc":
                        left, right = question["prompt"].split("=")
                        self.assertEqual(right, module.BLANK)
                        self.assertEqual(evaluate(left), int(question["answer"]))
                    elif question["kind"] == "missing":
                        left, right = question["prompt"].split("=")
                        self.assertIn("____", left)
                        filled = left.replace("____", question["answer"])
                        self.assertEqual(evaluate(filled), int(right))
                    if question["kind"] == "calc" and "(" in question["prompt"]:
                        paren_count += 1
                    for value in numbers_in(question["prompt"]):
                        self.assertLessEqual(value, 1000)
                    if question["kind"] != "reverse":
                        self.assertLessEqual(int(question["answer"]), 1000)
                        self.assertGreater(int(question["answer"]), 0)
                self.assertTrue(2 <= paren_count <= 5)

    def test_missing_blanks_need_no_two_digit_divisor(self):
        """反推空格所需的除法，除数（空格紧邻的已知乘数、除数）不得为两位数。"""
        for seed in range(200):
            with self.subTest(seed=seed):
                for expr, _ in module.missing_expressions(random.Random(seed), 3):
                    self.assertNotRegex(expr, r"____[×÷]\d{2}")
                    self.assertNotRegex(expr, r"\d{2}÷____")

    def test_seed_reproduces_worksheet(self):
        self.assertEqual(generate_worksheet(random.Random(42)),
                         generate_worksheet(random.Random(42)))
        self.assertNotEqual(generate_worksheet(random.Random(42)),
                            generate_worksheet(random.Random(43)))

    def test_fit_reduces_both_sections_when_page_overflows(self):
        height_10 = page_height_needed(generate_worksheet(random.Random(1), 10, 10))
        height_9 = page_height_needed(generate_worksheet(random.Random(1), 9, 9))
        height_6 = page_height_needed(generate_worksheet(random.Random(1), 6, 6))
        self.assertLessEqual(height_10, BOTTOM_Y)
        original = module.BOTTOM_Y
        module.BOTTOM_Y = (height_9 + height_10) / 2
        try:
            sheet = fit_worksheet(random.Random(1))
            self.assertEqual(len(sheet["questions"]), 18)
            self.assertEqual(sheet["n_forward"], 5)
            self.assertLessEqual(page_height_needed(sheet), module.BOTTOM_Y)
            module.BOTTOM_Y = height_6 - 1
            with self.assertRaises(ValueError):
                fit_worksheet(random.Random(1))
        finally:
            module.BOTTOM_Y = original


class PdfTests(unittest.TestCase):
    def test_printed_questions_and_answers(self):
        sheet = generate_worksheet(random.Random(42))
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "试卷" / "练习.pdf"
            write_pdf(output, [sheet])
            with pymupdf.open(output) as document:
                self.assertEqual(len(document), 2)
                for page in document:
                    self.assertAlmostEqual(page.rect.width * 25.4 / 72, 210, places=2)
                    self.assertAlmostEqual(page.rect.height * 25.4 / 72, 297, places=2)
                    for word in page.get_text("words"):
                        self.assertTrue(page.rect.contains(pymupdf.Rect(word[:4])))
                questions = document[0].get_text(sort=True)
                answers = document[1].get_text(sort=True)
                self.assertNotIn("参考答案", questions)
                for removed in ("三角尺拼角与四则混合运算填空", "姓名", "班级", "日期"):
                    self.assertNotIn(removed, questions)
                self.assertTrue(questions.strip().startswith("一、三角尺拼角填空"))
                lines = [line for line in questions.splitlines() if line.strip()]
                header_index = lines.index("二、四则混合运算填空")
                self.assertTrue(lines[header_index - 1].startswith("10."))
                self.assertTrue(lines[header_index + 1].startswith("11."))
                self.assertIn("二、四则混合运算填空", questions)
                self.assertIn("（见下方左图）", questions)
                self.assertIn("（见上方右图）", questions)
                self.assertIn("参考答案", answers)
                printed = parse_entries(answers)
                self.assertEqual(sorted(map(int, printed)), list(range(1, 21)))
                expected = {str(question["number"]): question["answer"]
                            for question in sheet["questions"]}
                self.assertEqual(printed, expected)
                printed_questions = parse_entries(questions)
                self.assertEqual(sorted(map(int, printed_questions)), list(range(1, 21)))
                for number, body in printed_questions.items():
                    self.assertIn(f"{number}.", f"{number}. {body}")
                forward_bodies = [body for number, body in printed_questions.items()
                                  if int(number) <= sheet["n_forward"]]
                self.assertEqual(len(forward_bodies), sheet["n_forward"])
                for body in forward_bodies:
                    self.assertIn("标“？”的角是", body)

    def test_multiple_copies_from_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            texts = []
            for run in range(2):
                output = Path(directory) / f"batch{run}.pdf"
                subprocess.run([sys.executable, str(SCRIPT), "--copies", "3",
                                "--seed", "42", "--output", str(output)],
                               check=True, capture_output=True)
                with pymupdf.open(output) as document:
                    self.assertEqual(len(document), 6)
                    batch = [page.get_text() for page in document]
                    texts.append(batch)
                    rng = random.Random(42)
                    for index in range(3):
                        sheet = fit_worksheet(rng)
                        questions, answers = batch[index], batch[index + 3]
                        self.assertNotIn("参考答案", questions)
                        self.assertIn("参考答案", answers)
                        for page_index in (index, index + 3):
                            page = document[page_index]
                            self.assertIn(f"第 {index + 1} 份", batch[page_index])
                            self.assertIn(f"第 {page_index + 1} 页", batch[page_index])
                            self.assertAlmostEqual(page.rect.width * 25.4 / 72, 210, places=2)
                            self.assertAlmostEqual(page.rect.height * 25.4 / 72, 297, places=2)
                        expected = {str(question["number"]): question["answer"]
                                    for question in sheet["questions"]}
                        printed = parse_entries(answers)
                        self.assertEqual(printed, expected)
                        for number, body in parse_entries(questions).items():
                            self.assertTrue(body.strip())
                    self.assertEqual(len(set(batch[:3])), 3)
            self.assertEqual(texts[0], texts[1])

    def test_rejects_non_positive_copies(self):
        for copies in ("0", "-2"):
            with self.subTest(copies=copies):
                with tempfile.TemporaryDirectory() as directory:
                    result = subprocess.run(
                        [sys.executable, str(SCRIPT), "--copies", copies,
                         "--output", str(Path(directory) / "x.pdf")],
                        capture_output=True)
                    self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
