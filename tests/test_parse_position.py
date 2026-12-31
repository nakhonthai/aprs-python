import unittest
from datetime import datetime

from aprslib.exceptions import ParseError
from aprslib.parsing import parse_position

class ParsePositionDataExtAndWeather(unittest.TestCase):
    def setUp(self):
        self.maxDiff = None

    def timestamp_from_partial(self, day, hour, minute):
        now = datetime.now()
        corrected = now.replace(day=day, hour=hour, minute=minute, second=0, microsecond=0)
        return int((corrected - datetime(1970, 1, 1)).total_seconds())

    def test_position_packet_only_weather_valid(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_g000t066r000p000...dUII"
        expected = {
            'messagecapable': True,
            'raw_timestamp': '092345z',
            'timestamp': self.timestamp_from_partial(9, 23, 45),
            'format': 'uncompressed',
            'posambiguity': 0,
            'symbol': '_',
            'symbol_table': '/',
            'latitude': 49.05833333333333,
            'longitude': -72.02916666666667,
            'comment': '...dUII',
            'weather': {
                'wind_gust': 0.0,
                'temperature': 18.88888888888889,
                'rain_1h': 0.0,
                'rain_24h': 0.0
            }
        }

        _, result = parse_position(packet_type, packet)
        self.assertEqual(expected, result)

    def test_position_packet_data_ext_and_weather_valid(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_090/001g000t066r000p000...dUII"
        expected = {
            'messagecapable': True,
            'raw_timestamp': '092345z',
            'timestamp': self.timestamp_from_partial(9, 23, 45),
            'format': 'uncompressed',
            'posambiguity': 0,
            'symbol': '_',
            'symbol_table': '/',
            'latitude': 49.05833333333333,
            'longitude': -72.02916666666667,
            'course': 90,
            'speed': 1*1.852,
            'comment': '...dUII',
            'weather': {
                'wind_direction': 90,
                'wind_speed': 1*0.44704,
                'wind_gust': 0.0,
                'temperature': 18.88888888888889,
                'rain_1h': 0.0,
                'rain_24h': 0.0
            }
        }

        _, result = parse_position(packet_type, packet)
        self.assertEqual(expected, result)

    def test_position_packet_optional_speed(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_090/...g000t066r000p000...dUII"
        expected = {
            'messagecapable': True,
            'raw_timestamp': '092345z',
            'timestamp': self.timestamp_from_partial(9, 23, 45),
            'format': 'uncompressed',
            'posambiguity': 0,
            'symbol': '_',
            'symbol_table': '/',
            'latitude': 49.05833333333333,
            'longitude': -72.02916666666667,
            'course': 90,
            'comment': '...dUII',
            'weather': {
                'wind_direction': 90,
                'wind_gust': 0.0,
                'temperature': 18.88888888888889,
                'rain_1h': 0.0,
                'rain_24h': 0.0
            }
        }

        _, result = parse_position(packet_type, packet)
        self.assertEqual(expected, result)

    def test_position_packet_optional_course(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_   /001g000t066r000p000...dUII"
        expected = {
            'messagecapable': True,
            'raw_timestamp': '092345z',
            'timestamp': self.timestamp_from_partial(9, 23, 45),
            'format': 'uncompressed',
            'posambiguity': 0,
            'symbol': '_',
            'symbol_table': '/',
            'latitude': 49.05833333333333,
            'longitude': -72.02916666666667,
            'speed': 1*1.852,
            'comment': '...dUII',
            'weather': {
                'wind_speed': 1*0.44704,
                'wind_gust': 0.0,
                'temperature': 18.88888888888889,
                'rain_1h': 0.0,
                'rain_24h': 0.0
            }
        }

        _, result = parse_position(packet_type, packet)
        self.assertEqual(expected, result)

    def test_position_packet_optional_speed_and_course(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_.../...g000t066r000p000...dUII"
        expected = {
            'messagecapable': True,
            'raw_timestamp': '092345z',
            'timestamp': self.timestamp_from_partial(9, 23, 45),
            'format': 'uncompressed',
            'posambiguity': 0,
            'symbol': '_',
            'symbol_table': '/',
            'latitude': 49.05833333333333,
            'longitude': -72.02916666666667,
            'comment': '...dUII',
            'weather': {
                'wind_gust': 0.0,
                'temperature': 18.88888888888889,
                'rain_1h': 0.0,
                'rain_24h': 0.0
            }
        }

        _, result = parse_position(packet_type, packet)
        self.assertEqual(expected, result)
    def test_position_packet_optional_course(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_   /001g000t066r000p000...dUII"
        expected = {
            'messagecapable': True,
            'raw_timestamp': '092345z',
            'timestamp': self.timestamp_from_partial(9, 23, 45),
            'format': 'uncompressed',
            'posambiguity': 0,
            'symbol': '_',
            'symbol_table': '/',
            'latitude': 49.05833333333333,
            'longitude': -72.02916666666667,
            'speed': 1*1.852,
            'comment': '...dUII',
            'weather': {
                'wind_speed': 1*0.44704,
                'wind_gust': 0.0,
                'temperature': 18.88888888888889,
                'rain_1h': 0.0,
                'rain_24h': 0.0
            }
        }

        _, result = parse_position(packet_type, packet)
        self.assertEqual(expected, result)

    def test_position_packet_weather_wind_zero(self):
        packet_type = ';'
        packet = "NW0020   *310628z1553.67N/10005.77E_332/000g000t088r000p...P...h51b.....L746"
        _, result = parse_position(packet_type, packet)
        self.assertEqual(result['course'], 332)
        self.assertEqual(result['weather']['wind_direction'], 332)
        self.assertEqual(result['weather']['wind_speed'], 0.0)
        self.assertEqual(result['weather']['wind_gust'], 0.0)
        self.assertIn('wind_speed', result['weather'])
        self.assertIn('wind_gust', result['weather'])

    def test_position_packet_weather_wind_missing(self):
        packet_type = ';'
        packet = "NW0020   *310628z1553.67N/10005.77E_338/...g...t088r000p...P...h51b.....L746"
        _, result = parse_position(packet_type, packet)
        self.assertEqual(result['course'], 338)
        self.assertEqual(result['weather']['wind_direction'], 338)
        self.assertNotIn('wind_speed', result['weather'])
        self.assertNotIn('wind_gust', result['weather'])

    def test_position_packet_weather_symbol_without_weather_data(self):
        # Weather symbol (_) only allows weather data; a plain position
        # report must fail instead of producing an empty weather object.
        packet_type = '@'
        packet = "311157z1356.72N/10020.83E_Indy Igate   T=36\xb0 H=36%  P=1010"
        self.assertRaises(ParseError, parse_position, packet_type, packet)

    def test_position_packet_weather_symbol_with_partial_wind_only(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_090/001"
        _, result = parse_position(packet_type, packet)
        self.assertEqual(result['weather']['wind_direction'], 90)
        self.assertEqual(result['weather']['wind_speed'], 1 * 0.44704)

    def test_position_packet_weather_symbol_with_placeholder_only(self):
        packet_type = '@'
        packet = "092345z4903.50N/07201.75W_.../...g...t...r...p...P...h..b....."
        self.assertRaises(ParseError, parse_position, packet_type, packet)


if __name__ == '__main__':
    unittest.main()
