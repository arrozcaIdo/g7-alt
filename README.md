# An Offline SMTP Sequence Validator

## Run locally
```bash
.\.venv\Scripts\Activate.ps1
python app.py
``` 

## First-time set up
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

## Running it from the project root
```bash
python main.py
python main.py transcripts/valid/01_basic.txt
python main.py transcripts/invalid/04_missing_sender_reply.txt
python main.py transcripts/anomalies/01_lf_dot.txt
python main.py transcripts/valid/01_basic.txt --json
python main.py transcripts/invalid/04_missing_sender_reply.txt -o reports/rejected.txt
python -m unittest discover -s tests -v
```

## File roles
```text
├── main.py
├── analyzer/
│   ├── __init__.py
│   ├── smtp_dfa.py             16-state Main DFA
│   ├── eod_dfa.py              6-state EOD DFA
│   ├── parser.py               transcript-to-symbol translation
│   ├── validator.py            central coordination and state trace
│   └── reporter.py             readable report
├── transcripts/
│   ├── valid/                  10 accepted example sessions
│   ├── invalid/                10 invalid command sequence examples
│   └── anomalies/              10 malformed data terminators examples
├── tests/                      Python unittest tests for files in analyzer/
├── sample_gen.py               rebuils sample files with exact CRLF bytes
└── requirements.txt            standard library only
```

## Status rules

- `ACCEPTED`: Main DFA ends in q12 (`Closed`).
- `REJECTED`: Main DFA hits qT; the report shows the first invalid transition.
- `INCOMPLETE`: File ends in a non-trap, nonaccepting state.

`main.py` returns exit code **0** for accepted, **1** for rejected/incomplete, and **2** on file read/save errors.

## Transcript format

The sample fixtures use `C:` (client) and `S:` (server) *annotation prefixes*:

```text
S: 220 Service ready
C: EHLO client.example.com
S: 250 Hello
C: MAIL FROM:<sender@example.com>
S: 250 Sender OK
C: RCPT TO:<receiver@example.com>
S: 250 Recipient OK
C: DATA
S: 354 Start mail input
C: Subject: Hello
C:
C: Hello!
C: .
S: 250 Message accepted
C: QUIT
S: 221 Bye
```