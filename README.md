# Small Business Admin Automation

Independent portfolio demonstration for small-business workflows. This is a new, AI-assisted reference project, not a commissioned client application or evidence of past commercial experience.

## Features
- Record customer orders and service charges in SGD.
- Track pending and paid orders; filter the order list.
- Calculate received, outstanding and total order values using integer cents.
- Export CSV for spreadsheet-based reporting.
- Persist data in a local SQLite database and expose a JSON API.

## Run locally
Requires Python 3.10+ and a modern browser. No external Python dependencies.

```sh
python app.py
```
Open `http://127.0.0.1:8000` in a browser. Three synthetic example orders are seeded on first run. Stop the server with Ctrl+C.

## Tests
```sh
python -m unittest -v
```
Tests use an isolated temporary database and a local HTTP server. The application database is not touched by the test suite.

## API
| Method | Path | Purpose |
|---|---|---|
| GET | /api/orders | List orders |
| POST | /api/orders | Create order with customer, service, cents, status |
| PATCH | /api/orders/{id} | Change payment status |
| GET | /api/summary | Return financial summary |
| GET | /api/export | Download CSV |

## Scope and next steps
A local, single-user demonstration; customer names are stored on orders, not in a separate customer registry. It does not issue tax invoices, process payments, or connect to live Xero, WhatsApp or Google Sheets accounts. No authentication, access control, production hosting or multi-tenant isolation is implemented. Do not expose this server to the internet or enter real customer information. A production version would require those safeguards, deployment monitoring and further testing.

Built with Python standard library, SQLite, JavaScript, HTML and CSS. AI-assisted implementation; review the source and verify the behavior before presenting or extending it.
