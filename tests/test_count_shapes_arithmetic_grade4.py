"""检查计数答案、结构多样性、随机复现与 PDF 中的题号和答案。"""

from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest

import pymupdf

from count_shapes_arithmetic_grade4 import (
    POOL, build_shape, classify, generate_sheet, write_pdf,
)


class CountShapesArithmeticTests(unittest.TestCase):
    def test_pool_answers_from_geometry(self):
        """结构池全部合法：小三角形数、折线段数、右下角位置，答案可由几何核重算。"""
        for n, configs in POOL.items():
            for config in configs:
                with self.subTest(n=n, config=config):
                    outline, chain, regions, corner = build_shape(n, *config)
                    self.assertEqual(len(regions), n)
                    self.assertEqual(len(chain), n)
                    self.assertGreater(corner[0], max(p[0] for p in chain[::2]))
                    para, trapezoid = classify(regions)
                    self.assertGreaterEqual(para, 1)
                    self.assertGreaterEqual(trapezoid, 1)

    def test_sheet_structure_across_seeds(self):
        for seed in range(50):
            with self.subTest(seed=seed):
                sheet = generate_sheet(random.Random(seed))
                figures = sheet["figures"]
                self.assertEqual([q["shape"][0] for q in figures], [5, 5, 6, 6, 6, 7])
                self.assertEqual(len({q["shape"] for q in figures}), 6)
                forms = [(q["para"], q["trapezoid"]) for q in figures]
                self.assertEqual(len(set(forms)), 6)
                for question in figures:
                    n, dx_left, e = question["shape"]
                    self.assertEqual((question["para"], question["trapezoid"]),
                                     classify(build_shape(n, dx_left, e)[2]))
                expressions = sheet["expressions"]
                self.assertEqual(len(expressions), 10)
                self.assertEqual(len({expr for expr, _ in expressions}), 10)

    def test_seed_reproduces_sheet(self):
        self.assertEqual(generate_sheet(random.Random(42)),
                         generate_sheet(random.Random(42)))
        self.assertNotEqual(generate_sheet(random.Random(42)),
                            generate_sheet(random.Random(43)))

    def test_printed_sheet_layout(self):
        sheet = generate_sheet(random.Random(42))
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "试卷" / "练习.pdf"
            write_pdf(output, [sheet])
            with pymupdf.open(output) as document:
                self.assertEqual(len(document), 1)
                page = document[0]
                self.assertAlmostEqual(page.rect.width * 25.4 / 72, 210, places=2)
                self.assertAlmostEqual(page.rect.height * 25.4 / 72, 297, places=2)
                for word in page.get_text("words"):
                    self.assertTrue(page.rect.contains(pymupdf.Rect(word[:4])))
                text = page.get_text(sort=True)
                for removed in ("姓名", "班级", "日期"):
                    self.assertNotIn(removed, text)
                self.assertTrue(text.startswith("一、图形计数"))
                self.assertIn("二、四则混合运算（直接写出得数）", text)
                self.assertIn("参考答案", text)
                self.assertEqual(len(re.findall(r"右图中一共有", text)), 6)
                for number, question in enumerate(sheet["figures"], 1):
                    answer = (f"{number}. 平行四边形 {question['para']} 个，"
                              f"梯形 {question['trapezoid']} 个")
                    self.assertIn(answer, text)
                for offset, (expr, value) in enumerate(sheet["expressions"]):
                    self.assertIn(f"{offset + 7}. {expr}=", text)
                    self.assertIn(f"{offset + 7}. {expr}={value}", text)

    def test_multiple_copies_from_cli(self):
        script = Path(__file__).resolve().parents[1] / "count_shapes_arithmetic_grade4.py"
        with tempfile.TemporaryDirectory() as directory:
            texts = []
            for run in range(2):
                output = Path(directory) / f"batch{run}.pdf"
                subprocess.run([sys.executable, str(script), "--copies", "3",
                                "--seed", "42", "--output", str(output)],
                               check=True, capture_output=True)
                with pymupdf.open(output) as document:
                    self.assertEqual(len(document), 3)
                    batch = [page.get_text() for page in document]
                    texts.append(batch)
                    rng = random.Random(42)
                    for index in range(3):
                        sheet = generate_sheet(rng)
                        page = document[index]
                        self.assertEqual(page.get_text(), batch[index])
                        self.assertIn(f"第 {index + 1} 份", batch[index])
                        self.assertIn(f"第 {index + 1} 页", batch[index])
                        self.assertAlmostEqual(
                            page.rect.width * 25.4 / 72, 210, places=2)
                        self.assertAlmostEqual(
                            page.rect.height * 25.4 / 72, 297, places=2)
                        for word in page.get_text("words"):
                            self.assertTrue(page.rect.contains(pymupdf.Rect(word[:4])))
                        for number, question in enumerate(sheet["figures"], 1):
                            answer = (f"{number}. 平行四边形 {question['para']} 个，"
                                      f"梯形 {question['trapezoid']} 个")
                            self.assertIn(answer, batch[index])
                        for offset, (expr, value) in enumerate(sheet["expressions"]):
                            self.assertIn(f"{offset + 7}. {expr}={value}", batch[index])
            self.assertEqual(texts[0], texts[1])

    def test_invalid_copies_rejected(self):
        script = Path(__file__).resolve().parents[1] / "count_shapes_arithmetic_grade4.py"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "invalid.pdf"
            for value in ("0", "-1", "1.5", "abc"):
                with self.subTest(value=value):
                    result = subprocess.run(
                        [sys.executable, str(script), "--copies", value,
                         "--output", str(output)], capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(b"--copies", result.stderr)
                    self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
