\# Currency Rate Pipeline



A small ETL pipeline in Python. It pulls historical exchange rates from the

free Frankfurter API, cleans the data, loads it into a local SQLite database,

and prints a latest-rate table and a SQL summary report.



\## How it works

1\. Extract: call the public API for a date range, retrying on network errors

2\. Transform: flatten the JSON, drop missing or invalid rates, round values

3\. Load: upsert into SQLite (re-running does not create duplicates)

4\. Report: latest rate, plus min, max and average per currency using SQL



\## Run it

python pipeline.py

python pipeline.py --to INR

python pipeline.py --from EUR --to INR,GBP --days 7

## Tests

python -m unittest -v



Options:

\- --from: currency to convert from (default: USD)

\- --to: comma-separated currencies to convert to (default: INR,EUR,GBP)

\- --days: days of history (default: 30)



\## Error handling

\- Network errors and timeouts are retried up to 3 times

\- Invalid currency codes fail immediately with a clear message

\- If the API cannot be reached, the database is left unchanged



\## Notes

\- Uses only the Python standard library, no extra installs.

\- Uses public data only.

\- No rates are published on weekends, so those days are absent.



\## Ideas for next steps

\- Add automated tests for the transform step

\- Schedule it to run daily

\- Export the report to CSV



Built with AI assistance (Claude); I reviewed, ran and extended the code

(added retry and error handling, and tested the failure cases).

