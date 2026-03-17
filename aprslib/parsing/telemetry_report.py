import re
from aprslib.exceptions import ParseError

__all__ = ['parse_telemetry_report']

TELEM_RE = re.compile(
    r"^#(\d{1,3}|MIC),(\d{1,3}),(\d{1,3}),(\d{1,3}),(\d{1,3}),(\d{1,3}),([01]{8})(.*)?$"
)


def parse_telemetry_report(body):
    match = TELEM_RE.match(body)
    if not match:
        raise ParseError("invalid telemetry report format")

    seq_raw, a1, a2, a3, a4, a5, bits, comment = match.groups()

    seq = seq_raw if seq_raw == 'MIC' else int(seq_raw)

    analog_values = []
    for raw in (a1, a2, a3, a4, a5):
        val = int(raw)
        if val > 255:
            raise ParseError("analog value out of range 0-255: %d" % val)
        analog_values.append(val)

    return ('', {
        'format': 'telemetry-report',
        'seq': seq,
        'analog_values': analog_values,
        'digital_bits': bits,
        'comment': (comment or '').strip(),
    })
