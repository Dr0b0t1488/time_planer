import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QUrl, QTimer
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineUrlRequestInterceptor
import os

os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox --disable-gpu"

class Interceptor(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        print("HEADERS:", info.httpHeaders())

app = QApplication(sys.argv)
view = QWebEngineView()
interceptor = Interceptor()
view.page().profile().setUrlRequestInterceptor(interceptor)
view.setUrl(QUrl("https://httpbin.org/get"))
QTimer.singleShot(2000, app.quit)
app.exec()
