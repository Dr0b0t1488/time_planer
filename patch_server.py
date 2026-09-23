import re

with open("main.py", "r", encoding="utf-8") as f:
    content = f.read()

imports_old = """from PyQt6.QtCore import Qt, QUrl, pyqtSignal, QTimer, QPropertyAnimation"""
imports_new = """from PyQt6.QtCore import Qt, QUrl, pyqtSignal, QTimer, QPropertyAnimation, QThread
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading"""
content = content.replace(imports_old, imports_new)

# Добавляем классы сервера перед PlannerApp
server_code = """
# --- ЛОКАЛЬНЫЙ СЕРВЕР ДЛЯ ПРИЕМА ЗАМЕТОК ОТ ESP32 ---
class SyncHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass # Отключаем спам в консоль

    def do_POST(self):
        if self.path == '/sync':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode('utf-8'))
                self.server.qt_signal.emit(data)
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')
            except Exception as e:
                self.send_response(400)
                self.end_headers()

class SyncServerThread(QThread):
    note_received = pyqtSignal(dict)
    
    def run(self):
        try:
            self.server = HTTPServer(('0.0.0.0', 8080), SyncHandler)
            self.server.qt_signal = self.note_received
            self.server.serve_forever()
        except Exception as e:
            print(f"Ошибка запуска сервера: {e}")

# --- ОСНОВНОЕ ПРИЛОЖЕНИЕ ---"""

content = content.replace("# --- ОСНОВНОЕ ПРИЛОЖЕНИЕ ---", server_code)

# Добавляем инициализацию сервера в PlannerApp.__init__
init_old = """        if self.mesh_headers:
            self.log_msg("[*] Ключи найдены. Запуск...", "#34C759")
            QTimer.singleShot(100, self.test_connection)"""
init_new = """        # Запускаем фоновый сервер для ESP32
        self.sync_thread = SyncServerThread()
        self.sync_thread.note_received.connect(self.on_note_from_esp32)
        self.sync_thread.start()
        self.log_msg("[*] Слушаю ESP32 на порту 8080...", "#8839ef")

        if self.mesh_headers:
            self.log_msg("[*] Ключи найдены. Запуск...", "#34C759")
            QTimer.singleShot(100, self.test_connection)"""
content = content.replace(init_old, init_new)

# Добавляем метод обработки сигнала
method_old = """    def show_loading_html(self, inner_html):"""
method_new = """    def on_note_from_esp32(self, data):
        date_str = data.get("date")
        subject = data.get("subject")
        note_text = data.get("note")
        
        if date_str and subject and note_text:
            database.save_note(date_str, subject, note_text)
            self.log_msg(f"[+] Получена заметка от ТГ-бота: {subject} ({date_str})", "#34C759")
            # Если мы сейчас смотрим на эту же неделю, обновляем UI
            self.render_schedule()

    def show_loading_html(self, inner_html):"""
content = content.replace(method_old, method_new)

with open("main.py", "w", encoding="utf-8") as f:
    f.write(content)
print("Server patched!")
