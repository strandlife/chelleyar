from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass
class Chelleh:
    id: str
    name: str
    display_name: str
    task: str
    levels: list
    cycle_number: int = 1
    cycle_start_date: str = ""
    name_hint: str = ""
    total_days: int = 40
    current_day: int = 1
    daily_logs: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    status: str = "active"  # "active" | "completed"
    cycle_start_day: int = 1

    # ---- فیلدهای رمزنگاری ----
    encrypted: bool = False
    ciphertext: str = ""
    salt: str = ""

    # ---------- تاریخ ----------
    def get_day_date(self, day: int) -> date:
        return date.fromisoformat(self.cycle_start_date) + timedelta(days=day - 1)

    # ---------- وضعیت دوره ----------
    def is_last_day(self) -> bool:
        return self.current_day >= self.total_days

    def is_current_day(self, day) -> bool:
        """آیا این شماره روز، روز جاری دوره‌ی فعلی است؟"""
        try:
            return int(day) == int(self.current_day)
        except (TypeError, ValueError):
            return False

    def progress(self) -> int:
        """موفقیت‌های دوره جاری"""
        return sum(1 for v in self.daily_logs.values()
                   if v.get("result") == "success")

    def total_progress(self) -> int:
        """مجموع موفقیت‌های همه دوره‌ها + دوره جاری"""
        return sum(h.get("days_succeeded", 0) for h in self.history) + self.progress()

    # ---------- لاگ ----------
    def get_today_log(self, d: date | None = None) -> dict:
        key = str(self.current_day)
        if key not in self.daily_logs:
            self.daily_logs[key] = {
                "morning_note": "", "evening_note": "",
                "level_id": None, "score": 0, "result": None,
                "morning_saved": False, "evening_saved": False,
                "date": (d or self.get_day_date(self.current_day)).isoformat(),
            }
        return self.daily_logs[key]

    # ---------- چرخه دوره ----------
    def close_cycle(self, status: str = "completed") -> None:
        self.history.append({
            "cycle": self.cycle_number,
            "start_date": self.cycle_start_date,
            "end_date": self.get_day_date(self.current_day).isoformat(),
            "days_completed": self.current_day,
            "days_succeeded": self.progress(),
            "status": status,
            # اسنپ‌شات مستقل — تا ویرایش بعدی سطح‌ها روی گذشته اثر نگذارد
            "logs": {k: dict(v) for k, v in self.daily_logs.items()},
            "levels": [dict(lv) for lv in self.levels],
        })

    def renew_cycle(self) -> None:
        """بستن دوره جاری و شروع یک دوره مستقل"""
        self.close_cycle("completed")
        self.cycle_number += 1
        self.current_day = 1
        self.daily_logs = {}                     # لاگ‌ها فقط مال دوره جاری
        self.cycle_start_date = (
            date.fromisoformat(self.history[-1]["end_date"]) + timedelta(days=1)
        ).isoformat()

    def restart(self, start_date: date | None = None) -> None:
        """آغاز دوباره‌ی چله‌ی پایان‌یافته: یک دوره‌ی تازه در همین چله.

        دوره‌ی آخر هنگام «پایان چله» با close_cycle بسته شده، پس اینجا
        فقط دوره‌ی جدید باز می‌شود و history دست‌نخورده می‌ماند.
        """
        self.cycle_number += 1
        self.current_day = 1
        self.daily_logs = {}            # ← حیاتی: لاگ‌های دوره‌ی تمام‌شده هنوز روی آبجکت‌اند
        self.cycle_start_date = (start_date or date.today()).isoformat()
        self.status = "active"