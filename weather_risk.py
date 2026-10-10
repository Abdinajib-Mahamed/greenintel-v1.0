"""Transparent weather-favorability screening, independent of image inference.

These categories are NOT a validated infection/outbreak model. See WEATHER.md.
Sources: CPN gray-leaf-spot-of-corn and northern-corn-leaf-blight-of-corn;
University of Minnesota Extension common-rust-on-corn. RH/rain cannot measure
leaf wetness. Temperature/humidity endpoint samples stand in for hourly intervals.
"""
from dataclasses import dataclass
import math

DISEASES = ('Blight', 'Common Rust', 'Gray Leaf Spot')
NAMES = {'Blight': 'Northern Corn Leaf Blight (Blight)',
         'Common Rust': 'Common Rust', 'Gray Leaf Spot': 'Gray Leaf Spot'}
# Fahrenheit conversion avoids silently changing the published temperature bands.
RULES = {
    'Blight': ((64 - 32) * 5 / 9, (81 - 32) * 5 / 9, 7),  # CPN >6 hours -> 7 hourly slots
    'Common Rust': ((60 - 32) * 5 / 9, (76 - 32) * 5 / 9, 6),
    'Gray Leaf Spot': ((80 - 32) * 5 / 9, (90 - 32) * 5 / 9, 12),  # 80 <= F < 90
}


@dataclass(frozen=True)
class Risk:
    disease: str
    level: str
    reason: str
    favorable_hours: int
    longest_run: int
    required_run: int


def _valid(hour, disease):
    values = (hour.temperature, hour.humidity, hour.precipitation)
    bounds = ((-100, 70), (0, 100), (0, 1000))
    # Rain is not an input to the GLS or rust rules; missing rain must not invent
    # dry weather, but those two rules can still use complete T/RH evidence.
    needed = 3 if disease == 'Blight' else 2
    return all(isinstance(v, (float, int)) and not isinstance(v, bool)
               and math.isfinite(v) and lo <= v <= hi
               for v, (lo, hi) in zip(values[:needed], bounds[:needed]))


def _favorable(hour, disease):
    lower, upper, _ = RULES[disease]
    temperature_ok = lower <= hour.temperature <= upper
    if disease == 'Gray Leaf Spot':
        return lower <= hour.temperature < upper and hour.humidity > 90
    if disease == 'Common Rust':
        # >95% RH is an unmeasured dew/leaf-moisture proxy. Rain alone does not
        # substitute for the cited >95% RH condition. >80 F is outside the band.
        return temperature_ok and hour.humidity > 95
    # NCLB: rain >0 mm OR RH >95% is an explicit, unvalidated wetness proxy.
    # The RH cutoff is a near-saturation screening choice, not an NCLB fact.
    return temperature_ok and (hour.precipitation > 0 or hour.humidity > 95)


def assess_window(hours, disease, preceding=()):
    """Assess 24 hours; retain runs crossing a window boundary using forecast context.

    High: published duration met. Moderate: concurrent favorable samples exist
    but duration is not met. Low: no matching samples. These are display heuristics,
    not probability cutoffs. Missing required evidence -> Risk uncertain.
    """
    if disease not in RULES:
        return Risk(str(disease), 'Risk uncertain', 'Unsupported disease definition.', 0, 0, 0)
    required = RULES[disease][2]
    if (len(hours) != 24 or any(b.end - a.end != 3600 for a, b in zip(hours, hours[1:]))
            or not all(_valid(h, disease) for h in hours)):
        return Risk(disease, 'Risk uncertain',
                    'A complete 24-hour sequence of required weather values is unavailable.', 0, 0, required)
    run = 0
    # Carry only a contiguous, valid suffix of earlier forecast hours, not
    # yesterday's unobserved weather or a sum of separated wet episodes.
    previous_end = None
    for h in preceding:
        if previous_end is not None and h.end - previous_end != 3600:
            run = 0
        run = run + 1 if _valid(h, disease) and _favorable(h, disease) else 0
        previous_end = h.end
    if previous_end is not None and hours[0].end - previous_end != 3600:
        run = 0
    longest = count = 0
    for h in hours:
        match = _favorable(h, disease)
        count += int(match)
        run = run + 1 if match else 0
        longest = max(longest, run)
    if longest >= required:
        level = 'High'
        reason = f'Favorable temperature and moisture/humidity conditions persist for {longest} consecutive forecast hours (screen requires {required}).'
    elif count:
        level = 'Moderate'
        reason = f'{count} favorable hourly samples, but the longest consecutive sequence is {longest} hours; the {required}-hour duration is not met.'
    else:
        level = 'Low'
        reason = 'No hourly samples meet this disease’s combined temperature and moisture/humidity screen. This does not exclude disease.'
    if disease == 'Common Rust' and any(h.temperature > (80 - 32) * 5 / 9 for h in hours):
        reason += ' Some forecast hours exceed 80°F (26.7°C), which suppresses common rust development; cooler episodes are assessed separately.'
    return Risk(disease, level, reason, count, longest, required)


def environmental_level(risks):
    """Maximum known favorability; unknown diseases prevent a false Low/Moderate."""
    levels = [r.level for r in risks]
    if 'High' in levels:
        return 'High'
    if not levels or 'Risk uncertain' in levels:
        return 'Risk uncertain'
    return 'Moderate' if 'Moderate' in levels else 'Low'


def assess_forecast(forecast, prediction):
    diseases = DISEASES if prediction in (None, 'Healthy') else (prediction,)
    results = []
    for day in range(3):
        hours = forecast.hours[day * 24:(day + 1) * 24] if forecast else ()
        preceding = forecast.hours[:day * 24] if forecast else ()
        risks = tuple(assess_window(hours, disease, preceding) for disease in diseases)
        results.append({'level': environmental_level(risks), 'risks': risks})
    return results
