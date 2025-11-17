# 🌦️ Flask Weather App

A simple full-stack weather web application built with **Flask**, **SQLite**, and **Leaflet (OpenStreetMap)**.
It lets users search weather by city name, landmark, or GPS coordinates, view real-time data and a 5-day forecast, and save past queries with full CRUD operations.

---

## 🖼️ Overview

<img width="1440" height="781" alt="截屏2025-11-17 12 35 59" src="https://github.com/user-attachments/assets/1579783b-19d8-4d2e-a6b0-99c662bb3ab7" />
<img width="1440" height="587" alt="截屏2025-11-17 12 36 18" src="https://github.com/user-attachments/assets/2b469a37-d0c8-4a45-98dc-91422c4c279f" />
<img width="1440" height="525" alt="截屏2025-11-17 12 36 29" src="https://github.com/user-attachments/assets/6bfeb6f3-7dde-4733-ae7e-9fdbf7449f51" />
<img width="1440" height="718" alt="截屏2025-11-17 12 36 48" src="https://github.com/user-attachments/assets/fc27ddd2-6c63-4ea8-8d4b-5d4f556b69f3" />
<img width="1440" height="746" alt="截屏2025-11-17 12 36 59" src="https://github.com/user-attachments/assets/fe358807-086c-45de-bb13-2f8b956edceb" />
<img width="1440" height="778" alt="截屏2025-11-17 12 37 09" src="https://github.com/user-attachments/assets/54ceadb9-f0ee-429b-8374-800231349578" />
<img width="1440" height="696" alt="截屏2025-11-17 12 37 18" src="https://github.com/user-attachments/assets/440465cb-4f47-4390-8587-8fe159f9dd15" />


### ✨ Features

* **Real-time weather data** (temperature, conditions, wind, precipitation)
* **5-day forecast** with clear table display
* **Interactive map** with zoom and drag (Leaflet + OpenStreetMap)
* **Automatic or manual location input**
* **Persistent storage (SQLite)** — all user queries are saved
* **CRUD operations** — Create, Read, Update, Delete saved queries
* **Data export** in multiple formats (CSV, JSON, Markdown)
* **Responsive design** with [PicoCSS](https://picocss.com/)

---

## 🧰 Tech Stack

| Layer    | Technology                                                       |
| :------- | :--------------------------------------------------------------- |
| Backend  | Flask (Python)                                                   |
| Database | SQLite (via SQLAlchemy)                                          |
| Frontend | HTML / Jinja2 / PicoCSS / Leaflet.js                             |
| API      | [Open-Meteo](https://open-meteo.com) (free, no API key required) |
| Map      | [Leaflet + OpenStreetMap](https://leafletjs.com)                 |

---

## ⚙️ Setup & Run Locally

### Clone the repo

```bash
git clone https://github.com/Wwwendyy/Weather-App.git
cd Weather-App
```

### Create a virtual environment & install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run the app

```bash
flask run
```

Visit the site locally at:
**[http://127.0.0.1:5000/](http://127.0.0.1:5000/)**

---

## How to Test

### 1. Search weather

* Enter a **city name** (e.g., `New York`), or **GPS coordinates** (`40.7,-74.0`).
* Click **“Use My Location”** for automatic detection.
* You’ll see the **current temperature**, condition (e.g., “Cloudy”, “Rain”), and a **5-day forecast**.

### 2. Explore the map

* Below the forecast, an **interactive map** will show the location.
  You can zoom, drag, or view surrounding areas.

### 3. Check & manage saved records

* Go to **Records (CRUD)** page from the top navigation bar.
* You can:

  * **Expand** any record to view its stored forecast details.
  * **Update** a query (change date range or unit).
  * **Delete** entries.
* All changes persist in the local SQLite database (`weather.db`).

### 4. Export data

* Click **Export → CSV / JSON / Markdown**
* The exported files include:

  * Location
  * Dates
  * Temperature min/max
  * Condition
  * Precipitation probability

---

## Notes

* No API key is needed — all weather and geocoding come from **Open-Meteo**.
* Map data comes from **OpenStreetMap** (via Leaflet).
* The app creates `weather.db` automatically on first run.
* To reset stored data, simply delete `weather.db`.
