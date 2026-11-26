"""Диалог для общения с настроенным ИИ-ассистентом."""

from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from ai.assistant import chat_with_assistant
from config import Config


class ChatWindow(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Чат с ИИ")
        self.resize(760, 620)
        self.setMinimumSize(560, 440)
        self._history: list[dict[str, str]] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Чат с ИИ")
        title.setStyleSheet("font-size: 19px; font-weight: 700; color: #0F172A;")
        layout.addWidget(title)

        backend = f"Ollama · {Config.OLLAMA_MODEL}" if Config.AI_BACKEND == "ollama" else "ИИ отключён"
        self._status = QLabel(backend)
        self._status.setStyleSheet("color: #64748B;")
        layout.addWidget(self._status)

        self._transcript = QTextEdit()
        self._transcript.setReadOnly(True)
        self._transcript.setPlaceholderText("История диалога появится здесь")
        layout.addWidget(self._transcript, stretch=1)
        self._append_line("Ассистент", "Привет! Чем помочь с расписанием или планами?")

        input_row = QHBoxLayout()
        self._input = QLineEdit()
        self._input.setPlaceholderText("Напишите сообщение...")
        self._input.returnPressed.connect(self._send_message)
        input_row.addWidget(self._input, stretch=1)

        self._send_button = QPushButton("Отправить")
        self._send_button.setObjectName("PrimaryBtn")
        self._send_button.clicked.connect(self._send_message)
        input_row.addWidget(self._send_button)
        layout.addLayout(input_row)

    def _append_line(self, speaker: str, text: str) -> None:
        cursor = self._transcript.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(f"{speaker}\n{text}\n\n")
        self._transcript.setTextCursor(cursor)
        self._transcript.ensureCursorVisible()

    def _send_message(self) -> None:
        text = self._input.text().strip()
        if not text:
            return

        self._input.clear()
        self._history.append({"role": "user", "content": text})
        self._append_line("Вы", text)
        self._send_button.setEnabled(False)
        self._status.setText("ИИ готовит ответ...")
        QApplication.processEvents()

        try:
            reply = chat_with_assistant(self._history)
        except Exception as exc:
            self._append_line("Ошибка", str(exc))
            self._status.setText("Проверьте настройки ИИ")
        else:
            self._history.append({"role": "assistant", "content": reply})
            self._append_line("Ассистент", reply)
            self._status.setText(f"Ollama · {Config.OLLAMA_MODEL}")
        finally:
            self._send_button.setEnabled(True)
            self._input.setFocus()