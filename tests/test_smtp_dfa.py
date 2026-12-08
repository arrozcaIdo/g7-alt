import unittest
from analyzer.smtp_dfa import (
    ACCEPTING_STATE,
    ALPHABET,
    SMTPDFA,
    STATE_NAMES,
    TRAP_STATE,
    _TRANSITIONS,
    transition,
)


class SMTPDFATests(unittest.TestCase):
    def test_all_defined_table_edges_and_fallbacks(self):
        self.assertEqual(set(STATE_NAMES), set(_TRANSITIONS))
        self.assertEqual(len(STATE_NAMES), 16)
        for state, edges in _TRANSITIONS.items():
            for symbol, expected in edges.items():
                self.assertEqual(transition(state, symbol), expected)
            for symbol in ALPHABET - set(edges):
                self.assertEqual(transition(state, symbol), TRAP_STATE)

    def test_acceptance_membership_fix(self):
        dfa = SMTPDFA()
        self.assertEqual(ACCEPTING_STATE, frozenset({"q12"}))
        self.assertEqual(dfa.status, "INCOMPLETE")
        for symbol in [
            "SERVER_READY",
            "EHLO/HELO",
            "GREET_ACCEPTED",
            "QUIT",
            "SESSION_CLOSED",
        ]:
            dfa.step(symbol)
        self.assertEqual(dfa.state, "q12")
        self.assertEqual(dfa.status, "ACCEPTED")
        dfa.step("MAIL_FROM")
        self.assertEqual(dfa.status, "REJECTED")

    def test_expected_and_reset(self):
        dfa = SMTPDFA()
        self.assertEqual(dfa.expected_symbols(), ("SERVER_READY",))
        dfa.step("RCPT_TO")
        self.assertEqual(dfa.state, "qT")
        self.assertEqual(dfa.expected_symbols(), ())
        dfa.reset()
        self.assertEqual(dfa.state, "q0")
        self.assertEqual(dfa.status, "INCOMPLETE")

    def test_main_uses_class_step_and_demo_helper(self):
        dfa = SMTPDFA()
        self.assertEqual(dfa.step("SERVER_READY"), "q1")
        self.assertEqual(transition("q0", "SERVER_READY"), "q1")
