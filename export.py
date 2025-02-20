from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QPushButton, QFileDialog, QMessageBox,
    QHBoxLayout, QLabel, QApplication, QComboBox, QLineEdit, QFormLayout, QGroupBox
)
from PyQt5.QtCore import Qt
import pandas as pd
import sqlite3
import os
from openpyxl import Workbook

class DatabaseManager:
    def __init__(self, db_name="bd/disciplin.db"):
        self.db_name = db_name
        self.create_tables()

    def fetch_groups(self):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT group_number FROM kursant")
            return [str(row[0]) for row in cursor.fetchall()]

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
                id_kursant INTEGER,
                comment TEXT,
                date TEXT,
                file1 BLOB,
                file2 BLOB,
                file3 BLOB,
                FOREIGN KEY (id_kursant) REFERENCES kursant (id) ON DELETE CASCADE
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS punishment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_kursant INTEGER,
                comment TEXT,
                date TEXT,
                file1 BLOB,
                file2 BLOB,
                file3 BLOB,
                FOREIGN KEY (id_kursant) REFERENCES kursant (id) ON DELETE CASCADE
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
            cursor.execute("DELETE FROM promotion WHERE id_kursant=?", (id_kursant,))
            cursor.execute("DELETE FROM punishment WHERE id_kursant=?", (id_kursant,))
            cursor.execute("DELETE FROM kursant WHERE id=?", (id_kursant,))
            conn.commit()

    def is_number_token_unique(self, number_token):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM kursant WHERE number_token=?", (number_token,))
            result = cursor.fetchone()[0]
            return result == 0

    def count_promotions(self, id_kursant):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM promotion WHERE id_kursant=?", (id_kursant,))
            return cursor.fetchone()[0]

    def count_punishments(self, id_kursant):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM punishment WHERE id_kursant=?", (id_kursant,))
            return cursor.fetchone()[0]

    def add_promotion(self, id_kursant, comment, date, file1, file2, file3):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO promotion (id_kursant, comment, date, file1, file2, file3) 
            VALUES (?, ?, ?, ?, ?, ?)
            """, (id_kursant, comment, date, file1, file2, file3))
            conn.commit()

    def add_punishment(self, id_kursant, comment, date, file1, file2, file3):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO punishment (id_kursant, comment, date, file1, file2, file3) 
            VALUES (?, ?, ?, ?, ?, ?)
            """, (id_kursant, comment, date, file1, file2, file3))
            conn.commit()

    def is_valid_database(self, file_path):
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

class ExportImportWindow(QWidget):
    def __init__(self, main_window=None):
        super().__init__()
        self.main_window = main_window  # Сохраняем ссылку на главное окно
        self.setWindowTitle("Экспорт/Импорт данных")
        self.setGeometry(200, 200, 600, 400)
        self.setStyleSheet("background-color: #f9f9f9; color: #333;")
        self.db = DatabaseManager()  # Добавляем экземпляр DatabaseManager
        layout = QVBoxLayout()

        # Кнопка "Назад"
        back_layout = QHBoxLayout()
        self.back_button = QPushButton("Назад")
        self.back_button.clicked.connect(self.back_to_main_menu)
        back_layout.addWidget(self.back_button)
        layout.addLayout(back_layout)

        tab_widget = QTabWidget()
        tab_widget.addTab(self.create_export_tab(), "Экспорт")
        tab_widget.addTab(self.create_import_tab(), "Импорт")
        layout.addWidget(tab_widget)

        self.setLayout(layout)

    def create_export_tab(self):
        export_layout = QVBoxLayout()
        form_group = QGroupBox("Параметры экспорта")
        form_layout = QFormLayout()
        self.export_format_combo = QComboBox()
        self.export_format_combo.addItems(["Excel", "База данных"])
        form_layout.addRow(QLabel("Формат:"), self.export_format_combo)
        self.export_file_input = QLineEdit(placeholderText="Выберите путь к файлу...")
        self.export_file_button = QPushButton("Обзор", clicked=self.select_export_file)
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.export_file_input)
        file_layout.addWidget(self.export_file_button)
        form_layout.addRow(QLabel("Файл:"), file_layout)
        form_group.setLayout(form_layout)
        export_layout.addWidget(form_group)
        self.export_button = QPushButton("Экспорт", clicked=self.perform_export)
        self.export_button.setStyleSheet("background-color: #4caf50; color: white; padding: 8px; border-radius: 4px;")
        export_layout.addWidget(self.export_button, alignment=Qt.AlignCenter)
        container = QWidget()
        container.setLayout(export_layout)
        return container

    def create_import_tab(self):
        import_layout = QVBoxLayout()
        form_group = QGroupBox("Параметры импорта")
        form_layout = QFormLayout()
        self.import_format_combo = QComboBox()
        self.import_format_combo.addItems(["Excel", "База данных"])
        form_layout.addRow(QLabel("Формат:"), self.import_format_combo)
        self.import_file_input = QLineEdit(placeholderText="Выберите файл для импорта...")
        self.import_file_button = QPushButton("Обзор", clicked=self.select_import_file)
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.import_file_input)
        file_layout.addWidget(self.import_file_button)
        form_layout.addRow(QLabel("Файл:"), file_layout)
        form_group.setLayout(form_layout)
        import_layout.addWidget(form_group)
        self.import_button = QPushButton("Импорт", clicked=self.perform_import)
        self.import_button.setStyleSheet("background-color: #ff9800; color: white; padding: 8px; border-radius: 4px;")
        import_layout.addWidget(self.import_button, alignment=Qt.AlignCenter)
        container = QWidget()
        container.setLayout(import_layout)
        return container

    def select_export_file(self):
        options = QFileDialog.Options()
        file_name, _ = QFileDialog.getSaveFileName(
            self, "Сохранить файл", "", "Excel Files (*.xlsx);;All Files (*)", options=options
        )
        if file_name:
            if not file_name.endswith(".xlsx"):
                file_name += ".xlsx"
            self.export_file_input.setText(file_name)

    def select_import_file(self):
        options = QFileDialog.Options()
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Открыть файл", "", "Excel Files (*.xlsx);;All Files (*)", options=options
        )
        if file_name:
            self.import_file_input.setText(file_name)

    def perform_export(self):
        format_ = self.export_format_combo.currentText()
        file_path = self.export_file_input.text().strip()
        if not file_path:
            QMessageBox.warning(self, "Ошибка", "Укажите путь к файлу!")
            return
        try:
            if format_ == "Excel":
                db_path = "bd/disciplin.db"
                with sqlite3.connect(db_path) as conn:
                    query = """
                    SELECT kursant.*, 
                    promotion.comment AS promotion_comment, promotion.date AS promotion_date,
                    punishment.comment AS punishment_comment, punishment.date AS punishment_date
                    FROM kursant
                    LEFT JOIN promotion ON kursant.id = promotion.id_kursant
                    LEFT JOIN punishment ON kursant.id = punishment.id_kursant
                    """
                    df = pd.read_sql_query(query, conn)
                    if df.empty:
                        QMessageBox.warning(self, "Ошибка", "Нет данных для экспорта!")
                        return
                    df.rename(columns={
                        "id": "ID",
                        "kurs": "Курс",
                        "group_number": "Группа",
                        "FIO": "ФИО",
                        "number_token": "Номер жетона",
                        "post": "Должность",
                        "birthplace": "Место рождения",
                        "gender": "Пол",
                        "B_kategory": "Категория B",
                        "birthdate": "Дата рождения",
                        "rank": "Звание",
                        "promotion_comment": "Комментарий поощрения",
                        "promotion_date": "Дата поощрения",
                        "punishment_comment": "Комментарий взыскания",
                        "punishment_date": "Дата взыскания"
                    }, inplace=True)
                    if not file_path.endswith(".xlsx"):
                        file_path += ".xlsx"
                    df.to_excel(file_path, index=False)
                    QMessageBox.information(self, "Успешно", f"Данные успешно экспортированы в {file_path}")
            elif format_ == "База данных":
                source_db_path = "bd/disciplin.db"
                if not os.path.exists(source_db_path):
                    raise FileNotFoundError("Исходная база данных не найдена!")
                if not file_path.endswith((".db", ".sqlite")):
                    file_path += ".db"
                import shutil
                shutil.copy2(source_db_path, file_path)
                QMessageBox.information(self, "Успешно", f"Копия базы данных успешно создана в {file_path}")
        except FileNotFoundError:
            QMessageBox.critical(self, "Ошибка", "Исходная база данных не найдена!")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")

    def perform_import(self):
        format_ = self.import_format_combo.currentText()
        file_path = self.import_file_input.text().strip()
        if not file_path and format_ == "Excel":
            QMessageBox.warning(self, "Ошибка", "Выберите файл для импорта!")
            return
        if format_ == "Excel":
            try:
                df = pd.read_excel(file_path)
                required_columns = {
                    "Курс", "Группа", "ФИО", "Номер жетона", "Должность", "Место рождения", "Пол", "Категория B", "Дата рождения", "Звание"
                }
                optional_columns = {
                    "Комментарий поощрения", "Дата поощрения", "Комментарий взыскания", "Дата взыскания"
                }
                if not required_columns.issubset(df.columns):
                    QMessageBox.critical(self, "Ошибка", "Некорректный формат файла!")
                    return
                with sqlite3.connect("bd/disciplin.db") as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT number_token FROM kursant")
                    existing_tokens = {row[0] for row in cursor.fetchall()}
                    skipped_records = []
                    added_records = 0
                    for _, row in df.iterrows():
                        number_token = row["Номер жетона"]
                        if number_token in existing_tokens:
                            skipped_records.append(f"Номер жетона: {number_token}, ФИО: {row['ФИО']}")
                            continue
                        kursant_data = tuple(row[required_columns])
                        cursor.execute("""
                        INSERT INTO kursant (kurs, group_number, FIO, number_token, post, birthplace, 
                        gender, B_kategory, birthdate, rank)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, kursant_data)
                        existing_tokens.add(number_token)
                        # Получаем ID нового курсанта
                        cursor.execute("SELECT last_insert_rowid()")
                        id_kursant = cursor.fetchone()[0]
                        # Добавляем поощрение, если есть
                        promotion_comment = row.get("Комментарий поощрения")
                        promotion_date = row.get("Дата поощрения")
                        if promotion_comment and promotion_date:
                            self.db.add_promotion(id_kursant, promotion_comment, promotion_date, None, None, None)
                        # Добавляем взыскание, если есть
                        punishment_comment = row.get("Комментарий взыскания")
                        punishment_date = row.get("Дата взыскания")
                        if punishment_comment and punishment_date:
                            self.db.add_punishment(id_kursant, punishment_comment, punishment_date, None, None, None)
                        added_records += 1
                    conn.commit()
                    QMessageBox.information(self, "Успешно", f"Добавлено новых записей: {added_records}")
                    if skipped_records:
                        skipped_message = "\n".join(skipped_records)
                        QMessageBox.warning(self, "Пропущенные записи", f"Следующие записи не были добавлены, так как уже существуют:\n\n{skipped_message}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")
        elif format_ == "База данных":
            try:
                if not os.path.exists(file_path):
                    QMessageBox.critical(self, "Ошибка", "Файл базы данных не найден!")
                    return
                if not self.db.is_valid_database(file_path):
                    QMessageBox.critical(self, "Ошибка", "Выбранный файл не является действительной базой данных SQLite.")
                    return
                with sqlite3.connect(file_path) as source_conn, sqlite3.connect(self.db.db_name) as target_conn:
                    source_cursor = source_conn.cursor()
                    target_cursor = target_conn.cursor()
                    # Загружаем все уникальные number_token из нашей базы в множество
                    target_cursor.execute("SELECT number_token FROM kursant")
                    existing_tokens = {row[0] for row in target_cursor.fetchall()}
                    skipped_records = []
                    added_records = 0
                    source_cursor.execute("""
                    SELECT kurs, group_number, FIO, number_token, post, birthplace, gender, B_kategory, birthdate, rank
                    FROM kursant
                    """)
                    for row in source_cursor.fetchall():
                        number_token = row[3]  # Индекс 3 — это поле number_token
                        if number_token in existing_tokens:
                            skipped_records.append(f"Номер жетона: {number_token}, ФИО: {row[2]}")
                            continue
                        target_cursor.execute("""
                        INSERT INTO kursant (kurs, group_number, FIO, number_token, post, birthplace, 
                        gender, B_kategory, birthdate, rank)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, row)
                        existing_tokens.add(number_token)  # Добавляем в память новый жетон
                        added_records += 1
                    target_conn.commit()  # Фиксируем изменения в БД
                    QMessageBox.information(self, "Успешно", f"Добавлено новых записей: {added_records}")
                    if skipped_records:
                        skipped_message = "\n".join(skipped_records)
                        QMessageBox.warning(
                            self, "Пропущенные записи",
                            f"Следующие записи не были добавлены, так как уже существуют:\n\n{skipped_message}"
                        )
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e):
                    QMessageBox.critical(self, "Ошибка", "База данных заблокирована. Возможно, она используется другим процессом.")
                else:
                    QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")

    def back_to_main_menu(self):
        reply = QMessageBox.question(
            self, "Подтверждение", "Вы уверены, что хотите вернуться в главное меню?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.main_window:
                self.main_window.show()  # Показываем главное окно
            self.close()  # Закрываем текущее окно

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    window = ExportImportWindow()
    window.show()
    sys.exit(app.exec_())