\# Currency Rate Pipeline



A small ETL pipeline in Python. It pulls 30 days of USD exchange rates

(INR, EUR, GBP) from the free Frankfurter API, cleans the data, loads it

into a local SQLite database, and prints a SQL summary report.



\## How it works

1\. Extract: call the public API for a date range

2\. Transform: flatten the JSON, drop missing or invalid rates, round values

3\. Load: upsert into SQLite (re-running does not create duplicates)

4\. Report: min, max and average rate per currency using SQL



\## Run it

python pipeline.py



\## Notes

\- Uses only the Python standard library, no extra installs.

\- Uses public data only.

\- No rates are published on weekends, so those days are absent.



\## Ideas for next steps

\- Add more currencies and a command-line option for the date range

\- Add basic tests and error handling for API failures

\- Schedule it to run daily

