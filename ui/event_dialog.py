"""Диалог добавления или редактирования личного дела (врач, планы после учёбы и др.)."""

from PyQt6.QtCore import QDate, QTime
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QTimeEdit,
    QVBoxLayout,
)

from database.models import add_event


class EventDialog(QDialog):
    """Окно создания дела или записи к врачу."""

    CATEGORIES = [
        ("Врач", "doctor"),
        ("После учёбы", "after_school"),
        ("Домашка", "homework"),
        ("Личное", "personal"),
    ]

    def __init__(
        self,
        date_str: str,
        start_time: str = "15:00",
        end_time: str = "16:00",
        default_title: str = "",
        default_category: str = "personal",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Новое дело / Запись")
        self.resize(420, 340)
        self._init_ui(date_str, start_time, end_time, default_title, default_category)

    def _init_ui(
        self,
        date_str: str,
        start_time: str,
        end_time: str,
        default_title: str,
        default_category: str,
    ) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.title_edit = QLineEdit(default_title, self)
        self.title_edit.setPlaceholderText("Например: Стоматолог / Тренировка")
        form.addRow("Название:", self.title_edit)

        self.category_combo = QComboBox(self)
        for label, key in self.CATEGORIES:
            self.category_combo.addItem(label, key)
        idx = next((i for i, (_, k) in enumerate(self.CATEGORIES) if k == default_category), 3)
        self.category_combo.setCurrentIndex(idx)
        form.addRow("Категория:", self.category_combo)

        self.date_edit = QDateEdit(QDate.fromString(date_str, "yyyy-MM-dd"), self)
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        form.addRow("Дата:", self.date_edit)

        self.start_edit = QTimeEdit(QTime.fromString(start_time, "HH:mm"), self)
        self.start_edit.setDisplayFormat("HH:mm")
        form.addRow("Начало:", self.start_edit)

        self.end_edit = QTimeEdit(QTime.fromString(end_time, "HH:mm"), self)
        self.end_edit.setDisplayFormat("HH:mm")
        form.addRow("Окончание:", self.end_edit)

        self.remind_spin = QSpinBox(self)
        self.remind_spin.setRange(0, 180)
        self.remind_spin.setValue(30)
        self.remind_spin.setSuffix(" мин")
        form.addRow("Напомнить за:", self.remind_spin)

        self.desc_edit = QTextEdit(self)
        self.desc_edit.setPlaceholderText("Адрес, кабинет или комментарий...")
        self.desc_edit.setMaximumHeight(80)
        form.addRow("Описание:", self.desc_edit)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        save_btn = QPushButton("Сохранить", self)
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._on_save)
        cancel_btn = QPushButton("Отмена", self)
        cancel_btn.clicked.connect(self.reject)
        buttons.addStretch()
        buttons.addWidget(save_btn)
        buttons.addWidget(cancel_btn)
        layout.addLayout(buttons)

    def _on_save(self) -> None:
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Ошибка", "Введите название дела.")
            return
        start = self.start_edit.time()
        end = self.end_edit.time()
        if start >= end:
            QMessageBox.warning(self, "Ошибка", "Время окончания должно быть позже времени начала.")
            return

        add_event(
            title=title,
            category=self.category_combo.currentData(),
            date=self.date_edit.date().toString("yyyy-MM-dd"),
            start_time=start.toString("HH:mm"),
            end_time=end.toString("HH:mm"),
            description=self.desc_edit.toPlainText().strip(),
            source="desktop",
            remind_before_min=self.remind_spin.value(),
        )
        self.accept()
