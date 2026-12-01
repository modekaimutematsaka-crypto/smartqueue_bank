# SmartQueue Bank — Intelligent Queue Management System

SmartQueue is a bank queue management system built with Django. It replaces physical waiting lines with a digital check-in, live mobile ticket tracking, and real-time dashboards for tellers and branch managers.

## Group members

| Name | Role |
| ---- | ---- |
| _Member 1_ | _e.g. Backend_ |
| _Member 2_ | _e.g. Frontend_ |
| _Member 3_ | _e.g. Testing & documentation_ |

_(Replace the rows above with your group's names and roles.)_

## Features

**Customers**
- Check-in kiosk: name, phone number and service.
- Printable ticket with a QR code, generated locally on the server (no third-party API).
- Live tracking page (refreshes every 30 s) showing position in the line and estimated wait time.

**Tellers**
- Dashboard that auto-updates every 10 s (HTMX) with the waiting queue and priorities (High, Normal, Delayed).
- One-click actions: take next customer, mark done, mark delayed/missing.
- Own statistics for the day and a log of recent SMS notifications.

**Branch managers**
- Reassign tickets, change priority, move tickets to another service, return to queue, or delete.
- Live analytics (Chart.js): queue vs. completed, tickets per service.
- Teller audit table (logged in, busy/idle, served today, average service time) and CSV export of today's tickets.
- Create teller accounts from the dashboard (`/signup/`).

## How it works

- **Concurrency:** ticket actions run inside `transaction.atomic()` with `select_for_update()` row locking so a manager and a teller cannot overwrite each other.
- **Phone numbers:** customers may type local (`0771234567`) or international (`+44 7700 900123`) numbers. The backend normalises them to international format before saving and sending SMS (`queueing/phone.py`).
- **SMS:** sent through [Africa's Talking](https://africastalking.com/). If no API key is configured, messages are simulated and stored on the ticket.
- **Daily cleanup:** delayed tickets from previous days are removed once per day.

## Requirements

- Python 3.12 or newer
- Packages listed in `requirements.txt`

## Setup (Windows)

```bat
git clone https://github.com/<your-username>/smartqueue_bank.git
cd smartqueue_bank

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env

python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
```

On macOS/Linux use `source venv/bin/activate` and `cp .env.example .env`.

`seed_demo` creates the default services (Withdrawal, Deposit, Inquiries, Account Opening). `createsuperuser` creates the first **manager** account; managers are users with staff status (the superuser has it).

## Running

```bat
python manage.py runserver
```

To test QR-code scanning from a phone, the server must be reachable on your LAN, so do **not** use `localhost`:

1. Connect the computer and phone to the same Wi-Fi network.
2. Find the computer's IPv4 address (`ipconfig` on Windows, `ifconfig` on Mac/Linux).
3. Start the server on that address, for example:

   ```bat
   python manage.py runserver 192.168.1.20:8000
   ```

4. Open `http://192.168.1.20:8000/` on the kiosk/computer and scan the ticket QR code with the phone.

## First-use walkthrough

1. Log in at `/login/` with the superuser account (manager dashboard at `/manager/`).
2. Click to create tellers (`/signup/`). Each teller gets a unique counter number.
3. Open `/` to check in a customer, then log in as a teller to serve the ticket.

## Configuration

Settings are read from environment variables (or a local `.env` file, see `.env.example`):

| Variable | Purpose | Default |
| -------- | ------- | ------- |
| `DJANGO_DEBUG` | Debug mode | `True` |
| `DJANGO_SECRET_KEY` | Django secret key (required when debug is off) | dev-only key |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts (used when debug is off) | any host in debug |
| `AT_USERNAME` | Africa's Talking username | `sandbox` |
| `AT_API_KEY` | Africa's Talking API key | _empty → SMS simulated_ |

Never commit your `.env` file or API keys.

## Tests

```bat
python manage.py test
```

## Project structure

```
smartqueue_bank/
├── manage.py
├── requirements.txt
├── smartqueue_bank/      # project settings and URLs
├── queueing/             # app: models, views, forms, services, phone helper, tests
│   └── management/commands/seed_demo.py
└── templates/            # HTML templates
```

## Known limitations

- Ticket tracking pages are addressed by ticket ID and have no extra access token.
- Each teller serves one customer at a time (`max_concurrent` is stored but not enforced yet).
- Uses SQLite, which is suitable for development and demos, not a busy production branch.
