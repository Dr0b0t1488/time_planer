import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QUrl
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineUrlRequestInterceptor
import os

os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox --disable-gpu"

class Interceptor(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        url = info.requestUrl().toString()
        if "api/" in url and ("schedule" in url or "profile" in url or "family" in url):
            print(f"--- INTERCEPTED: {url} ---")
            auth = info.requestHeader(b"Auth-Token").data().decode('utf-8', 'ignore')
            prof = info.requestHeader(b"Profile-Id").data().decode('utf-8', 'ignore')
            authz = info.requestHeader(b"Authorization").data().decode('utf-8', 'ignore')
            print(f"Auth-Token: {auth[:10]}...")
            print(f"Profile-Id: {prof}")
            print(f"Authorization: {authz[:10]}...")

app = QApplication(sys.argv)
view = QWebEngineView()
interceptor = Interceptor()
view.page().profile().setUrlRequestInterceptor(interceptor)
view.setUrl(QUrl("https://school.mos.ru/"))
# view.show()
print("Interceptor compiled successfully.")
