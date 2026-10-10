"""No-key Open-Meteo forecasts for explicitly selected city coordinates."""
from dataclasses import dataclass
from datetime import datetime, timezone
import math
import requests

API_URL = 'https://api.open-meteo.com/v1/forecast'
FIELDS = ('temperature_2m', 'relative_humidity_2m', 'precipitation', 'precipitation_probability')
UNITS = ('°C', '%', 'mm', '%')


class WeatherUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class Hour:
    # Timestamp ends the precipitation interval; T/RH are endpoint samples.
    end: int
    temperature: float | None
    humidity: float | None
    precipitation: float | None
    probability: float | None = None


@dataclass(frozen=True)
class Forecast:
    latitude: float
    longitude: float
    fetched_at: int
    start: int
    utc_offset: int
    timezone_name: str
    hours: tuple[Hour, ...]
    current: Hour | None
    current_interval: int | None


def _number(value, minimum, maximum):
    # Missing, non-finite and physically invalid readings stay unknown, never zero.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and minimum <= value <= maximum else None


def _values(values):
    return (_number(values[0], -100, 70), _number(values[1], 0, 100),
            _number(values[2], 0, 1000), _number(values[3], 0, 100))


def normalize_forecast(payload, latitude, longitude, now=None):
    """Validate units/time axes, retain missing values and create 72 explicit slots."""
    now = int(datetime.now(timezone.utc).timestamp()) if now is None else int(now)
    try:
        if not isinstance(payload, dict) or payload.get('error'):
            raise ValueError('API error')
        hourly = payload['hourly']
        times = hourly['time']
        if (not isinstance(times, list) or not times
                or any(isinstance(t, bool) or not isinstance(t, int) or t % 3600 for t in times)
                or any(b <= a for a, b in zip(times, times[1:]))):
            raise ValueError('Invalid hourly timestamps')
        columns = []
        for field, unit in zip(FIELDS, UNITS):
            column = hourly.get(field)
            if column is None:
                column = [None] * len(times)
            elif (not isinstance(column, list) or len(column) != len(times)
                  or payload.get('hourly_units', {}).get(field) != unit):
                raise ValueError('Invalid hourly units/array lengths')
            columns.append(column)
        offset = payload['utc_offset_seconds']
        if isinstance(offset, bool) or not isinstance(offset, int) or not -43200 <= offset <= 50400:
            raise ValueError('Invalid timezone offset')
        start = math.ceil(now / 3600) * 3600
        rows = {t: Hour(t, *_values([col[i] for col in columns])) for i, t in enumerate(times)}
        # At least 24 forecast timestamps are needed to call this a usable forecast.
        if sum(start < t <= start + 72 * 3600 for t in times) < 24:
            raise ValueError('Insufficient or stale forecast coverage')
        hours = tuple(rows.get(t, Hour(t, None, None, None))
                      for t in range(start + 3600, start + 73 * 3600, 3600))
        if not any(h.temperature is not None or h.humidity is not None or h.precipitation is not None
                   for h in hours):
            raise ValueError('No usable forecast values')
        current = None
        interval = None
        raw = payload.get('current') or {}
        stamp = raw.get('time')
        # Freshness tolerance is an engineering policy, not an agronomic threshold.
        if (isinstance(stamp, int) and not isinstance(stamp, bool)
                and now - 7200 <= stamp <= now + 900
                and all(payload.get('current_units', {}).get(f) == u
                        for f, u in zip(FIELDS[:3], UNITS[:3]))):
            current = Hour(stamp, *_values([raw.get(f) for f in FIELDS]))
            raw_interval = raw.get('interval')
            if isinstance(raw_interval, int) and not isinstance(raw_interval, bool) and 0 < raw_interval <= 3600:
                interval = raw_interval
        return Forecast(latitude, longitude, now, start, offset,
                        str(payload.get('timezone', 'local time')), hours, current, interval)
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError) as exc:
        raise WeatherUnavailable('Live weather unavailable: invalid, stale or incomplete API response.') from exc


def fetch_weather(latitude, longitude, now=None):
    """No device location, secrets, sample values or stale-on-error fallback."""
    if _number(latitude, -90, 90) is None or _number(longitude, -180, 180) is None:
        raise WeatherUnavailable('Live weather unavailable: select a city with known coordinates.')
    params = {
        'latitude': latitude, 'longitude': longitude,
        'current': ','.join(FIELDS[:3]), 'hourly': ','.join(FIELDS),
        'forecast_days': 5, 'timezone': 'auto', 'timeformat': 'unixtime',
        'temperature_unit': 'celsius', 'precipitation_unit': 'mm',
    }
    try:
        response = requests.get(API_URL, params=params, timeout=(5, 15))
        response.raise_for_status()
        return normalize_forecast(response.json(), latitude, longitude, now=now)
    except (requests.RequestException, ValueError) as exc:
        raise WeatherUnavailable('Live weather unavailable: forecast service could not be reached.') from exc
