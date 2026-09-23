import os
os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox --disable-gpu"
import sys
import json
from datetime import datetime
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QPushButton, QLabel, QTextEdit, QMessageBox, QDialog)
from PyQt6.QtCore import Qt, QUrl, pyqtSignal, QTimer
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile

import database
from mesh_api import MeshAPI

class MeshLoginDialog(QDialog):
    token_found = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Авторизация в МЭШ")
        self.resize(1000, 700)
        self.layout = QVBoxLayout(self)
        
        info = QLabel("Войдите в свой аккаунт МЭШ. Окно закроется автоматически, как только мы поймаем ваш токен.")
        info.setStyleSheet("font-size: 14px; font-weight: bold; color: #4CAF50;")
        self.layout.addWidget(info)
        
        self.browser = QWebEngineView()
        self.layout.addWidget(self.browser)
        
        self.profile = self.browser.page().profile()
        self.cookie_store = self.profile.cookieStore()
        self.cookie_store.cookieAdded.connect(self.on_cookie_added)
        
        self.browser.setUrl(QUrl("https://school.mos.ru/"))
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_local_storage)
        self.timer.start(2000)
        
        self.found = False

    def on_cookie_added(self, cookie):
        if self.found: return
        name = cookie.name().data().decode('utf-8', errors='ignore')
        value = cookie.value().data().decode('utf-8', errors='ignore')
        
        if name in ['auth_token', 'aupd_token'] and len(value) > 20:
            self.found = True
            self.token_found.emit(value)
            self.accept()

    def check_local_storage(self):
        if self.found: return
        js_code = """
        (function() {
            try {
                let token = window.localStorage.getItem('auth_token') || 
                            window.localStorage.getItem('token');
                if (!token && window.sessionStorage) {
                    token = window.sessionStorage.getItem('auth_token');
                }
                return token;
            } catch(e) {
                return null;
            }
        })();
        """
        self.browser.page().runJavaScript(js_code, self.on_js_result)
        
    def on_js_result(self, result):
        if self.found: return
        if result and isinstance(result, str) and len(result) > 20:
            self.found = True
            self.token_found.emit(result)
            self.accept()


class PlannerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("МЭШ Локал-Планировщик")
        self.resize(600, 700)
        
        database.init_db()
        self.token = database.get_token()
        self.api = None
        
        self.init_ui()
        self.open_login_window()
        if self.token:
            self.test_connection()
        
    def init_ui(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        
        title = QLabel("Локальный Планировщик")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold; margin-bottom: 20px;")
        self.layout.addWidget(title)
        
        self.auth_btn = QPushButton("🔑 Авторизоваться через МЭШ (Встроенный браузер)")
        self.auth_btn.clicked.connect(self.open_login_window)
        self.auth_btn.setStyleSheet("padding: 15px; font-size: 16px; background-color: #cba6f7; color: #11111b; font-weight: bold; border-radius: 8px;")
        self.layout.addWidget(self.auth_btn)
        
        self.get_sch_btn = QPushButton("📅 Получить расписание на сегодня")
        self.get_sch_btn.clicked.connect(self.fetch_schedule)
        self.get_sch_btn.setStyleSheet("padding: 15px; font-size: 14px; background-color: #89b4fa; color: #11111b; font-weight: bold; border-radius: 8px;")
        self.get_sch_btn.setEnabled(bool(self.token))
        self.layout.addWidget(self.get_sch_btn)
        
        self.layout.addWidget(QLabel("Консоль / Расписание:"))
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setStyleSheet("font-size: 14px; background-color: #1e1e2e; color: #cdd6f4; padding: 10px; border-radius: 8px;")
        self.layout.addWidget(self.result_text)
        
        if not self.token:
            self.result_text.append("Добро пожаловать! Нажмите кнопку авторизации, чтобы войти в МЭШ.")

    def open_login_window(self):
        self.login_dialog = MeshLoginDialog(self)
        self.login_dialog.token_found.connect(self.save_and_test)
        self.login_dialog.exec()

    def save_and_test(self, token):
        database.save_token(token)
        self.token = token
        self.test_connection()

    def test_connection(self):
        self.api = MeshAPI(self.token)
        self.result_text.append("\n[*] Проверка связи с МЭШ...")
        success, msg = self.api.test_connection()
        if success:
            self.result_text.append(f"<span style='color: lime;'>[+] {msg}</span>")
            self.result_text.append(f"Ваш ID студента: {self.api.student_id}")
            self.get_sch_btn.setEnabled(True)
            self.auth_btn.setText("🔄 Переавторизоваться (Сменить аккаунт)")
        else:
            self.result_text.append(f"<span style='color: red;'>[-] {msg}</span>")
            self.get_sch_btn.setEnabled(False)

    def fetch_schedule(self):
        if not self.api or not self.api.student_id:
            self.result_text.append("<span style='color: red;'>[-] Нет подключения! Авторизуйтесь заново.</span>")
            return
                
        self.result_text.append("\n[*] Скачиваю расписание...")
        today = datetime.now().strftime("%Y-%m-%d")
        data, err = self.api.get_schedule(today)
        
        if err:
            self.result_text.append(f"<span style='color: red;'>[-] Ошибка: {err}</span>")
        else:
            pretty_json = json.dumps(data, indent=2, ensure_ascii=False)
            self.result_text.append(f"<span style='color: cyan;'>Ответ от МЭШ:</span>\n<pre>{pretty_json}</pre>")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = PlannerApp()
    window.show()
    sys.exit(app.exec())
