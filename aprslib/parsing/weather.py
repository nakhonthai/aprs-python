import re
from aprslib.exceptions import ParseError

__all__ = [
    'parse_weather',
    'parse_weather_data',
    ]

# constants
wind_multiplier = 0.44704
rain_multiplier = 0.254

# AESPG4 firmware reports 000/000g000 when no wind sensor data is available.
# Such values have to be interpreted as missing (.../...g...) instead of 0.
AESPG4_DESTINATION = 'AESPG4'


def apply_weather_destination_rules(weather, tocall):
    """Apply destination callsign specific rules to parsed weather data.

    For AESPG4 packets the wind values 000/000g000 mean that no wind data
    is available (same as .../...g...), so the wind fields are removed
    instead of being reported as zero.

    Args:
        weather (dict): Parsed weather dict (modified in place)
        tocall (str): Destination callsign of the packet

    Returns:
        dict: The weather dict
    """
    if not isinstance(weather, dict):
        return weather
    if str(tocall or '').upper() != AESPG4_DESTINATION:
        return weather
    if (weather.get('wind_direction') == 0
            and weather.get('wind_speed') == 0
            and weather.get('wind_gust') == 0):
        weather.pop('wind_direction', None)
        weather.pop('wind_speed', None)
        weather.pop('wind_gust', None)
    return weather

key_map = {
    # Standard APRS weather fields
    'g': 'wind_gust',
    'c': 'wind_direction',
    't': 'temperature',
    'S': 'wind_speed',
    'r': 'rain_1h',
    'p': 'rain_24h',
    'P': 'rain_since_midnight',
    'h': 'humidity',
    'b': 'pressure',
    'l': 'luminosity',
    'L': 'luminosity',
    's': 'snow',
    '#': 'rain_raw',
    # ESP32APRS extended fields (ESP32APRS_LoRa by HS5TQA)
    'm': 'soil_temp',        # Soil temperature (°C)
    'M': 'soil_moisture',    # Soil moisture (%VWC)
    'w': 'water_temp',       # Water temperature (°C)
    'W': 'water_tds',        # Water TDS (ppm)
    'v': 'water_level',      # Water level (mm)
    'd': 'pm25',             # Dust PM2.5 (μg/m³)
    'D': 'pm100',            # Dust PM10 (μg/m³)
    'x': 'co2',              # CO2 (ppm, 0–9999)
    'X': 'co2',              # CO2 (ppm ÷10, 10000–99990)
    'F': 'ch2o',             # Formaldehyde CH2O (μg/m³)
    'o': 'tvoc',             # TVOC (μg/m³)
    'u': 'uv',               # UV index
    'n': 'sound',            # Sound level (dB)
    'T': 'temperature',      # Temperature high-precision (°C), overwrites 't'
    'H': 'humidity',         # Humidity high-precision (%RH), overwrites 'h'
    'B': 'vbat',             # Battery voltage (V, ×100 encoded)
    'I': 'ibat',             # Battery current (mA, signed)
    'V': 'vsolar',           # Solar cell voltage (V, ×100 encoded)
}

val_map = {
    # Standard APRS
    'g': lambda x: int(x) * wind_multiplier,
    'c': lambda x: int(x),
    'S': lambda x: int(x) * wind_multiplier,
    't': lambda x: (float(x) - 32) / 1.8,
    'r': lambda x: int(x) * rain_multiplier,
    'p': lambda x: int(x) * rain_multiplier,
    'P': lambda x: int(x) * rain_multiplier,
    'h': lambda x: 100 if int(x) == 0 else int(x),
    'b': lambda x: float(x) / 10,
    'l': lambda x: int(x) + 1000,
    'L': lambda x: int(x),
    's': lambda x: float(x) * 25.4,
    '#': lambda x: int(x),
    # ESP32APRS extended fields
    'm': lambda x: (float(x) - 32) / 1.8,          # °F → °C
    'M': lambda x: float(x) / 10.0,                # ×10 → %VWC
    'w': lambda x: (float(x) - 32) / 1.8,          # °F → °C
    'W': lambda x: int(x),                          # ppm
    'v': lambda x: int(x),                          # mm
    'd': lambda x: int(x),                          # μg/m³
    'D': lambda x: int(x),                          # μg/m³
    'x': lambda x: int(x),                          # ppm
    'X': lambda x: int(x) * 10,                     # ÷10 encoded → ppm
    'F': lambda x: int(x),                          # μg/m³
    'o': lambda x: int(x),                          # μg/m³
    'u': lambda x: int(x),                          # UV index
    'n': lambda x: int(x),                          # dB
    'T': lambda x: (float(x) / 50.0 - 32) / 1.8,  # (°F×50) → °C
    'H': lambda x: float(x) / 10.0,                # ×10 → %RH
    'B': lambda x: int(x) / 100.0,                 # ×100 → V
    'I': lambda x: int(x),                         # signed mA
    'V': lambda x: int(x) / 100.0,                 # ×100 → V
}


def parse_weather_data(body):
    parsed = {}

    # parse weather data
    body = re.sub(r"^([0-9]{3})/([0-9]{3})", "c\\1s\\2", body)
    body = body.replace('s', 'S', 1)

    # match as many parameters from the start, rest is comment
    data = re.match(
        r"^("
        r"[cSgtrpPlLs#][0-9\-\. ]{3}"  # standard 3-char fields
        r"|h[0-9\. ]{2}"                # humidity 2-char
        r"|b[0-9\. ]{5}"               # pressure 5-char
        r"|[mwvdDn][0-9]{3}"           # soil/water/dust/sound 3-digit
        r"|[MW][0-9]{3}"               # soil_moisture, water_tds 3-digit
        r"|[xXFo][0-9]{4}"             # co2, ch2o, tvoc 4-digit
        r"|u[0-9]{2}"                  # UV index 2-digit
        r"|T-?[0-9]{3,4}"              # temperature high-precision
        r"|H[0-9]{3}"                  # humidity high-precision
        r"|B[0-9]{4}"                  # battery voltage (×100 V)
        r"|I-?[0-9]{4}"                # battery current (mA, signed)
        r"|V[0-9]{4}"                  # solar voltage (×100 V)
        r")+", body)

    if data:
        data = data.group()
        # split out data from comment
        body = body[len(data):]
        # parse all weather parameters
        data = re.findall(
            r"("
            r"[cSgtrpPlLs#]\d{3}"   # standard 3-digit
            r"|t-\d{2}"              # negative temperature (°F)
            r"|h\d{2}"               # humidity
            r"|b\d{5}"               # pressure
            r"|s\.\d{2}|s\d\.\d"    # snow decimal variants
            r"|[mwvdDn]\d{3}"        # soil/water/dust/sound 3-digit
            r"|[MW]\d{3}"            # soil_moisture, water_tds
            r"|[xXFo]\d{4}"          # co2, ch2o, tvoc 4-digit
            r"|u\d{2}"               # UV index
            r"|T-?\d{3,4}"           # temperature high-precision
            r"|H\d{3}"               # humidity high-precision
            r"|B\d{4}"               # battery voltage
            r"|I-?\d{4}"             # battery current
            r"|V\d{4}"               # solar voltage
            r")", data)
        data = map(lambda x: (key_map[x[0]], val_map[x[0]](x[1:])), data)
        parsed.update(dict(data))

    return (body, parsed)


def parse_weather(body, tocall=None):
    match = re.match(r"^(\d{8})c[\. \d]{3}s[\. \d]{3}g[\. \d]{3}t[\. \d]{3}", body)
    if not match:
        raise ParseError("invalid positionless weather report format")

    comment, weather = parse_weather_data(body[8:])
    weather = apply_weather_destination_rules(weather, tocall)
    if not weather:
        # Positionless weather reports (packet type '_') must contain at
        # least one weather value, otherwise the packet fails parsing.
        raise ParseError("positionless weather report without weather data")

    parsed = {
        'format': 'wx',
        'wx_raw_timestamp': match.group(1),
        'comment': comment.strip(' '),
        'weather': weather,
        }

    return ('', parsed)
