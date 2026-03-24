# Habit Tracker

A production-level daily habit tracking web app built with Flask, SQLite, Alpine.js, and Tailwind CSS.

## Features

- **Authentication** — Secure user accounts with hashed passwords and session management
- **Habit Management** — Create habits with name, description, category, and color label
- **Daily Check-offs** — Quick check-off buttons with progress tracking
- **Streak Tracking** — Current streak, longest streak, and 30-day completion percentage
- **Calendar Heatmap** — GitHub-style contribution graph showing consistency over time
- **Weekly Overview** — Dashboard chart showing the current week at a glance
- **Stats Page** — Trends over time, best performing habits, weekly/monthly summaries
- **Drag & Drop** — Reorder habits on the dashboard
- **Reminders** — Custom frequency reminders (daily, specific weekdays, every X days)
- **Archive** — Archive habits without losing historical data
- **Dark Mode** — Toggle between light and dark themes
- **Fully Responsive** — Works great on mobile and desktop

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Flask (Python) |
| Database | SQLite + Flask-SQLAlchemy |
| Auth | Flask-Login + Werkzeug password hashing |
| Frontend | Tailwind CSS + Alpine.js |
| Charts | Chart.js |

## Project Structure

```
habit-tracker/
├── app/
│   ├── __init__.py        # App factory
│   ├── models.py          # Database models
│   ├── auth/              # Authentication blueprint
│   ├── habits/            # Habits blueprint
│   ├── stats/             # Stats blueprint
│   └── templates/         # Jinja2 HTML templates
├── config.py              # App configuration
├── requirements.txt       # Python dependencies
└── run.py                 # Entry point
```

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/Anushree-naik/habit-tracker.git
cd habit-tracker
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the app
```bash
python run.py
```

Then open [http://localhost:5001](http://localhost:5001) in your browser.

## Deployment

See the [deployment guide](#) for instructions on deploying to Railway, Render, or PythonAnywhere.
