import csv
import io
import json
import unittest

from costledger.export import to_csv, to_json
from costledger.ledger import Entry, Ledger


def filled() -> Ledger:
    ledger = Ledger()
    ledger.record(Entry("a", "small", 10, 5, 100))
    ledger.record(Entry("b", "large", 20, 8, 400))
    return ledger


class ExportTest(unittest.TestCase):
    def test_csv_has_header_and_one_row_per_entry(self):
        rows = list(csv.DictReader(io.StringIO(to_csv(filled()))))
        self.assertEqual([r["key"] for r in rows], ["a", "b"])
        self.assertEqual(rows[1]["cost_micros"], "400")

    def test_csv_of_empty_ledger_is_header_only(self):
        self.assertEqual(
            to_csv(Ledger()), "key,model,input_tokens,output_tokens,cost_micros\n"
        )

    def test_json_round_trips_and_filters_by_key(self):
        rows = json.loads(to_json(filled(), "b"))
        self.assertEqual(rows, [
            {"key": "b", "model": "large", "input_tokens": 20,
             "output_tokens": 8, "cost_micros": 400}
        ])

    def test_values_with_commas_are_quoted(self):
        ledger = Ledger()
        ledger.record(Entry("team,a", "small", 1, 1, 5))
        rows = list(csv.DictReader(io.StringIO(to_csv(ledger))))
        self.assertEqual(rows[0]["key"], "team,a")


if __name__ == "__main__":
    unittest.main()
