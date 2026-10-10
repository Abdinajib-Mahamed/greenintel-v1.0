"""Synthetic weather ONLY for automated tests; never used as an app fallback."""
from datetime import datetime, timezone
from weather_service import normalize_forecast


def payload_fixture(now=None, temperature=20, humidity=98, precipitation=0):
    now = int(datetime.now(timezone.utc).timestamp()) if now is None else now
    base = (now // 3600) * 3600
    return {
        'timezone': 'Africa/Mogadishu', 'utc_offset_seconds': 10800,
        'hourly_units': {'temperature_2m': '°C', 'relative_humidity_2m': '%',
                         'precipitation': 'mm', 'precipitation_probability': '%'},
        'current_units': {'temperature_2m': '°C', 'relative_humidity_2m': '%', 'precipitation': 'mm'},
        'current': {'time': now, 'interval': 900, 'temperature_2m': temperature,
                    'relative_humidity_2m': humidity, 'precipitation': precipitation},
        'hourly': {'time': [base + i * 3600 for i in range(100)],
                   'temperature_2m': [temperature] * 100,
                   'relative_humidity_2m': [humidity] * 100,
                   'precipitation': [precipitation] * 100,
                   'precipitation_probability': [30] * 100},
    }


def forecast_fixture(**kwargs):
    return normalize_forecast(payload_fixture(**kwargs), 9.56, 44.06, now=kwargs.get('now'))
