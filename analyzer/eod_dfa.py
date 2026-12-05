class EndOfDataDFA:

    TRANSITIONS = {
        "d0": {"CR": "d1", "LF": "d0", "DOT": "d0", "OTHER": "d0"},
        "d1": {"CR": "d1", "LF": "d2", "DOT": "d0", "OTHER": "d0"},
        "d2": {"CR": "d1", "LF": "d0", "DOT": "d3", "OTHER": "d0"},
        "d3": {"CR": "d4", "LF": "d0", "DOT": "d0", "OTHER": "d0"},
        "d4": {"CR": "d1", "LF": "d5", "DOT": "d0", "OTHER": "d0"},
        "d5": {"CR": "d5", "LF": "d5", "DOT": "d5", "OTHER": "d5"},
    }

    def __init__(self):
        self.state = "d0"

    @staticmethod
    def classify_byte(byte_val: int) -> str:
        if byte_val == 0x0D:
            return "CR"
        if byte_val == 0x0A:
            return "LF"
        if byte_val == 0x2E:
            return "DOT"
        return "OTHER"

    def prime_after_354(self, reply_ending: bytes = b"\r\n"):
        self.state = "d0"
        
        for byte_val in reply_ending:
            self.step(byte_val)
        #self.step(0x0D)  # -> d1
        #self.step(0x0A)  # -> d2

    def step(self, byte_val: int) -> str:
        symbol = self.classify_byte(byte_val)
        self.state = self.TRANSITIONS[self.state][symbol]
        return self.state

    def scan_stream(self, data: bytes) -> tuple[bool, int]:
        self.prime_after_354()
        for idx, b in enumerate(data):
            if self.step(b) == "d5":
                return True, idx + 1
        return False, -1
