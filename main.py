import sys
import json
import os
import urllib.parse
from datetime import datetime, timedelta

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QTextEdit, QMessageBox, QDialog, QButtonGroup, QComboBox,
                             QGraphicsDropShadowEffect)
from PyQt6.QtCore import Qt, QUrl, pyqtSignal, QTimer, QPropertyAnimation
from PyQt6.QtGui import QColor, QFont

from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineUrlRequestInterceptor, QWebEnginePage

os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

import database
from mesh_api import MeshAPI

def apply_shadow(widget):
    shadow = QGraphicsDropShadowEffect()
    shadow.setBlurRadius(15)
    shadow.setColor(QColor(0, 0, 0, 20))
    shadow.setOffset(0, 4)
    widget.setGraphicsEffect(shadow)

class HeaderInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self, dialog):
        super().__init__(dialog)
        self.dialog = dialog
        
    def interceptRequest(self, info):
        url = info.requestUrl().toString()
        if "api/" in url and ("schedule" in url or "profile" in url or "family" in url):
            headers = {}
            for k, v in info.httpHeaders().items():
                name = k.data().decode("utf-8", "ignore")
                val = v.data().decode("utf-8", "ignore")
                if name.lower() in ["auth-token", "authorization", "profile-id", "x-mes-subsystem"]:
                    headers[name] = val
                    
            if any(k.lower() in ["auth-token", "authorization"] for k in headers.keys()):
                QTimer.singleShot(0, lambda: self.dialog.on_headers_found(headers))

class MeshLoginDialog(QDialog):
    headers_found = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Авторизация в МЭШ")
        self.resize(1000, 700)
        self.layout = QVBoxLayout(self)
        
        info = QLabel("Войдите в свой аккаунт МЭШ. Окно автоматически закроется после авторизации.")
        info.setStyleSheet("font-size: 14px; font-weight: bold; color: #007AFF;")
        self.layout.addWidget(info)
        
        self.browser = QWebEngineView()
        self.layout.addWidget(self.browser)
        
        self.interceptor = HeaderInterceptor(self)
        self.browser.page().profile().setUrlRequestInterceptor(self.interceptor)
        self.browser.setUrl(QUrl("https://school.mos.ru/"))
        self.found = False

    def on_headers_found(self, headers):
        if self.found: return
        self.found = True
        self.headers_found.emit(headers)
        self.accept()

class SchedulePage(QWebEnginePage):
    link_clicked = pyqtSignal(QUrl)
    
    def acceptNavigationRequest(self, url, _type, isMainFrame):
        if url.scheme() == "note":
            self.link_clicked.emit(url)
            return False
        return super().acceptNavigationRequest(url, _type, isMainFrame)

class NoteDialog(QDialog):
    def __init__(self, date, subject, parent=None):
        super().__init__(parent)
        self.date = date
        self.subject = subject
        self.setWindowTitle(f"Заметки: {subject} ({date})")
        self.resize(500, 400)
        self.layout = QVBoxLayout(self)
        
        lbl = QLabel(f"<b>{subject}</b><br>Задачи и комментарии:")
        lbl.setStyleSheet("color: #1D1D1F; font-size: 15px;")
        self.layout.addWidget(lbl)
        
        self.text_edit = QTextEdit()
        self.text_edit.setStyleSheet("font-size: 15px; background-color: #FFFFFF; color: #1D1D1F; padding: 12px; border-radius: 12px; border: 1px solid #E5E5EA;")
        old_note = database.get_note(self.date, self.subject)
        self.text_edit.setText(old_note)
        self.layout.addWidget(self.text_edit)
        
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.setFixedHeight(45)
        self.save_btn.setStyleSheet("""
            QPushButton { background-color: #007AFF; color: white; font-weight: bold; border-radius: 12px; font-size: 15px; }
            QPushButton:hover { background-color: #0056b3; }
        """)
        apply_shadow(self.save_btn)
        self.save_btn.clicked.connect(self.save_and_close)
        self.layout.addWidget(self.save_btn)

    def save_and_close(self):
        database.save_note(self.date, self.subject, self.text_edit.toPlainText())
        self.accept()

class ProfileDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_app = parent
        self.setWindowTitle("Профиль")
        self.resize(300, 150)
        self.layout = QVBoxLayout(self)
        
        status = "Авторизован" if parent.mesh_headers else "Не авторизован"
        color = "#34C759" if parent.mesh_headers else "#FF3B30"
        
        self.status_label = QLabel(f"<b>Статус:</b> <span style='color: {color};'>{status}</span>")
        self.status_label.setStyleSheet("font-size: 16px; color: #1D1D1F;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.status_label)
        
        btn_text = "Сменить аккаунт" if parent.mesh_headers else "Войти"
        self.auth_btn = QPushButton(btn_text)
        self.auth_btn.setFixedHeight(45)
        self.auth_btn.setStyleSheet("""
            QPushButton { background-color: #007AFF; color: white; font-weight: bold; border-radius: 12px; font-size: 14px; }
            QPushButton:hover { background-color: #0056b3; }
        """)
        apply_shadow(self.auth_btn)
        self.auth_btn.clicked.connect(self.do_login)
        self.layout.addWidget(self.auth_btn)
        
    def do_login(self):
        self.parent_app.open_login_window()
        self.accept()

class SettingsDialog(QDialog):
    def __init__(self, parent, logs):
        super().__init__(parent)
        self.setWindowTitle("Настройки и Консоль")
        self.resize(600, 400)
        self.layout = QVBoxLayout(self)
        
        lbl = QLabel("<b>Системный журнал:</b>")
        lbl.setStyleSheet("color: #1D1D1F; font-size: 14px;")
        self.layout.addWidget(lbl)
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setStyleSheet("font-size: 13px; background-color: #FFFFFF; color: #1D1D1F; padding: 10px; border-radius: 12px; font-family: monospace; border: 1px solid #E5E5EA;")
        self.console.setHtml(logs)
        self.layout.addWidget(self.console)

# --- ОСНОВНОЕ ПРИЛОЖЕНИЕ ---
class PlannerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("МЭШ Планировщик")
        self.resize(800, 900)
        self.logs = ""
        
        today = datetime.now()
        self.base_date = today - timedelta(days=today.weekday())
        self.selected_date = today
        self.week_data = {}
        self.week_marks = {}
        
        database.init_db()
        self.mesh_headers = database.get_headers()
        self.api = None
        
        self.init_ui()
        
        if self.mesh_headers:
            self.log_msg("[*] Ключи найдены. Запуск...", "#34C759")
            QTimer.singleShot(100, self.test_connection)
        else:
            self.show_loading_html("<h2 style='color: #FF3B30;'>Нет доступа.</h2><p>Перейдите в Профиль для авторизации.</p>")

    def log_msg(self, msg, color="#007AFF"):
        self.logs += f"<span style='color: {color};'>{msg}</span><br>"

    def init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(15)
        
        # --- ВЕРХНЯЯ ПАНЕЛЬ ---
        self.top_bar = QHBoxLayout()
        title = QLabel("МЭШ Планировщик")
        title.setStyleSheet("font-size: 26px; font-weight: 800; color: #1D1D1F; letter-spacing: -0.5px;")
        self.top_bar.addWidget(title)
        
        self.top_bar.addStretch()
        
        self.week_selector = QComboBox()
        self.week_selector.setFixedHeight(40)
        self.week_selector.setStyleSheet("""
            QComboBox { font-size: 14px; padding: 5px 15px; background-color: #FFFFFF; color: #1D1D1F; border-radius: 12px; font-weight: 600; border: none; }
            QComboBox::drop-down { border: none; }
        """)
        apply_shadow(self.week_selector)
        
        today = datetime.now()
        current_monday = today - timedelta(days=today.weekday())
        for i in range(-4, 5):
            mon = current_monday + timedelta(days=i*7)
            sun = mon + timedelta(days=6)
            label = f"{mon.strftime('%d.%m')} - {sun.strftime('%d.%m')}"
            if i == 0: label += " (Текущая)"
            elif i == 1: label += " (След.)"
            elif i == -1: label += " (Прошлая)"
            
            self.week_selector.addItem(label, mon)
        
        self.week_selector.setCurrentIndex(4)
        self.week_selector.currentIndexChanged.connect(self.on_week_changed)
        self.top_bar.addWidget(self.week_selector)
        
        self.settings_btn = QPushButton("Настройки")
        self.settings_btn.setFixedHeight(40)
        self.settings_btn.setStyleSheet("QPushButton { font-size: 14px; font-weight: 600; padding: 0 15px; border-radius: 12px; background-color: #FFFFFF; border: none; color: #1D1D1F; } QPushButton:hover { background-color: #E5E5EA; }")
        apply_shadow(self.settings_btn)
        self.settings_btn.clicked.connect(self.open_settings)
        self.top_bar.addWidget(self.settings_btn)
        
        self.profile_btn = QPushButton("Профиль")
        self.profile_btn.setFixedHeight(40)
        self.profile_btn.setStyleSheet("QPushButton { font-size: 14px; font-weight: 600; padding: 0 15px; border-radius: 12px; background-color: #FFFFFF; border: none; color: #1D1D1F; } QPushButton:hover { background-color: #E5E5EA; }")
        apply_shadow(self.profile_btn)
        self.profile_btn.clicked.connect(self.open_profile)
        self.top_bar.addWidget(self.profile_btn)
        self.layout.addLayout(self.top_bar)
        
        # --- НАВИГАЦИЯ ПО ДНЯМ ---
        self.nav_bar = QHBoxLayout()
        self.nav_bar.setSpacing(10)
        
        self.day_buttons = []
        self.btn_group = QButtonGroup(self)
        weekdays = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        for i in range(7):
            btn = QPushButton(f"{weekdays[i]}\n--")
            btn.setCheckable(True)
            btn.setFixedHeight(55)
            btn.setStyleSheet("""
                QPushButton { background-color: #FFFFFF; color: #86868B; border-radius: 14px; font-weight: 700; font-size: 14px; border: none; }
                QPushButton:hover { background-color: #E5E5EA; }
                QPushButton:checked { background-color: #007AFF; color: white; }
            """)
            apply_shadow(btn)
            btn.clicked.connect(lambda checked, idx=i: self.select_day(idx))
            self.btn_group.addButton(btn, i)
            self.day_buttons.append(btn)
            self.nav_bar.addWidget(btn)
            
        self.layout.addLayout(self.nav_bar)
        self.update_nav_ui()
        
        # --- WEB ENGINE ДЛЯ РАСПИСАНИЯ ---
        self.schedule_view = QWebEngineView()
        self.custom_page = SchedulePage(self.schedule_view)
        self.custom_page.link_clicked.connect(self.on_link_clicked)
        self.schedule_view.setPage(self.custom_page)
        self.schedule_view.page().setBackgroundColor(QColor(0, 0, 0, 0)) 
        self.layout.addWidget(self.schedule_view)

    def on_week_changed(self, index):
        if not self.api: return
        new_mon = self.week_selector.itemData(index)
        self.base_date = new_mon
        
        today = datetime.now()
        current_monday = today - timedelta(days=today.weekday())
        if new_mon.date() == current_monday.date():
            self.selected_date = today
        else:
            self.selected_date = self.base_date
            
        self.update_nav_ui()
        self.fetch_week_schedule()

    def update_nav_ui(self):
        weekdays = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        for i in range(7):
            d = self.base_date + timedelta(days=i)
            if d.date() == self.selected_date.date():
                self.day_buttons[i].setChecked(True)
            self.day_buttons[i].setText(f"{weekdays[i]}\n{d.strftime('%d.%m')}")

    def select_day(self, idx):
        self.selected_date = self.base_date + timedelta(days=idx)
        self.render_schedule()

    def open_profile(self):
        dlg = ProfileDialog(self)
        dlg.exec()
        
    def open_settings(self):
        dlg = SettingsDialog(self, self.logs)
        dlg.exec()

    def open_login_window(self):
        self.login_dialog = MeshLoginDialog(self)
        self.login_dialog.headers_found.connect(self.save_and_test)
        self.login_dialog.exec()

    def save_and_test(self, headers):
        database.save_headers(headers)
        self.mesh_headers = headers
        self.test_connection()

    def test_connection(self):
        self.api = MeshAPI(self.mesh_headers)
        self.log_msg("[*] Проверка соединения...", "#FF9500")
        success, msg = self.api.test_connection()
        if success:
            self.log_msg(f"[+] {msg}", "#34C759")
            self.fetch_week_schedule()
        else:
            self.log_msg(f"[-] {msg}", "#FF3B30")
            self.show_loading_html("<h2 style='color: #FF3B30;'>Ошибка связи.</h2><p>Попробуйте переавторизоваться в Профиле.</p>")

    def show_loading_html(self, inner_html):
        html = f"""
        <html><body style="font-family: -apple-system, sans-serif; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 80vh; color: #86868B; text-align: center;">
            {inner_html}
        </body></html>
        """
        self.schedule_view.setHtml(html)

    def fetch_week_schedule(self):
        self.show_loading_html("""
            <div style='width: 40px; height: 40px; border: 4px solid #E5E5EA; border-top: 4px solid #007AFF; border-radius: 50%; animation: spin 1s linear infinite;'></div>
            <style>@keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }</style>
            <h2 style='color: #1D1D1F; margin-top: 20px;'>Загрузка...</h2>
        """)
        QApplication.processEvents()
        
        self.log_msg("[*] Скачивание данных...", "#007AFF")
        
        week_dates = [self.base_date + timedelta(days=i) for i in range(7)]
        dates_str = ",".join([d.strftime("%Y-%m-%d") for d in week_dates])
        
        data, err = self.api.get_schedule(dates_str)
        if err:
            self.log_msg(f"[-] Ошибка: {err}", "#FF3B30")
            self.show_loading_html(f"<h2 style='color: #FF3B30;'>Ошибка</h2><p>{err}</p>")
            return

        mon_str = week_dates[0].strftime("%Y-%m-%d")
        sun_str = week_dates[-1].strftime("%Y-%m-%d")
        marks_data, marks_err = self.api.get_marks(mon_str, sun_str)
        
        self.week_data = {}
        if data and 'payload' in data:
            for day in data['payload']:
                self.week_data[day.get('date')] = day
                
        self.week_marks = {}
        if marks_data:
            for m in marks_data:
                d = m.get('date')
                subj = m.get('subject_name')
                val = m.get('value')
                weight = m.get('weight', 1)
                key = f"{d}_{subj}"
                if key not in self.week_marks:
                    self.week_marks[key] = []
                self.week_marks[key].append({'val': val, 'weight': weight})
        
        self.render_schedule()

    def render_schedule(self):
        date_str = self.selected_date.strftime("%Y-%m-%d")
        day_data = self.week_data.get(date_str, {})
        lessons = day_data.get('lessons', [])
        
        lessons.sort(key=lambda x: x.get('begin_time', '00:00'))
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
                background-color: transparent;
                color: #1D1D1F;
                margin: 0; padding: 10px;
                animation: fadeIn 0.4s ease-out;
                -webkit-font-smoothing: antialiased;
                -moz-osx-font-smoothing: grayscale;
                text-rendering: optimizeLegibility;
            }}
            @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}
            
            h2 {{ color: #1D1D1F; margin: 0 0 5px 5px; font-weight: 800; font-size: 24px; }}
            .subtitle {{ color: #86868B; margin: 0 0 20px 5px; font-size: 14px; }}
            
            .card {{
                background: white;
                border-radius: 16px;
                padding: 16px 20px;
                margin-bottom: 12px;
                box-shadow: 0 4px 14px rgba(0,0,0,0.04);
                display: flex;
                align-items: center;
                text-decoration: none;
                color: inherit;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
                cursor: pointer;
            }}
            .card:hover {{
                transform: translateY(-3px);
                box-shadow: 0 8px 24px rgba(0,0,0,0.08);
            }}
            
            .time-col {{ width: 70px; flex-shrink: 0; border-right: 2px solid #F5F5F7; padding-right: 15px; margin-right: 15px; text-align: right; }}
            .time-start {{ font-size: 18px; font-weight: 800; color: #007AFF; }}
            .time-end {{ font-size: 13px; font-weight: 600; color: #86868B; margin-top: 4px; }}
            
            .info-col {{ flex-grow: 1; }}
            .subject-wrapper {{ display: flex; align-items: center; gap: 8px; }}
            .subject {{ font-size: 17px; font-weight: 700; color: #1D1D1F; }}
            .topic {{ font-size: 14px; color: #86868B; margin-top: 4px; line-height: 1.4; }}
            
            .marks-col {{ flex-shrink: 0; display: flex; gap: 6px; margin-left: 15px; }}
            .mark {{ padding: 6px 12px; border-radius: 8px; font-weight: 800; font-size: 16px; display: flex; align-items: baseline; }}
            .mark-5 {{ background: #E4F8EA; color: #34C759; }}
            .mark-4 {{ background: #E4F8EA; color: #34C759; }}
            .mark-3 {{ background: #FFF4E5; color: #FF9500; }}
            .mark-2 {{ background: #FFEBE9; color: #FF3B30; }}
            .mark-1 {{ background: #FFEBE9; color: #FF3B30; }}
            .weight {{ font-size: 11px; opacity: 0.7; margin-left: 2px; font-weight: 600; }}
            
            .note-badge {{ background: #E5F0FF; color: #007AFF; font-size: 12px; padding: 3px 8px; border-radius: 6px; font-weight: 700; }}
            
            .break-card {{
                display: flex;
                align-items: center;
                gap: 10px;
                margin: 0px 20px 12px 105px;
                padding: 10px 16px;
                border-radius: 12px;
                border: 2px dashed #D1D1D6;
                color: #86868B;
                font-size: 14px;
                font-weight: 600;
                text-decoration: none;
                transition: all 0.2s ease;
                cursor: pointer;
            }}
            .break-card:hover {{
                border-color: #007AFF;
                color: #007AFF;
                background-color: #F5F9FF;
                transform: translateX(5px);
            }}
        </style>
        </head>
        <body>
            <h2>{self.selected_date.strftime('%d.%m.%Y')}</h2>
            <div class='subtitle'>Нажмите на карточку предмета или перемены для заметок</div>
        """
        
        if not lessons:
            html += "<div style='text-align: center; color: #86868B; margin-top: 60px; font-size: 18px; font-weight: 600;'>Нет занятий</div>"
        else:
            for i, lesson in enumerate(lessons):
                b_time = lesson.get('begin_time', '')
                e_time = lesson.get('end_time', '')
                
                subject = lesson.get('subject_name') or lesson.get('group_name', 'Без названия')
                if "Шкул" in subject or "(" in subject:
                    parts = subject.split('(')
                    if len(parts) > 1: subject = parts[1].replace(')', '').strip()
                
                topic = lesson.get('lesson_name') or ""
                topic_html = f"<div class='topic'>{topic.strip()}</div>" if topic else ""
                
                has_note = database.get_note(date_str, subject)
                note_html = "<span class='note-badge'>Заметка</span>" if has_note else ""
                
                marks_html = ""
                marks = self.week_marks.get(f"{date_str}_{subject}", [])
                for m in marks:
                    val = str(m['val'])
                    weight = m['weight']
                    cls = f"mark-{val}" if val in ["5", "4", "3", "2", "1"] else "mark-5"
                    w_html = f"<span class='weight'>x{weight}</span>" if int(weight) > 1 else ""
                    marks_html += f"<div class='mark {cls}'>{val}{w_html}</div>"

                subject_encoded = urllib.parse.quote(subject)
                link = f"note://{date_str}/{subject_encoded}"

                html += f"""
                <a href='{link}' class='card'>
                    <div class='time-col'>
                        <div class='time-start'>{b_time}</div>
                        <div class='time-end'>{e_time}</div>
                    </div>
                    <div class='info-col'>
                        <div class='subject-wrapper'>
                            <span class='subject'>{subject}</span>
                            {note_html}
                        </div>
                        {topic_html}
                    </div>
                    <div class='marks-col'>
                        {marks_html}
                    </div>
                </a>
                """
                
                if i < len(lessons) - 1:
                    next_lesson = lessons[i+1]
                    next_b_time = next_lesson.get('begin_time', '')
                    
                    if e_time and next_b_time:
                        try:
                            t1 = datetime.strptime(e_time, "%H:%M")
                            t2 = datetime.strptime(next_b_time, "%H:%M")
                            diff_minutes = int((t2 - t1).total_seconds() / 60)
                            
                            if diff_minutes > 0:
                                break_subj = f"Перемена {e_time} - {next_b_time}"
                                break_encoded = urllib.parse.quote(break_subj)
                                break_link = f"note://{date_str}/{break_encoded}"
                                
                                has_break_note = database.get_note(date_str, break_subj)
                                break_note_html = "<span class='note-badge'>Заметка</span>" if has_break_note else ""
                                
                                html += f"""
                                <a href='{break_link}' class='break-card'>
                                    <span>Перемена: <b>{diff_minutes} мин.</b></span>
                                    {break_note_html}
                                </a>
                                """
                        except Exception:
                            pass

        html += "</body></html>"
        self.schedule_view.setHtml(html)

    def on_link_clicked(self, url):
        if url.scheme() == "note":
            path = url.path().strip("/")
            date_str = url.host()
            subject = urllib.parse.unquote(path)
            
            dialog = NoteDialog(date_str, subject, self)
            dialog.exec()
            self.render_schedule()

if __name__ == "__main__":
    if hasattr(Qt.HighDpiScaleFactorRoundingPolicy, "PassThrough"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    font = app.font()
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    app.setFont(font)
    
    app.setStyleSheet("QMainWindow { background-color: #F5F5F7; } QDialog { background-color: #F5F5F7; }")
    window = PlannerApp()
    window.show()
    sys.exit(app.exec())
