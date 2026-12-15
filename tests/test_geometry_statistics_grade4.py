"""核对变式数学约束、PDF题答对应、实际作图尺寸与命令行行为。"""

from dataclasses import replace
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest

import pymupdf

import geometry_statistics_grade4 as g


SCRIPT = Path(__file__).resolve().parents[1] / "geometry_statistics_grade4.py"


class GeometryStatisticsTests(unittest.TestCase):
    def test_dash_instructions_have_required_phase(self):
        """缺少虚线相位会使严格PDF阅读器停止渲染后续内容。"""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "dash.pdf"
            g.write_pdf(output, [g.generate_worksheet(random.Random(42))])
            with pymupdf.open(output) as document:
                for page in document:
                    for xref in page.get_contents():
                        stream = document.xref_stream(xref)
                        self.assertNotRegex(stream, rb"\[[^\]]*\]\s+d\b",
                                            "PDF d指令必须包含虚线数组和相位两个参数")
                first = b"\n".join(document.xref_stream(x) for x in document[0].get_contents())
                self.assertRegex(first, rb"\[3 2\]\s+0\s+d\b")

    def test_random_variants_and_mathematical_constraints(self):
        branches = [set() for _ in range(15)]
        for seed in range(500):
            w = g.generate_worksheet(random.Random(seed))
            self.assertEqual(w, g.generate_worksheet(random.Random(seed)))
            for position, branch in enumerate(w.variants):
                branches[position].add(branch)
            self.assertEqual(len(w.options), len(set(w.options)))
            self.assertEqual(w.options.count(g.choice_answer(w)), 1)
            self.assertTrue(all(option > 0 for option in w.options))
            self.assertGreater(w.choice_leg, (w.choice_lower-w.choice_upper)/2)
            self.assertTrue(8 < max(w.previous) <= 16)
            for values in (w.sales, w.water, w.electricity):
                self.assertEqual(len(values), len(set(values)))
            self.assertNotEqual(sum(w.classes[0]), sum(w.classes[1]))
            peaks = [max(range(4), key=lambda i: row[i]) for row in w.classes]
            self.assertEqual(peaks[0], peaks[1])
            for row in w.classes:
                self.assertEqual(row.count(max(row)), 1)
                self.assertLessEqual(max(row), 25)
        self.assertEqual(branches, [{0, 1, 2} for _ in range(15)])

    def test_geometry_oracles_and_semantic_variation(self):
        # Independently enumerated nondegenerate quadrilaterals in the three diagrams.
        self.assertEqual([g.count_figures(i) for i in range(3)], [(6, 6), (6, 8), (3, 4)])
        base = replace(g.generate_worksheet(random.Random(42)), bases=24, leg=8,
                       angle=55, upper=10, multiple=4, choice_upper=5,
                       choice_lower=7, choice_leg=3, short_side=5, ratio=3)
        expected = {1: ("40", "24", "8"), 2: ("125", "55", "125"),
                    4: ("30；10", "30；10", "50；40")}
        for branch in range(3):
            options = (16, 8, 8)[branch]
            w = replace(base, variants=(branch,)*15, options=(options, 19, 20, 21))
            self.assertEqual(g.choice_answer(w), options)
            for number, answers in expected.items():
                self.assertIn(answers[branch], g.short_answer(w, number))
            self.assertIn("75（平方厘米）", g.short_answer(w, 15))
        # These branches must differ after removing all numerical changes.
        for number in (1, 2, 3, 4, 6, 7, 8, 15):
            texts = {re.sub(r"\d+", "#", g.short_question(
                replace(base, variants=(v,)*15), number)) for v in range(3)}
            self.assertEqual(len(texts), 3, number)

    def check_document(self, document, worksheets):
        count = len(worksheets)
        self.assertEqual(len(document), count*3)
        for index, page in enumerate(document):
            text = page.get_text()
            self.assertAlmostEqual(page.rect.width*25.4/72, 210, places=2)
            self.assertAlmostEqual(page.rect.height*25.4/72, 297, places=2)
            self.assertEqual("参考答案" in text, index >= count*2)
            self.assertNotIn("多位数乘两位数", text)
            for word in page.get_text("words"):
                self.assertTrue(page.rect.contains(pymupdf.Rect(word[:4])), word)
            if count > 1:
                copy = index//2+1 if index < 2*count else index-2*count+1
                self.assertIn(f"第 {copy} 份", text)
        for i, w in enumerate(worksheets):
            questions = document[2*i].get_text() + document[2*i+1].get_text()
            answers = document[2*count+i].get_text()
            self.assertEqual(re.findall(r"(?m)^(\d+)\. ", questions),
                             [str(n) for n in range(1, 16)])
            self.assertTrue(document[2*i].get_text(sort=True).startswith("一、填空题"))
            for word in ("姓名", "日期", "参考答案"):
                self.assertNotIn(word, questions)
            for n in range(1, 9):
                compact = re.sub(r"\s+", "", answers)
                self.assertIn(re.sub(r"\s+", "", f"{n}. " + g.short_answer(w, n)), compact)
            # The solution rectangle must be centimetres, not millimetres.
            rectangles = [d["rect"] for d in document[2*count+i].get_drawings()
                          if any(item[0] == "re" for item in d["items"])]
            self.assertTrue(any(abs(rect.width-w.length*72/2.54) < .01 and
                                abs(rect.height-w.width*72/2.54) < .01
                                for rect in rectangles))

    def test_single_and_all_variant_branches(self):
        with tempfile.TemporaryDirectory() as directory:
            for branch in range(3):
                w = g.generate_worksheet(random.Random(branch))
                w = replace(w, variants=(branch,)*15,
                            options=(g.choice_answer(replace(w, variants=(branch,)*15)), 99, 98, 97))
                output = Path(directory) / f"branch{branch}.pdf"
                g.write_pdf(output, [w])
                with pymupdf.open(output) as document:
                    self.check_document(document, [w])

    def test_cli_multiple_copies_and_reproducibility(self):
        rng = random.Random(42)
        worksheets = [g.generate_worksheet(rng) for _ in range(3)]
        with tempfile.TemporaryDirectory() as directory:
            batches = []
            for run in range(2):
                output = Path(directory) / "中文目录" / f"batch{run}.pdf"
                subprocess.run([sys.executable, str(SCRIPT), "--copies", "3", "--seed", "42",
                                "--output", str(output)], check=True, capture_output=True)
                with pymupdf.open(output) as document:
                    self.check_document(document, worksheets)
                    batches.append([page.get_text() for page in document])
            self.assertEqual(batches[0], batches[1])
            self.assertEqual(len(set(worksheets)), 3)

    def test_cli_rejects_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "invalid.pdf"
            for value in ("0", "-2", "1.5", "abc"):
                result = subprocess.run([sys.executable, str(SCRIPT), "--copies", value,
                                         "--output", str(output)], capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(output.exists())
            result = subprocess.run([sys.executable, str(SCRIPT), "--output",
                                     str(Path(directory)/"invalid.txt")], capture_output=True)
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
