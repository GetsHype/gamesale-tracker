# GameSale Scraper

A Python web scraper that extracts gaming items for sale from the [r/GameSale](https://www.reddit.com/r/GameSale/) subreddit using the Reddit API and PRAW (Python Reddit API Wrapper).

## Features

- **Reddit Post Scraping**: Fetches recent posts from r/GameSale subreddit
- **Item Parsing**: Extracts gaming platform, item names, and pricing information
- **Platform Detection**: Recognizes 40+ gaming platforms and their aliases
- **CSV Exports**: Generates multiple categorized CSV files:
  - `gamesale_items.csv` - All parsed items
  - `gamesale_ambiguous_items.csv` - Items needing manual review
  - `gamesale_review_items.csv` - High-confidence items for review
  - `gamesale_platform_conflicts.csv` - Platform detection conflicts
  - `gamesale_unknown_platform_items.csv` - Items with unknown platforms
  - `gamesale_merch_collectibles.csv` - Merchandise and collectibles
  - `gamesale_bundle_decompositions.csv` - Bundle item breakdowns
  - And more...
- **SQLite Database**: Stores historical data and enrichment information
- **Data Enrichment**: Tracks price history and identifies deals/trends
- **JSON/CSV Summaries**: Generates run summaries for analysis

## Prerequisites

- Python 3.7+
- Reddit API credentials (free, see setup below)
- Git (optional, for cloning)

## Installation

### 1. Clone or Download

```bash
cd gamesale-tracker
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## Configuration

### 1. Set Up Reddit API Credentials

1. Go to [Reddit Applications](https://www.reddit.com/prefs/apps)
2. Click **"Create another app..."** at the bottom
3. Fill in the form:
   - **name**: gamesale-scraper (or any name)
   - **app type**: Select "script"
   - **redirect uri**: http://localhost:8080
4. Click **"Create app"**
5. You'll see your credentials:
   - **Client ID**: Under the app name (looks like: `XXXXXXXXXX-XXXX`)
   - **Client Secret**: Shown after "secret"

### 2. Create .env File

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Edit `.env` and fill in your Reddit credentials:

```env
REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=gamesale-scraper/1.0
```

**Other Optional Settings**:

```env
# Subreddit settings
SUBREDDIT=GameSale
SCAN_LIMIT=100                    # Posts to fetch per run
AGE_DAYS=3                        # Days to consider as "stale"

# Output settings
EXPORT_RESULTS_DIR=gamesale_outputs
EXPORT_SHEET_RESULTS=1            # Export CSVs after each run
EXPORT_POST_PDFS=1                # Save posts as PDFs

# Performance
FAST_MODE=1                       # Skip detailed comment analysis
LOOP_INTERVAL_SEC=0               # 0 = single run, >0 = loop interval (seconds)
```

## Usage

### Single Run

```bash
python gamesale_scraper.py
```

### Continuous Monitoring (Loop Mode)

Set `LOOP_INTERVAL_SEC` in `.env` to a value like `3600` (1 hour) or `60` (1 minute):

```env
LOOP_INTERVAL_SEC=3600
```

Then run:

```bash
python gamesale_scraper.py
```

## Output Files

After running, the following files are generated:

| File | Description |
|------|-------------|
| `gamesale_items.csv` | All parsed gaming items |
| `gamesale_review_items.csv` | High-confidence items for review |
| `gamesale_ambiguous_items.csv` | Items needing clarification |
| `gamesale_platform_conflicts.csv` | Platform detection conflicts |
| `gamesale_unknown_platform_items.csv` | Items with unrecognized platforms |
| `gamesale_merch_collectibles.csv` | Non-game merchandise |
| `gamesale_bundle_decompositions.csv` | Bundle item breakdowns |
| `gamesale_marketplace.db` | SQLite database with historical data |
| `gamesale_run_summary.json` | JSON summary of latest run |
| `gamesale_run_summary.csv` | CSV summary of latest run |

## Supported Gaming Platforms

The scraper recognizes aliases for:

- Nintendo 64, GameCube, Wii, Wii U, Switch, Switch 2
- PlayStation 1, 2, 3, 4, 5
- Xbox, Xbox 360, Xbox One, Xbox Series X/S
- Sega Genesis, Dreamcast, Saturn
- Game Boy, Game Boy Color, Game Boy Advance
- And many more...

## Troubleshooting

### 401 Unauthorized Error

**Problem**: `received 401 HTTP response`

**Solution**: Your Reddit API credentials are invalid, expired, or revoked.

- Verify credentials in your `.env` file
- Regenerate credentials at [Reddit Applications](https://www.reddit.com/prefs/apps)
- Ensure `.env` file is in the same directory as `gamesale_scraper.py`

### Module Not Found

**Problem**: `ModuleNotFoundError: No module named 'praw'`

**Solution**: 
```bash
# Ensure virtual environment is activated
pip install -r requirements.txt
```

### Permission Denied

**Problem**: Cannot write to output directory

**Solution**: Ensure the script has write permissions in the current directory

```bash
# On Windows, run Command Prompt as Administrator
# Or on Linux/macOS:
chmod 755 .
```

## Architecture

### Core Components

1. **Reddit Fetching**: Uses PRAW to fetch posts from r/GameSale
2. **Title Parsing**: Regex-based extraction of [H] (have) and [W] (want) sections
3. **Platform Detection**: Matches gaming platforms using alias dictionaries
4. **Data Enrichment**: 
   - Tracks historical prices in SQLite
   - Identifies bundle decompositions
   - Flags deals and trends
5. **CSV Export**: Categorizes items into specialized CSV files

### Data Flow

```
Reddit Posts → PRAW API → Parse Title → Platform Detection → Enrich → CSV + SQLite
```

## Dependencies

- **praw** (7.7.0): Python Reddit API Wrapper
- **python-dotenv** (1.0.0): Environment variable loader
- Standard library: os, re, csv, json, sqlite3, datetime, pathlib

## Notes

- The scraper uses **read-only** access to Reddit (no posting/commenting)
- Respects Reddit's rate limiting and API guidelines
- Caches historical data locally in SQLite
- Can run continuously with `LOOP_INTERVAL_SEC`

## License

For use with the r/GameSale community data extraction purposes.

## Support

For issues or questions:

1. Check the Troubleshooting section above
2. Verify your `.env` configuration
3. Ensure dependencies are installed: `pip install -r requirements.txt`
4. Check Reddit app credentials at https://www.reddit.com/prefs/apps
