from pathlib import Path
import os
import re

from flask import Flask, jsonify, render_template, request

from analyzer.eod_dfa import EndOfDataDFA
from analyzer.parser import iter_wire_lines
from analyzer.smtp_dfa import ACCEPTING_STATE, INITIAL_STATE, STATE_NAMES, _TRANSITIONS
from analyzer.validator import analyze_bytes

ROOT = Path(__file__).resolve().parent
TRANSCRIPTS = ROOT / "transcripts"
SAMPLE_CATEGORIES = {
    "valid": "Valid sessions",
    "incomplete": "Incomplete sessions",
    "invalid": "Invalid sequences",
    "anomalies": "Malformed terminators",
}
MAX_TRANSCRIPT_BYTES = 1024 * 1024
FILENAME = re.compile(r"[a-zA-Z0-9_-]+\.txt\Z")

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=MAX_TRANSCRIPT_BYTES + 100_000,
    MAX_FORM_MEMORY_SIZE=MAX_TRANSCRIPT_BYTES + 10_000,
    JSON_SORT_KEYS=False,
)


@app.errorhandler(413)
def too_large(_error):
    """Return a clear error for oversized transcript uploads."""
    return (
        jsonify(
            error="Transcript or request is too large (maximum transcript: 1 MiB)."
        ),
        413,
    )


@app.get("/")
def home():
    """Render the transcript analyzer."""
    return render_template("index.html")


@app.get("/how-it-works")
def how_it_works():
    """Render the DFA documentation page."""
    return render_template("how-it-works.html")


def sample_catalog() -> list[dict]:
    """Build the categorized list of available sample transcripts."""
    categories = []
    for category, label in SAMPLE_CATEGORIES.items():
        directory = TRANSCRIPTS / category
        files = sorted(f for f in directory.glob("*.txt") if FILENAME.fullmatch(f.name))
        categories.append(
            {
                "key": category,
                "label": label,
                "samples": [
                    {
                        "id": f"{category}/{f.name}",
                        "filename": f.name,
                        "label": f.stem.replace("_", " ").title(),
                        "bytes": f.stat().st_size,
                    }
                    for f in files
                ],
            }
        )
    return categories


@app.get("/api/samples")
def list_samples():
    """Return the available transcript samples."""
    return jsonify(categories=sample_catalog())


@app.get("/api/meta")
def automata_metadata():
    """Return the state and transition data used by the browser visualizers."""
    return jsonify(
        smtp={
            "initial": INITIAL_STATE,
            "accepting": sorted(ACCEPTING_STATE),
            "states": STATE_NAMES,
            "transitions": _TRANSITIONS,
        },
        eod={
            "initial": "d0",
            "accepting": ["d5"],
            "states": {
                "d0": "Start",
                "d1": "CR",
                "d2": "CR LF",
                "d3": "CR LF .",
                "d4": "CR LF . CR",
                "d5": "Complete",
            },
            "transitions": EndOfDataDFA.TRANSITIONS,
        },
    )


def get_sample_path(sample_id: str) -> Path | None:
    """Resolve a validated sample ID to a transcript file."""
    try:
        category, filename = sample_id.split("/", 1)
    except ValueError:
        return None
    if category not in SAMPLE_CATEGORIES or not FILENAME.fullmatch(filename):
        return None
    path = TRANSCRIPTS / category / filename
    return path if path.is_file() else None


@app.get("/api/sample-preview")
def sample_preview():
    """Return a sample transcript preview and its line-ending counts."""
    path = get_sample_path(request.args.get("id", ""))
    if path is None:
        return jsonify(error="Unknown sample transcript."), 404
    data = path.read_bytes()
    return jsonify(
        filename=path.name,
        content=data.decode("utf-8", errors="replace"),
        line_endings=ending_counts(data),
    )


def ending_counts(data: bytes) -> dict[str, int]:
    """Count CRLF, bare LF, and bare CR line endings in transcript bytes."""
    crlf = data.count(b"\r\n")
    return {
        "crlf": crlf,
        "bare_lf": data.count(b"\n") - crlf,
        "bare_cr": data.count(b"\r") - crlf,
    }


def obtain_transcript():
    """Read transcript bytes from the selected input source."""
    mode = request.form.get("source", "")
    if mode == "sample":
        sample_id = request.form.get("sample_id", "")
        path = get_sample_path(sample_id)
        if path is None:
            return None, None, "Select a valid sample transcript."
        return path.read_bytes(), path.name, None

    if mode == "upload":
        file = request.files.get("transcript")
        if not file or not file.filename:
            return None, None, "Select a .txt transcript to upload."
        filename = file.filename.replace("\\", "/").split("/")[-1]
        if not filename.lower().endswith(".txt"):
            return None, None, "Only .txt transcript files are supported."
        contents = file.read(MAX_TRANSCRIPT_BYTES + 1)
        if not contents:
            return None, None, "The uploaded transcript is empty."
        return contents, filename, None

    if mode == "paste":
        contents = request.form.get("transcript_text", "")
        if not contents.strip():
            return None, None, "Paste an SMTP transcript first."
        if request.form.get("line_endings", "crlf") == "crlf":
            contents = (
                contents.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\r\n")
            )
        return contents.encode("utf-8"), "pasted_transcript.txt", None

    return None, None, "Select upload, paste, or sample input."


@app.post("/api/analyze")
def analyze_transcript():
    """Validate the submitted transcript and return analysis details."""
    data, filename, error = obtain_transcript()

    if error:
        return jsonify(error=error), 400

    if len(data) > MAX_TRANSCRIPT_BYTES:
        return jsonify(error="Transcript exceeds the 1 MiB limit."), 413

    result = analyze_bytes(data, source=filename)
    payload = result.as_dict()
    physical_lines = sum(1 for _ in iter_wire_lines(data))
    evaluated_lines = result.anomaly.line if result.anomaly else physical_lines

    return jsonify(
        analysis=payload,
        metrics={
            "transitions": len(result.trace),
            "physical_lines": physical_lines,
            "evaluated_lines": evaluated_lines,
            "data_bytes_scanned": getattr(result, "eod_total", None),
            "eod_displayed": len(payload["eod_trace"]),
            "line_endings": ending_counts(data),
        },
        transcript=data.decode("utf-8", errors="replace"),
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
