"""Regression tests for the educational target and valid IDNA inputs."""
import unittest
from targets import parse_record, check_record
from idna_target import check_idna

class TargetTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_record(b"CFG1A\x02\x02\x04"), 3)
        self.assertEqual(parse_record(b"CFG1S\x02\x02\x04"), 6)
        self.assertEqual(parse_record(b"CFG1X\x02\x02\x04"), 6)

    def test_invalid_length(self):
        with self.assertRaises(ValueError):
            parse_record(b"CFG1S\x02\x01")

    def test_regression(self):
        sample = b"CFG1A\x00"
        with self.assertRaises(ZeroDivisionError):
            parse_record(sample, fixed=False)
        with self.assertRaises(ValueError):
            parse_record(sample, fixed=True)
        check_record(sample, fixed=True)

    def test_idna(self):
        check_idna(b"example.test")
        check_idna(b"\xff")

if __name__ == "__main__":
    unittest.main()
