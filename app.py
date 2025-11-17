import json
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, url_for, jsonify, Response
from models import db, WeatherQuery
from forms import parse_location_input, validate_dates
import requests

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///weather.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

with app.app_context():
    db.create_all()

OPEN_METEO_GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_FORECAST = "https://api.open-meteo.com/v1/forecast"

WEATHERCODE_DESC = {
    0:"Clear",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",45:"Fog",48:"Depositing rime fog",
    51:"Light drizzle",53:"Moderate drizzle",55:"Dense drizzle",
    56:"Freezing drizzle (light)",57:"Freezing drizzle (dense)",
    61:"Slight rain",63:"Moderate rain",65:"Heavy rain",
    66:"Freezing rain (light)",67:"Freezing rain (heavy)",
    71:"Slight snow",73:"Moderate snow",75:"Heavy snow",77:"Snow grains",
    80:"Rain showers (slight)",81:"Rain showers (moderate)",82:"Rain showers (violent)",
    85:"Snow showers (slight)",86:"Snow showers (heavy)",
    95:"Thunderstorm",96:"Thunderstorm with slight hail",99:"Thunderstorm with heavy hail"
}
def describe_code(code):
    try: return WEATHERCODE_DESC.get(int(code), "—")
    except Exception: return "—"

def _normalize_bbox(first):
    bbox = first.get("bbox") or first.get("bounding_box")
    if not bbox:
        keys = ("west","south","east","north")
        if all(k in first for k in keys):
            return [first["west"], first["south"], first["east"], first["north"]]
        alt = ("longitude_min","latitude_min","longitude_max","latitude_max")
        if all(k in first for k in alt):
            return [first["longitude_min"], first["latitude_min"],
                    first["longitude_max"], first["latitude_max"]]
        return None
    if isinstance(bbox, list) and len(bbox) >= 4:
        return [float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])]
    if isinstance(bbox, dict):
        west = bbox.get("west") or bbox.get("min_lon") or bbox.get("longitude_min")
        south = bbox.get("south") or bbox.get("min_lat") or bbox.get("latitude_min")
        east = bbox.get("east") or bbox.get("max_lon") or bbox.get("longitude_max")
        north = bbox.get("north") or bbox.get("max_lat") or bbox.get("latitude_max")
        if None not in (west, south, east, north):
            return [float(west), float(south), float(east), float(north)]
    return None

def geocode(q):
    r = requests.get(OPEN_METEO_GEOCODE, params={"name": q, "count": 1}, timeout=15)
    if r.status_code != 200:
        return None
    js = r.json()
    if not js.get("results"):
        return None
    first = js["results"][0]
    bbox = _normalize_bbox(first)
    return (
        first.get("name"),
        first.get("latitude"),
        first.get("longitude"),
        first.get("admin1"),
        first.get("country"),
        bbox
    )

def fetch_forecast(lat, lon, unit="fahrenheit", days=5, start=None, end=None):
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": True,
        "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": "auto",
    }
    if unit == "fahrenheit":
        params["temperature_unit"] = "fahrenheit"
        wind_unit = "mph"
    else:
        params["temperature_unit"] = "celsius"
        wind_unit = "km/h"

    if start and end:
        params["start_date"] = start
        params["end_date"] = end
    else:
        today = date.today()
        params["start_date"] = today.isoformat()
        params["end_date"] = (today + timedelta(days=days-1)).isoformat()

    r = requests.get(OPEN_METEO_FORECAST, params=params, timeout=15)
    r.raise_for_status()
    js = r.json()

    current = None
    if "current_weather" in js:
        cw = js["current_weather"]
        current = {
            "temperature": cw.get("temperature"),
            "windspeed": cw.get("windspeed"),
            "windunit": wind_unit,
            "winddir": cw.get("winddirection"),
            "code": cw.get("weathercode"),
            "condition": describe_code(cw.get("weathercode")),
            "time": cw.get("time")
        }

    daily = []
    d = js.get("daily", {})
    times = d.get("time", []) or []
    tmaxs = d.get("temperature_2m_max", []) or []
    tmins = d.get("temperature_2m_min", []) or []
    pops  = d.get("precipitation_probability_max", []) or []
    codes = d.get("weathercode", []) or []

    for i, dt in enumerate(times):
        tmax = tmaxs[i] if i < len(tmaxs) else None
        tmin = tmins[i] if i < len(tmins) else None
        pop  = pops[i]  if i < len(pops)  else None
        code = codes[i] if i < len(codes) else None
        daily.append({
            "date": dt,
            "tmax": tmax,
            "tmin": tmin,
            "pop":  pop,
            "code": code,
            "condition": describe_code(code)
        })

    return js, current, daily, params["start_date"], params["end_date"]

def parse_saved_weather(raw_json, unit_for_wind="mph"):
    """解析数据库中保存的 Open-Meteo 响应，返回 (current, daily)"""
    try:
        js = raw_json if isinstance(raw_json, dict) else json.loads(raw_json)
    except Exception:
        return None, []
    cur = None
    cw = js.get("current_weather")
    if cw:
        cur = {
            "temperature": cw.get("temperature"),
            "windspeed": cw.get("windspeed"),
            "windunit": unit_for_wind,
            "winddir": cw.get("winddirection"),
            "code": cw.get("weathercode"),
            "condition": describe_code(cw.get("weathercode")),
            "time": cw.get("time")
        }
    daily = []
    d = js.get("daily", {}) or {}
    times = d.get("time", []) or []
    tmaxs = d.get("temperature_2m_max", []) or []
    tmins = d.get("temperature_2m_min", []) or []
    pops  = d.get("precipitation_probability_max", []) or []
    codes = d.get("weathercode", []) or []
    for i, dt in enumerate(times):
        tmax = tmaxs[i] if i < len(tmaxs) else None
        tmin = tmins[i] if i < len(tmins) else None
        pop  = pops[i]  if i < len(pops)  else None
        code = codes[i] if i < len(codes) else None
        daily.append({
            "date": dt, "tmax": tmax, "tmin": tmin, "pop": pop,
            "code": code, "condition": describe_code(code)
        })
    return cur, daily

@app.route("/", methods=["GET"])
def index():
    q = request.args.get("q", "").strip()
    unit = request.args.get("unit", "fahrenheit")
    error = None
    location = None
    current = None
    daily = None

    if q:
        parsed = parse_location_input(q)
        if parsed["mode"] == "coords":
            lat, lon = parsed["lat"], parsed["lon"]
            location = {"name":"Coordinates", "latitude":lat, "longitude":lon,
                        "admin1":None, "country":None, "bbox":None}
        else:
            g = geocode(parsed["q"])
            if not g:
                error = "Could not find that location."
                return render_template("index.html", q=q, unit=unit, error=error)
            name, lat, lon, admin1, country, bbox = g
            location = {"name":name, "latitude":lat, "longitude":lon,
                        "admin1":admin1, "country":country, "bbox":bbox}

        try:
            raw_json, cur, dly, start_used, end_used = fetch_forecast(
                location["latitude"], location["longitude"], unit=unit, days=5
            )
            current, daily = cur, dly
            # 自动保存首页查询
            rec = WeatherQuery(
                user_name=None,
                raw_location_input=q,
                location_name=(f"{location['name']}, {location['country']}" if location.get('country') else location['name']),
                latitude=location["latitude"],
                longitude=location["longitude"],
                start_date=start_used,
                end_date=end_used,
                unit=unit,
                fetched_json=json.dumps(raw_json)
            )
            db.session.add(rec)
            db.session.commit()
        except Exception as e:
            error = f"Weather fetch failed: {e}"

    return render_template("index.html", q=q, unit=unit, error=error, location=location, current=current, daily=daily)

@app.route("/records", methods=["GET"])
def records():
    recs = WeatherQuery.query.order_by(WeatherQuery.created_at.desc()).all()
    view_models = []
    for r in recs:
        wind_unit = "mph" if (r.unit or "fahrenheit") == "fahrenheit" else "km/h"
        cur, daily = parse_saved_weather(r.fetched_json, unit_for_wind=wind_unit)
        view_models.append({
            "record": r,
            "current": cur,
            "daily": daily
        })
    return render_template("records.html", view_models=view_models, error=request.args.get("error"))

@app.route("/records/<int:rec_id>", methods=["GET"])
def read_record(rec_id):
    rec = WeatherQuery.query.get_or_404(rec_id)
    return jsonify(rec.to_dict(with_data=True))

@app.route("/records/<int:rec_id>/update", methods=["POST"])
def update_record(rec_id):
    rec = WeatherQuery.query.get_or_404(rec_id)

    raw_location = (request.form.get("raw_location") or "").strip()
    start = (request.form.get("start") or "").strip()
    end = (request.form.get("end") or "").strip()
    unit = (request.form.get("unit") or "").strip()

    new_unit = rec.unit if not unit else unit
    new_start = rec.start_date if not start else start
    new_end = rec.end_date if not end else end

    ok, msg = validate_dates(new_start, new_end)
    if not ok:
        return redirect(url_for("records", error=msg))

    lat, lon, loc_name = rec.latitude, rec.longitude, rec.location_name
    if raw_location:
        parsed = parse_location_input(raw_location)
        if parsed["mode"] == "coords":
            lat, lon = parsed["lat"], parsed["lon"]
            loc_name = "Coordinates"
        else:
            g = geocode(parsed["q"])
            if not g:
                return redirect(url_for("records", error="Could not geocode that location."))
            nm, la, lo, a1, c, _bbox = g
            lat, lon = la, lo
            loc_name = f"{nm}, {c}" if c else nm
        rec.raw_location_input = raw_location

    try:
        raw_json, _, _, _, _ = fetch_forecast(lat, lon, unit=new_unit, start=new_start, end=new_end)
    except Exception as e:
        return redirect(url_for("records", error=f"Weather fetch failed: {e}"))

    rec.location_name = loc_name
    rec.latitude = lat
    rec.longitude = lon
    rec.start_date = new_start
    rec.end_date = new_end
    rec.unit = new_unit
    rec.fetched_json = json.dumps(raw_json)

    db.session.commit()
    return redirect(url_for("records"))

@app.route("/records/<int:rec_id>/delete", methods=["POST"])
def delete_record(rec_id):
    rec = WeatherQuery.query.get_or_404(rec_id)
    db.session.delete(rec)
    db.session.commit()
    return redirect(url_for("records"))

# ------- 导出 -------

def _flatten_rows():
    """
    生成逐日明细行：每条记录 * 每天 一行
    """
    rows = WeatherQuery.query.order_by(WeatherQuery.id.asc()).all()
    for r in rows:
        unit = r.unit or "fahrenheit"
        wind_unit = "mph" if unit == "fahrenheit" else "km/h"
        _, daily = parse_saved_weather(r.fetched_json, unit_for_wind=wind_unit)
        for d in daily:
            yield {
                "id": r.id,
                "created_at": r.created_at.isoformat(),
                "location": r.location_name,
                "lat": r.latitude,
                "lon": r.longitude,
                "start": r.start_date,
                "end": r.end_date,
                "unit": unit,
                "date": d["date"],
                "tmin": d["tmin"],
                "tmax": d["tmax"],
                "condition": d["condition"],
                "precip_prob": d["pop"]
            }

@app.route("/export/json_flat")
def export_json_flat():
    return jsonify(list(_flatten_rows()))

@app.route("/export/json")
def export_json():
    rows = [r.to_dict(with_data=True) for r in WeatherQuery.query.all()]
    return jsonify(rows)

@app.route("/export/meta")
def export_meta():
    """保留旧的纯元数据 CSV"""
    rows = WeatherQuery.query.order_by(WeatherQuery.id.asc()).all()
    def gen():
        yield "id,created_at,user_name,raw_location,location_name,lat,lon,start,end,unit\n"
        for r in rows:
            line = f'{r.id},{r.created_at.isoformat()},{(r.user_name or "").replace(","," ")},{r.raw_location_input.replace(","," ")},{r.location_name.replace(","," ")},{r.latitude},{r.longitude},{r.start_date},{r.end_date},{r.unit}\n'
            yield line
    return Response(gen(), mimetype="text/csv")

@app.route("/export/csv")
def export_csv():
    """升级版 CSV：逐日明细（含天气现象与降水概率）"""
    def gen():
        yield "record_id,created_at,location,lat,lon,start,end,unit,date,tmin,tmax,condition,precip_prob\n"
        for row in _flatten_rows():
            line = (
                f"{row['id']},{row['created_at']},"
                f"{str(row['location']).replace(',',' ')},"
                f"{row['lat']},{row['lon']},"
                f"{row['start']},{row['end']},{row['unit']},"
                f"{row['date']},{row['tmin']},{row['tmax']},"
                f"{str(row['condition']).replace(',',' ')},"
                f"{'' if row['precip_prob'] is None else row['precip_prob']}\n"
            )
            yield line
    return Response(gen(), mimetype="text/csv")

@app.route("/export/markdown")
def export_md():
    """Markdown 也输出逐日明细"""
    lines = [
        "| rec_id | when | location | date | min | max | cond | precip |",
        "|---:|---|---|---|---:|---:|---|---:|"
    ]
    for row in _flatten_rows():
        precip = "" if row["precip_prob"] is None else f"{row['precip_prob']}%"
        lines.append(
            f"| {row['id']} | {row['created_at']} | {row['location']} | {row['date']} | "
            f"{row['tmin']} | {row['tmax']} | {row['condition']} | {precip} |"
        )
    md = "\n".join(lines)
    return Response(md, mimetype="text/markdown")

if __name__ == "__main__":
    app.run(debug=True)
