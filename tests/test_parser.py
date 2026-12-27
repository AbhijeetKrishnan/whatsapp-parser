"""Regression tests using only fictional chat data and the standard library."""

import csv
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import parser

DEMO = Path(__file__).with_name("demo.txt")


class ParserTests(unittest.TestCase):
    def test_system_messages(self):
        examples = {
            "subject_name_change": 'Sam changed the subject from "Tea" to "Coffee"',
            "phone_num_change": "Sam changed their phone number to a new number. Tap to message or add the new number.",
            "phone_num_change_full": "Sam changed to Alex",
            "group_icon_change": "Sam changed this group's icon",
            "group_icon_delete": "Sam deleted this group's icon",
            "added": "Sam added Alex",
            "left": "Sam left",
            "you_left": "You left",
            "removed": "Sam removed Alex",
            "security_code_change": "Your security code with Sam changed. Tap to learn more.",
            "security_code_change_all": "Your security code with all participants changed. Tap to learn more.",
            "disappearing_enable": "Sam turned on disappearing messages. All new messages will disappear from this chat 2 days after they're sent.",
            "disappearing_disable": "Sam turned off disappearing messages.",
            "call_start": "Sam started a call",
            "missed_video_call": "Sam: Missed video call",
            "media_omitted": "Sam: <Media omitted>",
        }
        self.assertEqual(set(examples), set(map(str, parser.MessageType)))
        for expected, message in examples.items():
            with self.subTest(message=message):
                self.assertEqual(parser.detect_message_type(message)[0], expected)

    def test_lookalikes_are_regular_messages(self):
        for text in ("Sam: You left", "Alex: Sam added Pat", "Sam: <Media omitted> today"):
            with self.subTest(text=text):
                self.assertEqual(parser.detect_message_type(text)[0], "message")

    def test_without_records(self):
        for text in ("", "export header only"):
            with self.subTest(text=text):
                self.assertEqual(list(parser.get_records(text)), [])

    def test_unknown_notice_does_not_drop_next_message(self):
        text = "1/1/23, 9:00 am - A new notice\n1/1/23, 9:01 am - Sam: Hi"
        records = list(parser.get_records(text))
        self.assertEqual(records[0]["message_type"], "unknown")
        self.assertEqual(records[0]["message"], "A new notice")
        self.assertEqual(records[1]["message"], "Hi")

    def test_demo_to_csv(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "chat.csv"
            subprocess.run([sys.executable, parser.__file__, DEMO, output], check=True)
            with output.open(newline="") as stream:
                rows = list(csv.reader(stream))
        self.assertEqual(rows, [
            ["datetime", "name", "message", "message_type"],
            ["2024-02-29 00:03:00", "Alex", "First line, with a comma\nand a second line: café!", "message"],
            ["2024-02-29 12:04:00", "Sam", "Sam: <Media omitted>", "media_omitted"],
            ["2024-02-29 13:15:00", "Alex", "Alex added Sam", "added"],
            ["2024-02-29 13:16:00", "Sam", '"Hello"', "message"],
        ])
