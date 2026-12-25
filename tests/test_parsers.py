"""Тесты разбора источников (stdlib only — идут в CI без тяжёлых зависимостей)."""
import json
import tempfile
import unittest
from pathlib import Path

from parsers import parse_tg_html, parse_tg_json, parse_txt


class Tmp(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def write(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p


class TestParseTxt(Tmp):
    def test_named_roles(self):
        p = self.write("a.txt", "Аня: Привет!\nБорис: Как дела?\n")
        self.assertEqual(parse_txt(p), [
            {"speaker": "Аня", "text": "Привет!"},
            {"speaker": "Борис", "text": "Как дела?"},
        ])

    def test_dash_and_colon(self):
        p = self.write("a.txt", "Ivan — Первая строка\nMaria: Вторая\n")
        self.assertEqual([m["speaker"] for m in parse_txt(p)], ["Ivan", "Maria"])

    def test_multiline_continuation(self):
        p = self.write("a.txt", "Аня: Строка один\nпродолжение\nБорис: Ответ\n")
        msgs = parse_txt(p)
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0]["text"], "Строка один продолжение")

    def test_plain_lines(self):
        p = self.write("a.txt", "Раз\nДва\n")
        msgs = parse_txt(p)
        self.assertEqual(len(msgs), 2)
        self.assertTrue(all(m["speaker"] == "говорящий" for m in msgs))

    def test_blank_lines_skipped(self):
        p = self.write("a.txt", "\nАня: Привет\n\n\nБорис: Да\n")
        self.assertEqual(len(parse_txt(p)), 2)


class TestParseTgJson(Tmp):
    def test_export_dict(self):
        data = {"messages": [
            {"type": "message", "from": "Аня", "text": "Привет"},
            {"type": "message", "from": "Борис", "text": ["Хорошо, ", {"type": "bold", "text": "договорились"}]},
            {"type": "service", "from": "Аня", "text": "вступил"},
            {"type": "message", "from": "Аня", "text": "   "},
        ]}
        p = self.write("result.json", json.dumps(data, ensure_ascii=False))
        self.assertEqual(parse_tg_json(p), [
            {"speaker": "Аня", "text": "Привет"},
            {"speaker": "Борис", "text": "Хорошо, договорились"},
        ])

    def test_list_form(self):
        p = self.write("m.json", json.dumps([{"from": None, "text": "Привет"}], ensure_ascii=False))
        self.assertEqual(parse_tg_json(p), [{"speaker": "говорящий", "text": "Привет"}])


class TestParseTgHtml(Tmp):
    def test_from_name_and_text(self):
        html = ('<div class="from_name">Аня</div><div class="text">Привет<br>друг</div>'
                '<div class="from_name">Борис</div><div class="text">Да</div>')
        p = self.write("messages.html", html)
        self.assertEqual(parse_tg_html(p), [
            {"speaker": "Аня", "text": "Привет друг"},
            {"speaker": "Борис", "text": "Да"},
        ])


if __name__ == "__main__":
    unittest.main()
