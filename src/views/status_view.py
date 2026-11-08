from datetime import date, timedelta
import flet as ft
import jdatetime
from farscal import format_jdate

from utils import _is_desktop, readable_text_color, to_persian_digits


def _to_jd(gd: date) -> jdatetime.date:
    """میلادی → شمسی (jdatetime.date)"""
    return jdatetime.date.fromgregorian(date=gd)

def _as_gdate(v) -> date:
    """تحمل هر دو نوع: str ISO یا date (رکوردهای قدیمی تاریخچه)"""
    return v if isinstance(v, date) else date.fromisoformat(v)

def _build_past_cycle_tile(app, h, desktop=False) -> ft.Control:
    is_success = h.get("status") == "completed"
    color = "#2E7D32" if is_success else "#C62828"
    icon = ft.Icons.CHECK_CIRCLE if is_success else ft.Icons.CANCEL

    body = ft.Column([
        ft.Row([
            ft.Icon(ft.Icons.DATE_RANGE, size=14, color=ft.Colors.GREY_600),
            ft.Text(
                f"از {format_jdate(_to_jd(_as_gdate(h['start_date'])), 'd MMMM yyyy')}"
                f" تا {format_jdate(_to_jd(_as_gdate(h['end_date'])), 'd MMMM yyyy')}",
                size=11, color=ft.Colors.GREY_600),
        ], spacing=6),
        ft.Row([
            _mini_stat("موفق", h.get("days_succeeded", 0), "#2E7D32"),
            _mini_stat("طول دوره", h.get("days_completed", 0), ft.Colors.GREY_700),
        ], spacing=8),
    ], spacing=6)

    # اگر لاگ‌ها آرشیو شده باشند، شبکه‌ی گذشته هم نمایش داده می‌شود
    if h.get("logs"):
        body.controls.append(ft.Container(height=6))
        body.controls.append(_build_archive_grid(app, h, desktop))

    return ft.ExpansionTile(
        title=ft.Text(f"دوره {to_persian_digits(str(h['cycle']))}",
                      size=13, weight=ft.FontWeight.BOLD),
        subtitle=ft.Text("تمام‌شده" if is_success else "شکست خورده",
                         size=10, color=ft.Colors.GREY_600),
        leading=ft.Container(
            content=ft.Icon(icon, color=ft.Colors.WHITE, size=18),
            width=32, height=32, bgcolor=color, border_radius=16,
            alignment=ft.Alignment.CENTER),
        controls=[ft.Container(content=body, padding=ft.Padding.only(bottom=8))],
        #initially_expanded=False,
        icon_color=ft.Colors.GREY_600,
    )


def _mini_stat(label, value, color) -> ft.Container:
    return ft.Container(
        content=ft.Row([
            ft.Text(f"{label}:", size=10, color=ft.Colors.GREY_600),
            ft.Text(f"{to_persian_digits(str(value))} روز",
                    size=11, weight=ft.FontWeight.BOLD, color=color),
        ], spacing=4),
        padding=ft.Padding.symmetric(vertical=3, horizontal=8),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST, border_radius=8,
    )

def _build_cycles_section(app, c, desktop=False) -> ft.Control:
    # ---- دوره جاری (همیشه باز) ----

    current_block = ft.Column([
        _cycle_badge_row(c, desktop),
        ft.Container(height=10),
        _build_day_grid(app, c, desktop),
    ], spacing=0)

    children = [current_block]

    # ---- دوره‌های گذشته: جدیدترین اول ----
    for h in reversed(c.history):
        if c.status == 'completed':
            children = [
                ft.Button(
                    'آغاز دوباره دوره', 
                    on_click=lambda e: app.restart_chelleh(c),
                    style=ft.ButtonStyle(bgcolor=ft.Colors.PRIMARY, color=ft.Colors.WHITE),
                    ),
                ft.Container(height=10),
                ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
                _build_past_cycle_tile(app, h, desktop),
            ]
        else:
            children += [
                ft.Container(height=10),
                ft.Divider(height=1, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK)),
                _build_past_cycle_tile(app, h, desktop),
            ]

    if c.status == 'completed':
        return ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.HISTORY, size=18, color=ft.Colors.PRIMARY),
                    ft.Text("دوره‌ها", size=15 if desktop else 14, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True),
                ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Container(height=4),
                *children,
            ], spacing=0),
            padding=16, border_radius=16,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.04, ft.Colors.BLACK),
                                offset=ft.Offset(0, 2)),
        )
    else:
        return ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.HISTORY, size=18, color=ft.Colors.PRIMARY),
                    ft.Text("دوره‌ها", size=15 if desktop else 14, weight=ft.FontWeight.BOLD),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text(
                            f"{to_persian_digits(str(c.cycle_number))} دوره",
                            size=10, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                        padding=ft.Padding.symmetric(vertical=3, horizontal=10),
                        bgcolor=ft.Colors.PRIMARY, border_radius=8),
                ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Container(height=4),
                ft.Text("برای ثبت یادداشت و وضعیت، روی هر روز کلیک کنید",
                        size=11, color=ft.Colors.GREY_600),
                ft.Container(height=10),
                *children,
            ], spacing=0),
            padding=16, border_radius=16,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.04, ft.Colors.BLACK),
                                offset=ft.Offset(0, 2)),
        )

def _cycle_badge_row(c, desktop=False) -> ft.Row:
    return ft.Row([
        ft.Container(
            content=ft.Text(f"دوره {to_persian_digits(str(c.cycle_number))}",
                            size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            padding=ft.Padding.symmetric(vertical=4, horizontal=10),
            bgcolor=ft.Colors.PRIMARY, border_radius=8),
        ft.Container(
            content=ft.Text("جاری", size=10, color=ft.Colors.PRIMARY, weight=ft.FontWeight.BOLD),
            padding=ft.Padding.symmetric(vertical=4, horizontal=8),
            bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.PRIMARY), border_radius=8),
        ft.Container(expand=True),
        ft.Text(f"روز {to_persian_digits(str(c.current_day))} از "
                f"{to_persian_digits(str(c.total_days))}",
                size=12, color=ft.Colors.GREY_600),
    ], vertical_alignment=ft.CrossAxisAlignment.CENTER)

def build_status_view(app) -> ft.Control:
    c = app.current_chelleh
    
    if not c:
        return ft.Container(content=ft.Text("چله‌ای انتخاب نشده"), padding=40)

    desktop = _is_desktop(app)

    body = ft.ResponsiveRow([
        ft.Container(_build_summary_card(c, desktop), col=12),
        ft.Container(_build_cycles_section(app, c, desktop), col=12),
    ], spacing=20, run_spacing=20)

    return ft.Column(
        [ft.Container(
            content=body,
            padding=ft.Padding(left=40 if desktop else 16, right=40 if desktop else 16,
                               top=24 if desktop else 16, bottom=32 if desktop else 24),
        )],
        spacing=0, scroll=ft.ScrollMode.AUTO, expand=True,
    )

# ---------- کارت خلاصه ----------
def _build_summary_card(c, desktop=False) -> ft.Container:
    prog = c.progress()
    is_done = c.status == "completed"
    ratio = prog / c.total_days if c.total_days else 0

    if is_done:
        status_label = "تکمیل شده ✅"
        status_color = "#2E7D32"
    else:
        current_day = to_persian_digits(str(c.current_day))
        total_days = to_persian_digits(str(c.total_days))
        status_label = f"روز {current_day} از {total_days}"
        status_color = ft.Colors.PRIMARY

    return ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    c.name,
                                    size=18 if desktop else 16,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Text(
                                    c.task,
                                    size=12 if desktop else 11,
                                    color=ft.Colors.GREY_600,
                                ),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        ft.Container(
                            content=ft.Text(
                                status_label,
                                size=11 if desktop else 10,
                                color=ft.Colors.WHITE,
                                weight=ft.FontWeight.BOLD,
                            ),
                            padding=ft.Padding.symmetric(
                                vertical=6, horizontal=14 if desktop else 12
                            ),
                            bgcolor=status_color,
                            border_radius=10,
                        ),
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(height=10),
                ft.Row(
                    [
                        ft.Text(
                            f"{to_persian_digits(str(prog))} روز موفق",
                            size=12 if desktop else 11,
                            color=ft.Colors.GREY_600,
                        ),
                        ft.Container(expand=True),
                        ft.Text(
                            f"دوره {to_persian_digits(str(c.cycle_number))}",
                            size=12 if desktop else 11,
                            color=ft.Colors.GREY_600,
                        ),
                    ]
                ),
                ft.Container(height=4),
                ft.ProgressBar(
                    value=ratio,
                    color=ft.Colors.PRIMARY,
                    bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.PRIMARY),
                    height=8,
                    border_radius=4,
                ),
            ]
        ),
        padding=20 if desktop else 16,
        border_radius=16,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        shadow=ft.BoxShadow(
            blur_radius=10, spread_radius=0,
            color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK),
            offset=ft.Offset(0, 3),
        ),
    )

def _make_day_cell(app, i, day_label, *, rec, levels, locked, is_current,
                   desktop=False) -> ft.Container:
    result = rec.get("result")

    if result == "success":
        lv = next((x for x in levels if x.get("id") == rec.get("level_id")), None)
        if lv is None:
            li = rec.get("level_index")
            if isinstance(li, int) and 0 <= li < len(levels):
                lv = levels[li]
        bg = lv["color"] if lv else "#2E7D32"
        fg = readable_text_color(bg)
    elif result == "failure":
        bg, fg = "#C62828", ft.Colors.WHITE
    elif locked:
        bg, fg = ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.GREY_500
    elif is_current:
        bg, fg = ft.Colors.SECONDARY_CONTAINER, ft.Colors.PRIMARY
    else:
        bg, fg = ft.Colors.SURFACE_CONTAINER_HIGHEST, ft.Colors.GREY_600

    if result == "success":
        icon = ft.Icon(ft.Icons.CHECK, size=15, color=fg)
    elif result == "failure":
        icon = ft.Icon(ft.Icons.CLOSE, size=15, color=fg)
    elif locked:
        icon = ft.Icon(ft.Icons.LOCK, size=15, color=fg)
    else:
        icon = ft.Container(width=15)

    if _is_desktop(app):
        row = ft.Row([
            ft.Text(to_persian_digits(str(i)), size=15, weight=ft.FontWeight.BOLD,
                    color=fg, expand=2),
            ft.Text(day_label, size=12 if desktop else 10, color=fg, expand=2),
            ft.Container(icon, expand=1,
                        alignment=ft.Alignment.CENTER),
            ],
            spacing=4,
            margin=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
    else:
        row = ft.Row([
            ft.Column(
                [ft.Text(to_persian_digits(str(i)), size=15, weight=ft.FontWeight.BOLD,
                        color=fg),
                ft.Text(day_label, size=14 if desktop else 10, color=fg)],
                expand=3,
                spacing=0,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Container(icon, expand=1,alignment=ft.Alignment.CENTER),
            ],
            spacing=0,
            #margin=5,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    clickable = not locked
    return ft.Container(
        content=row, 
        height=52 if desktop else 48,
        bgcolor=bg, 
        border=ft.Border.all(2, ft.Colors.PRIMARY) if is_current else None,
        border_radius=10, 
        alignment=ft.Alignment.CENTER,
        ink=clickable,
        on_click=(lambda e: (setattr(app, "selected_day", i), app.navigate("/day")))
                 if clickable else None,
        tooltip="این روز هنوز نرسیده" if locked else None,
        col={"xs": 3, "sm": 2, "md": 2, "lg": 1.5, "xl": 1.5},
        animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
    )


def _build_day_grid(app, c, desktop=False) -> ft.Control:
    cells = []
    for i in range(1, c.total_days + 1):
        d = c.get_day_date(i)
        cells.append(
            _make_day_cell(
                app, i, format_jdate(_to_jd(d), "d MMMM"),
                rec=c.daily_logs.get(str(i), {}), levels=c.levels,
                locked=d > date.today(),
                is_current=c.is_current_day(i) and c.status == "active",
                desktop=desktop)
            )
    return ft.ResponsiveRow(cells, spacing=6, run_spacing=6)


def _build_archive_grid(app, h, desktop=False) -> ft.Control:
    logs, levels = h.get("logs") or {}, h.get("levels") or []
    start = _as_gdate(h["start_date"])
    cells = []
    for i in range(1, int(h.get("days_completed", 0)) + 1):
        d = start + timedelta(days=i - 1)
        cells.append(
            _make_day_cell(
                app, i, format_jdate(_to_jd(d), "d MMMM"),
                rec=logs.get(str(i), {}), levels=levels,
                locked=True, is_current=False, desktop=desktop)
            )   # فقط‌خواندنی
    return ft.ResponsiveRow(cells, spacing=6, run_spacing=6)