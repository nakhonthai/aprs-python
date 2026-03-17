import re
from aprslib.exceptions import ParseError
from aprslib.parsing.common import parse_timestamp

__all__ = [
        'parse_status',
        'parse_invalid',
        'parse_user_defined',
        'parse_maidenhead',
        'parse_capabilities',
        'parse_query',
        ]

# MAIDENHEAD LOCATOR BEACON
#
# [IO91SX/# Clive
# [IO91]text
MAIDEN_RE = re.compile(
    r"^([A-Ra-r]{2}[0-9]{2}[A-Xa-x]{0,2})"  # 4 or 6 char grid ([ already stripped)
    r"(?:/([\x21-\x7e]))?"                    # optional /symbol
    r"\]?(.*)?$"                              # optional ] then comment
)


def _maidenhead_to_latlon(grid):
    grid = grid.upper()
    lon = (ord(grid[0]) - ord('A')) * 20 - 180 + int(grid[2]) * 2
    lat = (ord(grid[1]) - ord('A')) * 10 - 90 + int(grid[3])
    if len(grid) == 6:
        lon += (ord(grid[4]) - ord('A')) * (2.0 / 24) + (1.0 / 24)
        lat += (ord(grid[5]) - ord('A')) * (1.0 / 24) + (0.5 / 24)
    else:
        lon += 1.0
        lat += 0.5
    return lat, lon


def parse_maidenhead(body):
    match = MAIDEN_RE.match(body)
    if not match:
        raise ParseError("invalid maidenhead locator format")

    grid, symbol, comment = match.groups()
    lat, lon = _maidenhead_to_latlon(grid)

    return ('', {
        'format': 'maidenhead',
        'grid': grid.upper(),
        'latitude': round(lat, 6),
        'longitude': round(lon, 6),
        'symbol': symbol,
        'symbol_table': '/' if symbol else None,
        'comment': (comment or '').strip(),
    })


# STATION CAPABILITIES
#
# <IGATE,MSG_CNT=43,LOC_CNT=15
CAP_TOKEN_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)(?:=([^\s,]*))?")


def parse_capabilities(body):
    caps = {}
    for key, value in CAP_TOKEN_RE.findall(body):
        caps[key.lower()] = value if value else None

    return ('', {
        'format': 'capabilities',
        'capabilities': caps,
    })


# GENERAL QUERY
#
# ?APRS?  (body arrives as "APRS?" since leading '?' was the packet_type char)
# ?WX?
QUERY_RE = re.compile(r"^([A-Za-z?]{1,9})\?(.*)$")


def parse_query(body):
    match = QUERY_RE.match(body)
    if not match:
        raise ParseError("invalid general query format")

    query_type, comment = match.groups()

    return ('', {
        'format': 'query',
        'query_type': query_type.upper(),
        'comment': comment.strip(),
    })


# STATUS PACKET
#
# >DDHHMMzComments
# >Comments
def parse_status(packet_type, body):
    body, result = parse_timestamp(body, packet_type)

    result.update({
        'format': 'status',
        'status': body.strip(' ')
        })

    return (body, result)


# INVALID
#
# ,.........................
def parse_invalid(body):
    return ('', {
        'format': 'invalid',
        'body': body
        })


# USER DEFINED
#
# {A1................
# {{.................
def parse_user_defined(body):
    return ('', {
        'format': 'user-defined',
        'id': body[0],
        'type': body[1],
        'body': body[2:],
        })
