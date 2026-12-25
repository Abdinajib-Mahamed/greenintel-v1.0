"""Optional weather section; failures never block image results or Grad-CAM."""
from datetime import datetime, timedelta, timezone
import streamlit as st
import weather_service
from weather_risk import NAMES, assess_forecast
from translations import translate, WEATHER_UNAVAILABLE, WEATHER_REFERENCES, weather_reason


def t(text, **values):
    return translate(text, st.session_state.get('language', 'English'), **values)

ICONS = {'Low': '🟢', 'Moderate': '🟠', 'High': '🔴', 'Risk uncertain': '⚪'}
LABELS = ('Next 24 hours', '24–48 hours', '48–72 hours')


@st.cache_data(ttl=600, max_entries=32, show_spinner=False)
def get_weather(latitude, longitude):
    # Only successful fetches are cached; exceptions are not fake forecast values.
    return weather_service.fetch_weather(latitude, longitude)


def _value(value, suffix=''):
    return t('unavailable') if value is None else f'{value:g}{suffix}'


def _local(stamp, forecast):
    return datetime.fromtimestamp(stamp, timezone(timedelta(seconds=forecast.utc_offset))).strftime('%d %b %Y %H:%M')


def _period(forecast, day):
    start = forecast.start + day * 86400
    return f'{_local(start, forecast)} → {_local(start + 86400, forecast)} ({forecast.timezone_name})'


def _summary(hours):
    def bounds(attr, suffix):
        values = [getattr(h, attr) for h in hours]
        if not values or any(v is None for v in values):
            return t('incomplete')
        return f'{min(values):g}–{max(values):g}{suffix}'
    rain = [h.precipitation for h in hours]
    total = t('incomplete') if not rain or any(v is None for v in rain) else f'{sum(rain):.2f} mm'
    probabilities = [h.probability for h in hours if h.probability is not None]
    chance = f'{max(probabilities):g}%' if probabilities else t('unavailable')
    if 0 < len(probabilities) < len(hours):
        chance += t(' (partial data)')
    return t('Temperature {temperature} · RH {humidity} · Precipitation total {total} · Highest hourly rain probability {chance}',
             temperature=bounds('temperature', '°C'), humidity=bounds('humidity', '%'), total=total, chance=chance)


def render_weather(region, prediction=None):
    st.markdown('### ' + t('Weather ({city})', city=region['name']))
    try:
        return _render_weather(region, prediction)
    except Exception:
        # Intentionally isolated from prediction/Grad-CAM and WhatsApp rendering.
        # Never display raw HTTP errors, credentials or a static weather fallback.
        st.warning(t('Live weather unavailable'))
        st.info(t(WEATHER_UNAVAILABLE))
        st.caption(t('Risk uncertain — forecast weather could not be assessed. '
                   'Your image prediction, Grad-CAM and recommendations are unaffected. '
                   'Check your connection and try Predict again.'))
        return (t(WEATHER_UNAVAILABLE),)


def _render_weather(region, prediction):
    if region.get('lat') is None or region.get('lon') is None:
        st.warning(t('Live weather unavailable'))
        st.caption(t('Risk uncertain — choose a listed city. Custom has no configured coordinates; device location is not used.'))
        return (t('Risk uncertain — choose a listed city. Custom has no configured coordinates; device location is not used.'),)
    with st.spinner(t('Loading live city forecast...')):
        forecast = get_weather(region['lat'], region['lon'])
    now = datetime.now(timezone.utc).timestamp()
    if now - forecast.fetched_at > 900 or forecast.fetched_at > now + 60:
        raise weather_service.WeatherUnavailable('Stale cached forecast')
    current = forecast.current
    if current is not None:
        st.write(t('Current modeled conditions: {temperature} · RH {humidity}',
                   temperature=_value(current.temperature, '°C'), humidity=_value(current.humidity, '%')))
        interval = forecast.current_interval
        if interval is not None:
            st.write(t('Precipitation: {rain} (preceding {minutes} minutes)',
                       rain=_value(current.precipitation, ' mm'), minutes=f'{interval / 60:g}'))
        else:
            st.write(t('Current precipitation interval unavailable; see hourly forecast totals below.'))
        st.caption(t('Current conditions time: {time} ({zone}).', time=_local(current.end, forecast), zone=forecast.timezone_name))
    else:
        st.caption(t('Live current conditions unavailable; hourly forecast is shown below.'))
    st.caption(t('Selected city coordinates: {lat}, {lon}. Retrieved: {time}. Cache: up to 10 minutes.',
                 lat=f'{region["lat"]:g}', lon=f'{region["lon"]:g}', time=_local(forecast.fetched_at, forecast)))
    st.caption(t('Source: [Open-Meteo](https://open-meteo.com/) · '
               '[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). '
               'Weather-model estimates, not on-site measurements.'))
    st.markdown(t('#### Weather & Disease Risk'))
    st.caption(t('Forecast periods use full hourly intervals starting at the next whole hour. '
               'Temperature/RH samples approximate conditions during each hour.'))
    st.caption(t('Leaf moisture is a proxy, NOT measured leaf wetness: for Northern Corn Leaf Blight, '
               'forecast rain >0 mm or RH >95%; for Common Rust, RH >95% is a dew/moisture proxy. '
               'Gray Leaf Spot uses high RH directly. Irrigation and actual leaf moisture are unknown.'))
    st.caption(t('These Low/Moderate/High labels are transparent screening heuristics, not diagnostic '
               'certainty or a validated outbreak forecast. Low does not rule out disease.'))
    assessments = assess_forecast(forecast, prediction)
    # Return only visible text for optional narration; no second risk calculation.
    spoken = [t('Weather ({city})', city=region['name']),
              t('These Low/Moderate/High labels are transparent screening heuristics, not diagnostic '
                'certainty or a validated outbreak forecast. Low does not rule out disease.')]
    if prediction is None:
        st.write(t('**No image disease prediction**'))
        st.caption(t('General environmental pressure across the supported maize diseases. '
                   'This is not evidence that disease is currently present.'))
    elif prediction == 'Healthy':
        st.write(t('**Image prediction: Healthy**'))
        level = assessments[0]['level']
        st.write(t('**{icon} Environmental disease pressure: {level}** — next 24-hour window', icon=ICONS[level], level=t(level)))
        st.caption(t('Preventive weather favorability across Northern Corn Leaf Blight, Common Rust and '
                   'Gray Leaf Spot; not evidence that disease is currently present. '
                   'The summary uses the highest disease level; incomplete evidence may leave it uncertain.'))
    for col, label, day, assessment in zip(st.columns(3), LABELS, range(3), assessments):
        with col:
            level = assessment['level']
            st.markdown(f'**{t(label)}**')
            st.write(f'{ICONS[level]} ' + (t(level) if level == 'Risk uncertain'
                     else t('{level} weather favorability', level=t(level))))
            st.caption(_period(forecast, day))
            spoken.append(t(label) + ': ' + (t(level) if level == 'Risk uncertain'
                          else t('{level} weather favorability', level=t(level))) + '. ' + _period(forecast, day))
    for day, assessment in enumerate(assessments):
        # Details remain accessible for every period while keeping the UI compact.
        with st.expander(t('{period} — disease assessment and weather values', period=t(LABELS[day])), expanded=day == 0):
            st.caption(_period(forecast, day))
            st.write(_summary(forecast.hours[day * 24:(day + 1) * 24]))
            for risk in assessment['risks']:
                level = risk.level
                label = t(level) if level == 'Risk uncertain' else t('{level} weather favorability', level=t(level))
                st.markdown(f'**{ICONS[level]} {t(NAMES.get(risk.disease, risk.disease))} — {label}**')
                st.write(t('Reason: ') + weather_reason(risk, st.session_state.get('language', 'English')))
            st.caption(t('Consecutive sequences may include earlier hours of this forecast when they '
                       'continue into this period. Past observed leaf wetness is not available.'))
    with st.expander(t('How the screen works and agronomic references')):
        st.markdown(
            t(WEATHER_REFERENCES))
    return tuple(spoken)
