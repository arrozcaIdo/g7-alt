<p align="center">
  <img src="static/assets/logo.png" alt="ALT Project Logo" width="150">
</p>

# Offline SMTP Protocol Behavior Analysis Using Deterministic Finite Automata

An offline SMTP sequence validator with an interactive web interface and a command-line interface (CLI).

Developed for **COSC 302: Automata and Language Theory**, Polytechnic University of the Philippines, College of Computer and Information Sciences, A.Y. 2026–2027.

## Overview

The project models SMTP session behavior using deterministic finite automata (DFAs). It analyzes readable, pre-captured SMTP transcripts to determine whether commands and server replies follow the modeled protocol sequence and whether message termination follows the strict end-of-data pattern.

The analyzer identifies the first invalid transition, records the sequence of states, and reports the final session status. It is an educational, offline protocol validator, not a mail server, network capture tool, or comprehensive SMTP security scanner.

<p align="center">
  <img src="docs/media/overview.png" alt="SMTP analyzer interface" width="100%">
</p>

<p align="center"><em>Figure 1. SMTP analyzer web interface.</em></p>

## Objectives

- Model SMTP sessions using defined states, input symbols, transitions, initial and accepting states.
- Parse SMTP transcripts into standardized input symbols.
- Validate command and reply ordering using deterministic transitions.
- Identify invalid transitions and report the step at which a violation occurs.
- Evaluate the analyzer using valid and irregular sample sessions.

## Features

- Upload or drag and drop `.txt` transcripts, paste transcript text, or select built-in examples.
- Preview sample transcripts and inspect line-ending counts.
- Visualize the Main SMTP DFA and End-of-Data (EOD) DFA.
- Play, pause, replay, and manually navigate execution traces at adjustable speeds.
- Inspect synchronized transcript highlights, state transitions, session metrics, and anomaly diagnostics.
- Explore interactive automata demonstrations on the How It Works page.
- Generate text or JSON reports through the CLI.
- Run locally without a live SMTP connection or external analysis service.

<p align="center">
  <img src="docs/media/analysis-workflow.gif" alt="Sample selection and analysis workflow" width="100%">
</p>

<p align="center"><em>Figure 2. Selecting and analyzing an SMTP transcript.</em></p>

## System architecture

The architecture follows the three layers described in Section V of the research paper.

```text
Input layer
  SMTP transcript (upload, paste, or sample)
                 |
                 v
Control layer
  Input processor / parser
                 |
                 v
  Main SMTP DFA <--> End-of-Data DFA (during DATA)
                 |
                 v
  Protocol validation
                 |
                 v
Output layer
  State trace, anomaly diagnostics, final session status
                 |
                 v
  Web interface or CLI report
```

The Python analyzer performs validation. Flask exposes the analysis and automata metadata to the browser, while HTML, CSS, and JavaScript provide the interface and interactive visualization. The CLI uses the same analyzer independently of Flask.

### Main SMTP DFA

The Main DFA has 16 states, including the initial state `q0`, accepting state `q12` (Closed), and trap state `qT`. It processes standardized symbols derived from SMTP commands, replies, and message content. Unexpected transitions lead to the trap state.

<p align="center">
  <img src="docs/media/smtp-dfa.gif" alt="Main SMTP DFA execution playback" width="100%">
</p>

<p align="center"><em>Figure 3. Animated execution of the Main SMTP DFA.</em></p>

### End-of-Data DFA

The six-state EOD DFA (`d0` through `d5`) recognizes the strict byte sequence `\r\n.\r\n` (CR LF DOT CR LF) during the DATA phase. It uses the actual line ending of the server's `354` reply to initialize recognition and emits `END_OF_DATA` when the terminator is recognized. The implementation records byte-level transitions for visualization.

The research paper describes the derivation from a regular expression through intermediate automata to the final DFA. The application executes the resulting DFA; it does not dynamically construct those intermediate automata.

<p align="center">
  <img src="docs/media/eod-dfa.gif" alt="End-of-Data DFA execution playback" width="100%">
</p>

<p align="center"><em>Figure 4. Byte-level recognition of the SMTP end-of-data sequence.</em></p>

## Requirements

- Python 3.10 or newer (minimum inferred from the type annotation syntax used in the source).
- Flask, as specified in `requirements.txt` (`>=3.1.3,<3.2`).
- A modern browser with JavaScript enabled for the web interface.

The core analyzer and CLI use the Python standard library. No database or Node.js build process is required.

## Installation and startup

Extract the project archive or obtain the repository, then open a terminal in the project root (the directory containing `app.py`).

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000/> in your browser. The application binds to the local loopback address by default. Press `Ctrl+C` in the terminal to stop it.

For subsequent runs, activate the existing virtual environment and run `python app.py`. Reinstall dependencies only when needed. The development server is intended for local use, not public production deployment.

## Web interface guide

1. Select an input mode: upload, paste, or sample.
2. Provide a transcript or choose a sample category and example.
3. For pasted text, enable CRLF conversion if you want standard SMTP line endings. Leave it disabled when testing the line endings supplied by the browser; use file upload for exact original bytes.
4. Run the analysis and inspect the session overview.
5. Select the Main SMTP DFA or End-of-Data DFA visualization.
6. Use playback, speed controls, the progress slider, or manual step navigation to examine transitions. Select a trace row to inspect its corresponding step.
7. Review the transcript highlights and anomaly diagnostics, if present.

The How It Works page is available at <http://127.0.0.1:5000/how-it-works> while the application is running.

The web interface accepts transcripts up to 1 MiB. Empty uploads, unsupported file extensions, and oversized inputs are handled through input validation.

<p align="center">
  <img src="docs/media/how-it-works-1.png" alt="How It Works documentation page" width="100%">
</p>

<p align="center"><em>Figure 5. Interactive documentation and automata demonstrations.</em></p>

## Transcript format

Use readable SMTP session text in chronological order. Optional `C:` and `S:` prefixes identify client and server events; these are transcript annotations, not SMTP wire commands.

Example of a valid session (save with CRLF line endings):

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

The parser also supports unannotated commands and replies. Annotation prefixes can help distinguish message content from protocol events.

### Preserving line endings

CRLF (`\r\n`), bare LF (`\n`), and bare CR (`\r`) are distinct byte sequences. Their preservation is essential for testing strict end-of-data recognition.

- Upload original files or select built-in samples for byte-accurate analysis.
- Do not normalize, reformat, or resave malformed-terminator fixtures in a text editor.
- Paste mode optionally converts line endings to CRLF and cannot guarantee preservation of the original clipboard bytes.
- The repository's transcript-specific Git and editor settings should preserve fixture bytes. Keep these settings when distributing the project.
- `sample_gen.py` generates the sample fixtures with deliberate line endings. Run it only when intentionally regenerating fixtures.

## Analysis results

| Status | Meaning |
| --- | --- |
| `ACCEPTED` | The Main DFA ends in `q12` (Closed). |
| `REJECTED` | The Main DFA reaches `qT`; analysis stops at the first invalid transition. |
| `INCOMPLETE` | The transcript ends in a nonaccepting, non-trap state. |

A rejected session includes the violation step and physical line, previous state, received symbol, expected symbols, and explanation. An incomplete session includes the symbols expected at end of file in the analysis result.

The web interface reports the number of Main DFA transitions, total physical transcript lines, evaluated lines, line-ending counts, and EOD scanning metrics. Physical lines and transitions are different measurements because parsing can emit a different number of symbols than the number of lines read.

Acceptance means conformity to the implemented model, not proof that a session is fully RFC-compliant or secure.

### Example analysis outcomes

#### Accepted session

<p align="center">
  <img src="docs/media/accepted.png" alt="Accepted session analysis" width="100%">
</p>

<p align="center"><em>Figure 6. An accepted session reaching q12.</em></p>

#### Rejected session

<p align="center">
  <img src="docs/media/rejected.png" alt="Rejected session analysis" width="100%">
</p>

<p align="center"><em>Figure 7. A rejected session with anomaly diagnostics.</em></p>

#### Incomplete session

<p align="center">
  <img src="docs/media/incomplete.png" alt="Incomplete session analysis" width="100%">
</p>

<p align="center"><em>Figure 8. A session ending before acceptance.</em></p>

## Built-in samples

| Directory | Count | Purpose |
| --- | ---: | --- |
| `transcripts/valid/` | 10 | Accepted sessions |
| `transcripts/invalid/` | 10 | Invalid command/reply sequences |
| `transcripts/anomalies/` | 10 | Malformed message terminators |
| `transcripts/incomplete/` | 1 | Session ending before acceptance |
| **Total** | **31** | |

Examples include multiple recipients, STARTTLS, transaction reset, multiple messages, dot-stuffed content, missing replies, and malformed line endings.

## Scope and limitations

The project follows the restricted SMTP model described in Section IV of the research paper, based on RFC 5321 and RFC 3207.

- Supported commands: EHLO/HELO, STARTTLS, MAIL FROM, RCPT TO, DATA, RSET, and QUIT. EHLO and HELO share an input symbol.
- Modeled success reply codes: 220, 221, 250, and 354. Negative replies (4yz and 5yz) are treated as anomalies even where a real SMTP server could continue.
- AUTH, PIPELINING, BDAT, VRFY, EXPN, and NOOP are outside the modeled scope.
- STARTTLS is represented as a transition back to the greeting stage after the successful reply. The analyzer does not negotiate TLS or decrypt encrypted traffic.
- Only readable offline transcripts are analyzed. The system does not capture live traffic, dynamically learn protocol states, or fuzz SMTP servers.
- Lenient message-boundary interpretations are not accepted as valid terminators. A malformed boundary can result in rejection or an incomplete session depending on the remaining input.
- The analyzer does not establish that a real-world SMTP smuggling attack has occurred.

**Implementation clarification:** The research proposal excludes multiline 250 replies from its formal scope. The current parser nevertheless handles multiline replies as a practical parsing extension. This does not expand the formal Main DFA command/reply model.

## Command-line interface

Run the following commands from the project root:

```bash
# Original hard-coded symbol demonstration
python main.py

# Analyze a transcript
python main.py transcripts/valid/01_basic.txt
python main.py transcripts/invalid/04_missing_sender_reply.txt
python main.py transcripts/anomalies/01_lf_dot.txt
python main.py transcripts/incomplete/01_after_greeting.txt

# JSON report
python main.py transcripts/valid/01_basic.txt --json

# Save a text report
python main.py transcripts/invalid/04_missing_sender_reply.txt -o reports/rejected.txt

# Display available arguments
python main.py --help
```

| Exit code | Meaning |
| --- | --- |
| `0` | Accepted |
| `1` | Rejected or incomplete |
| `2` | File read/save error or invalid CLI arguments |

## Project structure

```text
g7-alt/
├── app.py                  # Flask application and API routes
├── main.py                 # Command-line interface
├── analyzer/
│   ├── __init__.py
│   ├── smtp_dfa.py          # Main SMTP DFA
│   ├── eod_dfa.py           # End-of-Data DFA
│   ├── parser.py            # Transcript parsing and classification
│   ├── validator.py         # Analysis coordination and traces
│   └── reporter.py          # Text and JSON reports
├── templates/
│   ├── index.html           # Analyzer interface
│   └── how-it-works.html    # Documentation and demonstrations
├── static/
│   ├── assets/
│   ├── css/
│   │   ├── style.css
│   │   ├── visualization.css
│   │   ├── details.css
│   │   ├── responsive.css
│   │   ├── refinements.css
│   │   └── how-it-works.css
│   └── js/
│       ├── app.js
│       ├── dfa.js
│       └── how-it-works.js
├── docs/
│   └── media/              # README screenshots and GIFs
├── transcripts/
│   ├── valid/
│   ├── invalid/
│   ├── anomalies/
│   └── incomplete/
├── tests/
│   ├── test_app.py
│   ├── test_eod.py
│   ├── test_packaging.py
│   ├── test_parser.py
│   ├── test_report_validator.py
│   └── test_smtp_dfa.py
├── sample_gen.py
├── package.py
├── requirements.txt
└── README.md
```

Local environments, caches, Git metadata, and generated distribution archives are omitted from this tree.

## Testing

Install the requirements, then run:

```bash
python -m unittest discover -s tests -v
```

The suite covers DFA transitions, parser behavior, strict terminator recognition, transcript analysis, report generation, Flask endpoints, and packaging.

### Development regression record

The development team reported 35 passing automated tests and 57 passing manual frontend regression checks, with no failures or pending frontend checks. Manual coverage included input modes, analysis results, visualization, playback, diagnostics, documentation, responsiveness, accessibility checks, and error handling.

These are reported development results, not an independent security or accessibility certification. Rerun the automated suite and verify the final packaged application before submission.

## Distribution packaging

From the project root, run:

```bash
python package.py
```

This creates `dist/g7-alt.zip`. The packaging script excludes `.git/`, `.venv/`, `backup/`, `__pycache__/`, `dist/`, compiled Python files, and ZIP files. It archives transcript files without rewriting their contents.

To specify a different destination:

```bash
python package.py --output dist/g7-alt-final.zip
```

Extract the generated archive into a separate directory, install the requirements, run the tests, and start the application to verify that the distribution is self-contained.

## References

- Group 7. (2026, November 5). *Offline SMTP Protocol Behavior Analysis Using Deterministic Finite Automata* (Revised Proposal #1). Polytechnic University of the Philippines. Sections III–V provide the objectives, scope, architecture, and automata methodology.
- Klensin, J. (2008). *Simple Mail Transfer Protocol* (RFC 5321). <https://www.rfc-editor.org/rfc/rfc5321>
- Hoffman, P. (2002). *SMTP Service Extension for Secure SMTP over Transport Layer Security* (RFC 3207). <https://www.rfc-editor.org/rfc/rfc3207>

## Contributors

Group 7, BSCS 3-4

- Aspa, Angelica C.
- Lallego, John Mark
- Lumbay, Princess Herionnie
- Manango, Elyssa Marie B.

Course instructor: Prof. Ria A. Sagum
