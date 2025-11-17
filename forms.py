import re
from datetime import date
from dateutil.parser import isoparse

COORDS_RE = re.compile(r"^\s*(-?\d+(\.\d+)?)\s*,\s*(-?\d+(\.\d+)?)\s*$")

def parse_location_input(s: str):
    """
    Accepts:
      - "lat,lon" (e.g., "41.8781,-87.6298")
      - names/zip/landmarks (we'll geocode with Open-Meteo)
    Returns dict: {"mode":"coords","lat":...,"lon":...} or {"mode":"text","q":...}
    """
    s = (s or "").strip()
    m = COORDS_RE.match(s)
    if m:
        lat = float(m.group(1))
        lon = float(m.group(3))
        return {"mode":"coords","lat":lat,"lon":lon}
    return {"mode":"text","q":s}

def validate_dates(start_str, end_str):
    """Validate YYYY-MM-DD and start <= end, both reasonable dates."""
    try:
        start = isoparse(start_str).date()
        end = isoparse(end_str).date()
    except Exception:
        return False, "Dates must be in YYYY-MM-DD format."
    if start > end:
        return False, "Start date must be on or before end date."
    # Optional: clamp very long ranges if desired
    if (end - start).days > 31:
        return False, "Date range too long (max 31 days for this demo)."
    if start.year < 1979 or end.year > 2100:
        return False, "Date out of supported range."
    return True, ""
