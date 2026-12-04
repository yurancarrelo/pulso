"""Tests run without network: the connect function and the clock are injected."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from pulso import __main__ as cli
from pulso import history, measure, page, table

TARGET = {"nome": "Exemplo", "host": "exemplo.invalid", "porta": 443}


def fake_connect(times):
    """Return a connect function that yields the given times; None means failure."""
    queue = list(times)

    def connect(host, port):
        value = queue.pop(0)
        if value is None:
            raise OSError("unreachable")
        return value

    return connect


class SummariseTest(unittest.TestCase):
    def test_median_min_max(self):
        result = measure.summarise([30.0, 10.0, 20.0], failures=0)
        self.assertEqual(result, {"mediana": 20.0, "min": 10.0, "max": 30.0, "falhas": 0, "amostras": 3})

    def test_even_number_of_samples_uses_the_mean_of_the_middle_two(self):
        self.assertEqual(measure.summarise([10.0, 20.0, 30.0, 40.0], 0)["mediana"], 25.0)

    def test_median_resists_one_outlier(self):
        self.assertEqual(measure.summarise([10.0, 11.0, 12.0, 13.0, 900.0], 0)["mediana"], 12.0)

    def test_all_failed(self):
        result = measure.summarise([], failures=5)
        self.assertIsNone(result["mediana"])
        self.assertEqual((result["falhas"], result["amostras"]), (5, 5))

    def test_values_are_rounded_to_one_decimal(self):
        self.assertEqual(measure.summarise([10.04, 10.06], 0)["min"], 10.0)


class MeasureTargetTest(unittest.TestCase):
    def test_counts_failures_and_keeps_good_samples(self):
        pauses = []
        result = measure.measure_target(
            TARGET, samples=4, pause=0.5, connect=fake_connect([10.0, None, 30.0, None]), sleep=pauses.append
        )
        self.assertEqual((result["mediana"], result["falhas"], result["amostras"]), (20.0, 2, 4))
        self.assertEqual(pauses, [0.5, 0.5, 0.5], "pauses between samples, not after the last")

    def test_measure_all_uses_target_names_as_keys(self):
        results = measure.measure_all([TARGET], samples=1, connect=fake_connect([7.0]), sleep=lambda s: None)
        self.assertEqual(list(results), ["Exemplo"])


class HistoryTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "historico.json"

    def test_missing_file_is_empty(self):
        self.assertEqual(history.load(self.path), [])

    def test_broken_file_is_empty(self):
        for content in ("not json", "[1, 2]", '{"medicoes": 3}'):
            self.path.write_text(content)
            self.assertEqual(history.load(self.path), [], content)

    def test_round_trip_keeps_accents(self):
        rounds = history.append([], "2026-12-05T00:00:00+00:00", {"Wikipédia": measure.summarise([5.0], 0)})
        history.save(self.path, rounds)
        self.assertEqual(history.load(self.path), rounds)
        self.assertIn("Wikipédia", self.path.read_text(encoding="utf-8"))

    def test_append_keeps_only_the_newest(self):
        rounds = []
        for i in range(5):
            rounds = history.append(rounds, str(i), {}, limit=3)
        self.assertEqual([r["quando"] for r in rounds], ["2", "3", "4"])

    def test_append_does_not_change_the_original_list(self):
        original = []
        history.append(original, "x", {})
        self.assertEqual(original, [])

    def test_series_and_availability(self):
        rounds = [
            {"quando": "a", "alvos": {"X": measure.summarise([10.0, 10.0], 0)}},
            {"quando": "b", "alvos": {"X": measure.summarise([], 2)}},
            {"quando": "c", "alvos": {}},
        ]
        self.assertEqual(history.series(rounds, "X"), [10.0, None, None])
        self.assertEqual(history.availability(rounds, "X"), 50.0)
        self.assertIsNone(history.availability(rounds, "Y"))


class TableTest(unittest.TestCase):
    def test_table_uses_decimal_comma_and_marks_failures(self):
        text = table.render({"A": measure.summarise([12.34], 0), "Bê": measure.summarise([], 3)})
        lines = text.split("\n")
        self.assertEqual(len(lines), 3)
        self.assertIn("12,3 ms", lines[1])
        self.assertIn("falhou", lines[2])
        self.assertIn("3/3", lines[2])
        self.assertEqual(len({len(line) for line in lines}), 1, "all rows have the same width")


class PageTest(unittest.TestCase):
    def rounds(self):
        return [
            {"quando": "2026-12-04T23:00:00+00:00", "alvos": {"A & B": measure.summarise([10.0], 0)}},
            {"quando": "2026-12-05T00:17:00+00:00", "alvos": {"A & B": measure.summarise([14.5], 0)}},
        ]

    def test_page_shows_latest_value_and_date(self):
        html = page.render(["A & B"], self.rounds())
        self.assertIn("14,5 <small>ms</small>", html)
        self.assertIn("5 dez 2026, 00:17 UTC", html)
        self.assertIn('lang="pt-PT"', html)

    def test_names_are_escaped(self):
        html = page.render(["A & B", "<script>"], self.rounds())
        self.assertIn("A &amp; B", html)
        self.assertNotIn("<script>", html)

    def test_page_is_self_contained(self):
        html = page.render(["A & B"], self.rounds())
        for forbidden in ("<script", "<link", "@import", "url("):
            self.assertNotIn(forbidden, html)

    def test_empty_history(self):
        self.assertIn("Ainda sem medições", page.render(["A"], []))

    def test_target_without_answer(self):
        rounds = [{"quando": "2026-12-05T00:00:00+00:00", "alvos": {"A": measure.summarise([], 5)}}]
        html = page.render(["A"], rounds)
        self.assertIn("sem resposta", html)
        self.assertIn("0,0 %", html)

    def test_forced_scheme(self):
        self.assertIn('data-esquema="escuro"', page.render(["A"], [], scheme="escuro"))

    def test_sparkline_breaks_on_failures(self):
        svg = page.sparkline([10.0, 12.0, None, 11.0, 13.0])
        self.assertEqual(svg.count("<polyline"), 2)
        self.assertEqual(svg.count("<rect"), 1, "one failure mark")

    def test_sparkline_with_constant_values_does_not_divide_by_zero(self):
        self.assertIn("<polyline", page.sparkline([10.0, 10.0, 10.0]))

    def test_sparkline_without_data_is_empty(self):
        self.assertEqual(page.sparkline([None, None]), "")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.base = Path(self.dir.name)
        self.targets = self.base / "alvos.json"
        self.targets.write_text(json.dumps([TARGET]))

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_medir_prints_table_and_writes_history_and_page(self):
        hist, html = self.base / "h.json", self.base / "index.html"
        fake = lambda targets, samples: {"Exemplo": measure.summarise([8.0, 9.0], 0)}
        with mock.patch.object(cli.measure, "measure_all", fake):
            for _ in range(2):
                code, out, _ = self.run_cli("medir", "--alvos", str(self.targets),
                                            "--historico", str(hist), "--pagina", str(html))
        self.assertEqual(code, 0)
        self.assertIn("Exemplo", out)
        self.assertEqual(len(history.load(hist)), 2, "the second run appends to the first")
        self.assertIn("8,5 <small>ms</small>", html.read_text(encoding="utf-8"))

    def test_missing_targets_file(self):
        code, _, err = self.run_cli("medir", "--alvos", str(self.base / "nope.json"))
        self.assertEqual(code, 1)
        self.assertIn("pulso: erro", err)

    def test_incomplete_target(self):
        self.targets.write_text(json.dumps([{"nome": "sem host"}]))
        code, _, err = self.run_cli("pagina", "--alvos", str(self.targets))
        self.assertEqual(code, 1)
        self.assertIn("alvo incompleto", err)

    def test_sample_count_is_limited(self):
        code, _, err = self.run_cli("medir", "--alvos", str(self.targets), "--amostras", "500")
        self.assertEqual(code, 1)
        self.assertIn("entre 1 e 20", err)


if __name__ == "__main__":
    unittest.main()
