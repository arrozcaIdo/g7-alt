import unittest
from analyzer.parser import TranscriptParser, split_ending, iter_wire_lines


class ParserTests(unittest.TestCase):
    def test_response_250_is_contextual(self):
        mapping = {
            "q2": "GREET_ACCEPTED",
            "q4": "SENDER_ACCEPTED",
            "q6": "RCPT_ACCEPTED",
            "q9": "MSG_ACCEPTED",
            "q10": "RSET_ACCEPTED",
            "q8": "MSG_ACCEPTED",
        }
        for state, expected in mapping.items():
            with self.subTest(state=state):
                result = TranscriptParser().parse_line(b"S: 250 OK\r\n", 2, state)
                self.assertEqual(result[0].symbol, expected)

    def test_unlabeled_reply_and_command(self):
        parser = TranscriptParser()
        self.assertEqual(
            parser.parse_line(b"220 Ready\r\n", 1, "q0")[0].symbol, "SERVER_READY"
        )
        self.assertEqual(
            parser.parse_line(b"EHLO localhost\r\n", 2, "q1")[0].symbol, "EHLO/HELO"
        )
        self.assertEqual(
            parser.parse_line(b"MAIL FROM:<a@example.com>\r\n", 3, "q3")[0].symbol,
            "MAIL_FROM",
        )
        self.assertEqual(
            parser.parse_line(b"RCPT TO:<b@example.com>\r\n", 4, "q5")[0].symbol,
            "RCPT_TO",
        )

    def test_multiline_reply(self):
        parser = TranscriptParser()
        self.assertEqual(parser.parse_line(b"S: 250-hello\r\n", 3, "q2"), [])
        self.assertEqual(parser.parse_line(b"S: 250-SIZE 123\r\n", 4, "q2"), [])
        self.assertEqual(
            parser.parse_line(b"S: 250 OK\r\n", 5, "q2")[0].symbol, "GREET_ACCEPTED"
        )

    def test_mismatched_multiline(self):
        parser = TranscriptParser()
        self.assertEqual(parser.parse_line(b"S: 250-hello\r\n", 1, "q2"), [])
        self.assertEqual(
            parser.parse_line(b"S: 220 wrong\r\n", 2, "q2")[0].symbol,
            "MISMATCHED_MULTILINE_REPLY",
        )

    def test_data_mode_and_dot_end(self):
        parser = TranscriptParser()
        parser.begin_data(b"\r\n")
        self.assertEqual(
            parser.parse_line(b"C: Subject: Test\r\n", 1, "q8")[0].symbol, "MSG"
        )
        self.assertEqual(parser.parse_line(b"C: \r\n", 2, "q8")[0].symbol, "MSG")
        self.assertEqual(
            parser.parse_line(b"C: .\r\n", 3, "q8")[0].symbol, "END_OF_DATA"
        )

    def test_eod_trace_retains_all_byte_transitions(self):
        parser = TranscriptParser()
        parser.begin_data(b"\r\n")
        body = b"x" * 6000

        parser.parse_line(b"C: " + body + b"\r\n", 1, "q8")

        self.assertGreater(parser.eod_total, 5000)
        self.assertEqual(len(parser.eod_trace), parser.eod_total)
        self.assertEqual(parser.eod_trace[-1].index, parser.eod_total)

    def test_line_separator_bytes_preserved(self):
        self.assertEqual(split_ending(b"a\r\n"), (b"a", b"\r\n"))
        self.assertEqual(split_ending(b"a\n"), (b"a", b"\n"))
        self.assertEqual(split_ending(b"a\r"), (b"a", b"\r"))
        self.assertEqual(
            list(iter_wire_lines(b"A\x0bB\r\nC\rD\nE")),
            [b"A\x0bB\r\n", b"C\r", b"D\n", b"E"],
        )

    def test_unknown_command_delivered_to_dfa(self):
        self.assertEqual(
            TranscriptParser().parse_line(b"C: NOOP\r\n", 1, "q3")[0].symbol,
            "UNKNOWN_COMMAND",
        )
