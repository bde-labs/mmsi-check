import contextlib
import hashlib
import io
import os
import subprocess
import sys
import unittest
from unittest import mock

from mmsi_check import cli

USAGE = "usage: python3 -B -m mmsi_check FILE\n"
HELP = (
    "mmsi-check reads one saved nine-digit maritime identity and prints its class.\n"
    "usage: python3 -B -m mmsi_check FILE\n"
)


class CLITests(unittest.TestCase):
    def invoke(self, args, data=None, error=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            if data is None and error is None:
                code = cli.main(args)
            else:
                with mock.patch.object(cli.os, "open", side_effect=error, return_value=42) as opened, \
                     mock.patch.object(cli.os, "read", return_value=data) as read, \
                     mock.patch.object(cli.os, "close"):
                    code = cli.main(args)
                    opened.assert_called_once_with(args[0], os.O_RDONLY)
                    if error is None:
                        read.assert_called_once_with(42, 65)
        return code, stdout.getvalue(), stderr.getvalue()

    def process(self, *args):
        result = subprocess.run([sys.executable, "-B", *args], capture_output=True, check=False)
        return result.returncode, result.stdout, result.stderr

    def test_module_mmsi_check(self):
        self.assertEqual(self.process("-m", "mmsi_check", "samples/clean.txt"), (0, b"mmsi all-coast 009990000\n", b""))

    def test_module_mmsi_check_cli(self):
        self.assertEqual(self.process("-c", "import mmsi_check.cli"), (0, b"", b""))
        self.assertEqual(self.process("-m", "mmsi_check.cli"), (2, b"", USAGE.encode()))

    def test_help_ignores_columns(self):
        for columns in ("20", "200"):
            for arg in ("-h", "--help"):
                with mock.patch.dict(os.environ, {"COLUMNS": columns}):
                    self.assertEqual(self.invoke([arg]), (0, HELP, ""))

    def test_oserror_unreadable(self):
        self.assertEqual(self.invoke(["secret/path"], error=PermissionError()), (1, "error unreadable\n", ""))
        with mock.patch.object(cli.os, "open", return_value=42), mock.patch.object(cli.os, "read", side_effect=OSError()), mock.patch.object(cli.os, "close"):
            self.assertEqual(self.invoke_real(["some/path"]), (1, "error unreadable\n", ""))

    def invoke_real(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_clean_stdout_md5(self):
        code, out, err = self.process("-m", "mmsi_check", "samples/clean.txt")
        self.assertEqual((code, out, err), (0, b"mmsi all-coast 009990000\n", b""))
        self.assertEqual(hashlib.md5(out).hexdigest(), "8b01e264c16b95c7394d0bad34b273da")

    def test_failing_stdout_md5(self):
        code, out, err = self.process("-m", "mmsi_check", "samples/failing.txt")
        self.assertEqual((code, out, err), (1, b"error bad-char\n", b""))
        self.assertEqual(hashlib.md5(out).hexdigest(), "28cb02d3cdfee6fee6925c2200b23312")


def add_test(name, function):
    function.__name__ = name
    setattr(CLITests, name, function)


for name, args in {
    "zero_arguments_usage": [], "two_arguments_usage": ["a", "b"],
    "unknown_dash_option_usage": ["-x"], "help_with_file_usage": ["-h", "a"],
    "double_dash_usage": ["--"], "newline_argument_usage_fixed_text": ["-x\nother"],
}.items():
    def test(self, args=args):
        self.assertEqual(self.invoke(args), (2, "", USAGE))
    add_test("test_" + name, test)

for name, path, expected in [
    ("dash_filename_is_unreadable_not_usage", "-", (1, b"error unreadable\n", b"")),
    ("missing_path_unreadable", "samples/missing", (1, b"error unreadable\n", b"")),
    ("directory_unreadable", "samples", (1, b"error unreadable\n", b"")),
    ("clean_sample_file", "samples/clean.txt", (0, b"mmsi all-coast 009990000\n", b"")),
    ("failing_sample_file", "samples/failing.txt", (1, b"error bad-char\n", b"")),
]:
    def test(self, path=path, expected=expected):
        self.assertEqual(self.process("-m", "mmsi_check", path), expected)
    add_test("test_" + name, test)

for name, data, code in [
    ("empty_bad_length", b"", "bad-length"), ("lone_lf_bad_length", b"\n", "bad-length"),
    ("crlf_bad_char", b"123456789\r\n", "bad-char"), ("two_lfs_bad_char", b"123456789\n\n", "bad-char"),
    ("space_bad_char", b"12345678 \n", "bad-char"), ("hyphen_bad_char", b"123-45678\n", "bad-char"),
    ("tab_bad_char", b"12345678\t", "bad-char"), ("fullwidth_digit_bad_char", "12345678０".encode(), "bad-char"),
    ("letter_inside_bad_char", b"12345678A", "bad-char"), ("eight_digits_bad_length", b"12345678\n", "bad-length"),
    ("ten_digits_bad_length", b"1234567890\n", "bad-length"), ("twelve_digits_bad_length", b"970123456789", "bad-length"),
    ("twelve_char_letters_bad_char", b"970AB0000XYZ", "bad-char"), ("sixty_four_digits_bad_length", b"1" * 64, "bad-length"),
    ("sixty_four_letters_bad_char", b"A" * 64, "bad-char"), ("sixty_five_digits_too_large", b"1" * 65, "too-large"),
    ("sixty_five_letters_too_large", b"A" * 65, "too-large"), ("sixty_four_digits_plus_lf_too_large", b"1" * 64 + b"\n", "too-large"),
]:
    def test(self, data=data, code=code):
        self.assertEqual(self.invoke(["input"], data=data), (1, "error " + code + "\n", ""))
    add_test("test_" + name, test)

for name, digits, category in [
    ("nine_digits_without_lf", "123456789", "ship"),
    ("all_coast_009990000", "009990000", "all-coast"), ("misread_009999999_is_coast", "009999999", "coast"),
    ("near_all_coast_009990001_is_coast", "009990001", "coast"), ("coast_001234567", "001234567", "coast"),
    ("coast_group_001230000", "001230000", "coast"), ("coast_sixth_digit_9", "001239999", "coast"),
    ("coast_sixth_digit_1", "001231234", "coast"), ("coast_000000000", "000000000", "coast"),
    ("group_ship_012345678", "012345678", "group-ship"), ("group_ship_011111111", "011111111", "group-ship"),
    ("aircraft_111234567", "111234567", "aircraft"), ("aircraft_group_111234000", "111234000", "aircraft"),
    ("aircraft_seventh_digit_1", "111234100", "aircraft"), ("aircraft_seventh_digit_5", "111234500", "aircraft"),
    ("aircraft_seventh_digit_9", "111234900", "aircraft"), ("aircraft_seventh_digit_0", "111234001", "aircraft"),
    ("aircraft_mid_000", "111000000", "aircraft"), ("aton_991234567", "991234567", "aton"),
    ("aton_sixth_1", "991231234", "aton"), ("aton_sixth_6", "991236234", "aton"),
    ("aton_sixth_8", "991238234", "aton"), ("aton_sixth_9", "991239999", "aton"),
    ("craft_981234567", "981234567", "craft"), ("craft_980000000", "980000000", "craft"),
    ("device_970123456", "970123456", "device"), ("device_manufacturer_00", "970003456", "device"),
    ("device_970_sequence_0000", "970000000", "device"), ("device_970_manufacturer_99", "970999999", "device"),
    ("device_972", "972000000", "device"), ("device_974", "974999999", "device"),
    ("amrd_979123456", "979123456", "amrd-b"), ("amrd_979000000", "979000000", "amrd-b"),
    ("amrd_979999999", "979999999", "amrd-b"), ("handheld_812345678", "812345678", "handheld"),
    ("handheld_fifth_digit_9", "812395678", "handheld"), ("handheld_800000000", "800000000", "handheld"),
    ("ship_123456789", "123456789", "ship"), ("ship_971234567", "971234567", "ship"),
    ("ship_973", "973000000", "ship"), ("ship_975", "975000000", "ship"), ("ship_976", "976000000", "ship"),
    ("ship_977", "977000000", "ship"), ("ship_978", "978000000", "ship"), ("ship_200000000", "200000000", "ship"),
]:
    def test(self, name=name, digits=digits, category=category):
        data = digits.encode() + (b"" if name == "nine_digits_without_lf" else b"\n")
        self.assertEqual(self.invoke(["input"], data=data), (0, "mmsi {} {}\n".format(category, digits), ""))
    add_test("test_" + name, test)
