"""SMTP Session DFA"""

INITIAL_STATE = "q0"
ACCEPTING_STATE = frozenset({"q12"})
TRAP_STATE = "qT"

STATE_NAMES = {
    "q0": "Connect",
    "q1": "Greeted",
    "q2": "GreetSent",
    "q3": "Ready",
    "q4": "MailSent",
    "q5": "SenderAccept",
    "q6": "RcptSent",
    "q7": "RcptAccept",
    "q8": "DataMode",
    "q9": "MsgSent",
    "q10": "ResetSent",
    "q11": "QuitSent",
    "q12": "Closed",
    "q13": "DataSent",
    "q14": "TlsSent",
    "qT": "Trap",
}

# Each omitted state/symbol pair transitions to qT.
_TRANSITIONS = {
    "q0": {"SERVER_READY": "q1"},
    "q1": {"EHLO/HELO": "q2", "QUIT": "q11"},
    "q2": {"GREET_ACCEPTED": "q3"},
    "q3": {
        "EHLO/HELO": "q2",
        "STARTTLS": "q14",
        "MAIL_FROM": "q4",
        "RSET": "q10",
        "QUIT": "q11",
    },
    "q4": {"SENDER_ACCEPTED": "q5"},
    "q5": {
        "EHLO/HELO": "q2",
        "RCPT_TO": "q6",
        "RSET": "q10",
        "QUIT": "q11",
    },
    "q6": {"RCPT_ACCEPTED": "q7"},
    "q7": {
        "EHLO/HELO": "q2",
        "RCPT_TO": "q6",
        "DATA": "q13",
        "RSET": "q10",
        "QUIT": "q11",
    },
    "q8": {"MSG": "q8", "END_OF_DATA": "q9"},
    "q9": {"MSG_ACCEPTED": "q3"},
    "q10": {"RSET_ACCEPTED": "q3"},
    "q11": {"SESSION_CLOSED": "q12"},
    "q12": {},
    "q13": {"DATA_READY": "q8"},
    "q14": {"TLS_READY": "q1"},
    "qT": {},
}

ALPHABET = frozenset(
    symbol for transitions in _TRANSITIONS.values() for symbol in transitions
)


class SMTPDFA:
    """Track one offline SMTP session."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        """Start a new session."""
        self.state = INITIAL_STATE

    def expected_symbols(self) -> tuple[str, ...]:
        """Return the tokens that can advance or loop at the current state."""
        return tuple(_TRANSITIONS[self.state])

    def step(self, symbol: str) -> str:
        """Consume one standardized token and return the new state."""
        self.state = _TRANSITIONS[self.state].get(symbol, TRAP_STATE)
        return self.state

    @property
    def status(self) -> str:
        """Return the session verdict if input ends at the current state."""
        if self.state == ACCEPTING_STATE:
            return "ACCEPTED"
        if self.state == TRAP_STATE:
            return "REJECTED"
        return "INCOMPLETE"

def transition(state: str, symbol: str) -> str:
    """Compatibility helper for the original main.py transition-based demo."""
    return _TRANSITIONS.get(state, {}).get(symbol, TRAP_STATE)