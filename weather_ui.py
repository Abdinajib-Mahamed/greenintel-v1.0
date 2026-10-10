"""Optional weather section; failures never block image results or Grad-CAM."""
from datetime import datetime, timedelta, timezone
import streamlit as st
import weather_service
from weather_risk import NAMES, assess_forecast

ICONS = {'Low': '🟢', 'Moderate': '🟠', 'High': '🔴', 'Risk uncertain': '⚪'}
LABELS = ('Next 24 hours', '24–48 hours', '48–72 hours')


@st.cache_data(ttl=600, max_entries=32, show_spinner=False)
def get_weather(latitude, longitude):
    # Only successful fetches are cached; exceptions are not fake forecast values.
    return weather_service.fetch_weather(latitude, longitude)


def _value(value, suffix=''):
    return 'unavailable' if value is None else f'{value:g}{suffix}'


def _local(stamp, forecast):
    return datetime.fromtimestamp(stamp, timezone(timedelta(seconds=forecast.utc_offset))).strftime('%d %b %Y %H:%M')


def _period(forecast, day):
    start = forecast.start + day * 86400
    return f'{_local(start, forecast)} → {_local(start + 86400, forecast)} ({forecast.timezone_name})'


def _summary(hours):
    def bounds(attr, suffix):
        values = [getattr(h, attr) for h in hours]
        if not values or any(v is None for v in values):
            return 'incomplete'
        return f'{min(values):g}–{max(values):g}{suffix}'
    rain = [h.precipitation for h in hours]
    total = 'incomplete' if not rain or any(v is None for v in rain) else f'{sum(rain):.2f} mm'
    probabilities = [h.probability for h in hours if h.probability is not None]
    chance = f'{max(probabilities):g}%' if probabilities else 'unavailable'
    if 0 < len(probabilities) < len(hours):
        chance += ' (partial data)'
    return (f'Temperature {bounds("temperature", "°C")} · RH {bounds("humidity", "%")} · '
            f'Precipitation total {total} · Highest hourly rain probability {chance}')


def render_weather(region, prediction=None):
    st.markdown(f'### Weather ({region["name"]})')
    try:
        _render_weather(region, prediction)
    except Exception:
        # Intentionally isolated from prediction/Grad-CAM and WhatsApp rendering.
        # Never display raw HTTP errors, credentials or a static weather fallback.
        st.warning('Live weather unavailable')
        st.caption('Risk uncertain — forecast weather could not be assessed. '
                   'Your image prediction, Grad-CAM and recommendations are unaffected. '
                   'Check your connection and try Predict again.')


def _render_weather(region, prediction):
    if region.get('lat') is None or region.get('lon') is None:
        st.warning('Live weather unavailable')
        st.caption('Risk uncertain — choose a listed city. Custom has no configured coordinates; device location is not used.')
        return
    with st.spinner('Loading live city forecast...'):
        forecast = get_weather(region['lat'], region['lon'])
    now = datetime.now(timezone.utc).timestamp()
    if now - forecast.fetched_at > 900 or forecast.fetched_at > now + 60:
        raise weather_service.WeatherUnavailable('Stale cached forecast')
    current = forecast.current
    if current is not None:
        st.write(f'Current modeled conditions: {_value(current.temperature, "°C")} · '
                 f'RH {_value(current.humidity, "%")}')
        interval = forecast.current_interval
        if interval is not None:
            st.write(f'Precipitation: {_value(current.precipitation, " mm")} '
                     f'(preceding {interval / 60:g} minutes)')
        else:
            st.write('Current precipitation interval unavailable; see hourly forecast totals below.')
        st.caption(f'Current conditions time: {_local(current.end, forecast)} ({forecast.timezone_name}).')
    else:
        st.caption('Live current conditions unavailable; hourly forecast is shown below.')
    st.caption(f'Selected city coordinates: {region["lat"]:g}, {region["lon"]:g}. '
               f'Retrieved: {_local(forecast.fetched_at, forecast)}. Cache: up to 10 minutes.')
    st.caption('Source: [Open-Meteo](https://open-meteo.com/) · '
               '[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). '
               'Weather-model estimates, not on-site measurements.')
    st.markdown('#### Weather & Disease Risk')
    st.caption('Forecast periods use full hourly intervals starting at the next whole hour. '
               'Temperature/RH samples approximate conditions during each hour.')
    st.caption('Leaf moisture is a proxy, NOT measured leaf wetness: for Northern Corn Leaf Blight, '
               'forecast rain >0 mm or RH >95%; for Common Rust, RH >95% is a dew/moisture proxy. '
               'Gray Leaf Spot uses high RH directly. Irrigation and actual leaf moisture are unknown.')
    st.caption('These Low/Moderate/High labels are transparent screening heuristics, not diagnostic '
               'certainty or a validated outbreak forecast. Low does not rule out disease.')
    assessments = assess_forecast(forecast, prediction)
    if prediction is None:
        st.write('**No image disease prediction**')
        st.caption('General environmental pressure across the supported maize diseases. '
                   'This is not evidence that disease is currently present.')
    elif prediction == 'Healthy':
        st.write('**Image prediction: Healthy**')
        level = assessments[0]['level']
        st.write(f'**{ICONS[level]} Environmental disease pressure: {level}** — next 24-hour window')
        st.caption('Preventive weather favorability across Northern Corn Leaf Blight, Common Rust and '
                   'Gray Leaf Spot; not evidence that disease is currently present. '
                   'The summary uses the highest disease level; incomplete evidence may leave it uncertain.')
    for col, label, day, assessment in zip(st.columns(3), LABELS, range(3), assessments):
        with col:
            level = assessment['level']
            st.markdown(f'**{label}**')
            st.write(f'{ICONS[level]} {level}' if level == 'Risk uncertain'
                     else f'{ICONS[level]} {level} weather favorability')
            st.caption(_period(forecast, day))
    for day, assessment in enumerate(assessments):
        # Details remain accessible for every period while keeping the UI compact.
        with st.expander(f'{LABELS[day]} — disease assessment and weather values', expanded=day == 0):
            st.caption(_period(forecast, day))
            st.write(_summary(forecast.hours[day * 24:(day + 1) * 24]))
            for risk in assessment['risks']:
                level = risk.level
                label = level if level == 'Risk uncertain' else f'{level} weather favorability'
                st.markdown(f'**{ICONS[level]} {NAMES.get(risk.disease, risk.disease)} — {label}**')
                st.write('Reason: ' + risk.reason)
            st.caption('Consecutive sequences may include earlier hours of this forecast when they '
                       'continue into this period. Past observed leaf wetness is not available.')
    with st.expander('How the screen works and agronomic references'):
        st.markdown(
            '- **High:** a consecutive favorable sequence meets the cited duration.\n'
            '- **Moderate:** some concurrent favorable samples, but duration is not met.\n'
            '- **Low:** no samples match the combined conditions in the assessed window.\n'
            '- **Risk uncertain:** required values or hours are missing.\n\n'
            '[CPN — Gray Leaf Spot](https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn): '
            '80s°F (26.7 to below 32.2°C), RH >90%, at least 12 consecutive hours.\n\n'
            '[CPN — Northern Corn Leaf Blight](https://cropprotectionnetwork.org/encyclopedia/northern-corn-leaf-blight-of-corn): '
            '64–81°F (17.8–27.2°C), more than 6 hours of leaf wetness; '
            'this screen uses 7 hourly proxy samples.\n\n'
            '[UMN — Common Rust](https://extension.umn.edu/agriculture/crop-production/corn/common-rust-on-corn): '
            '60–76°F (15.6–24.4°C), RH >95%, about 6 hours of leaf wetness; '
            'above 80°F suppresses development.\n\n'
            'The category mapping, consecutive hourly interpretation and moisture proxies are '
            'documented implementation choices, not validated disease probabilities. '
            'Variety, crop stage, pathogen presence, residue and field microclimate are not modeled.')
