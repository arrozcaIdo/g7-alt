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
    "SESSION_CLOSED"
]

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
