import argparse
from pathlib import Path
import sys

from analyzer.smtp_dfa import transition
from analyzer.validator import analyze_file
from analyzer.reporter import text_report, json_report

symbols = [
    "SERVER_READY",
    "EHLO/HELO",
    "GREET_ACCEPTED",
    "MAIL_FROM",
    "SENDER_ACCEPTED",
    "RCPT_TO",
    "RCPT_ACCEPTED",
    "DATA",
    "DATA_READY",
    "MSG",
    "END_OF_DATA",
    "MSG_ACCEPTED",
    "QUIT",
    "SESSION_CLOSED",
]


def run_demo() -> int:
    state = "q0"

    for step, symbol in enumerate(symbols, start=1):
        next_state = transition(state, symbol)
        print(f"{step}: {symbol} | {state} -> {next_state}")

        state = next_state

        if state == "qT":
            break

    if state == "q12":
        print("Final Status: ACCEPTED")
    elif state == "qT":
        print("Final Status: REJECTED")
    else:
        print("Final Status: INCOMPLETE")
    return 0 if state == "q12" else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate pre-captured SMTP .txt transcripts using two DFAs."
    )
    parser.add_argument(
        "transcript",
        nargs="?",
        type=Path,
        help="SMTP transcript (.txt). Omit to run the original symbol demo.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run the group's original hard-coded symbol sequence.",
    )
    parser.add_argument(
        "--json", action="store_true", help="Print a machine-readable JSON report."
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        help="Save an analysis report to the selected file.",
    )
    args = parser.parse_args(argv)

    if args.demo or args.transcript is None:
        if args.transcript is not None or args.json or args.output:
            parser.error("--demo is separate from transcript analysis; select one mode")
        return run_demo()

    try:
        result = analyze_file(args.transcript)
    except OSError as exc:
        print(f"Cannot read transcript: {exc}", file=sys.stderr)
        return 2

    output = json_report(result) if args.json else text_report(result)
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
        except OSError as exc:
            print(f"Cannot save report: {exc}", file=sys.stderr)
            return 2
        print(f"Report saved to {args.output}")
    else:
        print(output, end="")
    return 0 if result.status == "ACCEPTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
