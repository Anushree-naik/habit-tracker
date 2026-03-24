from datetime import date, timedelta
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Habit, HabitCompletion
from app import db

stats_bp = Blueprint("stats", __name__)


@stats_bp.route("/")
@login_required
def index():
    today = date.today()

    habits = (
        Habit.query
        .filter_by(user_id=current_user.id, is_archived=False)
        .order_by(Habit.order_index)
        .all()
    )

    # ---- summary cards ----
    total_habits = len(habits)
    total_completions = sum(h.total_completions for h in habits)
    best_current_streak = max((h.current_streak for h in habits), default=0)
    best_longest_streak = max((h.longest_streak for h in habits), default=0)

    # Avg daily completion % over last 30 days
    thirty_days_pcts = [h.completion_rate_30d for h in habits]
    avg_30d = round(sum(thirty_days_pcts) / len(thirty_days_pcts)) if thirty_days_pcts else 0

    # ---- 30-day trend (% of habits done each day) ----
    trend = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        done = sum(
            1 for h in habits
            if HabitCompletion.query.filter_by(habit_id=h.id, completed_date=d).first()
        )
        trend.append({
            "label": d.strftime("%b %d"),
            "pct": round((done / total_habits * 100) if total_habits else 0),
        })

    # ---- Top habits by 30-day rate ----
    top_habits = sorted(habits, key=lambda h: h.completion_rate_30d, reverse=True)[:8]

    # ---- Weekly summary (last 8 weeks) ----
    weekly_summary = []
    for w in range(7, -1, -1):
        week_start = today - timedelta(days=today.weekday() + w * 7)
        week_end = week_start + timedelta(days=6)
        total_possible = total_habits * 7
        done_week = 0
        for h in habits:
            done_week += HabitCompletion.query.filter(
                HabitCompletion.habit_id == h.id,
                HabitCompletion.completed_date >= week_start,
                HabitCompletion.completed_date <= min(week_end, today),
            ).count()
        days_in_week = min((today - week_start).days + 1, 7)
        possible = total_habits * days_in_week
        weekly_summary.append({
            "label": week_start.strftime("%b %d"),
            "pct": round((done_week / possible * 100) if possible else 0),
            "done": done_week,
            "possible": possible,
        })

    # ---- Overall heatmap (all habits, last 53 weeks) ----
    days_since_monday = today.weekday()
    heatmap_start = today - timedelta(days=days_since_monday + 52 * 7)

    # Build date → completion_pct map
    date_pct = {}
    current = heatmap_start
    while current <= today:
        done_day = sum(
            1 for h in habits
            if HabitCompletion.query.filter_by(habit_id=h.id, completed_date=current).first()
        )
        pct = (done_day / total_habits * 100) if total_habits else 0
        if pct == 0:
            level = 0
        elif pct <= 25:
            level = 1
        elif pct <= 50:
            level = 2
        elif pct <= 75:
            level = 3
        else:
            level = 4
        date_pct[current] = {"pct": round(pct), "level": level, "done": done_day, "total": total_habits}
        current += timedelta(days=1)

    # Build heatmap weeks
    overall_heatmap = []
    current = heatmap_start
    while current <= today:
        week = []
        for _ in range(7):
            if current <= today:
                info = date_pct.get(current, {"pct": 0, "level": 0, "done": 0, "total": total_habits})
                week.append({
                    "date": current.isoformat(),
                    "label": current.strftime("%b %d, %Y"),
                    "level": info["level"],
                    "pct": info["pct"],
                    "done": info["done"],
                    "total": info["total"],
                })
            else:
                week.append(None)
            current += timedelta(days=1)
        overall_heatmap.append(week)

    return render_template(
        "stats/index.html",
        habits=habits,
        total_habits=total_habits,
        total_completions=total_completions,
        best_current_streak=best_current_streak,
        best_longest_streak=best_longest_streak,
        avg_30d=avg_30d,
        trend=trend,
        top_habits=top_habits,
        weekly_summary=weekly_summary,
        overall_heatmap=overall_heatmap,
        today=today,
    )
