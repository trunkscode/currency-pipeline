import argparse
import json
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

DB_FILE = "rates.db"


def parse_args():
    parser = argparse.ArgumentParser(description="Currency rate pipeline")
    parser.add_argument("--from", dest="base", default="USD",
                        help="currency to convert from (default: USD)")
    parser.add_argument("--to", default="INR,EUR,GBP",
                        help="comma-separated currencies to convert to (default: INR,EUR,GBP)")
    parser.add_argument("--days", type=int, default=30,
                        help="how many days of history (default: 30)")
    return parser.parse_args()


def extract(base, symbols, start, end, retries=3, wait_seconds=2):
    """Get rates for a date range. Retry on network problems."""
    url = (f"https://api.frankfurter.dev/v1/{start}..{end}"
           f"?base={base}&symbols={','.join(symbols)}")

    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as error:
            # 4xx means our request is wrong (e.g. unknown currency): retrying won't help
            if 400 <= error.code < 500:
                raise ValueError(f"API rejected the request (HTTP {error.code}). "
                                 f"Check the currency codes.")
            print(f"Attempt {attempt} of {retries} failed: {error}")
        except (urllib.error.URLError, TimeoutError) as error:
            print(f"Attempt {attempt} of {retries} failed: {error}")

        if attempt == retries:
            raise ConnectionError("API unavailable after all retries")
        time.sleep(wait_seconds)


def transform(data):
    """Flatten the nested data into rows and drop bad values."""
    rows = []
    for day, rates in data["rates"].items():
        for currency, rate in rates.items():
            if rate is None or rate <= 0:
                continue
            rows.append((day, data["base"], currency, round(rate, 4)))
    return rows


def load(rows):
    """Save rows into a local SQLite database (safe to re-run)."""
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS rates (
               rate_date TEXT,
               base TEXT,
               currency TEXT,
               rate REAL,
               PRIMARY KEY (rate_date, base, currency)
           )"""
    )
    conn.executemany("INSERT OR REPLACE INTO rates VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    conn.close()


def latest_rates(base, symbols):
    """Print the most recent rate we have for each requested currency."""
    conn = sqlite3.connect(DB_FILE)
    marks = ",".join("?" * len(symbols))
    query = f"""
        SELECT currency, rate, rate_date
        FROM rates AS r
        WHERE base = ? AND currency IN ({marks})
          AND rate_date = (
              SELECT MAX(rate_date) FROM rates
              WHERE base = r.base AND currency = r.currency
          )
        ORDER BY currency
    """
    print(f"Latest rates (1 {base} =)")
    print(f"{'Currency':<10}{'Rate':>10}  {'Date'}")
    for currency, rate, rate_date in conn.execute(query, (base, *symbols)):
        print(f"{currency:<10}{rate:>10}  {rate_date}")
    print()
    conn.close()


def report(base, symbols, start):
    """Print min, max and average for the chosen period."""
    conn = sqlite3.connect(DB_FILE)
    marks = ",".join("?" * len(symbols))
    query = f"""
        SELECT currency, MIN(rate), MAX(rate), ROUND(AVG(rate), 4), COUNT(*)
        FROM rates
        WHERE base = ? AND rate_date >= ? AND currency IN ({marks})
        GROUP BY currency
        ORDER BY currency
    """
    print(f"Summary (1 {base} =)")
    print(f"{'Currency':<10}{'Min':>10}{'Max':>10}{'Average':>10}{'Days':>6}")
    for currency, low, high, avg, days in conn.execute(query, (base, str(start), *symbols)):
        print(f"{currency:<10}{low:>10}{high:>10}{avg:>10}{days:>6}")
    conn.close()


def main():
    args = parse_args()
    base = args.base.strip().upper()
    symbols = [s.strip().upper() for s in args.to.split(",") if s.strip()]
    symbols = [s for s in symbols if s != base]  # converting a currency to itself is pointless

    if not symbols:
        print("Please give at least one currency in --to that differs from --from.")
        raise SystemExit(1)

    end = date.today()
    start = end - timedelta(days=args.days)

    try:
        data = extract(base, symbols, start, end)
    except Exception as error:
        print(f"Could not fetch data. Database was not changed. Reason: {error}")
        raise SystemExit(1)

    rows = transform(data)
    load(rows)
    print(f"Loaded {len(rows)} rows into {DB_FILE}\n")
    latest_rates(base, symbols)
    report(base, symbols, start)


if __name__ == "__main__":
    main()