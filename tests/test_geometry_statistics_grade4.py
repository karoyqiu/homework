from dataclasses import replace
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

import pymupdf

import geometry_statistics_layout as g


def worksheet():
    topics = ("classify", "sides", "scale", "right", "perimeter",
              "lines", "trapezoid", "half", "angles", "compare", "distance", "construct",
              "records", "double", "interval", "angles", "count")
    sections = (0,)*5 + (1,)*5 + (2,)*2 + (3,)*4 + (4,)
    levels = ("基础",)*4 + ("应用",) + ("基础",)*7 + ("应用",)*4 + ("拓展",)
    answer_figure = g.diagram(3, dashed=(((1, .5), (1, 2.5)),), labels=((1.2, 2, "H"),))
    chart = g.bars("分类统计", ("甲", "乙"), ((3, 5), (1, 2)), ("一组", "二组"), step=2)
    questions = []
    for number, (topic, section, level) in enumerate(zip(topics, sections, levels), 1):
        prompt = f"测试题干{number}。"
        if section == 1:
            prompt += "（　　）\nA. 甲  B. 乙\nC. 丙  D. 丁"
        questions.append(g.Question(topic, level, section, g.Content(
            prompt, f"核对答案{number}，3−1=2。",
            figures=(chart,) if number == 14 else (),
            answer_figures=(answer_figure,) if number == 11 else (),
            workspace=60 if section == 2 else 0,
        )))
    return tuple(questions)


class GeometryStatisticsTests(unittest.TestCase):
    def test_choice_options_use_equal_columns_and_aligned_rows(self):
        with pymupdf.open() as doc:
            for columns, option in (
                (4, "短选项"),
                (2, "中等长度的选项"),
                (1, "需要单独排一行的较长选项"),
            ):
                with self.subTest(columns=columns):
                    page = g.make_page(doc, None, 1)
                    column = g.Column(page, 32, 42)
                    prompt = "在括号里填选项（　　）。\n" + "\n".join(
                        f"{letter}. {option}" for letter in "ABCD"
                    )
                    g.draw_choice(column, 6, prompt)
                    positions = [(word[0], word[1]) for word in page.get_text("words")
                                 if re.fullmatch(r"[A-D]\.", word[4])]
                    self.assertEqual(len(positions), 4)
                    for index, (x, y) in enumerate(positions):
                        self.assertAlmostEqual(x, 32 + (index % columns)*251/columns, places=2)
                        self.assertAlmostEqual(y, positions[0][1] + (index // columns)*15.75, places=2)
        with self.assertRaisesRegex(ValueError, "四个选项"):
            g.draw_choice(g.Column(None), 6, "题干\nA. 甲  B. 乙  D. 丁")

    def test_single_pdf_size_numbering_and_actual_centimetres(self):
        questions = worksheet()
        with TemporaryDirectory() as directory:
            path = Path(directory)/"中文"/"样卷.pdf"
            g.write_pdf(path, questions)
            with pymupdf.open(path) as doc:
                self.assertEqual(len(doc), 3)
                texts = []
                for index, page in enumerate(doc):
                    self.assertAlmostEqual(page.rect.width*25.4/72, 210, places=2)
                    self.assertAlmostEqual(page.rect.height*25.4/72, 297, places=2)
                    texts.append(page.get_text())
                    self.assertEqual("参考答案" in texts[-1], index == 2)
                    self.assertNotIn("第 1 份", texts[-1])
                    for word in page.get_text("words"):
                        self.assertTrue(page.rect.contains(pymupdf.Rect(word[:4])), word)
                self.assertTrue(doc[0].get_text(sort=True).startswith("一、填空题"))
                self.assertNotIn("【", texts[0]+texts[1])
                self.assertEqual(re.findall(r"(?m)^(\d+)\. ", texts[0]), list(map(str, range(1, 14))))
                self.assertEqual(re.findall(r"(?m)^(\d+)\. ", texts[1]), list(map(str, range(14, 18))))
                question_words = [word for word in doc[1].get_text("words")
                                  if re.fullmatch(r"1[4-7]\.", word[4])]
                for left in (True, False):
                    rows = [word[1] for word in question_words if (word[0] < g.PAGE_WIDTH/2) == left]
                    self.assertEqual(len(rows), 2)
                    self.assertGreater(rows[1]-rows[0], 250)
                for number, q in enumerate(questions, 1):
                    answer = q.content.answer.replace("−", "-")
                    self.assertIn(f"{number}. 【{g.TOPICS[q.topic][0]}】{answer}", texts[2])
                stream = doc[2].read_contents()
                self.assertRegex(stream, rb"\[3 2\]\s+0\s+d\b")
                self.assertNotRegex(stream, rb"\[[^\]]*\]\s+d\b")
                dashed = [d["rect"] for d in doc[2].get_drawings() if d["dashes"] != "[] 0"]
                self.assertEqual(len(dashed), 1)
                self.assertAlmostEqual(dashed[0].height, 2*72/2.54, places=3)

    def test_rejects_batch_and_invalid_blueprints_before_writing(self):
        questions = worksheet()
        with TemporaryDirectory() as directory:
            path = Path(directory)/"invalid.pdf"
            for invalid in (
                questions*2, questions[:-1], tuple(reversed(questions)),
                (replace(questions[0], level="应用"), *questions[1:]),
                (*questions[:10], replace(questions[10], topic="construct"), *questions[11:]),
                (*questions[:12], replace(questions[12], topic="single"), *questions[13:]),
            ):
                with self.assertRaises(ValueError):
                    g.write_pdf(path, invalid)
                self.assertFalse(path.exists())
            with self.assertRaisesRegex(ValueError, "作答空间"):
                too_tall = replace(questions[10], content=replace(questions[10].content, workspace=750))
                g.write_pdf(path, (*questions[:10], too_tall, *questions[11:]))
            self.assertFalse(path.exists())

    def test_rejects_invalid_figure_data(self):
        with self.assertRaises(ValueError):
            g.bars("图", ("甲", "乙"), ((3,),), ("人数",))
        with self.assertRaises(ValueError):
            g.bars("图", ("甲",), ((3,),), ("人数",), step=0)
        with self.assertRaises(ValueError):
            g.table(("甲", "乙"), (3,))
        with self.assertRaises(ValueError):
            g.diagram(2, dots=((8, 1),))
