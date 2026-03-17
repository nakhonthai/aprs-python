import re
import logging
from functools import reduce
from operator import xor
from datetime import datetime

from aprslib.exceptions import ParseError

logger = logging.getLogger(__name__)

__all__ = ['parse_nmea']

NMEA_TYPE_RE = re.compile(r"^(GP[A-Z]{3}),(.*)\*([0-9A-Fa-f]{2})$", re.DOTALL)
NMEA_TYPE_NOCHK_RE = re.compile(r"^(GP[A-Z]{3}),(.*)$", re.DOTALL)

GPRMC_RE = re.compile(
    r"^(\d{6}(?:\.\d+)?),"   # 1: hhmmss[.ss] UTC
    r"([AV]),"                # 2: status A=active V=void
    r"(\d{4}\.\d+),"          # 3: lat ddmm.mmm
    r"([NS]),"                # 4: N/S
    r"(\d{5}\.\d+),"          # 5: lon dddmm.mmm
    r"([EW]),"                # 6: E/W
    r"(\d*\.?\d*),"           # 7: speed over ground (knots)
    r"(\d*\.?\d*),"           # 8: course over ground (degrees)
    r"(\d{6})"                # 9: date ddmmyy
)

GPGGA_RE = re.compile(
    r"^(\d{6}(?:\.\d+)?),"   # 1: hhmmss UTC
    r"(\d{4}\.\d+),"          # 2: lat
    r"([NS]),"                # 3: N/S
    r"(\d{5}\.\d+),"          # 4: lon
    r"([EW]),"                # 5: E/W
    r"([0-8]),"               # 6: fix quality
    r"(\d{2}),"               # 7: num satellites
    r"(\d*\.?\d*),"           # 8: HDOP
    r"(-?\d+\.?\d*),"         # 9: altitude in meters
    r"M"                      # altitude unit
)


def _nmea_checksum_valid(data, checksum):
    computed = reduce(xor, map(ord, data), 0)
    return computed == int(checksum, 16)


def _nmea_latlon(raw, direction):
    dot = raw.index('.')
    degrees = int(raw[:dot - 2])
    minutes = float(raw[dot - 2:])
    decimal = degrees + minutes / 60.0
    if direction in ('S', 'W'):
        decimal = -decimal
    return round(decimal, 6)


def _nmea_timestamp(timestr, datestr):
    try:
        dt = datetime.strptime(datestr + timestr[:6], "%d%m%y%H%M%S")
        epoch = datetime(1970, 1, 1)
        return int((dt - epoch).total_seconds())
    except (ValueError, TypeError):
        return None


def parse_nmea(body):
    # body = everything after the '$' packet type char
    # Try with checksum first
    match = NMEA_TYPE_RE.match(body)
    if match:
        nmea_type, fields, checksum = match.groups()
        if not _nmea_checksum_valid(nmea_type + ',' + fields, checksum):
            raise ParseError("NMEA checksum mismatch")
    else:
        # No checksum — parse liberally
        match = NMEA_TYPE_NOCHK_RE.match(body)
        if match:
            nmea_type, fields = match.groups()
            logger.debug("NMEA sentence has no checksum")
        else:
            return ('', {
                'format': 'nmea',
                'nmea_type': None,
                'comment': body,
            })

    parsed = {
        'format': 'nmea',
        'nmea_type': nmea_type,
    }

    if nmea_type == 'GPRMC':
        m = GPRMC_RE.match(fields)
        if m:
            timestr, status, lat_raw, lat_dir, lon_raw, lon_dir, speed_knots, course, datestr = m.groups()
            parsed.update({
                'latitude': _nmea_latlon(lat_raw, lat_dir),
                'longitude': _nmea_latlon(lon_raw, lon_dir),
                'speed': round(float(speed_knots) * 1.852, 3) if speed_knots else None,
                'course': float(course) if course else None,
                'timestamp': _nmea_timestamp(timestr, datestr),
                'status': status,
                'comment': '',
            })

    elif nmea_type == 'GPGGA':
        m = GPGGA_RE.match(fields)
        if m:
            timestr, lat_raw, lat_dir, lon_raw, lon_dir, fix_quality, num_sats, hdop, altitude = m.groups()
            parsed.update({
                'latitude': _nmea_latlon(lat_raw, lat_dir),
                'longitude': _nmea_latlon(lon_raw, lon_dir),
                'altitude': float(altitude),
                'fix_quality': int(fix_quality),
                'num_satellites': int(num_sats),
                'comment': '',
            })
    else:
        parsed['comment'] = fields

    return ('', parsed)
