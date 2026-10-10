"""Deterministic agronomic screen, API contract and optional UI regression tests."""
from dataclasses import replace
import unittest
from unittest.mock import Mock, patch
import requests
from weather_service import Hour, WeatherUnavailable, fetch_weather, normalize_forecast
from weather_risk import RULES, assess_window, assess_forecast
from weather_fixtures import payload_fixture, forecast_fixture

NOW = 1791331200  # Explicit UTC fixture; independent of machine clock.


def hours(temperature=20, humidity=98, precipitation=0):
    return [Hour(NOW + (i + 1) * 3600, temperature, humidity, precipitation, 30) for i in range(24)]


class RiskTests(unittest.TestCase):
    def test_low_moderate_high_for_each_disease(self):
        for disease, (lower, upper, required) in RULES.items():
            with self.subTest(disease=disease):
                rows = hours(temperature=(lower + upper) / 2, humidity=98)
                self.assertEqual(assess_window(rows, disease).level, 'High')
                rows = [replace(h, humidity=40) if i >= required - 1 else h for i, h in enumerate(rows)]
                risk = assess_window(rows, disease)
                self.assertEqual(risk.level, 'Moderate')
                self.assertEqual(risk.longest_run, required - 1)
                rows = [replace(h, humidity=40) for h in rows]
                self.assertEqual(assess_window(rows, disease).level, 'Low')

    def test_exact_published_durations(self):
        for disease, temperature, duration in [('Blight', 20, 7), ('Common Rust', 20, 6), ('Gray Leaf Spot', 28, 12)]:
            rows = [replace(h, humidity=40) if i >= duration else h
                    for i, h in enumerate(hours(temperature=temperature))]
            self.assertEqual(assess_window(rows, disease).level, 'High')
            rows[duration - 1] = replace(rows[duration - 1], humidity=40)
            self.assertEqual(assess_window(rows, disease).level, 'Moderate')

    def test_separate_episodes_are_not_summed(self):
        rows = [replace(h, humidity=98 if i % 2 else 40) for i, h in enumerate(hours(temperature=28))]
        risk = assess_window(rows, 'Gray Leaf Spot')
        self.assertEqual((risk.level, risk.favorable_hours, risk.longest_run), ('Moderate', 12, 1))

    def test_strict_humidity_and_temperature_boundaries(self):
        self.assertEqual(assess_window(hours(28, 90), 'Gray Leaf Spot').level, 'Low')
        self.assertEqual(assess_window(hours(28, 90.1), 'Gray Leaf Spot').level, 'High')
        self.assertEqual(assess_window(hours(20, 95), 'Common Rust').level, 'Low')
        self.assertEqual(assess_window(hours(20, 95.1), 'Common Rust').level, 'High')
        for disease, (lower, upper, _) in RULES.items():
            self.assertEqual(assess_window(hours(lower), disease).level, 'High')
            self.assertEqual(assess_window(hours(lower - .01), disease).level, 'Low')
            self.assertEqual(assess_window(hours(upper + .01), disease).level, 'Low')
            self.assertEqual(assess_window(hours(upper), disease).level,
                             'Low' if disease == 'Gray Leaf Spot' else 'High')

    def test_rust_heat_does_not_cancel_cool_night_episode(self):
        rows = [replace(h, temperature=29 if i >= 6 else 20) for i, h in enumerate(hours())]
        risk = assess_window(rows, 'Common Rust')
        self.assertEqual(risk.level, 'High')
        self.assertIn('suppress', risk.reason)
        self.assertEqual(assess_window(hours(29), 'Common Rust').level, 'Low')

    def test_rain_proxy_and_probability_are_distinct(self):
        self.assertEqual(assess_window(hours(20, 40, .01), 'Blight').level, 'High')
        self.assertEqual(assess_window(hours(20, 40, .01), 'Common Rust').level, 'Low')
        rows = [replace(h, probability=100) for h in hours(20, 40, 0)]
        self.assertEqual(assess_window(rows, 'Blight').level, 'Low')

    def test_missing_values_gaps_and_unavailable_are_uncertain(self):
        for field in ['temperature', 'humidity', 'precipitation']:
            rows = hours(); rows[5] = replace(rows[5], **{field: None})
            self.assertEqual(assess_window(rows, 'Blight').level, 'Risk uncertain')
        rows = hours(); rows[5] = replace(rows[5], end=rows[5].end + 3600)
        self.assertEqual(assess_window(rows, 'Blight').level, 'Risk uncertain')
        self.assertEqual(assess_window(hours()[:-1], 'Blight').level, 'Risk uncertain')
        self.assertEqual(assess_window(hours(), 'unknown').level, 'Risk uncertain')
        self.assertTrue(all(day['level'] == 'Risk uncertain' for day in assess_forecast(None, 'Healthy')))

    def test_rain_not_required_by_rust_or_gls(self):
        rows = [replace(h, precipitation=None) for h in hours()]
        self.assertEqual(assess_window(rows, 'Common Rust').level, 'High')
        rows = [replace(h, temperature=28) for h in rows]
        self.assertEqual(assess_window(rows, 'Gray Leaf Spot').level, 'High')

    def test_runs_continue_across_window_boundaries(self):
        f = forecast_fixture(now=NOW, humidity=40)
        rows = [replace(h, humidity=98) if 21 <= i < 28 else h for i, h in enumerate(f.hours)]
        results = assess_forecast(replace(f, hours=tuple(rows)), 'Blight')
        self.assertEqual(results[0]['level'], 'Moderate')
        self.assertEqual(results[1]['level'], 'High')
        self.assertEqual(results[1]['risks'][0].longest_run, 7)
        self.assertEqual(results[2]['level'], 'Low')

    def test_healthy_assesses_three_diseases_and_uncertainty(self):
        f = forecast_fixture(now=NOW)
        result = assess_forecast(f, 'Healthy')[0]
        self.assertEqual(len(result['risks']), 3)
        self.assertEqual(result['level'], 'High')
        f = forecast_fixture(now=NOW, humidity=40)
        self.assertEqual(assess_forecast(f, 'Healthy')[0]['level'], 'Low')
        rows = list(f.hours); rows[3] = replace(rows[3], precipitation=None)
        self.assertEqual(assess_forecast(replace(f, hours=tuple(rows)), 'Healthy')[0]['level'], 'Risk uncertain')


class WeatherServiceTests(unittest.TestCase):
    def test_city_coordinates_and_key_free_request(self):
        response = Mock(); response.json.return_value = payload_fixture(NOW)
        with patch('weather_service.requests.get', return_value=response) as request:
            f = fetch_weather(9.94, 43.18, now=NOW)
        params = request.call_args.kwargs['params']
        self.assertEqual((params['latitude'], params['longitude']), (9.94, 43.18))
        self.assertNotIn('apikey', params)
        self.assertEqual(params['forecast_days'], 5)
        self.assertEqual(len(f.hours), 72)
        self.assertEqual((f.latitude, f.longitude), (9.94, 43.18))
        self.assertEqual(f.hours[-1].end - f.start, 72 * 3600)
        self.assertEqual(f.current_interval, 900)

    def test_request_failure_has_no_static_fallback(self):
        for error in [requests.Timeout(), requests.ConnectionError(), requests.HTTPError(), ValueError()]:
            with patch('weather_service.requests.get', side_effect=error):
                with self.assertRaisesRegex(WeatherUnavailable, 'Live weather unavailable'):
                    fetch_weather(9.56, 44.06)
        with patch('weather_service.requests.get') as request:
            with self.assertRaises(WeatherUnavailable):
                fetch_weather(None, None)
            request.assert_not_called()

    def test_missing_probability_is_optional_and_missing_rh_unknown(self):
        payload = payload_fixture(NOW)
        del payload['hourly']['precipitation_probability']
        f = normalize_forecast(payload, 9.56, 44.06, NOW)
        self.assertTrue(all(h.probability is None for h in f.hours))
        self.assertEqual(assess_forecast(f, 'Common Rust')[0]['level'], 'High')
        del payload['hourly']['relative_humidity_2m']
        f = normalize_forecast(payload, 9.56, 44.06, NOW)
        self.assertEqual(assess_forecast(f, 'Common Rust')[0]['level'], 'Risk uncertain')

    def test_invalid_units_timestamps_and_shapes_are_rejected(self):
        for mode in ['units', 'duplicate', 'unsorted', 'length', 'empty', 'stale']:
            p = payload_fixture(NOW)
            if mode == 'units': p['hourly_units']['temperature_2m'] = '°F'
            if mode == 'duplicate': p['hourly']['time'][1] = p['hourly']['time'][0]
            if mode == 'unsorted': p['hourly']['time'].reverse()
            if mode == 'length': p['hourly']['temperature_2m'].pop()
            if mode == 'empty': p['hourly']['time'] = []
            with self.subTest(mode=mode), self.assertRaises(WeatherUnavailable):
                normalize_forecast(p, 9.56, 44.06, NOW + 10 * 86400 if mode == 'stale' else NOW)

    def test_null_nan_and_out_of_range_are_unknown(self):
        for value in [None, float('nan'), float('inf'), -1, 101, True, '98']:
            p = payload_fixture(NOW)
            p['hourly']['relative_humidity_2m'][1] = value
            f = normalize_forecast(p, 9.56, 44.06, NOW)
            self.assertIsNone(f.hours[0].humidity)
            self.assertEqual(assess_forecast(f, 'Common Rust')[0]['level'], 'Risk uncertain')

    def test_missing_timestamp_is_not_filled_with_dry_weather(self):
        p = payload_fixture(NOW)
        for array in p['hourly'].values(): array.pop(3)
        f = normalize_forecast(p, 9.56, 44.06, NOW)
        self.assertIsNone(f.hours[2].temperature)
        self.assertEqual(assess_forecast(f, 'Blight')[0]['level'], 'Risk uncertain')

    def test_next_full_hour_and_local_timezone(self):
        f = normalize_forecast(payload_fixture(NOW), 9.56, 44.06, NOW + 1500)
        self.assertEqual(f.start, NOW + 3600)
        self.assertEqual(f.hours[0].end, NOW + 7200)
        self.assertEqual(f.utc_offset, 10800)
        self.assertEqual(f.timezone_name, 'Africa/Mogadishu')

    def test_stale_current_is_not_presented_as_current(self):
        p = payload_fixture(NOW); p['current']['time'] = NOW - 86400
        f = normalize_forecast(p, 9.56, 44.06, NOW)
        self.assertIsNone(f.current)
        self.assertEqual(len(f.hours), 72)

    def test_cache_reuses_city_and_keeps_cities_separate(self):
        from weather_ui import get_weather
        get_weather.clear()
        with patch('weather_service.fetch_weather', return_value=forecast_fixture()) as fetch:
            get_weather(9.56, 44.06); get_weather(9.56, 44.06)
            get_weather(9.94, 43.18)
            self.assertEqual(fetch.call_count, 2)
        get_weather.clear()


class WeatherUITests(unittest.TestCase):
    SCRIPT = """from weather_ui import render_weather
render_weather({'name': 'Hargeisa', 'lat': 9.56, 'lon': 44.06}, 'Healthy')
"""

    def test_healthy_preventive_pressure_and_three_periods(self):
        from streamlit.testing.v1 import AppTest
        with patch('weather_ui.get_weather', return_value=forecast_fixture()):
            app = AppTest.from_string(self.SCRIPT).run()
        self.assertEqual(len(app.exception), 0)
        text = '\n'.join(x.value for x in app.markdown)
        captions = '\n'.join(x.value for x in app.caption)
        self.assertIn('Image prediction: Healthy', text)
        self.assertIn('Environmental disease pressure: High', text)
        self.assertIn('48–72 hours', text)
        for disease in ['Northern Corn Leaf Blight', 'Common Rust', 'Gray Leaf Spot']:
            self.assertIn(disease, text)
        self.assertIn('NOT measured leaf wetness', captions)
        self.assertIn('not evidence that disease is currently present', captions)
        self.assertNotIn('No immediate risk', text)

    def test_unavailable_custom_and_stale_weather(self):
        from streamlit.testing.v1 import AppTest
        for mode in ['unavailable', 'stale', 'custom']:
            f = forecast_fixture()
            if mode == 'stale': f = replace(f, fetched_at=f.fetched_at - 3600)
            script = self.SCRIPT.replace("'lat': 9.56, 'lon': 44.06", "'lat': None, 'lon': None") if mode == 'custom' else self.SCRIPT
            with patch('weather_ui.get_weather', return_value=f,
                       side_effect=WeatherUnavailable() if mode == 'unavailable' else None):
                app = AppTest.from_string(script).run()
            self.assertEqual(len(app.exception), 0)
            self.assertIn('Live weather unavailable', [w.value for w in app.warning])
            self.assertTrue(any('Risk uncertain' in c.value for c in app.caption))


if __name__ == '__main__':
    unittest.main()
