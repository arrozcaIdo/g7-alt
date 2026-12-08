"""Readable and JSON reports from an AnalysisResult."""

import json

from .smtp_dfa import STATE_NAMES
from .validator import AnalysisResult


def text_report(result: AnalysisResult) -> str:
    lines = [
        "OFFLINE SMTP DFA ANALYSIS",
        "=" * 75,
        f"Source: {result.source}",
        f"Final Status: {result.status}",
        f"Final State: {result.final_state} ({STATE_NAMES[result.final_state]})",
        "",
        "STATE TRACE",
        f"{'Step':>4}  {'Line':>4}  {'Symbol':<26} Transition",
        "-" * 75,
    ]
    for row in result.trace:
        lines.append(
            f"{row.step:>4}  {row.line:>4}  {row.symbol:<26} "
            f"{row.from_state} -> {row.to_state}"
        )

    if result.anomaly is not None:
        a = result.anomaly
        lines += [
            "",
            "ANOMALY REPORT",
            "-" * 75,
            f"Type: {a.type}",
            f"Location: step {a.step}, transcript line {a.line}",
            f"Previous State: {a.previous_state} ({STATE_NAMES[a.previous_state]})",
            f"Received Symbol: {a.received_symbol}",
            f"Expected Symbols: {', '.join(a.expected_symbols) or '(none)'}",
            f"Explanation: {a.explanation}",
        ]
    elif result.status == "INCOMPLETE":
        lines += [
            "",
            "INCOMPLETE SESSION",
            "-" * 75,
            "The transcript ended before the accepting state q12 was reached.",
            f"Expected Next: {', '.join(result.expected_at_eof) or '(none)'}",
        ]
    else:
        lines += ["", "No anomalies detected; the Main SMTP DFA reached q12."]
    return "\n".join(lines) + "\n"


def json_report(result: AnalysisResult) -> str:
    return json.dumps(result.as_dict(), indent=2, ensure_ascii=False) + "\n"
