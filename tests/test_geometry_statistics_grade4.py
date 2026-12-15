"""验证教材覆盖、批内轮换、数学约束、题答对应及PDF兼容性。"""
from collections import Counter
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


def compact(value):
    return re.sub(r"\s+", "", value)


class GeometryStatisticsTests(unittest.TestCase):
    def test_blueprint_coverage_difficulty_and_rotation(self):
        positions = [set() for _ in range(15)]
        reached = set()
        for seed in range(16):
            batch = g.generate_batch(random.Random(seed), 3)
            self.assertEqual(batch, g.generate_batch(random.Random(seed), 3))
            self.assertEqual(batch[:1], g.generate_batch(random.Random(seed), 1))
            for worksheet in batch:
                q = worksheet.questions
                self.assertEqual(len(q), 15)
                self.assertEqual(worksheet.blocks, set(range(6)))
                self.assertEqual(Counter(item.section for item in q), {0: 5, 1: 3, 2: 2, 3: 4, 4: 1})
                self.assertEqual(Counter(item.level for item in q), {"基础": 9, "应用": 5, "拓展": 1})
                self.assertEqual(len({item.key for item in q}), 15)
                self.assertGreaterEqual(len({item.task for item in q}), 7)
                reached.update(item.key for item in q)
                for i, item in enumerate(q):
                    positions[i].add(item.topic)
        self.assertTrue(all(len(topics) >= 3 for topics in positions))
        self.assertEqual(reached, {t.key for t in g.BANK})
        # Batch balancing visits substantially more than one worksheet's topics.
        batch = g.generate_batch(random.Random(42), 8)
        self.assertEqual({q.topic for w in batch for q in w.questions}, set(g.TOPICS))
        self.assertTrue(any(batch[0].questions[i].key != batch[1].questions[i].key for i in range(15)))

    def test_templates_and_textbook_boundaries(self):
        self.assertEqual(len(g.BANK), 60)
        self.assertEqual(len({t.key for t in g.BANK}), 60)
        self.assertEqual({t.topic for t in g.BANK}, set(g.TOPICS))
        for t in g.BANK:
            c = t.build(random.Random(42))
            self.assertEqual(c, t.build(random.Random(42)))
            self.assertTrue(c.prompt)
            self.assertTrue(c.answer)
            self.assertIn(g.TOPICS[t.topic][1], range(6))
            for excluded in ("平行四边形面积", "梯形面积", "平均数公式", "概率", "默比乌斯", "扇形图"):
                self.assertNotIn(excluded, c.prompt+c.followup)
            if t.section == 1:
                options = re.findall(r"(?m)(?:^|  )[A-D]\. ([^\n]*?)(?=  [A-D]\. |$)", c.prompt)
                self.assertEqual(len(options), 4)
                self.assertEqual(len(set(options)), 4)
                self.assertRegex(c.answer, r"^[A-D]。")

    def test_data_and_geometry_oracles(self):
        self.assertEqual([g.count_figures(i) for i in range(3)], [(6, 6), (6, 8), (3, 4)])
        for seed in range(25):
            # Recount raw votes, independent of generation answers.
            c = g.app_votes(random.Random(seed))
            counts = Counter(c.prompt.split("\n")[1].split())
            expected = tuple(counts[k] for k in ("球", "绳", "棋", "书"))
            self.assertEqual(c.answer_figures[0].data[1][0][1:], expected)
            self.assertIn(str(sum(expected)), c.answer)
            c = g.app_group_records(random.Random(seed))
            values = list(map(int, re.findall(r"\d+", c.prompt.split("\n")[1])))
            bins = tuple(sum(lo <= value <= lo+9 for value in values) for lo in (120, 130, 140, 150))
            self.assertEqual(sum(bins), 12)
            self.assertEqual(c.answer_figures[0].data[1][0][1:], bins)
            for factory in (g.app_single, g.app_horizontal, g.app_double, g.app_triple, g.app_scale):
                c = factory(random.Random(seed))
                tab, graph = c.figures
                data = graph.data
                self.assertEqual(tuple(tuple(row[1:]) for row in tab.data[1]), data[2])
                self.assertLessEqual(max(max(row) for row in data[2]), data[6])
                self.assertEqual(data[6] % data[5], 0)
                self.assertTrue(data[8])  # question chart has missing bars
                self.assertFalse(c.answer_figures[0].data[8])
                self.assertFalse(c.answer_figures[0].data[9])
            c = g.app_scale(random.Random(seed))
            maximum = max(c.figures[0].data[1][0][1:])
            possible = [unit for unit in (1, 2, 5, 10) if unit*8 >= maximum]
            self.assertEqual(min(possible), 5)
            self.assertTrue(c.figures[1].data[-1])  # do not give away scale
            c = g.app_evidence(random.Random(seed))
            a, b = c.figures[0].data[2]
            self.assertEqual(sum(a)-sum(b), 5)
            self.assertLess(a[1], b[1])  # explicit counterexample to "every item"
            c = g.app_compare(random.Random(seed))
            a, b = c.figures[0].data[2]
            self.assertEqual(len({abs(x-y) for x, y in zip(a, b)}), 3)
            c = g.fill_angle_sum(random.Random(seed))
            angles = list(map(int, re.findall(r"\d+", c.prompt)))
            self.assertEqual(angles[0], 360)
            self.assertGreater(360-sum(angles[1:]), 0)
            self.assertIn(str(360-sum(angles[1:])), c.answer)

    def check_pdf(self, doc, worksheets):
        copies = len(worksheets)
        self.assertEqual(len(doc), 3*copies)
        has_dash = False
        for index, page in enumerate(doc):
            self.assertAlmostEqual(page.rect.width*25.4/72, 210, places=2)
            self.assertAlmostEqual(page.rect.height*25.4/72, 297, places=2)
            value = page.get_text()
            self.assertEqual("参考答案" in value, index >= copies*2)
            self.assertNotIn("多位数乘两位数", value)
            for word in page.get_text("words"):
                self.assertTrue(page.rect.contains(pymupdf.Rect(word[:4])), word)
            for xref in page.get_contents():
                stream = doc.xref_stream(xref)
                self.assertNotRegex(stream, rb"\[[^\]]*\]\s+d\b", "虚线d指令必须含相位参数")
                has_dash |= bool(re.search(rb"\[3 2\]\s+0\s+d\b", stream))
            if copies > 1:
                copy = index//2+1 if index<2*copies else index-2*copies+1
                self.assertIn(f"第 {copy} 份", value)
        self.assertTrue(has_dash)
        for i, worksheet in enumerate(worksheets):
            questions = doc[i*2].get_text()+doc[i*2+1].get_text()
            answers = compact(doc[2*copies+i].get_text())
            self.assertEqual(re.findall(r"(?m)^(\d+)\. ", questions), [str(n) for n in range(1, 16)])
            self.assertTrue(doc[i*2].get_text(sort=True).startswith("一、填空题"))
            self.assertNotIn("【", questions)
            for removed in ("姓名", "日期", "参考答案"):
                self.assertNotIn(removed, questions)
            for number, q in enumerate(worksheet.questions, 1):
                self.assertIn(compact(f"{number}. 【{g.TOPICS[q.topic][0]}】{q.content.answer}"), answers)

    def test_single_batch_and_cli_reproduction(self):
        with tempfile.TemporaryDirectory() as directory:
            for seed in (10, 26):
                single = g.generate_batch(random.Random(seed), 1)
                path = Path(directory)/f"single{seed}.pdf"
                g.write_pdf(path, single)
                with pymupdf.open(path) as doc:
                    self.check_pdf(doc, single)
            expected = g.generate_batch(random.Random(42), 3)
            texts = []
            for run in range(2):
                path = Path(directory)/"中文"/f"batch{run}.pdf"
                subprocess.run([sys.executable, str(SCRIPT), "--copies", "3", "--seed", "42",
                                "--output", str(path)], check=True, capture_output=True)
                with pymupdf.open(path) as doc:
                    self.check_pdf(doc, expected)
                    texts.append([page.get_text() for page in doc])
            self.assertEqual(texts[0], texts[1])

    def test_all_templates_render_and_actual_centimetres(self):
        with pymupdf.open() as doc:
            for t in g.BANK:
                c = t.build(random.Random(42))
                q = g.Question(t.key, t.topic, t.task, t.level, t.section, c)
                page = g.make_page(doc, None, 1, None)
                left, right = g.Column(page, 32, 45), g.Column(page, 313, 45)
                g.render_question(left, q, 1)
                g.render_question(right, q, 1, True)
                self.assertLess(left.y, 796, t.key)
                self.assertLess(right.y, 796, t.key)
                for word in page.get_text("words"):
                    self.assertTrue(page.rect.contains(pymupdf.Rect(word[:4])), (t.key, word))
                if t.key == "O08":
                    length, width = c.answer_figures[0].data
                    rectangles = [d["rect"] for d in page.get_drawings() if any(v[0]=="re" for v in d["items"])]
                    self.assertTrue(any(abs(v.width-length*72/2.54)<.01 and
                                        abs(v.height-width*72/2.54)<.01 for v in rectangles))
                if t.key == "O04":
                    lines = [d["rect"] for d in page.get_drawings() if d["dashes"] != "[] 0"]
                    self.assertTrue(any(abs(v.height-2*72/2.54)<.01 for v in lines))

    def test_cli_rejects_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"invalid.pdf"
            for value in ("0", "-1", "1.5", "abc"):
                result = subprocess.run([sys.executable, str(SCRIPT), "--copies", value,
                                         "--output", str(path)], capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(path.exists())
            result = subprocess.run([sys.executable, str(SCRIPT), "--output",
                                     str(Path(directory)/"invalid.txt")], capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_geometry_labels_do_not_overlap_followup_text(self):
        with pymupdf.open() as doc:
            page = g.make_page(doc, None, 1, None)
            c = g.Column(page, 32, 45)
            g.draw_figure(c, g.Figure("quad", ("parallelogram",)))
            old_spans = [span for block in page.get_text("dict")["blocks"]
                         for row in block.get("lines", []) for span in row["spans"]]
            label_boxes = [pymupdf.Rect(span["bbox"]) for span in old_spans if span["text"] in "ABCD"]
            c.text("（1）周长多少米？", 10.5)
            spans = [span for block in page.get_text("dict")["blocks"]
                     for row in block.get("lines", []) for span in row["spans"]]
            paragraph = [pymupdf.Rect(span["bbox"]) for span in spans if "周长" in span["text"]]
            self.assertTrue(paragraph)
            self.assertFalse(any(a.intersects(b) for a in label_boxes for b in paragraph))

if __name__ == "__main__":
    unittest.main()
