from dataclasses import asdict, dataclass
from pathlib import Path

from .parser import (
    Event,
    EODTraceEntry,
    TranscriptParser,
    iter_wire_lines,
    split_ending,
)
from .smtp_dfa import SMTPDFA, STATE_NAMES, TRAP_STATE


@dataclass(frozen=True)
class TraceEntry:
    step: int
    line: int
    raw: str
    symbol: str
    from_state: str
    to_state: str


@dataclass(frozen=True)
class Anomaly:
    step: int
    line: int
    type: str
    previous_state: str
    received_symbol: str
    expected_symbols: tuple[str, ...]
    explanation: str


@dataclass(frozen=True)
class AnalysisResult:
    source: str
    status: str
    final_state: str
    trace: tuple[TraceEntry, ...]
    anomaly: Anomaly | None
    expected_at_eof: tuple[str, ...]

    eod_total: int = 0
    eod_trace: tuple[EODTraceEntry, ...] = ()

    def as_dict(self) -> dict:
        return asdict(self)


def anomaly_type(state: str, symbol: str) -> tuple[str, str]:
    if state == "q12":
        return (
            "Command After Session Close",
            "An input event arrived after the session had already closed.",
        )
    if state == "q8":
        return (
            "Message Anomaly",
            "The event arrived during DATA mode without a recognized CRLF . CRLF terminator.",
        )
    if symbol.startswith(("UNKNOWN_", "UNEXPECTED_", "MISMATCHED_", "INTERRUPTED_")):
        return (
            "Unmodeled or Unexpected Input",
            "The input is outside the commands/replies supported by this DFA.",
        )
    if state in {"q2", "q4", "q6", "q9", "q10", "q11", "q13", "q14"}:
        return (
            "Missing or Unexpected Server Reply",
            "The DFA expected the server's response before this event.",
        )
    return (
        "Out-of-Sequence Command",
        "The parsed symbol is not valid in the current DFA state.",
    )


def analyze_bytes(data: bytes, source: str = "<bytes>") -> AnalysisResult:
    parser = TranscriptParser()
    dfa = SMTPDFA()
    trace: list[TraceEntry] = []
    anomaly: Anomaly | None = None

    for line_number, line in enumerate(iter_wire_lines(data), start=1):
        events = parser.parse_line(line, line_number, dfa.state)
        for event in events:
            from_state = dfa.state
            expected = dfa.expected_symbols()
            to_state = dfa.step(event.symbol)
            entry = TraceEntry(
                len(trace) + 1,
                event.line,
                event.raw,
                event.symbol,
                from_state,
                to_state,
            )
            trace.append(entry)

            if to_state == TRAP_STATE:
                kind, explanation = anomaly_type(from_state, event.symbol)
                anomaly = Anomaly(
                    entry.step,
                    event.line,
                    kind,
                    from_state,
                    event.symbol,
                    expected,
                    explanation,
                )
                break

            if from_state == "q13" and to_state == "q8":
                # Actual newline after 354, not a fabricated CRLF.
                _, ending = split_ending(line)
                parser.begin_data(ending, line_number)
        if anomaly is not None:
            break

    final_status = dfa.status
    return AnalysisResult(
        source=source,
        status=final_status,
        final_state=dfa.state,
        trace=tuple(trace),
        anomaly=anomaly,
        expected_at_eof=(
            dfa.expected_symbols() if final_status == "INCOMPLETE" else ()
        ),
        eod_total=parser.eod_total,
        eod_trace=tuple(parser.eod_trace),
    )


def analyze_file(path: str | Path) -> AnalysisResult:
    file_path = Path(path)
    return analyze_bytes(file_path.read_bytes(), source=str(file_path))
