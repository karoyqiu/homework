from pathlib import Path
import ast
import random
import re
import tempfile
import unittest

import pymupdf

from arithmetic_grade4 import BLANK, generate_problems, write_pdf
from multiplication_grade4 import PAGE_HEIGHT, PAGE_WIDTH


class ArithmeticGrade4Tests(unittest.TestCase):
    def test_problem_counts_and_answers(self):
        for seed in range(20):
            problems = generate_problems(random.Random(seed))
            prompts = [prompt for prompt, _ in problems]
            self.assertEqual(len(prompts), 20)
            self.assertEqual(len(set(prompts)), 20)
            self.assertEqual(sum(prompt.endswith(BLANK) for prompt in prompts), 14)
            self.assertEqual(sum("(" in prompt for prompt in prompts), 10)
            for prompt, answer in problems:
                self.assertEqual(prompt.count(BLANK), 1)
                left, right = prompt.replace(BLANK, str(answer)).translate(
                    str.maketrans("×÷", "*/")).split("=")
                self.assertEqual(eval(left), eval(right), prompt)

    def test_divisors_are_single_digit(self):
        """填入答案后每个除法的除数均为一位数；反推空格不需要两位数除法。"""
        for seed in range(100):
            for prompt, answer in generate_problems(random.Random(seed)):
                self.assertNotRegex(prompt, r"________\s*[×÷]\s*\d{2}")
                self.assertNotRegex(prompt, r"\d{2}\s*÷\s*________")
                left = prompt.replace(BLANK, str(answer)).translate(
                    str.maketrans("×÷", "*/")).split("=")[0]
                for node in ast.walk(ast.parse(left, mode="eval")):
                    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                        divisor = eval(compile(ast.Expression(node.right), "<div>", "eval"))
                        self.assertLessEqual(divisor, 9, prompt)

    def test_answers_share_page_with_questions_for_each_copy(self):
        rng = random.Random(42)
        sheets = [generate_problems(rng), generate_problems(rng)]
        self.assertEqual(sheets[0], generate_problems(random.Random(42)))
        self.assertNotEqual(*sheets)

        with tempfile.TemporaryDirectory() as folder:
            for count in (1, 2):
                output = Path(folder) / f"{count}.pdf"
                write_pdf(output, sheets[:count])
                with pymupdf.open(output) as document:
                    self.assertEqual(len(document), count)
                    for index, page in enumerate(document):
                        self.assertAlmostEqual(page.rect.width, PAGE_WIDTH, places=3)
                        self.assertAlmostEqual(page.rect.height, PAGE_HEIGHT, places=3)
                        question_text, answer_text = page.get_text().split("参考答案")
                        self.assertEqual(question_text.count(BLANK), 20)
                        for number, (prompt, _) in enumerate(sheets[index], 1):
                            self.assertIn(f"{number}.\n{prompt}\n", question_text)
                        self.assertEqual(
                            re.findall(r"^(\d+)\. (\d+)$", answer_text, re.M),
                            [(str(n), str(a)) for n, (_, a) in enumerate(sheets[index], 1)],
                        )
                        if count > 1:
                            self.assertIn(f"第 {index + 1} 份", question_text)
