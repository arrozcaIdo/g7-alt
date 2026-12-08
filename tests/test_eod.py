import unittest
from analyzer.eod_dfa import EndOfDataDFA


class EndOfDataDFATests(unittest.TestCase):
    def test_original_scan_stream(self):
        machine = EndOfDataDFA()
        ok, end = machine.scan_stream(b"Hello\r\n.\r\nS: 250 OK")
        self.assertTrue(ok)
        self.assertEqual(end, len(b"Hello\r\n.\r\n"))
        self.assertEqual(machine.state, "d5")

    def test_empty_body_after_354(self):
        self.assertEqual(EndOfDataDFA().scan_stream(b".\r\n"), (True, 3))

    def test_incremental_line_feed(self):
        machine = EndOfDataDFA()
        machine.prime_after_354(b"\r\n")
        for b in b"Hello\r\n":
            machine.step(b)
        self.assertEqual(machine.state, "d2")
        for b in b".\r\n":
            machine.step(b)
        self.assertEqual(machine.state, "d5")

    def test_malformed_dot_lines(self):
        for data in (
            b"Hello\r\n.\n",
            b"Hello\r\n.\r",
            b"Hello\r\n..\r\n",
            b"Hello\r\n. \r\n",
            b"Hello\r\n .\r\n",
        ):
            with self.subTest(data=data):
                found, index = EndOfDataDFA().scan_stream(data)
                self.assertFalse(found)
                self.assertEqual(index, -1)

    def test_real_lf_after_354_is_not_crlf(self):
        machine = EndOfDataDFA()
        machine.prime_after_354(b"\n")
        for b in b".\r\n":
            machine.step(b)
        self.assertNotEqual(machine.state, "d5")

    def test_transitions_complete(self):
        self.assertEqual(len(EndOfDataDFA.TRANSITIONS), 6)
        for transitions in EndOfDataDFA.TRANSITIONS.values():
            self.assertEqual(set(transitions), {"CR", "LF", "DOT", "OTHER"})
