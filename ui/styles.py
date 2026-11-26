"""QSS-стиль приложения МЭШ-Планировщик. Современный светлый дизайн с тёмным сайдбаром."""

APP_STYLESHEET = """
/* ── Базовые ── */
* {
    font-family: "Segoe UI", "Inter", "Ubuntu", "Arial", sans-serif;
    font-size: 13px;
    color: #1E293B;
}

QMainWindow, QDialog {
    background: #F1F5F9;
}

QWidget {
    background: transparent;
}

QFrame#HLine {
    background: #E2E8F0;
    border: none;
    min-height: 1px;
    max-height: 1px;
}

/* ── Боковое меню ── */
QFrame#Sidebar {
    background: #0F172A;
    border: none;
}

QFrame#Sidebar QFrame#HLine {
    background: #1E293B;
}

QWidget#LogoBlock {
    background: transparent;
}

QLabel#AppLogo {
    color: #F8FAFC;
    font-size: 18px;
    font-weight: 700;
}

QLabel#AppSubtitle {
    color: #94A3B8;
    font-size: 11px;
}

QWidget#NavBlock {
    background: transparent;
}

QPushButton#NavButton {
    background: transparent;
    color: #CBD5E1;
    border: none;
    border-radius: 8px;
    text-align: left;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 500;
    margin: 2px 0;
}
QPushButton#NavButton:hover {
    background: #1E293B;
    color: #FFFFFF;
}
QPushButton#NavButton:checked {
    background: #2563EB;
    color: #FFFFFF;
    font-weight: 600;
}

/* ── Карточка аккаунта в сайдбаре ── */
QFrame#AccountCard {
    background: #1E293B;
    border: 1px solid #334155;
    border-radius: 12px;
    margin: 12px;
}

QLabel#Avatar {
    background: #2563EB;
    color: #FFFFFF;
    font-size: 16px;
    font-weight: 700;
    border-radius: 20px;
}

QLabel#AccountName {
    color: #F8FAFC;
    font-weight: 600;
    font-size: 13px;
}

QLabel#AccountDetail {
    color: #94A3B8;
    font-size: 11px;
}

QPushButton#AccountAction {
    background: #334155;
    color: #E2E8F0;
    border: none;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    padding: 6px 8px;
}
QPushButton#AccountAction:hover {
    background: #475569;
    color: #FFFFFF;
}

QPushButton#AccountDanger {
    background: transparent;
    color: #FCA5A5;
    border: 1px solid #7F1D1D;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    padding: 5px 8px;
}
QPushButton#AccountDanger:hover {
    background: #7F1D1D;
    color: #FFFFFF;
}

/* ── Контентная область ── */
QFrame#ContentArea {
    background: #F1F5F9;
    border: none;
}

QWidget#PageWidget {
    background: #F1F5F9;
}

QFrame#PageHeader {
    background: #FFFFFF;
    border: none;
    border-bottom: 1px solid #E2E8F0;
    min-height: 64px;
    max-height: 64px;
}

QLabel#PageTitle {
    font-size: 20px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#DateDisplay {
    font-size: 13px;
    font-weight: 600;
    color: #0F172A;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 7px;
    padding: 6px 12px;
}

/* ── Карточки и статистика ── */
QFrame#Card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

QFrame#CardHeader {
    background: #FFFFFF;
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
}

QLabel#CardTitle {
    font-size: 14px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#CardSubtitle {
    font-size: 12px;
    color: #64748B;
}

QFrame#StatCard {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
}

QLabel#StatTitle {
    font-size: 12px;
    font-weight: 600;
    color: #64748B;
}

QLabel#StatValue {
    font-size: 26px;
    font-weight: 700;
    color: #2563EB;
}

QLabel#StatSubtitle {
    font-size: 12px;
    color: #94A3B8;
}

QLabel#BigNumber {
    font-size: 20px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#HintLabel {
    font-size: 13px;
    color: #64748B;
}

QLabel#InfoLabel {
    font-size: 14px;
    font-weight: 600;
    color: #334155;
}

QLabel#StatusBadgeOk {
    background: #DCFCE7;
    color: #166534;
    border: 1px solid #BBF7D0;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}

QLabel#StatusBadgeLocal {
    background: #DBEAFE;
    color: #1E40AF;
    border: 1px solid #BFDBFE;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}

QLabel#StatusBadgeGuest {
    background: #F1F5F9;
    color: #475569;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 600;
}

/* ── Таблица уроков ── */
QTableWidget {
    background: #FFFFFF;
    alternate-background-color: #F8FAFC;
    border: none;
    border-bottom-left-radius: 12px;
    border-bottom-right-radius: 12px;
    gridline-color: #F1F5F9;
    selection-background-color: #EFF6FF;
    selection-color: #1E40AF;
    outline: 0;
}

QTableWidget::item {
    padding: 8px 14px;
    border-bottom: 1px solid #F1F5F9;
    color: #1E293B;
}

QTableWidget::item:selected {
    background: #EFF6FF;
    color: #1E40AF;
}

QHeaderView::section {
    background: #F8FAFC;
    color: #64748B;
    font-weight: 600;
    font-size: 11px;
    padding: 10px 14px;
    border: none;
    border-bottom: 1px solid #E2E8F0;
    text-transform: uppercase;
}

/* ── Списки свободного времени и дел ── */
QListWidget {
    background: transparent;
    border: none;
    outline: 0;
    padding: 10px;
}

QListWidget#CompactList {
    padding: 8px 12px;
}

QListWidget::item {
    background: transparent;
    border: none;
    padding: 4px 0;
}

QFrame#SlotRow {
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
    border-radius: 10px;
}

QLabel#SlotTime {
    font-size: 14px;
    font-weight: 700;
    color: #0F172A;
    min-width: 120px;
}

QLabel#SlotDuration {
    font-size: 13px;
    font-weight: 600;
    color: #15803D;
}

QFrame#EventRow {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

/* ── Кнопки ── */
QPushButton {
    background: #FFFFFF;
    color: #334155;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background: #F8FAFC;
    border-color: #94A3B8;
}
QPushButton:pressed {
    background: #F1F5F9;
}

QPushButton#PrimaryBtn, QPushButton#PrimaryButton {
    background: #2563EB;
    color: #FFFFFF;
    border: none;
    font-weight: 600;
    padding: 8px 16px;
}
QPushButton#PrimaryBtn:hover, QPushButton#PrimaryButton:hover {
    background: #1D4ED8;
}
QPushButton#PrimaryBtn:pressed, QPushButton#PrimaryButton:pressed {
    background: #1E40AF;
}
QPushButton#PrimaryBtn:disabled {
    background: #93C5FD;
}

QPushButton#SecondaryBtn {
    background: #F1F5F9;
    color: #1E293B;
    border: 1px solid #CBD5E1;
    font-weight: 600;
    padding: 8px 14px;
}
QPushButton#SecondaryBtn:hover {
    background: #E2E8F0;
}

QPushButton#LinkBtn {
    background: transparent;
    color: #2563EB;
    border: none;
    padding: 4px 8px;
    font-weight: 600;
    font-size: 12px;
}
QPushButton#LinkBtn:hover {
    color: #1D4ED8;
    background: #EFF6FF;
}

QPushButton#SmallGreenBtn {
    background: #DCFCE7;
    color: #15803D;
    border: 1px solid #BBF7D0;
    border-radius: 7px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#SmallGreenBtn:hover {
    background: #BBF7D0;
}

QPushButton#DangerBtn {
    background: transparent;
    color: #DC2626;
    border: 1px solid #FECACA;
    border-radius: 7px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 500;
}
QPushButton#DangerBtn:hover {
    background: #FEF2F2;
}

QPushButton#DateNavBtn {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 6px 12px;
    color: #334155;
    font-weight: 500;
}
QPushButton#DateNavBtn:hover {
    background: #F8FAFC;
    border-color: #94A3B8;
}

/* ── Поля ввода и заметки ── */
QLineEdit, QTextEdit, QDateEdit, QTimeEdit, QComboBox, QSpinBox {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 8px 12px;
    color: #0F172A;
    selection-background-color: #DBEAFE;
}
QLineEdit:focus, QTextEdit:focus, QDateEdit:focus, QTimeEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #2563EB;
}

QTextEdit#NoteEdit {
    border: none;
    border-bottom-left-radius: 12px;
    border-bottom-right-radius: 12px;
    padding: 16px;
    font-size: 14px;
    background: #FFFFFF;
}

/* ── Вкладки (для окна входа) ── */
QTabWidget::pane {
    border: none;
    background: #FFFFFF;
}
QTabBar {
    background: #F8FAFC;
    border-bottom: 1px solid #E2E8F0;
}
QTabBar::tab {
    background: transparent;
    color: #64748B;
    padding: 12px 20px;
    border: none;
    border-bottom: 2px solid transparent;
    font-weight: 600;
}
QTabBar::tab:selected {
    color: #2563EB;
    border-bottom: 2px solid #2563EB;
    background: #FFFFFF;
}
QTabBar::tab:hover:!selected {
    color: #0F172A;
}

/* ── Скроллбар ── */
QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    border-radius: 3px;
    min-height: 24px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

QScrollBar:horizontal {
    background: transparent;
    height: 6px;
}
QScrollBar::handle:horizontal {
    background: #CBD5E1;
    border-radius: 3px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* ── Диалог ── */
QDialog {
    background: #FFFFFF;
}
"""
