import json
from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Habit, HabitCompletion

habits_bp = Blueprint("habits", __name__)


# ------------------------------------------------------------------ #
#  Helper                                                              #
# ------------------------------------------------------------------ #

def _get_user_habit(habit_id):
    return Habit.query.filter_by(id=habit_id, user_id=current_user.id).first_or_404()


# ------------------------------------------------------------------ #
#  List                                                                #
# ------------------------------------------------------------------ #

@habits_bp.route("/")
@login_required
def index():
    active = (
        Habit.query
        .filter_by(user_id=current_user.id, is_archived=False)
        .order_by(Habit.order_index)
        .all()
    )
    archived = (
        Habit.query
        .filter_by(user_id=current_user.id, is_archived=True)
        .order_by(Habit.name)
        .all()
    )
    today = date.today()
    return render_template("habits/index.html", active=active, archived=archived, today=today)


# ------------------------------------------------------------------ #
#  Create                                                              #
# ------------------------------------------------------------------ #

@habits_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "personal")
        color = request.form.get("color", "#6366f1")

        reminder_enabled = bool(request.form.get("reminder_enabled"))
        reminder_frequency = request.form.get("reminder_frequency", "daily")
        reminder_every_x = int(request.form.get("reminder_every_x") or 1)
        reminder_days_raw = request.form.getlist("reminder_days")
        reminder_days = json.dumps([int(d) for d in reminder_days_raw])

        if not name:
            flash("Habit name is required.", "error")
            return render_template("habits/form.html", habit=None, palette=Habit.PALETTE, categories=Habit.CATEGORIES)

        max_order = db.session.query(db.func.max(Habit.order_index)).filter_by(
            user_id=current_user.id, is_archived=False
        ).scalar() or 0

        habit = Habit(
            user_id=current_user.id,
            name=name,
            description=description,
            category=category if category in Habit.CATEGORIES else "personal",
            color=color if color.startswith("#") else "#6366f1",
            order_index=max_order + 1,
            reminder_enabled=reminder_enabled,
            reminder_frequency=reminder_frequency,
            reminder_every_x=reminder_every_x,
            reminder_days=reminder_days,
        )
        db.session.add(habit)
        db.session.commit()
        flash(f'"{habit.name}" added successfully!', "success")
        return redirect(url_for("dashboard.index"))

    return render_template("habits/form.html", habit=None, palette=Habit.PALETTE, categories=Habit.CATEGORIES)


# ------------------------------------------------------------------ #
#  Edit                                                                #
# ------------------------------------------------------------------ #

@habits_bp.route("/<int:habit_id>/edit", methods=["GET", "POST"])
@login_required
def edit(habit_id):
    habit = _get_user_habit(habit_id)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Habit name is required.", "error")
            return render_template("habits/form.html", habit=habit, palette=Habit.PALETTE, categories=Habit.CATEGORIES)

        habit.name = name
        habit.description = request.form.get("description", "").strip()
        category = request.form.get("category", "personal")
        habit.category = category if category in Habit.CATEGORIES else "personal"
        color = request.form.get("color", "#6366f1")
        habit.color = color if color.startswith("#") else "#6366f1"

        habit.reminder_enabled = bool(request.form.get("reminder_enabled"))
        habit.reminder_frequency = request.form.get("reminder_frequency", "daily")
        habit.reminder_every_x = int(request.form.get("reminder_every_x") or 1)
        reminder_days_raw = request.form.getlist("reminder_days")
        habit.reminder_days = json.dumps([int(d) for d in reminder_days_raw])

        db.session.commit()
        flash(f'"{habit.name}" updated.', "success")
        return redirect(url_for("habits.index"))

    return render_template("habits/form.html", habit=habit, palette=Habit.PALETTE, categories=Habit.CATEGORIES)


# ------------------------------------------------------------------ #
#  Archive / Restore / Delete                                          #
# ------------------------------------------------------------------ #

@habits_bp.route("/<int:habit_id>/archive", methods=["POST"])
@login_required
def archive(habit_id):
    habit = _get_user_habit(habit_id)
    habit.is_archived = True
    db.session.commit()
    flash(f'"{habit.name}" archived.', "info")
    return redirect(url_for("habits.index"))


@habits_bp.route("/<int:habit_id>/restore", methods=["POST"])
@login_required
def restore(habit_id):
    habit = _get_user_habit(habit_id)
    habit.is_archived = False
    max_order = db.session.query(db.func.max(Habit.order_index)).filter_by(
        user_id=current_user.id, is_archived=False
    ).scalar() or 0
    habit.order_index = max_order + 1
    db.session.commit()
    flash(f'"{habit.name}" restored.', "success")
    return redirect(url_for("habits.index"))


@habits_bp.route("/<int:habit_id>/delete", methods=["POST"])
@login_required
def delete(habit_id):
    habit = _get_user_habit(habit_id)
    name = habit.name
    db.session.delete(habit)
    db.session.commit()
    flash(f'"{name}" and all its history permanently deleted.', "warning")
    return redirect(url_for("habits.index"))


# ------------------------------------------------------------------ #
#  Heatmap view                                                        #
# ------------------------------------------------------------------ #

@habits_bp.route("/<int:habit_id>/heatmap")
@login_required
def heatmap(habit_id):
    habit = _get_user_habit(habit_id)
    heatmap_data = habit.get_heatmap_data(weeks=53)
    return render_template(
        "habits/heatmap.html",
        habit=habit,
        heatmap_data=heatmap_data,
        current_streak=habit.current_streak,
        longest_streak=habit.longest_streak,
        completion_rate=habit.completion_rate_30d,
        total=habit.total_completions,
    )


# ------------------------------------------------------------------ #
#  API: Toggle completion                                              #
# ------------------------------------------------------------------ #

@habits_bp.route("/api/<int:habit_id>/toggle", methods=["POST"])
@login_required
def api_toggle(habit_id):
    habit = _get_user_habit(habit_id)
    today = date.today()

    existing = HabitCompletion.query.filter_by(
        habit_id=habit_id, completed_date=today
    ).first()

    if existing:
        db.session.delete(existing)
        db.session.commit()
        completed = False
    else:
        c = HabitCompletion(habit_id=habit_id, user_id=current_user.id, completed_date=today)
        db.session.add(c)
        db.session.commit()
        completed = True

    return jsonify(
        {
            "completed": completed,
            "current_streak": habit.current_streak,
            "longest_streak": habit.longest_streak,
            "completion_rate": habit.completion_rate_30d,
        }
    )


# ------------------------------------------------------------------ #
#  API: Reorder                                                        #
# ------------------------------------------------------------------ #

@habits_bp.route("/api/reorder", methods=["POST"])
@login_required
def api_reorder():
    data = request.get_json(silent=True) or {}
    order = data.get("order", [])
    for idx, habit_id in enumerate(order):
        Habit.query.filter_by(id=habit_id, user_id=current_user.id).update({"order_index": idx})
    db.session.commit()
    return jsonify({"success": True})


# ------------------------------------------------------------------ #
#  API: Completion data for stats charts                               #
# ------------------------------------------------------------------ #

@habits_bp.route("/api/chart-data")
@login_required
def api_chart_data():
    """Last 30-day completion counts per day (for dashboard/stats)."""
    from datetime import timedelta
    today = date.today()
    habits = (
        Habit.query.filter_by(user_id=current_user.id, is_archived=False).all()
    )
    total_habits = len(habits)
    result = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        done = sum(1 for h in habits if d in {c.completed_date for c in h.completions.all()})
        result.append({
            "date": d.isoformat(),
            "label": d.strftime("%b %d"),
            "done": done,
            "total": total_habits,
            "pct": round((done / total_habits * 100) if total_habits else 0),
        })
    return jsonify(result)
