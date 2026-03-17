APRS library for Python from https://github.com/rossengeorgiev/aprs-python
~~~~~~~~~~~~~~~~~~~~~~~

A python library for dealing with APRS.
It can be used to interact with APRS-IS servers, sending and receiving.
Parsing functionality is included and supports the following packet formats:

- **Position reports** (``!``, ``=``, ``@``, ``/``, ``;``, ``)``) — compressed and uncompressed
- **Mic-E** (`` ` ``, ``'``) — compressed position for mobile units
- **Message** (``:``) — directed messages, bulletins, announcements, ACK/REJ
- **Status report** (``>``)
- **Positionless weather** (``_``)
- **Telemetry report** (``T``) — ``T#seq,a1,a2,a3,a4,a5,bits`` packets
- **Maidenhead locator beacon** (``[``) — grid square to lat/lon conversion
- **Station capabilities** (``<``) — IGATE and related capability advertisements
- **General query** (``?``) — APRS, WX, IGATE query packets
- **Raw GPS / NMEA** (``$``) — GPRMC and GPGGA sentences with checksum validation
- **Raw weather / Peet Bros** (``#``) — Ultimeter 2000 data-logging format
- **Complete weather / Peet Bros** (``*``) — Ultimeter 2000 complete record format
- **Third-party traffic** (``}``)
- **User-defined** (``{``)
- **Beacon** — fallback for common TOCALL patterns

See `the documentation <http://aprs-python.readthedocs.io/en/latest/>`_.

Installation
============

To install the latest dev version from the `Github repo <https://github.com/nakhonthai/aprs-python/>`_::

    pip install git+https://github.com/nakhonthai/aprs-python


Contribution
============

| Suggestions, issues and pull requests are welcome.
| Just visit the repository at https://github.com/rossengeorgiev/aprs-python
