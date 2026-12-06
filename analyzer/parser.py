from collections import deque
from dataclasses import dataclass
import re

from .eod_dfa import EndOfDataDFA

ROLE_PREFIX = re.compile(rb"^([CS])(?:[0-9]+)?:[ \t]?", re.IGNORECASE)
REPLY_PATTERN = re.compile(rb"^(\d{3})([ -])(.*)$")
REPLY_ONLY = re.compile(rb"^\d{3}$")

REPLY_250_BY_STATE = {
    "q2": "GREET_ACCEPTED",
    "q4": "SENDER_ACCEPTED",
    "q6": "RCPT_ACCEPTED",
    "q9": "MSG_ACCEPTED",
    "q10": "RSET_ACCEPTED",
}

@dataclass(frozen=True)
class Event:
    symbol: str
    line: int
    raw: str
    detail: str = ""
    
@dataclass(frozen=True)
class EODTraceEntry:
    index: int
    line: int
    byte_display: str
    byte_class: str
    from_state: str
    to_state: str
    priming: bool = False
    
def split_ending(line: bytes) -> tuple[bytes, bytes]:
    """Split line into content and ending, if any."""
    if line.endswith(b"\r\n"):
        return line[:-2], b"\r\n"
    if line.endswith(b"\n"):
        return line[:-1], b"\n"
    if line.endswith(b"\r"):
        return line[:-1], b"\r"
    return line, b""

def iter_wire_lines(data: bytes):
    start = 0
    i = 0
    while i < len(data):
        if data[i] == 0x0D: #CR
            i += 2 if i + 1 < len(data) and data[i + 1] == 0x0A else 1
            yield data[start:i]
            start = i
        elif data[i] == 0x0A: #LF
            i += 1
            yield data[start:i]
            start = i
        else:
            i += 1
    if start < len(data):
        yield data[start:]
        
def as_text(raw: bytes) -> str:
    """Convert a wire line to a string, replacing non-ASCII with U+FFFD."""
    return raw.decode("utf-8", errors="replace")

class TranscriptParser:
    """Parse a transcript of an SMTP session."""
    def __init__(self) -> None:
        self.end_dfa = EndOfDataDFA()
        self.pending_reply_code: bytes | None = None
        self.pending_reply_lines: int | None = None
        self.last_data_line_dot_candidate = False
        
        self.eod_total = 0
        self.eod_trace: deque[EODTraceEntry] = deque(maxlen=5000)
        
    def _step_eod(
        self,
        byte_val: int,
        line_no: int,
         priming: bool = False
    ) -> str:

        from_state = self.end_dfa.state
        byte_class = self.end_dfa.classify_byte(byte_val)

        to_state = self.end_dfa.step(byte_val)

        self.eod_total += 1

        self.eod_trace.append(
            EODTraceEntry(
                index=self.eod_total,
                line=line_no,
                byte_display=repr(bytes([byte_val]))[2:-1],
                byte_class=byte_class,
                from_state=from_state,
                to_state=to_state,
                priming=priming,
            )
        )

        return to_state
        
    def begin_data(self, reply_ending: bytes, line_no: int = 0) -> None:
        self.end_dfa.prime_after_354(b"")
        for byte_val in reply_ending:
            self._step_eod(
                byte_val,
                line_no,
                priming=True
            )
        self.last_data_line_dot_candidate = False

    @staticmethod
    def looks_like_reply(line: bytes) -> bool:
        """Return True if the line looks like a reply line."""
        return bool(REPLY_PATTERN.fullmatch(line) or REPLY_ONLY.fullmatch(line))
    
    def parse_line(self, line: bytes, line_no: int, current_state: str) -> list[Event]:
        """Parse a single line of the transcript, returning 0 or 1"""
        raw, ending = split_ending(line)
        prefixed = ROLE_PREFIX.match(raw)
        role = (prefixed.group(1).upper().decode("ascii") if prefixed else None)
        content = raw[prefixed.end():] if prefixed else raw
        stripped = content.strip()
        display = as_text(raw)
        
        if current_state == "q8" and role != "S":  # DATA state
            if (role is None and self.last_data_line_dot_candidate
                and self.looks_like_reply(stripped)):
                # This is a reply line that looks like a reply, but it is actually part of the message body.
                # We treat it as a message line, but we also need to check if it is the end of data.
                self.last_data_line_dot_candidate = False
                return self._parse_reply(stripped, line_no, current_state, display)
            
            self.last_data_line_dot_candidate = (stripped == b".")
            for byte_val in content + ending:
                if self._step_eod.step(byte_val, line_no) == "d5":
                    # This is the end of data. We will treat it as a message line, but we also need to check if it is the end of data.
                    self.last_data_line_dot_candidate = False
                    return [Event("END_OF_DATA", line_no, display, "Strict CRLF . CRLF recognized by the EOD DFA")]
            return [Event("MSG", line_no, display, "Message contents")]
        
        if role == "S" and not self.looks_like_reply(stripped):
            return [Event("UNEXPECTED_SERVER_LINE", line_no, display)]
        if role == "C" and self.looks_like_reply(stripped):
            return [Event("UNEXPECTED_CLIENT_REPLY", line_no, display)]
        
        if self.looks_like_reply(stripped):
            return self._parse_reply(stripped, line_no, current_state, display)
        
        if self.pending_reply_code is not None:
            self.pending_reply_code = None
            self.pending_reply_line = None
            return [Event("INTERRUPTED_MULTILINE_REPLY", line_no, display)]
        
        if not stripped:
            return [] #formatting whitespace outside the DATA phrase
        
        if re.fullmatch(rb"(?:EHLO|HELO)\s+\S+", stripped, re.I):
            symbol = "EHLO/HELO"
        elif re.fullmatch(rb"MAIL\s+FROM\s*:\s*\S+", stripped, re.I):
            symbol = "MAIL_FROM"
        elif re.fullmatch(rb"RCPT\s+TO\s*:\s*\S+", stripped, re.I):
            symbol = "RCPT_TO"
        elif stripped.upper() == b"STARTTLS":
            symbol = "STARTTLS"
        elif stripped.upper() == b"DATA":
            symbol = "DATA"
        elif stripped.upper() == b"RSET":
            symbol = "RSET"
        elif stripped.upper() == b"QUIT":
            symbol = "QUIT"
        else:
            symbol = "UNKNOWN_COMMAND"
        return [Event(symbol, line_no, display)]
        
    def _parse_reply(self, content: bytes, line_no: int, state: str,
                     display: str) -> list[Event]:
        match = REPLY_PATTERN.fullmatch(content)
        code, sep = (match.group(1), match.group(2)) if match else (content[:3], b" ")

        if self.pending_reply_code is not None:
            if code != self.pending_reply_code:
                self.pending_reply_code = None
                self.pending_reply_line = None
                return [Event("MISMATCHED_MULTILINE_REPLY", line_no, display)]
            if sep == b"-":
                return []  # continuation; no completed reply yet
            self.pending_reply_code = None
            self.pending_reply_line = None
        elif sep == b"-":
            self.pending_reply_code = code
            self.pending_reply_line = line_no
            return []
        
        if code == b"220":
            symbol = "TLS_READY" if state == "q14" else "SERVER_READY"
        elif code == b"250":
            # A reply in q8 indicates a server response before a valid
            # message terminator. The Main DFA must reject MSG_ACCEPTED.
            symbol = ("MSG_ACCEPTED" if state == "q8"
                      else REPLY_250_BY_STATE.get(state, "UNEXPECTED_RESPONSE_250"))
        elif code == b"354":
            symbol = "DATA_READY"
        elif code == b"221":
            symbol = "SESSION_CLOSED"
        else:
            symbol = f"UNEXPECTED_REPLY_{code.decode('ascii')}"
        return [Event(symbol, line_no, display, f"Server reply {code.decode('ascii')}")]
