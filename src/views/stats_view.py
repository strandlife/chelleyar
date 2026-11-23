from datetime import date, timedelta
import jdatetime
import flet as ft
import flet_charts as fch

from farscal import format_jdate
from theme import elevated_card
from utils import readable_text_color 
from utils import to_persian_digits, resolve_log_level




def _to_jd(gd: date) -> jdatetime.date:
    """میلادی → شمسی (jdatetime.date)"""
    return jdatetime.date.fromgregorian(date=gd)


def _as_gdate(v) -> date:
    """str ISO یا date — هر دو (رکوردهای قدیمیِ pre-fix)"""
    if v is None:
        return None
    if isinstance(v, date):
        return v
    return v if isinstance(v, date) else date.fromisoformat(v)


def build_stats_view(app) -> ft.Control:
    page = app.page
    c = app.current_chelleh
    # ---------- بررسی وجود چله ----------
    if not c:
        return ft.SafeArea(
            content=ft.Column([
                ft.Text("چله‌ای انتخاب نشده"),
                ft.TextButton("بازگشت", on_click=lambda e: app.navigate("/")),
            ], scroll=ft.ScrollMode.AUTO),
            expand=True,
        )

    # ---------- محاسبه آمار ----------
    start = _as_gdate(c.cycle_start_date) or date.today()
    total_score = 0
    done_days = 0
    failed_days = 0
    best_day_score = 0
    best_day_num = 0
    success_level_counts = {}   # {level_index: count}

    levels = [
        {
            "id":    lv.get("id"),
            "title": lv.get("title", "-"),
            "color": lv.get("color", "#9E9E9E"),
            "score": lv.get("score", 0),
        }
        for lv in c.levels
    ]

    level_stats = []

    for lv in levels:
        count = success_level_counts.get(lv.get("id"), 0)
        level_stats.append(level_stat_row(lv, count, done_days))

    for i in range(1, c.total_days + 1):
        rec = c.daily_logs.get(str(i), {})
        result = rec.get("result")

        if result == "success":
            score = rec.get("score", 0)
            lv = resolve_log_level(c, rec)
            total_score += score
            done_days += 1
            # شرط: اولین روز موفق، یا امتیاز بالاتر از بهترین فعلی
            if best_day_num == 0 or score > best_day_score:
                best_day_score, best_day_num = score, i
            if lv:
                lid = lv.get("id")
                success_level_counts[lid] = success_level_counts.get(lid, 0) + 1
            resolved_total = sum(success_level_counts.values())
        elif result == "failure":
            failed_days += 1

    avg = round(total_score / done_days, 1) if done_days else 0
    success_rate = round(done_days / c.total_days * 100) if c.total_days else 0

    # ---------- تفکیک سطوح (بعد از محاسبهٔ آمار) ----------
    resolved_total = sum(success_level_counts.values())
    level_stats = [
        level_stat_row(lv, success_level_counts.get(lv["id"], 0), resolved_total)
        for lv in levels
    ]

    # ---------- کارت‌های خلاصه ----------
    summary_row = ft.ResponsiveRow([
        _stat_card(
            icon=ft.Icons.CHECK_CIRCLE_OUTLINE,
            label="روزهای موفق",
            value=to_persian_digits(f"{done_days}"),
            subtitle=to_persian_digits(f"از {c.total_days} روز"),
            color="#2E7D32",
            col={"xs": 6, "sm": 6, "md": 3},
        ),
        _stat_card(
            icon=ft.Icons.STAR_OUTLINE,
            label="مجموع امتیاز",
            value=to_persian_digits(f"{total_score}"),
            subtitle=to_persian_digits(f"میانگین {avg} در روز"),
            color="#F57C00",
            col={"xs": 6, "sm": 6, "md": 3},
        ),
        _stat_card(
            icon=ft.Icons.TRENDING_UP,
            label="نرخ موفقیت",
            value=to_persian_digits(f"{success_rate}٪"),
            subtitle=to_persian_digits(f"{failed_days} روز شکست"),
            color="#1976D2",
            col={"xs": 6, "sm": 6, "md": 3},
        ),
        _stat_card(
            icon=ft.Icons.EMOJI_EVENTS,
            label="بهترین روز",
            value=to_persian_digits(f"روز {best_day_num}") if best_day_num else "—",
            subtitle=to_persian_digits(f"{best_day_score} امتیاز") if best_day_num else "ثبت نشده",
            color="#7B1FA2",
            col={"xs": 6, "sm": 6, "md": 3},
        ),
    ], spacing=10, run_spacing=10)

    # ---------- نمودار ستونی ----------
    # ✅ بعد
    chart_groups = []
    for i in range(c.total_days):
        day_key = str(i + 1)
        rec = c.daily_logs.get(day_key, {})
        result = rec.get("result")

        day_date_str = format_jdate(
            _to_jd(start + timedelta(days=i)), "d MMMM"
        )

        if result == "success":
            score = rec.get("score", 0)
            # منبع واحد تشخیص سطح — همان تابعی که در آمار و جزئیات استفاده می‌شود
            lv = resolve_log_level(c, rec)
            rod_color = lv["color"] if lv else "#4CAF50"
            tooltip_text = (
                f"روز {i + 1} ({day_date_str}): {score} امتیاز"
            )
        elif result == "failure":
            score = 0
            rod_color = "#C62828"
            tooltip_text = f"روز {i + 1} ({day_date_str}): شکست"
        else:
            score = 0
            rod_color = ft.Colors.with_opacity(0.15, ft.Colors.GREY)
            tooltip_text = f"روز {i + 1} ({day_date_str}): بدون ثبت"

        chart_groups.append(
            fch.BarChartGroup(
                x=i,
                rods=[
                    fch.BarChartRod(
                        from_y=0,
                        to_y=score if score > 0 else 0.1,
                        color=rod_color,
                        width=8,
                        border_radius=3,
                        tooltip=to_persian_digits(tooltip_text),
                    )
                ],
            )
        )


    max_score = max([lv["score"] for lv in levels] + [1])
    max_y = max_score + 1

    grid_interval = 1 if max_y <= 12 else max(1, max_y // 10)
    chart = fch.BarChart(
        groups=chart_groups,
        bottom_axis=fch.ChartAxis(
            labels=[
                fch.ChartAxisLabel(
                    value=j,
                    label=ft.Text(to_persian_digits(str(j + 1)), size=8),
                )
                for j in range(0, c.total_days, max(1, c.total_days // 8))
            ],
            label_size=26,
        ),
        left_axis=fch.ChartAxis(
            label_size=24,
            title=ft.Text("امتیاز", size=10),
        ),
        horizontal_grid_lines=fch.ChartGridLines(
            interval=grid_interval,
            color=ft.Colors.with_opacity(0.1, ft.Colors.GREY),
            width=0.5,
        ),
        tooltip=fch.BarChartTooltip(
            bgcolor=ft.Colors.with_opacity(0.9, "#212121"),
            border_radius=8,
        ),
        max_y=max_y,
        interactive=True,
        expand=True,
    )
    _legend_rows = [
        ft.Row([
            ft.Container(width=12, height=12, bgcolor=lv["color"],
                        border_radius=3),
            ft.Text(lv["title"], size=10, color=ft.Colors.GREY_600,
                    max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
        ], spacing=4)
        for lv in levels
    ]
    _legend_rows.append(
        ft.Row([
            ft.Container(
                width=12, height=12,
                bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREY),
                border_radius=3),
            ft.Text("بدون ثبت", size=10, color=ft.Colors.GREY_600),
        ], spacing=4)
    )

    chart_card = elevated_card(
        ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.BAR_CHART, size=18, color=ft.Colors.PRIMARY),
                ft.Text("نمودار امتیاز روزانه", size=14,
                        weight=ft.FontWeight.BOLD),
            ], spacing=8),
            ft.Container(
                content=chart,
                height=240,
                padding=ft.Padding.only(top=12),
            ),
            ft.Container(
                content=ft.Row(_legend_rows, spacing=14, wrap=True, run_spacing=6),
                padding=ft.Padding.only(top=8),
            ),
        ], 
        spacing=6
        ),
        padding=16,
    )
    
    # ---------- تفکیک بر اساس سطوح ----------
    levels_card = elevated_card(
        ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.LAYERS_OUTLINED, size=18,
                        color=ft.Colors.PRIMARY),
                ft.Text("تفکیک سطوح", size=14,
                        weight=ft.FontWeight.BOLD),
            ], spacing=8),
            ft.Container(height=4),
            *level_stats,

        ], spacing=8),
        padding=16,
    )

    # ---------- جزئیات روزهای انجام‌شده ----------
    detail_rows = []
    for i in range(1, c.total_days + 1):
        rec = c.daily_logs.get(str(i), {})
        if rec.get("result") != "success":
            continue
        lv = resolve_log_level(c, rec)
        title = lv["title"] if lv else "-"
        color = lv["color"] if lv else "#4CAF50"

        # تاریخ تقریبی (روز i ام بعد از شروع دوره)
        d = start + timedelta(days=i - 1)

        detail_rows.append(
            ft.Container(
                content=ft.Row([
                    ft.Container(
                        content=ft.Text(
                            to_persian_digits(str(i)),
                            size=11,
                            color=ft.Colors.WHITE,
                            weight=ft.FontWeight.BOLD
                            ),
                        width=32, height=32,
                        bgcolor=color,
                        border_radius=16,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Column([
                        ft.Text(title, size=12,
                                weight=ft.FontWeight.W_500),
                        ft.Text(
                            format_jdate(_to_jd(d), "d MMMM yyyy"),
                            size=10,
                            color=ft.Colors.GREY_600
                            ),
                    ], spacing=0, expand=True),
                    ft.Container(
                        content=ft.Text(
                            to_persian_digits(f"{rec.get('score', 0)}+"),
                            size=12, color=ft.Colors.WHITE,
                            weight=ft.FontWeight.BOLD),
                        padding=ft.Padding.symmetric(
                            vertical=4, horizontal=10),
                        bgcolor=color,
                        border_radius=10,
                    ),
                ], spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER),
                padding=8,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border_radius=10,
            )
        )
    # ---------- تاریخچه دوره‌ها ----------
    history_card = _build_history_card(c)

    # ---------- بازگشت ----------
    back_row = ft.Row([
        ft.TextButton(
            "بازگشت",
            icon=ft.Icons.ARROW_FORWARD,
            on_click=lambda e: app.navigate("/status"),
            style=ft.ButtonStyle(color=ft.Colors.GREY_700),
        ),
    ])

    # ---------- ساختار نهایی ----------
    return ft.Column([
        ft.Container(
            content=ft.Column([
                summary_row,
                chart_card,
                levels_card,
                history_card if history_card else ft.Container(),
                back_row,
                ft.Container(height=24),
            ], spacing=14),
            padding=ft.Padding.only(left=16, right=16, top=16, bottom=8),
        ),
    ], spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)

# ---------- کارت آمار ----------
def _stat_card(icon, label: str, value: str, subtitle: str,
               color: str, col) -> ft.Container:
    return ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Container(
                    content=ft.Icon(icon, size=18, color=color),
                    padding=8,
                    bgcolor=ft.Colors.with_opacity(0.12, color),
                    border_radius=10,
                ),
                ft.Container(expand=True),
            ]),
            ft.Container(height=4),
            ft.Text(value, size=22, weight=ft.FontWeight.BOLD,
                    color=color),
            ft.Text(label, size=12, weight=ft.FontWeight.W_500),
            ft.Text(subtitle, size=10, color=ft.Colors.GREY_600),
        ], spacing=2),
        padding=14,
        border_radius=14,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border=ft.Border.all(
            1, ft.Colors.with_opacity(0.08, color)),
        shadow=ft.BoxShadow(
            blur_radius=8, spread_radius=0,
            color=ft.Colors.with_opacity(0.04, ft.Colors.BLACK),
            offset=ft.Offset(0, 2),
        ),
        col=col,
    )


# ---------- ردیف تفکیک سطح ----------
def level_stat_row(lv: dict, count: int, successful_total: int) -> ft.Container:
    ratio = count / successful_total if successful_total else 0

    # ---------- جفت رنگ پس‌زمینه/متن ----------
    bg = lv.get("color", "#9E9E9E")        # رنگ سطح = پس‌زمینه (رنگ معنادار)
    fg = readable_text_color(bg)           # متن با کنتراست خودکار
    fg_muted = ft.Colors.with_opacity(0.8, fg)   # متن ثانویه

    return ft.Container(
        content=ft.Row([
            ft.Column([
                ft.Text(
                    lv.get("title", "-"),
                    size=12,
                    weight=ft.FontWeight.W_500,
                    max_lines=1, overflow=ft.TextOverflow.ELLIPSIS,
                    color=fg,
                ),
                ft.Text(
                    to_persian_digits(f"{lv.get('score', 0)} امتیاز"),
                    size=10,
                    color=fg_muted,
                ),
            ], spacing=0, expand=True),
            ft.Column([
                ft.Text(
                    to_persian_digits(f"{count}"),
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=fg,
                ),
                ft.Text(
                    to_persian_digits(f"{int(ratio * 100)}٪"),
                    size=18,
                    color=fg_muted,
                ),
            ], spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.END),
        ], spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.CENTER),
        padding=ft.Padding.symmetric(vertical=6, horizontal=8),
        bgcolor=bg,
        border_radius=10,
    )


# ---------- کارت تاریخچه ----------
def _build_history_card(c) -> ft.Container | None:
    if not c.history:
        return None

    # ✅ بعد
    rows = []
    for h in reversed(c.history):
        # --- گارد تاریخ‌ها ---
        start_raw = h.get("start_date")
        end_raw = h.get("end_date")
        if start_raw and end_raw:
            start_g = _as_gdate(start_raw)
            end_g = _as_gdate(end_raw)
            date_range_line = (
                f"از {format_jdate(_to_jd(start_g), 'd MMMM yyyy')} "
                f"تا {format_jdate(_to_jd(end_g), 'd MMMM yyyy')}"
            )
        else:
            date_range_line = "تاریخ نامشخص" if status in ("completed", "abandoned") else "در حال انجام"

        status = h.get("status")
        is_success = status == "completed"
        is_abandoned = status == "abandoned"
        is_failed = status == 'failed'

        if is_success:
            status_text = "موفق ✅"
            status_color = "#2E7D32"
            status_icon = ft.Icons.CHECK_CIRCLE
        elif is_abandoned:
            status_text = "رها شده ⏸"
            status_color = "#F57C00"
            status_icon = ft.Icons.PAUSE_CIRCLE
        elif is_failed:
            status_text = "شکست خورده"
            status_color = "#F50000"
            status_icon = ft.Icons.REMOVE_CIRCLE
        else:
            status_text = "در حال انجام ⏳"
            status_color = "#1976D2"
            status_icon = ft.Icons.HOURGLASS_EMPTY

        cycle = h.get("cycle", "-")
        days_completed = h.get("days_completed", 0)

        rows.append(
            ft.Container(
                content=ft.Row([
                    ft.Container(
                        content=ft.Icon(status_icon, size=20, color=status_color),
                        padding=8,
                        bgcolor=ft.Colors.with_opacity(0.12, status_color),
                        border_radius=10,
                    ),
                    ft.Column([
                        ft.Row([
                            ft.Text(
                                to_persian_digits(f"دوره {cycle}"),
                                size=12,
                                weight=ft.FontWeight.BOLD,
                            ),
                            
                            ft.Text(
                                date_range_line,
                                size=10,
                                color=ft.Colors.GREY_600,
                            ),
                            ft.Container(
                                content=ft.Text(
                                    status_text,
                                    size=10,
                                    color=ft.Colors.WHITE,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                padding=ft.Padding.symmetric(
                                    vertical=2, horizontal=8),
                                bgcolor=status_color,
                                border_radius=8,
                            ),
                        ], spacing=8),
                        
                        ft.Text(
                            to_persian_digits(f"{days_completed} روز موفق"),
                            size=10,
                        ),
                    ], spacing=2, expand=True),
                ], spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER),
                padding=10,
                bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
                border_radius=12,
            )
        )

    return elevated_card(
        ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.HISTORY, size=18, color=ft.Colors.PRIMARY),
                ft.Text("تاریخچه دوره‌ها", size=14,
                        weight=ft.FontWeight.BOLD),
                ft.Container(expand=True),
                ft.Container(
                    content=ft.Text(
                        to_persian_digits(f"{len(c.history)} دوره"),
                        size=10,
                        color=ft.Colors.WHITE,
                        weight=ft.FontWeight.BOLD),
                    padding=ft.Padding.symmetric(vertical=4, horizontal=10),
                    bgcolor=ft.Colors.PRIMARY,
                    border_radius=10,
                ),
            ], spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Container(height=4),
            ft.Column(rows, spacing=8),
        ], spacing=8),
        padding=16,
    )