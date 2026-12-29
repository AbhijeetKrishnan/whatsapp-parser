import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PARSER = Path(__file__).resolve().parents[1] / "parser.py"
FIELDS = ["datetime", "name", "message", "message_type"]


class ChatExportsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.first = self.folder / "first chat.txt"
        self.first.write_text("11/12/22, 1:00 PM - Alex: Hi, Jo!\nMore details\n", encoding="utf-8")
        self.output = self.folder / "all.csv"

    def convert(self, *inputs):
        subprocess.run([sys.executable, PARSER, *inputs, self.output], check=True)
        with self.output.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            return reader.fieldnames, list(reader)

    def test_single_export_keeps_existing_header(self):
        header, rows = self.convert(self.first)
        self.assertEqual(header, FIELDS)
        self.assertEqual(rows[0]["message"], "Hi, Jo!\nMore details")

    def test_combined_csv_preserves_source_and_file_order(self):
        second = self.folder / "second.txt"
        second.write_text("11/11/22, 2:05 PM - Jo: 你好\n", encoding="utf-8")
        header, rows = self.convert(self.first, second)
        self.assertEqual(header, FIELDS + ["source"])
        self.assertEqual([row["source"] for row in rows], [self.first.name, second.name])
        self.assertEqual([row["message"] for row in rows], ["Hi, Jo!\nMore details", "你好"])

    def test_duplicate_filenames_do_not_expose_directory_names(self):
        other = self.folder / "other" / self.first.name
        other.parent.mkdir()
        other.write_bytes(self.first.read_bytes())
        third = self.folder / "team.txt"
        third.write_bytes(self.first.read_bytes())
        _, rows = self.convert(self.first, other, third)
        self.assertEqual(
            [row["source"] for row in rows],
            ["1: first chat.txt", "2: first chat.txt", "3: team.txt"],
        )

    def test_output_cannot_overwrite_an_input(self):
        before = self.first.read_bytes()
        result = subprocess.run([sys.executable, PARSER, self.first, self.first], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.first.read_bytes(), before)

    def test_invalid_later_input_leaves_output_alone(self):
        invalid = self.folder / "invalid.txt"
        invalid.write_bytes(b"\xff")
        self.output.write_text("previous run", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, PARSER, self.first, invalid, self.output],
            capture_output=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "previous run")
