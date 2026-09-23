import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QUrl
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineUrlRequestInterceptor, QWebEngineUrlRequestInfo

class Interceptor(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        print(dir(info))

app = QApplication(sys.argv)
interceptor = Interceptor()
# We don't actually need to run the webengine to see methods if we just inspect the class.
print([m for m in dir(QWebEngineUrlRequestInfo) if not m.startswith('_')])
