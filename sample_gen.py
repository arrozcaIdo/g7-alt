# galing kay chatgbb

"""Generate SMTP transcript fixtures while preserving exact CR/LF bytes.

These are classroom fixtures, not independent real-world verification data.
"""

from pathlib import Path

ROOT = Path(__file__).parent / "transcripts"


def write(category: str, stem: str, lines: list[str | tuple[str, bytes]]) -> None:
    contents = bytearray()
    for line in lines:
        text, ending = line if isinstance(line, tuple) else (line, b"\r\n")
        contents.extend(text.encode("ascii") + ending)
    dest = ROOT / category / f"{stem}.txt"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(contents)


GREET = ["S: 220 Ready", "C: EHLO client.example.com", "S: 250 Hello"]
GREET_HELO = ["S: 220 Ready", "C: HELO client.example.com", "S: 250 Hello"]
MAIL = ["C: MAIL FROM:<sender@example.com>", "S: 250 Sender OK"]
RCPT = ["C: RCPT TO:<recipient@example.com>", "S: 250 Recipient OK"]
START_DATA = ["C: DATA", "S: 354 Start mail input"]
BODY = ["C: Subject: Hello", "C: ", "C: This is a test message.", "C: ."]
ACCEPT = ["S: 250 Message accepted"]
QUIT = ["C: QUIT", "S: 221 Goodbye"]
TX = MAIL + RCPT + START_DATA + BODY + ACCEPT

valid = {
    "01_basic": GREET + TX + QUIT,
    "02_helo": GREET_HELO + TX + QUIT,
    "03_multi_rcpt": GREET
    + MAIL
    + RCPT
    + ["C: RCPT TO:<two@example.com>", "S: 250 OK"]
    + START_DATA
    + BODY
    + ACCEPT
    + QUIT,
    "04_empty_body": GREET + MAIL + RCPT + START_DATA + ["C: ."] + ACCEPT + QUIT,
    "05_tls": GREET
    + [
        "C: STARTTLS",
        "S: 220 Go ahead",
        "C: EHLO client.example.com",
        "S: 250 Hello again",
    ]
    + TX
    + QUIT,
    "06_reset": GREET + MAIL + ["C: RSET", "S: 250 Reset done"] + TX + QUIT,
    "07_two_messages": GREET + TX + TX + QUIT,
    "08_repeat_ehlo": GREET
    + MAIL
    + ["C: EHLO client.example.com", "S: 250 Hello again"]
    + TX
    + QUIT,
    "09_dot_stuffed": GREET
    + MAIL
    + RCPT
    + START_DATA
    + ["C: ..Not the terminator", "C: ."]
    + ACCEPT
    + QUIT,
    "10_body_numeric_text": GREET
    + MAIL
    + RCPT
    + START_DATA
    + ["C: 250 OK", "C: ."]
    + ACCEPT
    + QUIT,
}
invalid = {
    "01_no_server_greeting": ["C: EHLO client.example.com"] + GREET,
    "02_rcpt_before_sender": GREET + ["C: RCPT TO:<recipient@example.com>"] + QUIT,
    "03_data_before_rcpt": GREET + MAIL + ["C: DATA"],
    "04_missing_sender_reply": GREET
    + ["C: MAIL FROM:<sender@example.com>", "C: RCPT TO:<recipient@example.com>"],
    "05_missing_greeting_reply": [
        "S: 220 Ready",
        "C: EHLO client.example.com",
        "C: MAIL FROM:<sender@example.com>",
    ],
    "06_unmodeled_noop": GREET + ["C: NOOP"],
    "07_reply_550": GREET
    + ["C: MAIL FROM:<sender@example.com>", "S: 550 Mailbox unavailable"],
    "08_354_without_data": GREET + MAIL + RCPT + ["S: 354 Send message"],
    "09_after_session_close": GREET + QUIT + ["C: MAIL FROM:<sender@example.com>"],
    "10_duplicate_mail_from": GREET + MAIL + ["C: MAIL FROM:<another@example.com>"],
}

# Each terminator anomaly includes an explicit S: reply. This disambiguates
# a server's premature acceptance from an email body line reading "250 OK".
anomalies = {
    "01_lf_dot": ["C: Message", ("C: .", b"\n")],
    "02_cr_dot": ["C: Message", ("C: .", b"\r")],
    "03_dot_stuffed_only": ["C: Message", "C: .."],
    "04_space_before_dot": ["C: Message", "C:  ."],
    "05_space_after_dot": ["C: Message", "C: . "],
    "06_triple_dot": ["C: Message", "C: ..."],
    "07_lf_before_dot": [("C: Message", b"\n"), "C: ."],
    "08_cr_before_dot": [("C: Message", b"\r"), "C: ."],
    "09_crcrlf_after_dot": ["C: Message", ("C: .", b"\r\r\n")],
    "10_missing_dot": ["C: Message", "C: Message ended"],
}
incomplete = {
    "01_after_greeting": GREET,
}

for group, data in (("valid", valid), ("invalid", invalid)):
    for name, lines in data.items():
        write(group, name, lines)
for name, body in anomalies.items():
    write("anomalies", name, GREET + MAIL + RCPT + START_DATA + body + ACCEPT + QUIT)
for name, lines in incomplete.items():
    write("incomplete", name, lines)

if __name__ == "__main__":
    print("Generated 10 valid, 10 invalid, 10 anomalous, and 1 incomplete transcript.")
