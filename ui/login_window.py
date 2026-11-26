"""Экран входа в МЭШ — современный дизайн с WebEngine и ручным вводом токена."""

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from database.models import save_mesh_session

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False

try:
    from PyQt6.QtWebEngineCore import QWebEngineUrlRequestInterceptor
    HAS_INTERCEPTOR = True
except ImportError:
    HAS_INTERCEPTOR = False


if HAS_INTERCEPTOR:
    class _TokenInterceptor(QWebEngineUrlRequestInterceptor):
        def __init__(self, callback) -> None:
            super().__init__()
            self._cb = callback

        def interceptRequest(self, info) -> None:
            if "school.mos.ru/api/" not in info.requestUrl().toString():
                return
            auth = bytes(info.requestHeader(b"Authorization")).decode("utf-8", errors="ignore")
            if auth.lower().startswith("bearer "):
                token = auth[7:].strip()
                if token:
                    self._cb(token)


class LoginWindow(QDialog):
    """Окно входа в МЭШ."""

    login_successful = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Вход в МЭШ")
        self.resize(1000, 720)
        self._done = False
        self._init_ui()

    def _init_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Левая панель — описание
        left = QWidget(self)
        left.setFixedWidth(300)
        left.setStyleSheet("background: #1E293B;")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(32, 40, 32, 40)
        ll.setSpacing(12)

        title = QLabel("МЭШ-Планировщик", left)
        title.setStyleSheet("color: #FFFFFF; font-size: 20px; font-weight: 700;")
        title.setWordWrap(True)
        ll.addWidget(title)

        desc = QLabel(
            "Войдите в свой аккаунт школьного портала МЭШ.\n\n"
            "После входа расписание уроков автоматически загрузится на главный экран.",
            left,
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #94A3B8; font-size: 13px; line-height: 1.6;")
        ll.addWidget(desc)
        ll.addStretch()

        hint = QLabel(
            "Если браузер не работает — скопируйте Bearer-токен из DevTools и вставьте справа.",
            left,
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #475569; font-size: 11px;")
        ll.addWidget(hint)

        root.addWidget(left)

        # Правая часть — браузер + ручной ввод
        right = QWidget(self)
        right.setStyleSheet("background: #FFFFFF;")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView(right)
            profile = self.web_view.page().profile()
            profile.cookieStore().cookieAdded.connect(self._on_cookie)
            if HAS_INTERCEPTOR:
                self._interceptor = _TokenInterceptor(self._complete)
                profile.setUrlRequestInterceptor(self._interceptor)
            self.web_view.loadFinished.connect(self._on_load)
            self.web_view.setUrl(QUrl("https://school.mos.ru/"))
            rl.addWidget(self.web_view, stretch=1)
        else:
            no_web = QLabel("WebEngine недоступен. Используйте ручной ввод токена.", right)
            no_web.setStyleSheet("padding: 40px; color: #64748B; font-size: 14px;")
            rl.addWidget(no_web, stretch=1)

        # Нижняя панель ручного ввода
        bottom = QWidget(right)
        bottom.setStyleSheet("background: #F8FAFC; border-top: 1px solid #E2E8F0;")
        bl = QHBoxLayout(bottom)
        bl.setContentsMargins(16, 12, 16, 12)
        bl.setSpacing(10)

        self.token_input = QLineEdit(bottom)
        self.token_input.setPlaceholderText("Bearer-токен МЭШ (для ручного ввода)...")
        self.token_input.setEchoMode(QLineEdit.EchoMode.Password)
        bl.addWidget(self.token_input, stretch=1)

        save_btn = QPushButton("Войти по токену", bottom)
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._manual_login)
        bl.addWidget(save_btn)

        if HAS_WEBENGINE:
            reload_btn = QPushButton("Обновить", bottom)
            reload_btn.clicked.connect(self.web_view.reload)
            bl.addWidget(reload_btn)

        rl.addWidget(bottom)
        root.addWidget(right, stretch=1)

    def _complete(self, token: str) -> None:
        if self._done or not token:
            return
        self._done = True
        save_mesh_session(token=token)
        self.login_successful.emit()
        self.accept()

    def _on_cookie(self, cookie) -> None:
        if self._done:
            return
        name = bytes(cookie.name()).decode("utf-8", errors="ignore")
        if name in ("aupd_token", "auth_token", "mes_token"):
            tok = bytes(cookie.value()).decode("utf-8", errors="ignore")
            if tok:
                self._complete(tok)

    def _on_load(self, ok: bool) -> None:
        if not ok or self._done or not HAS_WEBENGINE:
            return
        url = self.web_view.url().toString()
        if "school.mos.ru" in url and "login.mos.ru" not in url:
            self.web_view.page().runJavaScript(
                "localStorage.getItem('auth_token') || localStorage.getItem('aupd_token') || ''",
                lambda r: self._complete(r) if isinstance(r, str) and r.strip() else None,
            )

    def _manual_login(self) -> None:
        token = self.token_input.text().strip()
        if not token:
            QMessageBox.warning(self, "Ошибка", "Вставьте токен МЭШ.")
            return
        self._complete(token)
