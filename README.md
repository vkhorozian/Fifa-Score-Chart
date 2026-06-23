# FIFA World Cup 2026 Score Dashboard

A Python + Streamlit dashboard for **FIFA World Cup 2026** scores, group standings, and match stats. Data is fetched automatically each time you run the app — no API keys required.

**Author:** [Varoujan John Khorozian](https://github.com/vkhorozian)

## Features

- Live and recent match scores
- Group standings (Groups A–L) computed from results
- Charts: goals per team, group points, match goal timelines
- Team lookup for all 48 qualified teams (`data/teams.json`)
- Full tournament schedule with filters by date, group, and team

## Data sources

| Source | Purpose |
|--------|---------|
| [OpenFootball / football.db](https://github.com/openfootball/worldcup.json) | Schedule, final scores, goal scorers |
| [ESPN scoreboard API](https://www.espn.com/soccer/) | Live in-match scores and status |

This is an unofficial fan project and is **not affiliated with, endorsed by, or sponsored by FIFA**.

## Requirements

- Python 3.10 or newer
- Internet connection (to fetch live data)

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/vkhorozian/Fifa-Score-Chart.git
cd Fifa-Score-Chart
```

### 2. Create a virtual environment (recommended)

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Running the app

### Option A — Windows batch file (easiest)

Double-click `run.bat`, or from the project root:

```bat
run.bat
```

The script uses relative paths, installs dependencies if needed, and opens the Streamlit server at [http://localhost:8501](http://localhost:8501).

### Option B — Command line

```bash
streamlit run app.py
```

Then open [http://localhost:8501](http://localhost:8501) in your browser.

Use the **Refresh data** button in the app to re-fetch scores (results are cached for about 2 minutes).

## Project structure

```
Fifa-Score-Chart/
├── app.py                 # Streamlit dashboard
├── run.bat                # Windows launcher
├── requirements.txt
├── data/
│   └── teams.json         # 48 teams — group, FIFA code, confederation
└── src/
    ├── config.py
    ├── fetch_openfootball.py
    ├── fetch_espn.py
    ├── merge_matches.py
    ├── standings.py
    └── teams.py
```

## Contributing

Pull requests are welcome.

1. Fork the repo on GitHub
2. Create a feature branch from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. Make your changes and test locally:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
4. Commit with a clear message and push to your fork
5. Open a pull request against `main` on [vkhorozian/Fifa-Score-Chart](https://github.com/vkhorozian/Fifa-Score-Chart)

Please keep changes focused and include a short description of what you changed and why.

## Issues

If something breaks (e.g. a data source changes format), open an issue on the [GitHub Issues](https://github.com/vkhorozian/Fifa-Score-Chart/issues) page with steps to reproduce.

## License

This project is licensed under the [MIT License](LICENSE).
