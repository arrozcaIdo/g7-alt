from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from analyzer.reporter import json_report, text_report
from analyzer.validator import analyze_bytes, analyze_file
import main as main_module

ROOT = Path(__file__).resolve().parents[1]
TRANSCRIPTS = ROOT / "transcripts"


class IntegrationTests(unittest.TestCase):
    def test_10_valid(self):
        samples = sorted((TRANSCRIPTS / "valid").glob("*.txt"))
        self.assertEqual(len(samples), 10)
        for path in samples:
            with self.subTest(path=path.name):
                result = analyze_file(path)
                self.assertEqual(result.status, "ACCEPTED", path.name)
                self.assertEqual(result.final_state, "q12")
                self.assertIsNone(result.anomaly)

    def test_10_invalid(self):
        samples = sorted((TRANSCRIPTS / "invalid").glob("*.txt"))
        self.assertEqual(len(samples), 10)
        for path in samples:
            with self.subTest(path=path.name):
                result = analyze_file(path)
                self.assertEqual(result.status, "REJECTED", path.name)
                self.assertEqual(result.final_state, "qT")
                self.assertIsNotNone(result.anomaly)

    def test_10_message_anomalies(self):
        samples = sorted((TRANSCRIPTS / "anomalies").glob("*.txt"))
        self.assertEqual(len(samples), 10)
        for path in samples:
            with self.subTest(path=path.name):
                result = analyze_file(path)
                self.assertEqual(result.status, "REJECTED", path.name)
                self.assertEqual(result.anomaly.type, "Message Anomaly")

    def test_incomplete_and_empty(self):
        self.assertEqual(analyze_bytes(b"").status, "INCOMPLETE")
        result = analyze_bytes(b"220 Ready\r\nEHLO client\r\n250 OK\r\n")
        self.assertEqual(result.status, "INCOMPLETE")
        self.assertEqual(result.final_state, "q3")
        self.assertIn("QUIT", result.expected_at_eof)

    def test_unlabeled_valid_transcript(self):
        original = (TRANSCRIPTS / "valid" / "01_basic.txt").read_bytes()
        # C: and S: are teaching annotations; test without them.
        stripped = (
            b"\r\n".join(
                line[3:] if line.startswith((b"C: ", b"S: ")) else line
                for line in original.rstrip(b"\r\n").split(b"\r\n")
            )
            + b"\r\n"
        )
        self.assertEqual(analyze_bytes(stripped).status, "ACCEPTED")

    def test_raw_number_in_body_is_not_unconditionally_reply(self):
        data = (
            b"S: 220 Ready\r\nC: EHLO client\r\nS: 250 OK\r\n"
            b"C: MAIL FROM:<a@b.com>\r\nS: 250 OK\r\n"
            b"C: RCPT TO:<c@d.com>\r\nS: 250 OK\r\n"
            b"C: DATA\r\nS: 354 Continue\r\n"
            b"C: 250 OK\r\nC: .\r\nS: 250 OK\r\nC: QUIT\r\nS: 221 Bye\r\n"
        )
        self.assertEqual(analyze_bytes(data).status, "ACCEPTED")

    def test_invalid_at_expected_step_and_line(self):
        result = analyze_file(TRANSCRIPTS / "invalid" / "04_missing_sender_reply.txt")
        self.assertEqual(result.anomaly.step, 5)
        self.assertEqual(result.anomaly.line, 5)
        self.assertEqual(result.anomaly.previous_state, "q4")
        self.assertEqual(result.anomaly.received_symbol, "RCPT_TO")
        self.assertEqual(result.anomaly.expected_symbols, ("SENDER_ACCEPTED",))

    def test_report_text_and_json(self):
        result = analyze_file(TRANSCRIPTS / "invalid" / "04_missing_sender_reply.txt")
        self.assertIn("q4 -> qT", text_report(result))
        obj = json.loads(json_report(result))
        self.assertEqual(obj["status"], "REJECTED")
        self.assertEqual(obj["anomaly"]["received_symbol"], "RCPT_TO")

    def test_multiline_greeting(self):
        data = (
            b"S: 220 Ready\r\nC: EHLO client\r\nS: 250-hello\r\n"
            b"S: 250-SIZE 500\r\nS: 250 OK\r\nC: QUIT\r\nS: 221 Bye\r\n"
        )
        result = analyze_bytes(data)
        self.assertEqual(result.status, "ACCEPTED")
        self.assertEqual(
            [t.symbol for t in result.trace],
            ["SERVER_READY", "EHLO/HELO", "GREET_ACCEPTED", "QUIT", "SESSION_CLOSED"],
        )

    def test_actual_lf_354_not_accepted_as_crlf(self):
        data = (
            b"S: 220 Ready\r\nC: EHLO client\r\nS: 250 OK\r\n"
            b"C: MAIL FROM:<a@b.com>\r\nS: 250 OK\r\n"
            b"C: RCPT TO:<c@d.com>\r\nS: 250 OK\r\n"
            b"C: DATA\r\nS: 354 Continue\nC: .\r\nS: 250 OK\r\n"
        )
        result = analyze_bytes(data)
        self.assertEqual(result.status, "REJECTED")
        self.assertEqual(result.anomaly.type, "Message Anomaly")

    def test_incomplete_sample(self):
        samples = sorted((TRANSCRIPTS / "incomplete").glob("*.txt"))
        self.assertEqual(len(samples), 1)
        result = analyze_file(samples[0])
        self.assertEqual(result.status, "INCOMPLETE")
        self.assertEqual(result.final_state, "q3")

    def test_original_main_demo_returns_zero(self):
        with io.StringIO() as stream, redirect_stdout(stream):
            code = main_module.main([])
            output = stream.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("Final Status: ACCEPTED", output)
        self.assertIn("q8 -> q9", output)

    def test_main_can_analyze_and_save(self):
        with tempfile.TemporaryDirectory() as dirname:
            outfile = Path(dirname) / "report.json"
            with io.StringIO() as stream, redirect_stdout(stream):
                exit_code = main_module.main(
                    [
                        str(TRANSCRIPTS / "valid" / "01_basic.txt"),
                        "--json",
                        "-o",
                        str(outfile),
                    ]
                )
            self.assertEqual(exit_code, 0)
            self.assertEqual(
                json.loads(outfile.read_text(encoding="utf-8"))["status"], "ACCEPTED"
            )

    def test_missing_file_returns_error_2(self):
        with redirect_stdout(io.StringIO()):
            with __import__("contextlib").redirect_stderr(io.StringIO()):
                self.assertEqual(main_module.main(["missing_transcript.txt"]), 2)
