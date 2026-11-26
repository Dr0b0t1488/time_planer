"""Главное окно — современный дашборд с расписанием МЭШ, делами и заметками."""

from datetime import datetime, timedelta

from PyQt6.QtCore import QDate, Qt, QTimer, QSize
from PyQt6.QtGui import QFont, QIcon, QColor
from PyQt6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpacerItem,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.free_time import calculate_free_slots, get_total_free_time_summary
from database.models import (
    delete_event,
    get_events_by_date,
    get_lessons_by_date,
    get_notes,
    get_user_session,
    save_note,
    toggle_event_status,
)
from mesh_api.schedule_fetcher import MeshAuthExpiredError, sync_schedule_for_day, sync_week_schedule
from ui.event_dialog import EventDialog
from ui.chat_window import ChatWindow
from ui.login_window import LoginWindow

CAT_LABELS = {
    "doctor": "Врач",
    "after_school": "После учёбы",
    "homework": "Домашка",
    "personal": "Личное",
}

CAT_COLORS = {
    "doctor": "#EF4444",
    "after_school": "#8B5CF6",
    "homework": "#F59E0B",
    "personal": "#3B82F6",
}

WEEKDAYS_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
MONTHS_RU = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]


def _fmt_date_ru(date_str: str) -> str:
    """2026-11-26 -> 26 ноября 2026"""
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return f"{d.day} {MONTHS_RU[d.month - 1]} {d.year}"
    except ValueError:
        return date_str


def _fmt_weekday_ru(date_str: str) -> str:
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return WEEKDAYS_RU[d.weekday()]
    except ValueError:
        return ""


class _HLine(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setObjectName("HLine")


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("МЭШ-Планировщик")
        self.resize(1400, 860)
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self._build_ui()
        self.refresh()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(60_000)

    # ══════════════════════════════════════════════════════════
    #  СТРОИТЕЛЬСТВО UI
    # ══════════════════════════════════════════════════════════

    def _build_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._build_sidebar())
        layout.addWidget(self._build_content(), stretch=1)

    # ── Боковое меню ──────────────────────────────────────────

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Лого
        logo_w = QWidget()
        logo_w.setObjectName("LogoBlock")
        logo_l = QVBoxLayout(logo_w)
        logo_l.setContentsMargins(20, 28, 20, 20)
        logo_l.setSpacing(3)
        logo = QLabel("МЭШ-Планировщик")
        logo.setObjectName("AppLogo")
        logo_l.addWidget(logo)
        sub = QLabel("Умный дневник школьника")
        sub.setObjectName("AppSubtitle")
        logo_l.addWidget(sub)
        layout.addWidget(logo_w)

        layout.addWidget(_HLine())

        # Навигация
        self._pages = QStackedWidget()
        nav_items = [
            ("Дашборд", self._build_dashboard_page),
            ("Расписание", self._build_schedule_page),
            ("Свободное время", self._build_free_page),
            ("Мои дела", self._build_events_page),
            ("Заметки", self._build_notes_page),
        ]

        nav_block = QWidget()
        nav_block.setObjectName("NavBlock")
        nav_l = QVBoxLayout(nav_block)
        nav_l.setContentsMargins(10, 12, 10, 12)
        nav_l.setSpacing(2)

        self._nav_btns: list[QPushButton] = []
        for label, builder in nav_items:
            page = builder()
            self._pages.addWidget(page)
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            idx = len(self._nav_btns)
            btn.clicked.connect(lambda _, i=idx: self._switch_page(i))
            nav_l.addWidget(btn)
            self._nav_btns.append(btn)

        self._nav_btns[0].setChecked(True)
        layout.addWidget(nav_block)

        chat_btn = QPushButton("Чат с ИИ")
        chat_btn.setObjectName("NavButton")
        chat_btn.clicked.connect(self._open_ai_chat)
        layout.addWidget(chat_btn)
        layout.addStretch()

        layout.addWidget(_HLine())

        # Аккаунт
        self._account_card = self._build_account_card()
        layout.addWidget(self._account_card)

        return sidebar

    def _build_account_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("AccountCard")
        vl = QVBoxLayout(card)
        vl.setContentsMargins(14, 14, 14, 14)
        vl.setSpacing(4)

        self._acc_avatar = QLabel("N")
        self._acc_avatar.setObjectName("Avatar")
        self._acc_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._acc_avatar.setFixedSize(40, 40)

        self._acc_name_lbl = QLabel("Не подключено")
        self._acc_name_lbl.setObjectName("AccountName")
        self._acc_name_lbl.setWordWrap(True)

        self._acc_detail_lbl = QLabel("Войдите в МЭШ")
        self._acc_detail_lbl.setObjectName("AccountDetail")

        top_row = QHBoxLayout()
        top_row.setSpacing(10)
        top_row.addWidget(self._acc_avatar)
        name_col = QVBoxLayout()
        name_col.setSpacing(2)
        name_col.addWidget(self._acc_name_lbl)
        name_col.addWidget(self._acc_detail_lbl)
        top_row.addLayout(name_col, stretch=1)
        vl.addLayout(top_row)

        hl = QHBoxLayout()
        hl.setSpacing(6)
        login_btn = QPushButton("Войти в МЭШ")
        login_btn.setObjectName("AccountAction")
        login_btn.clicked.connect(self._open_login)
        hl.addWidget(login_btn)

        sync_btn = QPushButton("Загрузить")
        sync_btn.setObjectName("AccountAction")
        sync_btn.clicked.connect(self._sync_mesh)
        hl.addWidget(sync_btn)

        self._logout_btn = QPushButton("Выйти")
        self._logout_btn.setObjectName("AccountDanger")
        self._logout_btn.clicked.connect(self._logout)
        self._logout_btn.setVisible(False)
        hl.addWidget(self._logout_btn)

        vl.addLayout(hl)
        return card

    # ── Контентная часть ───────────────────────────────────────

    def _build_content(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("ContentArea")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Верхняя шапка с датой и навигацией по датам
        header = QFrame()
        header.setObjectName("PageHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 0, 24, 0)
        hl.setSpacing(12)

        self._page_title_lbl = QLabel("Дашборд")
        self._page_title_lbl.setObjectName("PageTitle")
        hl.addWidget(self._page_title_lbl)

        hl.addStretch()

        # Навигация по дате (стрелки + дата)
        prev_btn = QPushButton("< Назад")
        prev_btn.setObjectName("DateNavBtn")
        prev_btn.clicked.connect(self._prev_day)
        hl.addWidget(prev_btn)

        self._date_lbl = QLabel()
        self._date_lbl.setObjectName("DateDisplay")
        self._date_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._date_lbl.setMinimumWidth(180)
        hl.addWidget(self._date_lbl)

        next_btn = QPushButton("Вперед >")
        next_btn.setObjectName("DateNavBtn")
        next_btn.clicked.connect(self._next_day)
        hl.addWidget(next_btn)

        today_btn = QPushButton("Сегодня")
        today_btn.setObjectName("PrimaryBtn")
        today_btn.clicked.connect(self._go_today)
        hl.addWidget(today_btn)

        layout.addWidget(header)

        # Стек страниц
        layout.addWidget(self._pages, stretch=1)

        return frame

    # ══════════════════════════════════════════════════════════
    #  СТРАНИЦЫ
    # ══════════════════════════════════════════════════════════

    # ── Дашборд ───────────────────────────────────────────────

    def _build_dashboard_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("PageWidget")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Строка из 3 статусных карточек
        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)

        self._dash_lessons_card = self._make_stat_card("Уроков", "—", "на сегодня", "#6366F1")
        self._dash_free_card = self._make_stat_card("Свободно", "—", "часов сегодня", "#10B981")
        self._dash_events_card = self._make_stat_card("Дел", "—", "запланировано", "#F59E0B")

        stats_row.addWidget(self._dash_lessons_card)
        stats_row.addWidget(self._dash_free_card)
        stats_row.addWidget(self._dash_events_card)
        layout.addLayout(stats_row)

        # Две колонки: расписание + дела
        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        # Расписание сегодня (мини-таблица)
        sched_frame = QFrame()
        sched_frame.setObjectName("Card")
        sched_l = QVBoxLayout(sched_frame)
        sched_l.setContentsMargins(0, 0, 0, 0)
        sched_l.setSpacing(0)

        sched_header = QFrame()
        sched_header.setObjectName("CardHeader")
        sh_l = QHBoxLayout(sched_header)
        sh_l.setContentsMargins(16, 12, 16, 12)
        sh_l.setSpacing(0)
        sh_l.addWidget(self._card_title("Расписание на сегодня"))
        sh_l.addStretch()
        see_all = QPushButton("Смотреть все")
        see_all.setObjectName("LinkBtn")
        see_all.clicked.connect(lambda: self._switch_page(1))
        sh_l.addWidget(see_all)
        sched_l.addWidget(sched_header)
        sched_l.addWidget(_HLine())

        self._dash_schedule_table = QTableWidget(0, 4)
        self._dash_schedule_table.setHorizontalHeaderLabels(["Время", "Предмет", "Каб.", "Учитель"])
        h = self._dash_schedule_table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self._dash_schedule_table.verticalHeader().setVisible(False)
        self._dash_schedule_table.setShowGrid(False)
        self._dash_schedule_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._dash_schedule_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._dash_schedule_table.setFrameShape(QFrame.Shape.NoFrame)
        self._dash_schedule_table.verticalHeader().setDefaultSectionSize(42)
        sched_l.addWidget(self._dash_schedule_table, stretch=1)

        self._dash_no_lessons = QLabel("Нет уроков. Войдите в МЭШ и нажмите «Загрузить».")
        self._dash_no_lessons.setObjectName("HintLabel")
        self._dash_no_lessons.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._dash_no_lessons.setContentsMargins(0, 24, 0, 24)
        sched_l.addWidget(self._dash_no_lessons)

        bottom.addWidget(sched_frame, stretch=3)

        # Правая колонка: свободное время + дела
        right_col = QVBoxLayout()
        right_col.setSpacing(16)

        # Свободное время
        free_frame = QFrame()
        free_frame.setObjectName("Card")
        free_l = QVBoxLayout(free_frame)
        free_l.setContentsMargins(16, 14, 16, 14)
        free_l.setSpacing(8)
        free_l.addWidget(self._card_title("Свободное время"))
        self._dash_free_label = QLabel("—")
        self._dash_free_label.setObjectName("BigNumber")
        free_l.addWidget(self._dash_free_label)
        self._dash_free_desc = QLabel("данные загружаются...")
        self._dash_free_desc.setObjectName("CardSubtitle")
        free_l.addWidget(self._dash_free_desc)
        right_col.addWidget(free_frame)

        # Ближайшие дела
        events_frame = QFrame()
        events_frame.setObjectName("Card")
        ev_l = QVBoxLayout(events_frame)
        ev_l.setContentsMargins(0, 0, 0, 0)
        ev_l.setSpacing(0)

        ev_hdr = QFrame()
        ev_hdr.setObjectName("CardHeader")
        evh_l = QHBoxLayout(ev_hdr)
        evh_l.setContentsMargins(16, 12, 16, 12)
        evh_l.addWidget(self._card_title("Мои дела"))
        evh_l.addStretch()
        see_ev = QPushButton("Смотреть все")
        see_ev.setObjectName("LinkBtn")
        see_ev.clicked.connect(lambda: self._switch_page(3))
        evh_l.addWidget(see_ev)
        ev_l.addWidget(ev_hdr)
        ev_l.addWidget(_HLine())

        self._dash_events_list = QListWidget()
        self._dash_events_list.setObjectName("CompactList")
        self._dash_events_list.setFrameShape(QFrame.Shape.NoFrame)
        ev_l.addWidget(self._dash_events_list)

        right_col.addWidget(events_frame, stretch=1)

        bottom.addLayout(right_col, stretch=2)
        layout.addLayout(bottom, stretch=1)

        return w

    # ── Расписание (полная таблица) ────────────────────────────

    def _build_schedule_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("PageWidget")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # Подзаголовок-инфо
        self._schedule_info_lbl = QLabel("Загрузка...")
        self._schedule_info_lbl.setObjectName("InfoLabel")
        layout.addWidget(self._schedule_info_lbl)

        # Таблица уроков
        frame = QFrame()
        frame.setObjectName("Card")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(0, 0, 0, 0)
        fl.setSpacing(0)

        self._lessons_table = QTableWidget(0, 5)
        self._lessons_table.setHorizontalHeaderLabels(["Время", "Предмет", "Каб.", "Учитель", "Домашнее задание"])
        h = self._lessons_table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        h.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self._lessons_table.verticalHeader().setVisible(False)
        self._lessons_table.verticalHeader().setDefaultSectionSize(50)
        self._lessons_table.setShowGrid(False)
        self._lessons_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._lessons_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._lessons_table.setAlternatingRowColors(True)
        self._lessons_table.setFrameShape(QFrame.Shape.NoFrame)
        fl.addWidget(self._lessons_table)

        layout.addWidget(frame, stretch=1)
        return w

    # ── Свободное время ───────────────────────────────────────

    def _build_free_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("PageWidget")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Статусные карточки
        cards_row = QHBoxLayout()
        cards_row.setSpacing(14)
        self._free_total_card = self._make_stat_card("Свободно", "—", "часов сегодня", "#10B981")
        self._free_slots_card = self._make_stat_card("Промежутков", "—", "свободных окон", "#6366F1")
        cards_row.addWidget(self._free_total_card)
        cards_row.addWidget(self._free_slots_card)
        cards_row.addStretch()
        layout.addLayout(cards_row)

        # Список окон
        frame = QFrame()
        frame.setObjectName("Card")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(0, 0, 0, 0)

        hdr = QFrame()
        hdr.setObjectName("CardHeader")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(16, 12, 16, 12)
        hl.addWidget(self._card_title("Окна свободного времени"))
        fl.addWidget(hdr)
        fl.addWidget(_HLine())

        self._free_list = QListWidget()
        self._free_list.setObjectName("SlotList")
        self._free_list.setFrameShape(QFrame.Shape.NoFrame)
        fl.addWidget(self._free_list)

        layout.addWidget(frame, stretch=1)
        return w

    # ── Мои дела ──────────────────────────────────────────────

    def _build_events_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("PageWidget")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # Кнопка добавления
        top_row = QHBoxLayout()
        top_row.addStretch()
        add_btn = QPushButton("+ Добавить дело")
        add_btn.setObjectName("PrimaryBtn")
        add_btn.clicked.connect(lambda: self._open_event_dialog())
        top_row.addWidget(add_btn)
        layout.addLayout(top_row)

        frame = QFrame()
        frame.setObjectName("Card")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(0, 0, 0, 0)

        self._events_list = QListWidget()
        self._events_list.setObjectName("EventList")
        self._events_list.setFrameShape(QFrame.Shape.NoFrame)
        fl.addWidget(self._events_list)

        layout.addWidget(frame, stretch=1)
        return w

    # ── Заметки ───────────────────────────────────────────────

    def _build_notes_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("PageWidget")
        layout = QVBoxLayout(w)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        frame = QFrame()
        frame.setObjectName("Card")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(0, 0, 0, 0)

        hdr = QFrame()
        hdr.setObjectName("CardHeader")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(16, 12, 16, 12)
        hl.addWidget(self._card_title("Заметка на день"))
        hl.addStretch()
        save_btn = QPushButton("Сохранить")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save_note)
        hl.addWidget(save_btn)
        fl.addWidget(hdr)
        fl.addWidget(_HLine())

        self._note_edit = QTextEdit()
        self._note_edit.setObjectName("NoteEdit")
        self._note_edit.setPlaceholderText("Запишите здесь мысли, планы или задачи на день...")
        fl.addWidget(self._note_edit)

        layout.addWidget(frame, stretch=1)
        return w

    # ══════════════════════════════════════════════════════════
    #  ВСПОМОГАТЕЛЬНЫЕ ВИДЖЕТЫ
    # ══════════════════════════════════════════════════════════

    def _make_stat_card(self, title: str, value: str, subtitle: str, color: str) -> QFrame:
        card = QFrame()
        card.setObjectName("StatCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(4)

        t = QLabel(title)
        t.setObjectName("StatTitle")
        layout.addWidget(t)

        v = QLabel(value)
        v.setObjectName("StatValue")
        v.setStyleSheet(f"color: {color};")
        layout.addWidget(v)

        s = QLabel(subtitle)
        s.setObjectName("StatSubtitle")
        layout.addWidget(s)

        # Храним ссылку на value-label для обновления
        card._value_label = v  # type: ignore[attr-defined]
        return card

    def _card_title(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("CardTitle")
        return lbl

    # ══════════════════════════════════════════════════════════
    #  ОБНОВЛЕНИЕ ДАННЫХ
    # ══════════════════════════════════════════════════════════

    def refresh(self) -> None:
        self._refresh_date_display()
        self._refresh_account()
        lessons = get_lessons_by_date(self.current_date)
        events = get_events_by_date(self.current_date)
        self._refresh_lessons(lessons)
        self._refresh_free(self.current_date)
        self._refresh_events(events)
        self._refresh_notes()
        self._refresh_dashboard(lessons, events)

    def _refresh_date_display(self) -> None:
        wd = _fmt_weekday_ru(self.current_date)
        d = _fmt_date_ru(self.current_date)
        self._date_lbl.setText(f"{wd}, {d}")

    def _refresh_account(self) -> None:
        sess = get_user_session()
        if sess and sess.get("mesh_token"):
            name = sess.get("full_name") or "МЭШ подключён"
            short = name[0].upper() if name else "M"
            self._acc_avatar.setText(short)
            self._acc_name_lbl.setText(name)
            class_info = "11-Б, Школа 1357" if "Варламов" in name else ""
            self._acc_detail_lbl.setText(class_info or "Аккаунт МЭШ подключён")
            self._logout_btn.setVisible(True)
        else:
            self._acc_avatar.setText("?")
            self._acc_name_lbl.setText("Не подключено")
            self._acc_detail_lbl.setText("Войдите в МЭШ")
            self._logout_btn.setVisible(False)

    def _refresh_dashboard(self, lessons: list[dict], events: list[dict]) -> None:
        # Статусные карточки дашборда
        self._dash_lessons_card._value_label.setText(str(len(lessons)))  # type: ignore[attr-defined]
        free_slots = calculate_free_slots(self.current_date)
        total_free = get_total_free_time_summary(self.current_date)
        self._dash_free_card._value_label.setText(total_free or "—")  # type: ignore[attr-defined]
        self._dash_events_card._value_label.setText(str(len(events)))  # type: ignore[attr-defined]

        # Мини-расписание
        self._dash_schedule_table.setRowCount(0)
        if lessons:
            self._dash_no_lessons.setVisible(False)
            self._dash_schedule_table.setVisible(True)
            for i, l in enumerate(lessons):
                self._dash_schedule_table.insertRow(i)
                self._dash_schedule_table.setItem(i, 0, QTableWidgetItem(f"{l['start_time']} – {l['end_time']}"))
                self._dash_schedule_table.setItem(i, 1, QTableWidgetItem(l["subject"]))
                self._dash_schedule_table.setItem(i, 2, QTableWidgetItem(l.get("room", "")))
                self._dash_schedule_table.setItem(i, 3, QTableWidgetItem(l.get("teacher", "")))
        else:
            self._dash_schedule_table.setVisible(False)
            self._dash_no_lessons.setVisible(True)

        # Свободное время на дашборде
        self._dash_free_label.setText(total_free or "—")
        if free_slots:
            self._dash_free_desc.setText(f"Свободных окон: {len(free_slots)}")
        else:
            self._dash_free_desc.setText("Данные недоступны или день свободный")

        # Дела на дашборде
        self._dash_events_list.clear()
        if not events:
            self._dash_events_list.addItem("Дел нет — добавьте в разделе «Мои дела»")
        else:
            for ev in events:
                cat = CAT_LABELS.get(ev["category"], ev["category"])
                label = f"{ev['start_time']}  {ev['title']}  [{cat}]"
                self._dash_events_list.addItem(label)

    def _refresh_lessons(self, lessons: list[dict]) -> None:
        date_str = _fmt_date_ru(self.current_date)
        wd = _fmt_weekday_ru(self.current_date)
        self._lessons_table.setRowCount(0)
        if not lessons:
            self._schedule_info_lbl.setText(
                f"{wd}, {date_str} — уроков нет. Войдите в МЭШ и нажмите «Загрузить»."
            )
            return
        self._schedule_info_lbl.setText(f"{wd}, {date_str} — {len(lessons)} уроков")
        for i, l in enumerate(lessons):
            self._lessons_table.insertRow(i)
            items = [
                QTableWidgetItem(f"{l['start_time']} – {l['end_time']}"),
                QTableWidgetItem(l["subject"]),
                QTableWidgetItem(l.get("room", "")),
                QTableWidgetItem(l.get("teacher", "")),
                QTableWidgetItem(l.get("homework", "")),
            ]
            for col, item in enumerate(items):
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self._lessons_table.setItem(i, col, item)

    def _refresh_free(self, date: str) -> None:
        free_slots = calculate_free_slots(date)
        total_str = get_total_free_time_summary(date)

        self._free_total_card._value_label.setText(total_str or "—")  # type: ignore[attr-defined]
        self._free_slots_card._value_label.setText(str(len(free_slots)))  # type: ignore[attr-defined]

        self._free_list.clear()
        if not free_slots:
            self._free_list.addItem("Свободных окон нет")
            return

        for slot in free_slots:
            mins = slot["duration_min"]
            h, m = divmod(mins, 60)
            if h and m:
                dur_str = f"{h} ч {m} мин"
            elif h:
                dur_str = f"{h} ч"
            else:
                dur_str = f"{m} мин"

            row = QFrame()
            row.setObjectName("SlotRow")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(16, 12, 16, 12)
            rl.setSpacing(16)

            time_lbl = QLabel(f"{slot['start']} – {slot['end']}")
            time_lbl.setObjectName("SlotTime")
            rl.addWidget(time_lbl)

            dur_lbl = QLabel(dur_str)
            dur_lbl.setObjectName("SlotDuration")
            rl.addWidget(dur_lbl, stretch=1)

            plan_btn = QPushButton("Запланировать дело")
            plan_btn.setObjectName("SmallGreenBtn")
            plan_btn.clicked.connect(
                lambda _, s=slot["start"], e=slot["end"]: (
                    self._switch_page(3),
                    self._open_event_dialog(start_time=s, end_time=e),
                )
            )
            rl.addWidget(plan_btn)

            item = QListWidgetItem(self._free_list)
            item.setSizeHint(row.sizeHint())
            self._free_list.addItem(item)
            self._free_list.setItemWidget(item, row)

    def _refresh_events(self, events: list[dict]) -> None:
        self._events_list.clear()
        if not events:
            item = QListWidgetItem("На этот день дел нет — нажмите «+ Добавить дело»")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self._events_list.addItem(item)
            return

        for ev in events:
            row = QFrame()
            row.setObjectName("EventRow")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(16, 12, 16, 12)
            rl.setSpacing(12)

            # Цветная полоска категории
            stripe = QFrame()
            stripe.setFixedWidth(4)
            stripe.setStyleSheet(
                f"background: {CAT_COLORS.get(ev['category'], '#94A3B8')}; border-radius: 2px;"
            )
            rl.addWidget(stripe)

            cb = QCheckBox()
            cb.setChecked(bool(ev["is_completed"]))
            cb.stateChanged.connect(lambda _, eid=ev["id"]: self._toggle_event(eid))
            rl.addWidget(cb)

            cat = CAT_LABELS.get(ev["category"], ev["category"])
            info = QLabel(
                f"<b>{ev['start_time']} – {ev['end_time']}</b>"
                f"&nbsp;&nbsp;{ev['title']}"
                f"&nbsp;&nbsp;<span style='color:#94A3B8;font-size:11px;'>[{cat}]</span>"
                + (f"<br><span style='color:#64748B;font-size:11px;'>{ev['description']}</span>"
                   if ev.get("description") else "")
            )
            info.setTextFormat(Qt.TextFormat.RichText)
            info.setWordWrap(True)
            rl.addWidget(info, stretch=1)

            del_btn = QPushButton("Удалить")
            del_btn.setObjectName("DangerBtn")
            del_btn.clicked.connect(lambda _, eid=ev["id"]: self._delete_event(eid))
            rl.addWidget(del_btn)

            item = QListWidgetItem(self._events_list)
            item.setSizeHint(row.sizeHint())
            self._events_list.addItem(item)
            self._events_list.setItemWidget(item, row)

    def _refresh_notes(self) -> None:
        notes = get_notes(self.current_date)
        self._note_edit.setPlainText(notes[0]["content"] if notes else "")

    # ══════════════════════════════════════════════════════════
    #  НАВИГАЦИЯ И ДЕЙСТВИЯ
    # ══════════════════════════════════════════════════════════

    def _switch_page(self, idx: int) -> None:
        self._pages.setCurrentIndex(idx)
        titles = ["Дашборд", "Расписание", "Свободное время", "Мои дела", "Заметки"]
        self._page_title_lbl.setText(titles[idx] if idx < len(titles) else "")
        for i, btn in enumerate(self._nav_btns):
            btn.setChecked(i == idx)

    def _prev_day(self) -> None:
        d = datetime.strptime(self.current_date, "%Y-%m-%d") - timedelta(days=1)
        self.current_date = d.strftime("%Y-%m-%d")
        self._load_missing_schedule()
        self.refresh()

    def _next_day(self) -> None:
        d = datetime.strptime(self.current_date, "%Y-%m-%d") + timedelta(days=1)
        self.current_date = d.strftime("%Y-%m-%d")
        self._load_missing_schedule()
        self.refresh()

    def _go_today(self) -> None:
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self._load_missing_schedule()
        self.refresh()

    def _load_missing_schedule(self) -> None:
        session = get_user_session()
        if get_lessons_by_date(self.current_date) or not session or not session.get("mesh_token"):
            return
        try:
            sync_schedule_for_day(self.current_date)
        except Exception as exc:
            QMessageBox.warning(
                self,
                "Не удалось загрузить расписание",
                f"Для {self.current_date} не удалось получить расписание из МЭШ:\n{exc}",
            )

    def _open_login(self) -> None:
        dlg = LoginWindow(self)
        dlg.login_successful.connect(self._on_login_success)
        dlg.exec()

    def _open_ai_chat(self) -> None:
        ChatWindow(self).exec()

    def _on_login_success(self) -> None:
        self._refresh_account()
        self._sync_mesh()

    def _logout(self) -> None:
        from database.db import db_session
        with db_session() as conn:
            conn.execute("DELETE FROM users WHERE id = 1")
        self.refresh()

    def _sync_mesh(self) -> None:
        try:
            count = sync_week_schedule(self.current_date)
            self.refresh()
            msg = f"Загружено уроков на неделю: {count}"
            if count == 0:
                msg += "\n(Возможно, каникулы или нет уроков на эту неделю)"
            QMessageBox.information(self, "МЭШ — синхронизация", msg)
        except MeshAuthExpiredError as exc:
            QMessageBox.warning(self, "Требуется вход в МЭШ", str(exc))
            self._open_login()
        except Exception as exc:
            self.refresh()
            QMessageBox.critical(self, "Ошибка синхронизации", str(exc))

    def _open_event_dialog(
        self,
        start_time: str = "15:00",
        end_time: str = "16:00",
        default_title: str = "",
        default_category: str = "personal",
    ) -> None:
        dlg = EventDialog(
            date_str=self.current_date,
            start_time=start_time,
            end_time=end_time,
            default_title=default_title,
            default_category=default_category,
            parent=self,
        )
        if dlg.exec():
            self.refresh()

    def _toggle_event(self, eid: int) -> None:
        toggle_event_status(eid)
        self.refresh()

    def _delete_event(self, eid: int) -> None:
        delete_event(eid)
        self.refresh()

    def _save_note(self) -> None:
        save_note(content=self._note_edit.toPlainText().strip(), date=self.current_date)
        QMessageBox.information(self, "Готово", "Заметка сохранена.")
