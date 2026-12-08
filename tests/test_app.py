import unittest

from app import app


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_sample_catalog_includes_incomplete_sessions(self):
        response = self.client.get("/api/samples")
        self.assertEqual(response.status_code, 200)

        categories = response.get_json()["categories"]
        incomplete = next(
            category for category in categories if category["key"] == "incomplete"
        )
        self.assertEqual(incomplete["label"], "Incomplete sessions")
        self.assertEqual(
            [sample["id"] for sample in incomplete["samples"]],
            ["incomplete/01_after_greeting.txt"],
        )

    def test_evaluated_line_count_uses_anomaly_line(self):
        response = self.client.post(
            "/api/analyze",
            data={
                "source": "paste",
                "transcript_text": (
                    "S: 220 Ready\n"
                    "C: EHLO client\n"
                    "S: 250-first line\n"
                    "S: 250 completed\n"
                    "C: RCPT TO:<recipient@example.com>\n"
                ),
                "line_endings": "crlf",
            },
        )

        self.assertEqual(response.status_code, 200)
        metrics = response.get_json()["metrics"]
        self.assertEqual(metrics["transitions"], 4)
        self.assertEqual(metrics["evaluated_lines"], 5)
        self.assertEqual(metrics["physical_lines"], 5)


if __name__ == "__main__":
    unittest.main()
