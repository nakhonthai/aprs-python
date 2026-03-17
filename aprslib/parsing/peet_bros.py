import re
from aprslib.exceptions import ParseError

__all__ = ['parse_peet_bros_raw', 'parse_peet_bros_complete']

# Peet Bros Ultimeter 2000 hex-encoded weather
# wind speed multiplier (mph to m/s), consistent with weather.py
wind_multiplier = 0.44704

# Field layout (each field = 2 hex chars = 1 byte):
# 00-01  wind_speed   0.1 mph/count
# 02-03  wind_dir     (val/255.0)*360 degrees
# 04-05  wind_gust    0.1 mph/count
# 06-07  temp_hi      high byte of signed 16-bit outdoor temp
# 08-09  temp_lo      low byte; combined °F = signed16(hi,lo) * 0.1 → °C
# 10-11  rain_count   tip counter
# 12-13  pressure_hi  high byte of 16-bit pressure (0.1 inHg → hPa)
# 14-15  temp_in      signed 8-bit, 0.1°F → °C
# 16-17  rain_rate    tips/minute
# (Complete record only)
# 18-19  pressure_lo  low byte of pressure
# 20-21  humidity     percent (unsigned)

PEET_HEX_RE = re.compile(r"^([0-9A-Fa-f]{2})+")


def _signed16(high, low):
    raw = (high << 8) | low
    if raw >= 0x8000:
        raw -= 0x10000
    return raw


def _signed8(raw):
    if raw >= 0x80:
        raw -= 0x100
    return raw


def _peet_wind(raw):
    return round(raw * 0.1 * wind_multiplier, 4)


def _peet_wind_dir(raw):
    return round((raw / 255.0) * 360.0, 1)


def _peet_temp(fahrenheit_tenths):
    temp_f = fahrenheit_tenths * 0.1
    return round((temp_f - 32.0) / 1.8, 2)


def _peet_pressure(raw):
    return round(raw * 0.1 * 33.8639, 2)


def _parse_peet_fields(body):
    """Parse common Peet Bros hex fields from body string.
    Returns a weather dict and the number of hex chars consumed."""
    pairs = [body[i:i+2] for i in range(0, len(body), 2) if len(body[i:i+2]) == 2]
    # Validate all are hex
    try:
        ints = [int(p, 16) for p in pairs]
    except ValueError:
        raise ParseError("invalid Peet Bros hex data")

    weather = {}
    n = len(ints)

    if n >= 1:
        weather['wind_speed'] = _peet_wind(ints[0])
    if n >= 2:
        weather['wind_direction'] = _peet_wind_dir(ints[1])
    if n >= 3:
        weather['wind_gust'] = _peet_wind(ints[2])
    if n >= 5:
        temp_f_tenths = _signed16(ints[3], ints[4])
        weather['temperature'] = _peet_temp(temp_f_tenths)
    if n >= 6:
        weather['rain_count'] = ints[5]
    if n >= 7:
        # pressure high byte only — store raw for now, combine with low byte if available
        pressure_hi = ints[6]
        pressure_lo = ints[9] if n >= 10 else 0
        weather['pressure'] = _peet_pressure((pressure_hi << 8) | pressure_lo)
    if n >= 8:
        weather['temperature_in'] = _peet_temp(_signed8(ints[7]) * 10)
    if n >= 9:
        weather['rain_rate'] = ints[8]

    return weather, n


def parse_peet_bros_raw(body):
    """Parse Peet Bros Ultimeter 2000 raw weather packet (type '#')."""
    if not body or not re.match(r"^[0-9A-Fa-f]+$", body.split()[0] if body.split() else ''):
        raise ParseError("invalid Peet Bros raw weather format")

    # Take only the leading hex characters
    hex_body = re.match(r"^([0-9A-Fa-f]+)", body)
    if not hex_body:
        raise ParseError("invalid Peet Bros raw weather format")

    hex_str = hex_body.group(1)
    # Must be even number of hex chars
    if len(hex_str) % 2 != 0:
        hex_str = hex_str[:-1]

    weather, _ = _parse_peet_fields(hex_str)

    return ('', {
        'format': 'peet-bros-raw',
        'weather': weather,
    })


def parse_peet_bros_complete(body):
    """Parse Peet Bros Ultimeter 2000 complete weather record (type '*')."""
    hex_body = re.match(r"^([0-9A-Fa-f]+)", body)
    if not hex_body:
        raise ParseError("invalid Peet Bros complete weather format")

    hex_str = hex_body.group(1)
    if len(hex_str) % 2 != 0:
        hex_str = hex_str[:-1]

    weather, n = _parse_peet_fields(hex_str)

    # Additional field for complete record: humidity at offset 10 (byte index 10)
    pairs = [hex_str[i:i+2] for i in range(0, len(hex_str), 2)]
    ints = [int(p, 16) for p in pairs]
    if n >= 11:
        weather['humidity'] = ints[10]

    return ('', {
        'format': 'peet-bros-complete',
        'weather': weather,
    })
