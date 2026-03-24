import json
from datetime import date, timedelta
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.now())

    habits = db.relationship("Habit", backref="user", lazy="dynamic", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


class Habit(db.Model):
    __tablename__ = "habits"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    category = db.Column(db.String(50), default="personal")
    color = db.Column(db.String(7), default="#6366f1")
    order_index = db.Column(db.Integer, default=0)
    is_archived = db.Column(db.Boolean, default=False, nullable=False)

    # Reminder settings
    reminder_enabled = db.Column(db.Boolean, default=False)
    reminder_frequency = db.Column(db.String(20), default="daily")  # daily | weekdays | every_x_days
    reminder_days = db.Column(db.Text, default="[]")   # JSON: [0,1,2,3,4] weekday indices
    reminder_every_x = db.Column(db.Integer, default=1)

    created_at = db.Column(db.DateTime, default=db.func.now())

    completions = db.relationship(
        "HabitCompletion",
        backref="habit",
        lazy="dynamic",
        cascade="all, delete-orphan",
        order_by="HabitCompletion.completed_date",
    )

    CATEGORIES = ["health", "productivity", "learning", "fitness", "personal"]
    CATEGORY_COLORS = {
        "health": "#10b981",
        "productivity": "#3b82f6",
        "learning": "#8b5cf6",
        "fitness": "#f97316",
        "personal": "#ec4899",
    }
    PALETTE = [
        "#6366f1", "#8b5cf6", "#ec4899", "#ef4444",
        "#f97316", "#f59e0b", "#10b981", "#14b8a6",
        "#3b82f6", "#06b6d4", "#84cc16", "#64748b",
    ]

    @property
    def reminder_days_list(self):
        try:
            return json.loads(self.reminder_days or "[]")
        except (ValueError, TypeError):
            return []

    @reminder_days_list.setter
    def reminder_days_list(self, value):
        self.reminder_days = json.dumps(value)

    # ------------------------------------------------------------------ #
    #  Completion helpers                                                   #
    # ------------------------------------------------------------------ #

    def is_completed_today(self):
        today = date.today()
        return (
            HabitCompletion.query
            .filter_by(habit_id=self.id, completed_date=today)
            .first()
        ) is not None

    def completion_dates_set(self):
        return {c.completed_date for c in self.completions.all()}

    @property
    def current_streak(self):
        today = date.today()
        completion_dates = sorted(self.completion_dates_set(), reverse=True)
        if not completion_dates:
            return 0

        streak = 0
        check = today

        # Allow streak counting if today is not yet done (check yesterday as baseline)
        if completion_dates[0] < today - timedelta(days=1):
            return 0

        for d in completion_dates:
            if d == check:
                streak += 1
                check -= timedelta(days=1)
            elif d < check:
                break

        return streak

    @property
    def longest_streak(self):
        dates = sorted(self.completion_dates_set())
        if not dates:
            return 0
        max_s = cur_s = 1
        for i in range(1, len(dates)):
            if (dates[i] - dates[i - 1]).days == 1:
                cur_s += 1
                if cur_s > max_s:
                    max_s = cur_s
            else:
                cur_s = 1
        return max_s

    @property
    def completion_rate_30d(self):
        today = date.today()
        start = today - timedelta(days=29)
        count = self.completions.filter(
            HabitCompletion.completed_date >= start,
            HabitCompletion.completed_date <= today,
        ).count()
        return round((count / 30) * 100)

    @property
    def total_completions(self):
        return self.completions.count()

    def get_heatmap_data(self, weeks=53):
        """Return list-of-weeks (Mon→Sun) covering last `weeks` weeks."""
        today = date.today()
        # Align start to the Monday of `weeks` weeks ago
        days_since_monday = today.weekday()
        start = today - timedelta(days=days_since_monday + (weeks - 1) * 7)

        completed_dates = self.completion_dates_set()
        weeks_data = []
        current = start

        while current <= today or (len(weeks_data) == 0 or len(weeks_data[-1]) < 7):
            week = []
            for _ in range(7):
                if current > today:
                    week.append(None)
                else:
                    week.append(
                        {
                            "date": current.isoformat(),
                            "day": current.day,
                            "month": current.strftime("%b"),
                            "month_num": current.month,
                            "year": current.year,
                            "completed": current in completed_dates,
                        }
                    )
                current += timedelta(days=1)
            weeks_data.append(week)
            if current > today and len(weeks_data[-1]) == 7:
                break

        return weeks_data

    def get_last_30_days(self):
        """Return list of {date, completed} for last 30 days."""
        today = date.today()
        completed = self.completion_dates_set()
        result = []
        for i in range(29, -1, -1):
            d = today - timedelta(days=i)
            result.append({"date": d.isoformat(), "label": d.strftime("%b %d"), "completed": d in completed})
        return result

    def __repr__(self):
        return f"<Habit {self.name}>"


class HabitCompletion(db.Model):
    __tablename__ = "habit_completions"

    id = db.Column(db.Integer, primary_key=True)
    habit_id = db.Column(db.Integer, db.ForeignKey("habits.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    completed_date = db.Column(db.Date, nullable=False)
    completed_at = db.Column(db.DateTime, default=db.func.now())

    __table_args__ = (
        db.UniqueConstraint("habit_id", "completed_date", name="uq_habit_completion"),
    )

    def __repr__(self):
        return f"<HabitCompletion habit={self.habit_id} date={self.completed_date}>"
