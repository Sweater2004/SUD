import sys
import os
import sqlite3
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QHBoxLayout, QMessageBox, QDialog, QGridLayout, QLabel, QComboBox, QLineEdit, QGroupBox, QFormLayout, QFileDialog,
    QAction, QHeaderView, QInputDialog, QDateEdit, QTabWidget
)
from PyQt5.QtGui import QRegularExpressionValidator, QFont, QColor
from PyQt5.QtCore import QRegularExpression, QDate

# ============================================================================
# КЛАСС ДЛЯ РАБОТЫ С БАЗОЙ ДАННЫХ
# ============================================================================

class DatabaseManager:
    def __init__(self, db_name="bd/disciplin.db"):
        self.db_name = db_name
        self.create_tables()

    def fetch_groups(self):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT group_number FROM kursant")
            return [str(row[0]) for row in cursor.fetchall()]
    def get_last_promotion_issued_by(self, number_token):
        """Получает последнее значение 'issued_by' для поощрений курсанта."""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT issued_by FROM promotion 
            WHERE number_token=? ORDER BY date DESC LIMIT 1
            """, (number_token,))
            result = cursor.fetchone()
            return result[0] if result else None

    def get_last_punishment_issued_by(self, number_token):
        """Получает последнее значение 'issued_by' для наказаний курсанта."""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT issued_by FROM punishment 
            WHERE number_token=? ORDER BY date DESC LIMIT 1
            """, (number_token,))
            result = cursor.fetchone()
            return result[0] if result else None
    def create_tables(self):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kursant (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kurs INTEGER NOT NULL,
                    group_number INTEGER NOT NULL,
                    FIO TEXT NOT NULL,
                    number_token TEXT UNIQUE,
                    post TEXT,
                    birthplace TEXT NOT NULL,
                    gender TEXT NOT NULL,
                    B_kategory TEXT CHECK(B_kategory IN ('гражданская', 'военная')) NOT NULL,
                    birthdate TEXT NOT NULL,
                    rank TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS promotion (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    number_token TEXT,
                    comment TEXT,
                    date TEXT,
                    file1 BLOB,
                    file2 BLOB,
                    file3 BLOB,
                    FOREIGN KEY (number_token) REFERENCES kursant (number_token) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS punishment (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    number_token TEXT,
                    comment TEXT,
                    date TEXT,
                    file1 BLOB,
                    file2 BLOB,
                    file3 BLOB,
                    FOREIGN KEY (number_token) REFERENCES kursant (number_token) ON DELETE CASCADE
                )
            """)
            conn.commit()

    def fetch_data(self, filter_text="", group_filter=None):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM kursant WHERE (FIO LIKE ? OR number_token LIKE ?)"
            params = [f"%{filter_text}%", f"%{filter_text}%"]
            if group_filter and group_filter != "Все группы":
                query += " AND group_number=?"
                params.append(int(group_filter))
            cursor.execute(query, params)
            return cursor.fetchall()

    def add_cadet(self, data):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO kursant (kurs, group_number, FIO, number_token, post, birthplace, 
                gender, B_kategory, birthdate, rank)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, data)
            conn.commit()

    def update_cadet(self, id_kursant, data):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE kursant SET kurs=?, group_number=?, FIO=?, number_token=?, post=?, birthplace=?, 
                gender=?, B_kategory=?, birthdate=?, rank=? WHERE id=?
            """, data + [id_kursant])
            conn.commit()

    def delete_cadet(self, id_kursant):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            # При удалении курсанта также удаляются связанные записи
            cursor.execute("DELETE FROM promotion WHERE number_token=?", (id_kursant,))
            cursor.execute("DELETE FROM punishment WHERE number_token=?", (id_kursant,))
            cursor.execute("DELETE FROM kursant WHERE id=?", (id_kursant,))
            conn.commit()

    def is_number_token_unique(self, number_token):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM kursant WHERE number_token=?", (number_token,))
            result = cursor.fetchone()[0]
            return result == 0

    def count_promotions(self, number_token, date_from=None, date_to=None, issued_by=None):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            query = "SELECT COUNT(*) FROM promotion WHERE number_token=?"
            params = [number_token]
            if date_from and date_to:
                query += " AND date BETWEEN ? AND ?"
                params.extend([date_from, date_to])
            if issued_by:
                query += " AND comment LIKE ?"
                params.append(f"%{issued_by}%")
            cursor.execute(query, params)
            return cursor.fetchone()[0]

    def count_punishments(self, number_token, date_from=None, date_to=None, issued_by=None):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            query = "SELECT COUNT(*) FROM punishment WHERE number_token=?"
            params = [number_token]
            if date_from and date_to:
                query += " AND date BETWEEN ? AND ?"
                params.extend([date_from, date_to])
            if issued_by:
                query += " AND comment LIKE ?"
                params.append(f"%{issued_by}%")
            cursor.execute(query, params)
            return cursor.fetchone()[0]
        
    def add_promotion(self, number_token, comment, date, file1, file2, file3, issued_by):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO promotion (number_token, comment, date, file1, file2, file3, issued_by) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (number_token, comment, date, file1, file2, file3, issued_by))
            conn.commit()

    def add_punishment(self, number_token, comment, date, file1, file2, file3, issued_by):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO punishment (number_token, comment, date, file1, file2, file3, issued_by) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (number_token, comment, date, file1, file2, file3, issued_by))
            conn.commit()

    def update_promotion(self, promotion_id, comment, date, file1, file2, file3, issued_by):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            UPDATE promotion SET comment=?, date=?, file1=?, file2=?, file3=?, issued_by=? WHERE id=?
            """, (comment, date, file1, file2, file3, issued_by, promotion_id))
            conn.commit()

    def update_punishment(self, punishment_id, comment, date, file1, file2, file3, issued_by):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            UPDATE punishment SET comment=?, date=?, file1=?, file2=?, file3=?, issued_by=? WHERE id=?
            """, (comment, date, file1, file2, file3, issued_by, punishment_id))
            conn.commit()

    def get_promotion(self, id_kursant):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, comment, date, file1, file2, file3 FROM promotion
                WHERE number_token=? LIMIT 1
            """, (id_kursant,))
            return cursor.fetchone()

    def get_punishment(self, id_kursant):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, comment, date, file1, file2, file3 FROM punishment
                WHERE number_token=? LIMIT 1
            """, (id_kursant,))
            return cursor.fetchone()

    def get_promotion_by_id(self, promotion_id):
        """Получить полную информацию по поощрению по его ID"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, comment, date, file1, file2, file3 FROM promotion WHERE id=?", (promotion_id,))
            return cursor.fetchone()

    def get_punishment_by_id(self, punishment_id):
        """Получить полную информацию по взысканию по его ID"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, comment, date, file1, file2, file3 FROM punishment WHERE id=?", (punishment_id,))
            return cursor.fetchone()

    def delete_promotion(self, promotion_id):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM promotion WHERE id=?", (promotion_id,))
            conn.commit()

    def delete_punishment(self, punishment_id):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM punishment WHERE id=?", (punishment_id,))
            conn.commit()

    def is_valid_database(self, file_path):
        """Проверяет, является ли файл действительной базой данных SQLite."""
        if not os.path.isfile(file_path):
            return False

        try:
            conn = sqlite3.connect(file_path)
            cursor = conn.cursor()
            cursor.execute("PRAGMA integrity_check;")
            result = cursor.fetchone()[0]
            conn.close()
            return result == "ok"
        except sqlite3.DatabaseError:
            return False

# ============================================================================
# ФОРМА ДЛЯ ДОБАВЛЕНИЯ/РЕДАКТИРОВАНИЯ ДАННЫХ КУРСАНТА
# ============================================================================

class CadetForm(QDialog):
    def __init__(self, parent=None, cadet_data=None):
        super().__init__(parent)
        self.setWindowTitle("Редактирование курсанта" if cadet_data else "Добавить курсанта")
        self.setStyleSheet("background-color: #f9f9f9; color: #333;")
        self.layout = QVBoxLayout()
        self.form_group = QGroupBox("Данные курсанта")
        self.form_layout = QFormLayout()
        self.fields = {}
        
        # Остальные поля как QLineEdit
        self.fields["Курс"] = QLineEdit()
        self.fields["Группа"] = QLineEdit()
        self.fields["ФИО"] = QLineEdit()
        self.fields["Номер жетона"] = QLineEdit()
        self.fields["Должность"] = QLineEdit()
        self.fields["Место рождения"] = QLineEdit()
        self.fields["Звание"] = QLineEdit()
        
        # Для поля "Дата рождения" используем QDateEdit с ограничением – курсант должен быть не младше 16 лет.
        self.fields["Дата рождения"] = QDateEdit(calendarPopup=True)
        self.fields["Дата рождения"].setDisplayFormat("dd.MM.yyyy")
        default_birthdate = QDate.currentDate().addYears(-16)
        self.fields["Дата рождения"].setDate(default_birthdate)
        self.fields["Дата рождения"].setMaximumDate(default_birthdate)
        self.fields["Дата рождения"].setMinimumDate(QDate(1900, 1, 1))

        for key, widget in self.fields.items():
            widget.setStyleSheet("padding: 5px; border: 1px solid #ccc;")
            self.form_layout.addRow(key, widget)

        self.gender = QComboBox()
        self.gender.addItems(["Мужской", "Женский"])
        self.gender.setStyleSheet("padding: 5px;")
        self.form_layout.addRow("Пол", self.gender)

        self.b_category = QComboBox()
        self.b_category.addItems(["гражданская", "военная"])
        self.b_category.setStyleSheet("padding: 5px;")
        self.form_layout.addRow("Категория B", self.b_category)

        self.form_group.setLayout(self.form_layout)
        self.layout.addWidget(self.form_group)

        self.submit_btn = QPushButton("Сохранить")
        self.submit_btn.setStyleSheet("background-color: #42a5f5; color: white; padding: 8px; border-radius: 4px;")
        self.submit_btn.clicked.connect(self.validate_and_accept)
        self.layout.addWidget(self.submit_btn)

        self.setLayout(self.layout)

        if cadet_data:
            labels = ["Курс", "Группа", "ФИО", "Номер жетона", "Должность", "Место рождения", "Дата рождения", "Звание"]
            for key, value in zip(labels, cadet_data[1:]):  # Пропускаем ID
                if key == "Дата рождения":
                    date = QDate.fromString(str(value), "dd.MM.yyyy")
                    if date.isValid():
                        self.fields[key].setDate(date)
                    else:
                        self.fields[key].setDate(default_birthdate)
                else:
                    self.fields[key].setText(str(value))
            self.gender.setCurrentText(cadet_data[7])
            self.b_category.setCurrentText(cadet_data[8])

    def validate_and_accept(self):
        data = self.get_data()
        if all(data[:9]):
            self.accept()
        else:
            QMessageBox.warning(self, "Ошибка", "Заполните все обязательные поля!")

    def get_data(self):
        try:
            return [
                int(self.fields["Курс"].text().strip()),
                int(self.fields["Группа"].text().strip()),
                self.fields["ФИО"].text().strip(),
                self.fields["Номер жетона"].text().strip(),
                self.fields["Должность"].text().strip(),
                self.fields["Место рождения"].text().strip(),
                self.gender.currentText(),
                self.b_category.currentText(),
                self.fields["Дата рождения"].date().toString("dd.MM.yyyy"),
                self.fields["Звание"].text().strip()
            ]
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Поля 'Курс' и 'Группа' должны содержать числа!")
            return [None] * 10

# ============================================================================
# ФОРМА ДЛЯ ДОБАВЛЕНИЯ/РЕДАКТИРОВАНИЯ ЗАПИСЕЙ (ПООЩРЕНИЯ/ВЗЫСКАНИЯ)
# ============================================================================

class PromotionPunishmentForm(QDialog):
    def __init__(self, id_kursant, type_record, parent=None, record_data=None):
        super().__init__(parent)
        self.setWindowTitle(f"Редактировать {'поощрение' if type_record == 'promotion' else 'взыскание'}" if record_data else f"Добавить {'поощрение' if type_record == 'promotion' else 'взыскание'}")
        self.setStyleSheet("background-color: #f9f9f9; color: #333;")
        self.id_kursant = id_kursant
        self.type_record = type_record
        self.record_data = record_data
        self.layout = QVBoxLayout()
        self.form_layout = QFormLayout()

        # Комментарий
        self.comment_input = QLineEdit()
        self.comment_input.setStyleSheet("padding: 5px; border: 1px solid #ccc;")
        self.form_layout.addRow("Комментарий", self.comment_input)

        # Дата
        self.date_input = QDateEdit(calendarPopup=True)
        self.date_input.setDisplayFormat("dd.MM.yyyy")
        self.date_input.setStyleSheet("padding: 5px; border: 1px solid #ccc;")
        self.date_input.setDate(QDate.currentDate())
        self.form_layout.addRow("Дата", self.date_input)

        # От кого
        self.issued_by_input = QComboBox()
        self.issued_by_input.addItems([
            "командованием ВАС, гарнизона",
            "командованием факультета",
            "начальником курса",
            "курсовой офицер",
            "старшиной курса",
            "командиром группы",
            "командиром отделения"
        ])
        self.issued_by_input.setStyleSheet("padding: 5px;")
        self.form_layout.addRow("От кого", self.issued_by_input)

        # Файлы
        self.file1_button = QPushButton("Выбрать файл 1")
        self.file1_button.setStyleSheet("background-color: #42a5f5; color: white; padding: 8px; border-radius: 4px;")
        self.file1_button.clicked.connect(self.select_file1)
        self.form_layout.addRow("Файл 1", self.file1_button)
        self.file1_label = QLabel("(не выбран)")
        self.form_layout.addRow("", self.file1_label)

        self.file2_button = QPushButton("Выбрать файл 2")
        self.file2_button.setStyleSheet("background-color: #42a5f5; color: white; padding: 8px; border-radius: 4px;")
        self.file2_button.clicked.connect(self.select_file2)
        self.form_layout.addRow("Файл 2", self.file2_button)
        self.file2_label = QLabel("(не выбран)")
        self.form_layout.addRow("", self.file2_label)

        self.file3_button = QPushButton("Выбрать файл 3")
        self.file3_button.setStyleSheet("background-color: #42a5f5; color: white; padding: 8px; border-radius: 4px;")
        self.file3_button.clicked.connect(self.select_file3)
        self.form_layout.addRow("Файл 3", self.file3_button)
        self.file3_label = QLabel("(не выбран)")
        self.form_layout.addRow("", self.file3_label)

        self.layout.addLayout(self.form_layout)

        # Кнопка сохранения
        self.submit_btn = QPushButton("Сохранить")
        self.submit_btn.setStyleSheet("background-color: #66bb6a; color: white; padding: 8px; border-radius: 4px;")
        self.submit_btn.clicked.connect(self.validate_and_save)
        self.layout.addWidget(self.submit_btn)

        self.setLayout(self.layout)
        self.file1_path = None
        self.file2_path = None
        self.file3_path = None
    def select_file1(self):
        self.file1_path, _ = QFileDialog.getOpenFileName(self, "Выбрать файл", "", "Документы (*.docx)")
        if self.file1_path:
            self.file1_label.setText(os.path.basename(self.file1_path))
        else:
            self.file1_label.setText("(не выбран)")

    def select_file2(self):
        self.file2_path, _ = QFileDialog.getOpenFileName(self, "Выбрать файл", "", "Документы (*.docx)")
        if self.file2_path:
            self.file2_label.setText(os.path.basename(self.file2_path))
        else:
            self.file2_label.setText("(не выбран)")

    def select_file3(self):
        self.file3_path, _ = QFileDialog.getOpenFileName(self, "Выбрать файл", "", "Документы (*.docx)")
        if self.file3_path:
            self.file3_label.setText(os.path.basename(self.file3_path))
        else:
            self.file3_label.setText("(не выбран)")
        # Если форма в режиме редактирования, заполняем поля
        if self.record_data:
            self.record_id = self.record_data[0]
            self.comment_input.setText(self.record_data[1])
            date = QDate.fromString(self.record_data[2], "dd.MM.yyyy")
            if date.isValid():
                self.date_input.setDate(date)
            self.issued_by_input.setCurrentText(self.record_data[7])  # Заполняем поле "От кого"

    def validate_and_save(self):
        comment = self.comment_input.text().strip()
        date_str = self.date_input.date().toString("dd.MM.yyyy")
        issued_by = self.issued_by_input.currentText()  # Получаем значение "От кого"

        try:
            date = datetime.strptime(date_str, "%d.%m.%Y")
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Неверный формат даты. Используйте формат dd.MM.yyyy.")
            return

        today = datetime.now()
        five_years_ago = today - timedelta(days=5 * 365)
        if date > today:
            QMessageBox.warning(self, "Ошибка", "Дата не может быть больше сегодняшней.")
            return
        if date < five_years_ago:
            QMessageBox.warning(self, "Ошибка", "Дата не может быть старше 5 лет.")
            return
        if not comment:
            QMessageBox.warning(self, "Ошибка", "Введите комментарий!")
            return

        file1_content = self.read_file(self.file1_path) if self.file1_path else None
        file2_content = self.read_file(self.file2_path) if self.file2_path else None
        file3_content = self.read_file(self.file3_path) if self.file3_path else None
        if not any([file1_content, file2_content, file3_content]):
            QMessageBox.warning(self, "Ошибка", "Выберите хотя бы один файл!")
            return

        # Если record_data присутствует, обновляем запись, иначе добавляем новую
        if self.record_data:
            if self.type_record == "promotion":
                self.parent().db.update_promotion(self.record_id, comment, date_str, file1_content, file2_content, file3_content, issued_by)
            elif self.type_record == "punishment":
                self.parent().db.update_punishment(self.record_id, comment, date_str, file1_content, file2_content, file3_content, issued_by)
        else:
            if self.type_record == "promotion":
                self.parent().db.add_promotion(self.id_kursant, comment, date_str, file1_content, file2_content, file3_content, issued_by)
            elif self.type_record == "punishment":
                self.parent().db.add_punishment(self.id_kursant, comment, date_str, file1_content, file2_content, file3_content, issued_by)

        self.accept()

    def read_file(self, file_path):
        """Читает содержимое файла и возвращает его в виде байтов."""
        if file_path and os.path.exists(file_path):
            with open(file_path, "rb") as f:
                return f.read()
        return None


# ============================================================================
# ГЛАВНОЕ ОКНО ДЛЯ РАБОТЫ С КУРСАНТАМИ
# ============================================================================

class MainWindow(QWidget):
    def __init__(self, main_window=None):
        super().__init__()
        self.main_window = main_window
        self.setWindowTitle("Управление курсантами")
        self.setGeometry(100, 100, 900, 500)
        self.setStyleSheet("background-color: #f9f9f9; color: #333;")
        self.db = DatabaseManager()
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout()

        # Поиск
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск...")
        self.search_input.setStyleSheet("padding: 5px; border: 1px solid #ccc;")
        self.search_input.textChanged.connect(self.filter_data)
        search_layout.addWidget(QLabel("Поиск:", styleSheet="color: #333;"))
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)

        # Фильтр по группам
        group_layout = QHBoxLayout()
        self.group_combo = QComboBox()
        self.group_combo.addItem("Все группы")
        self.group_combo.addItems(self.db.fetch_groups())
        self.group_combo.setStyleSheet("padding: 5px;")
        self.group_combo.currentTextChanged.connect(self.filter_by_group)
        group_layout.addWidget(QLabel("Фильтр по группе:", styleSheet="color: #333;"))
        group_layout.addWidget(self.group_combo)
        layout.addLayout(group_layout)

        # Таблица курсанта
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(
            ["Группа", "ФИО", "Должность", "Место рождения", "Звание", "Категория B", 
            "Поощрения", "Наказания", "От кого (последнее поощрение)", "От кого (последнее наказание)"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

        # Кнопки управления
        btn_layout = QHBoxLayout()
        button_style = "background-color: #42a5f5; color: white; padding: 8px; border-radius: 4px; margin: 5px;"

        self.add_btn = QPushButton("Добавить курсанта")
        self.add_btn.setStyleSheet(button_style)
        self.add_btn.clicked.connect(self.add_cadet)
        btn_layout.addWidget(self.add_btn)

        self.edit_btn = QPushButton("Редактировать курсанта")
        self.edit_btn.setStyleSheet(button_style)
        self.edit_btn.clicked.connect(self.edit_cadet)
        btn_layout.addWidget(self.edit_btn)

        self.delete_btn = QPushButton("Удалить курсанта")
        self.delete_btn.setStyleSheet("background-color: #ef5350; color: white; padding: 8px; border-radius: 4px; margin: 5px;")
        self.delete_btn.clicked.connect(self.delete_cadet)
        btn_layout.addWidget(self.delete_btn)

        self.add_promotion_btn = QPushButton("Добавить поощрение")
        self.add_promotion_btn.setStyleSheet(button_style)
        self.add_promotion_btn.clicked.connect(lambda: self._add_record("promotion"))
        btn_layout.addWidget(self.add_promotion_btn)

        self.add_punishment_btn = QPushButton("Добавить взыскание")
        self.add_punishment_btn.setStyleSheet(button_style)
        self.add_punishment_btn.clicked.connect(lambda: self._add_record("punishment"))
        btn_layout.addWidget(self.add_punishment_btn)

        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.setStyleSheet(button_style)
        self.refresh_btn.clicked.connect(self.load_data)
        btn_layout.addWidget(self.refresh_btn)

        # Новая кнопка для управления поощрениями/взысканиями
        self.manage_records_btn = QPushButton("Управление поощрениями/взысканиями")
        self.manage_records_btn.setStyleSheet(button_style)
        self.manage_records_btn.clicked.connect(self.open_records_window)
        btn_layout.addWidget(self.manage_records_btn)

        # Кнопка "Назад"
        back_layout = QHBoxLayout()
        self.back_button = QPushButton("Назад")
        self.back_button.clicked.connect(self.return_to_main_window)
        back_layout.addWidget(self.back_button)
        layout.addLayout(back_layout)

        layout.addLayout(btn_layout)
        self.setLayout(layout)
        self.load_data()

    def filter_data(self, filter_text=""):
        group_filter = self.group_combo.currentText()
        self.load_data(filter_text=filter_text, group_filter=group_filter)

    def filter_by_group(self, group_filter):
        filter_text = self.search_input.text().strip()
        self.load_data(filter_text=filter_text, group_filter=group_filter)

    def load_data(self, filter_text="", group_filter=None, date_from=None, date_to=None, issued_by=None):
        self.table.setRowCount(0)
        query = "SELECT * FROM kursant WHERE (FIO LIKE ? OR number_token LIKE ?)"
        params = [f"%{filter_text}%", f"%{filter_text}%"]
        if group_filter and group_filter != "Все группы":
            query += " AND group_number=?"
            params.append(int(group_filter))
        with sqlite3.connect(self.db.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            for row_idx, row_data in enumerate(rows):
                id_kursant = row_data[0]
                num_promotions = self.db.count_promotions(
                    row_data[4],  # number_token
                    date_from=date_from,
                    date_to=date_to,
                    issued_by=issued_by
                )
                num_punishments = self.db.count_punishments(
                    row_data[4],  # number_token
                    date_from=date_from,
                    date_to=date_to,
                    issued_by=issued_by
                )
                self.table.insertRow(row_idx)
                last_promotion_issued_by = self.db.get_last_promotion_issued_by(id_kursant)
                last_punishment_issued_by = self.db.get_last_punishment_issued_by(id_kursant)

                table_data = [
                    row_data[2],  # Группа
                    row_data[3],  # ФИО
                    row_data[5],  # Должность
                    row_data[6],  # Место рождения
                    row_data[10], # Звание
                    row_data[8],  # Категория B
                    str(num_promotions),  # Количество поощрений
                    str(num_punishments),  # Количество наказаний
                    last_promotion_issued_by or "Нет данных",  # Последнее поощрение "От кого"
                    last_punishment_issued_by or "Нет данных",  # Последнее наказание "От кого"
                ]
                for col_idx, col_data in enumerate(table_data):
                    self.table.setItem(row_idx, col_idx, QTableWidgetItem(str(col_data)))
    def update_group_list(self):
        current_group = self.group_combo.currentText()
        self.group_combo.clear()
        self.group_combo.addItem("Все группы")
        self.group_combo.addItems(self.db.fetch_groups())
        self.group_combo.setCurrentText(current_group)

    def return_to_main_window(self):
        reply = QMessageBox.question(
            self, "Подтверждение", "Вы уверены, что хотите вернуться в главное меню?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.main_window:
                self.main_window.show()
            self.close()

    def add_cadet(self):
        form = CadetForm(self)
        if form.exec_() == QDialog.Accepted:
            data = form.get_data()
            if any(item is None for item in data):
                QMessageBox.warning(self, "Ошибка", "Заполните все обязательные поля!")
                return
            number_token = data[3]
            if not self.db.is_number_token_unique(number_token):
                QMessageBox.warning(self, "Ошибка", "Номер жетона уже существует!")
                return
            self.db.add_cadet(data)
            self.update_group_list()
            self.load_data()

    def edit_cadet(self):
        selected = self.table.currentRow()
        if selected >= 0:
            cadet_data = self.db.fetch_data()[selected]
            id_kursant = cadet_data[0]
            form = CadetForm(self, cadet_data)
            if form.exec_() == QDialog.Accepted:
                data = form.get_data()
                if all(data[:9]):
                    self.db.update_cadet(id_kursant, data)
                    self.update_group_list()
                    self.load_data()
                else:
                    QMessageBox.warning(self, "Ошибка", "Заполните все обязательные поля!")
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для редактирования")

    def delete_cadet(self):
        selected = self.table.currentRow()
        if selected >= 0:
            id_kursant = self.db.fetch_data()[selected][0]
            reply = QMessageBox.question(
                self, "Удаление", "Удалить курсанта и все его поощрения и взыскания?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.db.delete_cadet(id_kursant)
                self.update_group_list()
                self.load_data()
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для удаления")

    def _add_record(self, type_record):
        selected = self.table.currentRow()
        if selected >= 0:
            cadet_data = self.db.fetch_data()[selected]
            number_token = cadet_data[4]  # Предполагая, что number_token находится в 5-м столбце
            form = PromotionPunishmentForm(number_token, type_record, self)
            form.exec_()
            self.load_data()
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для добавления записи")
    def open_records_window(self):
        self.records_window = RecordsEditWindow(self)
        self.records_window.show()

# ============================================================================
# НОВОЕ ОКНО ДЛЯ РЕДАКТИРОВАНИЯ/УДАЛЕНИЯ ЗАПИСЕЙ (ПООЩРЕНИЙ И ВЗЫСКАНИЙ)
# ============================================================================

class RecordsEditWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Редактирование поощрений и взысканий")
        self.setGeometry(100, 100, 1000, 400)
        self.db = DatabaseManager()  # Можно использовать ту же БД
        self.init_ui()
        self.load_promotions()
        self.load_punishments()

    def init_ui(self):
        layout = QVBoxLayout()

        # Вкладки
        self.tab_widget = QTabWidget()

        # Вкладка поощрений
        self.promotions_tab = QWidget()
        promo_layout = QVBoxLayout()

        # Панель поиска для поощрений
        promo_search_layout = QHBoxLayout()
        self.promo_search_label = QLabel("Поиск по ФИО:")
        self.promo_search_input = QLineEdit()
        self.promo_search_input.setPlaceholderText("Введите ФИО...")
        self.promo_search_input.textChanged.connect(self.filter_promotions)  # Привязываем событие изменения текста
        promo_search_layout.addWidget(self.promo_search_label)
        promo_search_layout.addWidget(self.promo_search_input)

        # Кнопка "Назад" для поощрений
        self.promo_back_btn = QPushButton("Назад")
        self.promo_back_btn.clicked.connect(self.close)
        promo_search_layout.addWidget(self.promo_back_btn)

        promo_layout.addLayout(promo_search_layout)

        # Таблица поощрений
        self.promotions_table = QTableWidget()
        self.promotions_table.setColumnCount(9)  # Добавляем колонку для номера группы
        self.promotions_table.setHorizontalHeaderLabels(["ID", "Cadet ID", "ФИО", "Группа", "Комментарий", "Дата", "file1", "file2", "file3"])
        self.promotions_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.promotions_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.promotions_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.promotions_table.setColumnHidden(0, True)
        self.promotions_table.setColumnHidden(1, True)
        self.promotions_table.setColumnHidden(6, True)
        self.promotions_table.setColumnHidden(7, True)
        self.promotions_table.setColumnHidden(8, True)
        promo_layout.addWidget(self.promotions_table)

        # Кнопки для поощрений
        promo_btn_layout = QHBoxLayout()
        self.edit_promotion_btn = QPushButton("Редактировать поощрение")
        self.edit_promotion_btn.clicked.connect(self.edit_promotion)
        promo_btn_layout.addWidget(self.edit_promotion_btn)
        self.delete_promotion_btn = QPushButton("Удалить поощрение")
        self.delete_promotion_btn.clicked.connect(self.delete_promotion)
        promo_btn_layout.addWidget(self.delete_promotion_btn)
        promo_layout.addLayout(promo_btn_layout)

        self.promotions_tab.setLayout(promo_layout)
        self.tab_widget.addTab(self.promotions_tab, "Поощрения")

        # Вкладка взысканий
        self.punishments_tab = QWidget()
        pun_layout = QVBoxLayout()

        # Панель поиска для взысканий
        pun_search_layout = QHBoxLayout()
        self.pun_search_label = QLabel("Поиск по ФИО:")
        self.pun_search_input = QLineEdit()
        self.pun_search_input.setPlaceholderText("Введите ФИО...")
        self.pun_search_input.textChanged.connect(self.filter_punishments)  # Привязываем событие изменения текста
        pun_search_layout.addWidget(self.pun_search_label)
        pun_search_layout.addWidget(self.pun_search_input)

        # Кнопка "Назад" для взысканий
        self.pun_back_btn = QPushButton("Назад")
        self.pun_back_btn.clicked.connect(self.close)
        pun_search_layout.addWidget(self.pun_back_btn)

        pun_layout.addLayout(pun_search_layout)

        # Таблица взысканий
        self.punishments_table = QTableWidget()
        self.punishments_table.setColumnCount(9)  # Добавляем колонку для номера группы
        self.punishments_table.setHorizontalHeaderLabels(["ID", "Cadet ID", "ФИО", "Группа", "Комментарий", "Дата", "file1", "file2", "file3"])
        self.punishments_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.punishments_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.punishments_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.punishments_table.setColumnHidden(0, True)
        self.punishments_table.setColumnHidden(1, True)
        self.punishments_table.setColumnHidden(6, True)
        self.punishments_table.setColumnHidden(7, True)
        self.punishments_table.setColumnHidden(8, True)
        pun_layout.addWidget(self.punishments_table)

        # Кнопки для взысканий
        pun_btn_layout = QHBoxLayout()
        self.edit_punishment_btn = QPushButton("Редактировать взыскание")
        self.edit_punishment_btn.clicked.connect(self.edit_punishment)
        pun_btn_layout.addWidget(self.edit_punishment_btn)
        self.delete_punishment_btn = QPushButton("Удалить взыскание")
        self.delete_punishment_btn.clicked.connect(self.delete_punishment)
        pun_btn_layout.addWidget(self.delete_punishment_btn)
        pun_layout.addLayout(pun_btn_layout)

        self.punishments_tab.setLayout(pun_layout)
        self.tab_widget.addTab(self.punishments_tab, "Взыскания")

        layout.addWidget(self.tab_widget)
        self.setLayout(layout)

    def filter_promotions(self):
        search_text = self.promo_search_input.text().strip().lower()
        self.filter_table(self.promotions_table, search_text)

    def filter_punishments(self):
        search_text = self.pun_search_input.text().strip().lower()
        self.filter_table(self.punishments_table, search_text)

    def filter_table(self, table, search_text):
        for row in range(table.rowCount()):
            fio_item = table.item(row, 2)  # Колонка ФИО
            if fio_item:
                fio = fio_item.text().lower()
                if search_text in fio:
                    table.setRowHidden(row, False)
                else:
                    table.setRowHidden(row, True)

    def load_promotions(self):
        query = """
        SELECT p.id, k.number_token, k.FIO, k.group_number, p.comment, p.date, p.file1, p.file2, p.file3
        FROM promotion p
        JOIN kursant k ON k.number_token = p.number_token
        """     
        with sqlite3.connect(self.db.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            records = cursor.fetchall()
        self.promotions_table.setRowCount(0)
        for row in records:
            row_index = self.promotions_table.rowCount()
            self.promotions_table.insertRow(row_index)
            for col, item in enumerate(row):
                self.promotions_table.setItem(row_index, col, QTableWidgetItem(str(item) if item is not None else ""))

    def load_punishments(self):
        query = """
        SELECT p.id, k.number_token, k.FIO, k.group_number, p.comment, p.date, p.file1, p.file2, p.file3
        FROM punishment p
        JOIN kursant k ON k.number_token = p.number_token
        """
        with sqlite3.connect(self.db.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            records = cursor.fetchall()
        self.punishments_table.setRowCount(0)
        for row in records:
            row_index = self.punishments_table.rowCount()
            self.punishments_table.insertRow(row_index)
            for col, item in enumerate(row):
                self.punishments_table.setItem(row_index, col, QTableWidgetItem(str(item) if item is not None else ""))

    def edit_promotion(self):
        selected_row = self.promotions_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для редактирования")
            return
        promotion_id = self.promotions_table.item(selected_row, 0).text()
        cadet_id = self.promotions_table.item(selected_row, 1).text()
        record = self.db.get_promotion_by_id(promotion_id)
        if not record:
            QMessageBox.warning(self, "Ошибка", "Запись не найдена")
            return
        form = PromotionPunishmentForm(cadet_id, "promotion", self, record_data=record)
        if form.exec_() == QDialog.Accepted:
            self.load_promotions()

    def delete_promotion(self):
        selected_row = self.promotions_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для удаления")
            return
        promotion_id = self.promotions_table.item(selected_row, 0).text()
        reply = QMessageBox.question(self, "Подтверждение", "Удалить поощрение?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.db.delete_promotion(promotion_id)
            self.load_promotions()

    def edit_punishment(self):
        selected_row = self.punishments_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для редактирования")
            return
        punishment_id = self.punishments_table.item(selected_row, 0).text()
        cadet_id = self.punishments_table.item(selected_row, 1).text()
        record = self.db.get_punishment_by_id(punishment_id)
        if not record:
            QMessageBox.warning(self, "Ошибка", "Запись не найдена")
            return
        form = PromotionPunishmentForm(cadet_id, "punishment", self, record_data=record)
        if form.exec_() == QDialog.Accepted:
            self.load_punishments()

    def delete_punishment(self):
        selected_row = self.punishments_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для удаления")
            return
        punishment_id = self.punishments_table.item(selected_row, 0).text()
        reply = QMessageBox.question(self, "Подтверждение", "Удалить взыскание?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.db.delete_punishment(punishment_id)
            self.load_punishments()

# ============================================================================
# ЗАПУСК ПРОГРАММЫ
# ============================================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
