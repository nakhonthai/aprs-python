import logging
import re
from aprslib import base91
from aprslib.exceptions import ParseError
from aprslib.parsing import logger
from aprslib.parsing.common import parse_timestamp, parse_comment, parse_data_extentions
from aprslib.parsing.weather import parse_weather_data, wind_multiplier, apply_weather_destination_rules

__all__ = [
        'parse_position',
        'parse_compressed',
        'parse_normal',
        ]

def parse_position(packet_type, body, tocall=None):
    parsed = {}

    if packet_type not in '!=/@;)':
        _, body = body.split('!', 1)
        packet_type = '!'

    # Object report: ;NNNNNNNNN*DDHHMMzLAT/LON  (name is exactly 9 chars)
    if packet_type == ';':
        logger.debug("Attempting to parse object report format")
        match = re.match(r"^([\x20-\x7e]{9})(\*|_)", body)
        if match:
            parsed.update({
                'object_name': match.group(1).strip(),
                'alive': match.group(2) == '*',
            })
            body = body[10:]
        else:
            raise ParseError("invalid object format")

    # Item report: )NAME!LAT/LON  (name is 3-9 chars, no timestamp)
    elif packet_type == ')':
        logger.debug("Attempting to parse item report format")
        # item name: printable ASCII except '!' (\x21) and '_' (\x5f) which are used as flags
        match = re.match(r"^([\x20\x22-\x5e\x60-\x7e]{3,9})([!_])", body)
        if match:
            parsed.update({
                'item_name': match.group(1),
                'alive': match.group(2) == '!',
            })
            body = body[len(match.group(1)) + 1:]
        else:
            raise ParseError("invalid item format")

    # Regular position reports
    else:
        parsed.update({"messagecapable": packet_type in '@='})

    # decode timestamp — objects have timestamps, items do NOT
    if packet_type in "/@;":
        body, result = parse_timestamp(body, packet_type)
        parsed.update(result)

    if len(body) == 0 and 'timestamp' in parsed:
        raise ParseError("invalid position report format")

    # decode body
    body, result = parse_compressed(body)
    parsed.update(result)

    if len(result) > 0:
        logger.debug("Parsed as compressed position report")
    else:
        body, result = parse_normal(body)
        parsed.update(result)

        if len(result) > 0:
            logger.debug("Parsed as normal position report")
        else:
            raise ParseError("invalid format")

    # check comment for weather information
    # Page 62 of the spec
    if parsed['symbol'] == '_':
        # For weather stations the CS field holds wind direction and wind
        # speed in knots in the form ddd/sss (page 92 of the spec).
        # Keep zero values (000) as valid wind data, while "..." means no
        # value was sent and must not be reported.
        wind_match = re.match(r"^([0-9 \.]{3})/([0-9 \.]{3})", body)
        wind_direction = None
        wind_speed = None
        if wind_match:
            if wind_match.group(1).isdigit():
                wind_direction = int(wind_match.group(1))
            if wind_match.group(2).isdigit():
                wind_speed = int(wind_match.group(2)) * wind_multiplier

        # attempt to parse winddir/speed
        # Page 92 of the spec
        body, result = parse_data_extentions(body)
        parsed.update(result)

        logger.debug("Attempting to parse weather report from comment")
        body, result = parse_weather_data(body)
        if wind_direction is not None and 'wind_direction' not in result:
            result['wind_direction'] = wind_direction
        if wind_speed is not None and 'wind_speed' not in result:
            result['wind_speed'] = wind_speed
        result = apply_weather_destination_rules(result, tocall)
        if not result:
            # A packet using the weather station symbol (_ / WX) must carry
            # weather data. If no weather information was found, this is not
            # a valid weather report and the packet has to fail parsing.
            raise ParseError("weather station symbol without weather data")
        parsed.update({
            'comment': body.strip(' '),
            'weather': result,
        })
    else:
        # decode comment
        parse_comment(body, parsed)

    # set format for object / item
    if packet_type == ';':
        parsed.update({
            'object_format': parsed['format'],
            'format': 'object',
        })
    elif packet_type == ')':
        parsed.update({
            'object_format': parsed['format'],
            'format': 'item',
        })

    return ('', parsed)

def parse_compressed(body):
    parsed = {}

    if re.match(r"^[\/\\A-Za-j][!-|]{8}[!-{}][ -|]{3}", body):
        logger.debug("Attempting to parse as compressed position report")

        if len(body) < 13:
            raise ParseError("Invalid compressed packet (less than 13 characters)")

        parsed.update({'format': 'compressed'})

        compressed = body[:13]
        body = body[13:]

        symbol_table = compressed[0]
        symbol = compressed[9]

        try:
            latitude = 90 - (base91.to_decimal(compressed[1:5]) / 380926.0)
            longitude = -180 + (base91.to_decimal(compressed[5:9]) / 190463.0)
        except ValueError:
            raise ParseError("invalid characters in latitude/longitude encoding")

        # parse csT

        # converts the relevant characters from base91
        c1, s1, ctype = [ord(x) - 33 for x in compressed[10:13]]

        if c1 == -1:
            parsed.update({'gpsfixstatus': 1 if ctype & 0x20 == 0x20 else 0})

        if -1 in [c1, s1]:
            pass
        elif ctype & 0x18 == 0x10:
            parsed.update({'altitude': (1.002 ** (c1 * 91 + s1)) * 0.3048})
        elif c1 >= 0 and c1 <= 89:
            parsed.update({'course': 360 if c1 == 0 else c1 * 4})
            parsed.update({'speed': (1.08 ** s1 - 1) * 1.852})  # mul = convert knts to kmh
        elif c1 == 90:
            parsed.update({'radiorange': (2 * 1.08 ** s1) * 1.609344})  # mul = convert mph to kmh

        parsed.update({
            'symbol': symbol,
            'symbol_table': symbol_table,
            'latitude': latitude,
            'longitude': longitude,
            })

    return (body, parsed)


def parse_normal(body):
    parsed = {}

    match = re.findall(r"^(\d{2})([0-9 ]{2}\.[0-9 ]{2})([NnSs])([\/\\0-9A-Z])"
                       r"(\d{3})([0-9 ]{2}\.[0-9 ]{2})([EeWw])([\x21-\x7e])(.*)$", body)

    if match:
        parsed.update({'format': 'uncompressed'})

        (
            lat_deg,
            lat_min,
            lat_dir,
            symbol_table,
            lon_deg,
            lon_min,
            lon_dir,
            symbol,
            body
        ) = match[0]

        # position ambiguity
        posambiguity = lat_min.count(' ')

        if posambiguity != lon_min.count(' '):
            raise ParseError("latitude and longitude ambiguity mismatch")

        parsed.update({'posambiguity': posambiguity})

        # we center the position inside the ambiguity box
        if posambiguity >= 4:
            lat_min = "30"
            lon_min = "30"
        else:
            lat_min = lat_min.replace(' ', '5', 1)
            lon_min = lon_min.replace(' ', '5', 1)

        # validate longitude and latitude

        if int(lat_deg) > 89 or int(lat_deg) < 0:
            raise ParseError("latitude is out of range (0-90 degrees)")
        if int(lon_deg) > 179 or int(lon_deg) < 0:
            raise ParseError("longitude is out of range (0-180 degrees)")
        """
        f float(lat_min) >= 60:
            raise ParseError("latitude minutes are out of range (0-60)")
        if float(lon_min) >= 60:
            raise ParseError("longitude minutes are out of range (0-60)")

        The above is commented out intentionally
        apparently aprs.fi doesn't bound check minutes
        and there are actual packets that have >60min
        i don't even know why that's the case
        """

        # convert coordinates from DDMM.MM to decimal
        latitude = int(lat_deg) + (float(lat_min) / 60.0)
        longitude = int(lon_deg) + (float(lon_min) / 60.0)

        latitude *= -1 if lat_dir in 'Ss' else 1
        longitude *= -1 if lon_dir in 'Ww' else 1

        parsed.update({
            'symbol': symbol,
            'symbol_table': symbol_table,
            'latitude': latitude,
            'longitude': longitude,
            })

    return (body, parsed)


