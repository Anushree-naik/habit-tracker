from datetime import date, timedelta
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from app.models import Habit, HabitCompletion

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def root():
    return redirect(url_for("dashboard.index"))


@dashboard_bp.route("/dashboard")
@login_required
def index():
    today = date.today()
    habits = (
        Habit.query
        .filter_by(user_id=current_user.id, is_archived=False)
        .order_by(Habit.order_index)
        .all()
    )

    # Today's completion status per habit
    today_completed_ids = {
        c.habit_id
        for c in HabitCompletion.query.filter_by(
            user_id=current_user.id, completed_date=today
        ).all()
    }

    habits_today = [
        {
            "habit": h,
            "completed": h.id in today_completed_ids,
            "streak": h.current_streak,
            "rate": h.completion_rate_30d,
        }
        for h in habits
    ]

    total = len(habits)
    done = sum(1 for ht in habits_today if ht["completed"])

    # Weekly chart data (last 7 days)
    weekly = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        day_done = sum(
            1 for h in habits
            if HabitCompletion.query.filter_by(habit_id=h.id, completed_date=d).first()
        )
        weekly.append({
            "label": d.strftime("%a"),
            "date": d.isoformat(),
            "done": day_done,
            "total": total,
            "pct": round((day_done / total * 100) if total else 0),
            "is_today": d == today,
        })

    return render_template(
        "dashboard/index.html",
        habits_today=habits_today,
        total=total,
        done=done,
        weekly=weekly,
        today=today,
        today_str=today.strftime("%A, %B %d %Y"),
    )
