"""Local educational parser target."""

def parse_record(data: bytes, *, fixed: bool = True):
    """CFG1 + mode byte + count byte + count values (max 16)."""
    if len(data) < 6 or data[:4] != b"CFG1":
        raise ValueError("header")
    mode, count = data[4:6]
    values = data[6:]
    if count > 16 or len(values) != count:
        raise ValueError("length")
    if mode == ord("A"):
        if fixed and not count:
            raise ValueError("empty average")
        return sum(values) / count  # controlled defect if fixed=False
    if mode == ord("S"):
        return sum(values)
    if mode == ord("X"):
        result = 0
        for value in values:
            result ^= value
        return result
    raise ValueError("mode")


def check_record(data: bytes, *, fixed: bool = True):
    try:
        parse_record(data, fixed=fixed)
    except ValueError:
        pass


