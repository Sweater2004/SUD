from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QPushButton, QFileDialog, QMessageBox,
    QHBoxLayout, QLabel, QApplication, QComboBox, QLineEdit, QFormLayout, QGroupBox,QTextEdit
)
from PyQt5.QtCore import Qt
import pandas as pd
import sqlite3
import os
from docx import Document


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
                number_token TEXT,
                comment TEXT,
                date TEXT,
                file1 BLOB,
                file2 BLOB,
                file3 BLOB,
                issued_by TEXT,
                name_file1 TEXT,
                name_file2 TEXT,
                name_file3 TEXT,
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
                issued_by TEXT,
                name_file1 TEXT,
                name_file2 TEXT,
                name_file3 TEXT,
                FOREIGN KEY (number_token) REFERENCES kursant (number_token) ON DELETE CASCADE
            )
            """)
            conn.commit()

    def is_number_token_unique(self, number_token):
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM kursant WHERE number_token=?", (number_token,))
            result = cursor.fetchone()[0]
            return result == 0


class ExportImportWindow(QWidget):
    def __init__(self, main_window=None):
        super().__init__()
        self.hint_windows = []  # Add this line
        self.main_window = main_window
        self.setWindowTitle("Экспорт/Импорт данных")
        self.setGeometry(200, 200, 600, 400)
        self.setStyleSheet("background-color: #f9f9f9; color: #333;")
        self.db = DatabaseManager()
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
        
        # Выбор формата
        self.export_format_combo = QComboBox()
        self.export_format_combo.addItems(["Excel + Word", "База данных"])
        form_layout.addRow(QLabel("Формат:"), self.export_format_combo)
        
        # Путь сохранения
        self.export_file_input = QLineEdit(placeholderText="Выберите путь для сохранения...")
        self.export_file_button = QPushButton("Обзор", clicked=self.select_export_folder)
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.export_file_input)
        file_layout.addWidget(self.export_file_button)
        form_layout.addRow(QLabel("Путь:"), file_layout)
        
        form_group.setLayout(form_layout)
        export_layout.addWidget(form_group)

        # Кнопка подсказки для Excel
        excel_hint_button = QPushButton("Подсказка по формату Excel")
        excel_hint_button.clicked.connect(self.show_excel_export_hint)
        excel_hint_button.setStyleSheet("background-color: #2196f3; color: white; padding: 8px; border-radius: 4px;")
        export_layout.addWidget(excel_hint_button, alignment=Qt.AlignCenter)
        
        # Кнопка подсказки для БД
        db_hint_button = QPushButton("Подсказка по копированию БД")
        db_hint_button.clicked.connect(self.show_db_export_hint)
        db_hint_button.setStyleSheet("background-color: #2196f3; color: white; padding: 8px; border-radius: 4px;")
        export_layout.addWidget(db_hint_button, alignment=Qt.AlignCenter)

        # Кнопка экспорта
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
        
        # Добавляем выбор формата
        self.import_format_combo = QComboBox()
        self.import_format_combo.addItems(["Excel", "База данных"])
        form_layout.addRow(QLabel("Формат:"), self.import_format_combo)
        
        # Поле для файла
        self.import_file_input = QLineEdit(placeholderText="Выберите файл для импорта...")
        self.import_file_button = QPushButton("Обзор", clicked=self.select_import_file)
        file_layout = QHBoxLayout()
        file_layout.addWidget(self.import_file_input)
        file_layout.addWidget(self.import_file_button)
        form_layout.addRow(QLabel("Файл:"), file_layout)
        
        form_group.setLayout(form_layout)
        import_layout.addWidget(form_group)

        # Кнопка подсказки для Excel
        excel_hint_button = QPushButton("Подсказка по формату Excel")
        excel_hint_button.clicked.connect(self.show_excel_template_hint)
        excel_hint_button.setStyleSheet("background-color: #2196f3; color: white; padding: 8px; border-radius: 4px;")
        import_layout.addWidget(excel_hint_button, alignment=Qt.AlignCenter)
        
        # Кнопка подсказки для БД
        db_hint_button = QPushButton("Подсказка по копированию БД")
        db_hint_button.clicked.connect(self.show_db_copy_hint)
        db_hint_button.setStyleSheet("background-color: #2196f3; color: white; padding: 8px; border-radius: 4px;")
        import_layout.addWidget(db_hint_button, alignment=Qt.AlignCenter)

        # Кнопка импорта
        self.import_button = QPushButton("Импорт", clicked=self.perform_import)
        self.import_button.setStyleSheet("background-color: #ff9800; color: white; padding: 8px; border-radius: 4px;")
        import_layout.addWidget(self.import_button, alignment=Qt.AlignCenter)
        
        container = QWidget()
        container.setLayout(import_layout)
        return container

    
    def show_excel_template_hint(self):
        hint_window = QWidget()
        hint_window.setWindowTitle("Подсказка по формату Excel")
        hint_window.setGeometry(300, 300, 600, 400)
        layout = QVBoxLayout()

        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet("""
            background-color: #f9f9f9;
            color: #333;
            font-size: 12px;
            border: 1px solid #ccc;
            padding: 10px;
        """)
        
        hint_text = """
        <h3>Структура Excel-файла для импорта:</h3>
        <p><strong>Таблица "kursant":</strong></p>
        <ul>
            <li><strong>Курс</strong> (обязательно)</li>
            <li><strong>Группа</strong> (обязательно)</li>
            <li><strong>ФИО</strong> (обязательно)</li>
            <li><strong>Номер жетона</strong> (обязательно, уникальный)</li>
            <li><strong>Место рождения</strong> (обязательно)</li>
            <li><strong>Пол</strong> (обязательно)</li>
            <li><strong>Категория B</strong> (обязательно, 'гражданская' или 'военная')</li>
            <li><strong>Дата рождения</strong> (обязательно)</li>
            <li><strong>Звание</strong> (обязательно)</li>
        </ul>
        <p><strong>Пример структуры:</strong></p>
        <pre>
| Курс | Группа | ФИО          | Номер жетона | Место рождения | Пол | Категория B | Дата рождения | Звание |
|------|--------|--------------|--------------|----------------|-----|-------------|---------------|--------|
| 1    | 101    | Иванов И.И.  | 12345        | Москва         | М   | военная     | 01.01.1990    | Лейтенант |
        </pre>
        """
        text_edit.setHtml(hint_text)
        layout.addWidget(text_edit)

        close_button = QPushButton("Закрыть")
        close_button.setStyleSheet("background-color: #ff9800; color: white; padding: 8px; border-radius: 4px;")
        close_button.clicked.connect(hint_window.close)
        layout.addWidget(close_button, alignment=Qt.AlignCenter)

        hint_window.setLayout(layout)
        self.hint_windows.append(hint_window)  # Сохраняем ссылку на окно
        hint_window.show()

    def show_db_copy_hint(self):
        hint_window = QWidget()
        hint_window.setWindowTitle("Подсказка по копированию БД")
        hint_window.setGeometry(300, 300, 600, 400)
        layout = QVBoxLayout()

        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet("""
            background-color: #f9f9f9;
            color: #333;
            font-size: 12px;
            border: 1px solid #ccc;
            padding: 10px;
        """)
        
        hint_text = """
        <h3>Информация о копировании базы данных:</h3>
        <p>При копировании базы данных:</p>
        <ul>
            <li>Создается точная копия текущей базы данных</li>
            <li>Все таблицы и данные сохраняются в новом файле</li>
            <li>Структура базы данных:
                <ul>
                    <li>Таблица kursant: содержит информацию о курсантах</li>
                    <li>Таблица promotion: содержит данные о поощрениях</li>
                    <li>Таблица punishment: содержит данные о наказаниях</li>
                </ul>
            </li>
        </ul>
        <p><strong>Важно:</strong></p>
        <ul>
            <li>Убедитесь, что исходная база данных не используется во время копирования</li>
            <li>Рекомендуется делать резервные копии регулярно</li>
        </ul>
        """
        text_edit.setHtml(hint_text)
        layout.addWidget(text_edit)

        close_button = QPushButton("Закрыть")
        close_button.setStyleSheet("background-color: #ff9800; color: white; padding: 8px; border-radius: 4px;")
        close_button.clicked.connect(hint_window.close)
        layout.addWidget(close_button, alignment=Qt.AlignCenter)

        hint_window.setLayout(layout)
        self.hint_windows.append(hint_window)  # Сохраняем ссылку на окно
        hint_window.show()

    def show_excel_export_hint(self):
        hint_window = QWidget()
        hint_window.setWindowTitle("Подсказка по экспорту в Excel")
        hint_window.setGeometry(300, 300, 600, 400)
        layout = QVBoxLayout()

        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet("""
            background-color: #f9f9f9;
            color: #333;
            font-size: 12px;
            border: 1px solid #ccc;
            padding: 10px;
        """)
        
        hint_text = """
        <h3>Информация об экспорте в Excel:</h3>
        <p>При экспорте в формат Excel:</p>
        <ul>
            <li>Создается файл data.xlsx со следующими листами:
                <ul>
                    <li>kursant: данные о курсантах</li>
                    <li>promotion: данные о поощрениях</li>
                    <li>punishment: данные о наказаниях</li>
                </ul>
            </li>
        </ul>
        <p><strong>Структура файла:</strong></p>
        <p><strong>Лист "kursant":</strong></p>
        <pre>
| id | kurs | group_number | FIO | number_token | post | birthplace | gender | B_kategory | birthdate | rank |
        </pre>
        <p><strong>Лист "promotion":</strong></p>
        <pre>
| id | number_token | comment | date | file1 | file2 | file3 | issued_by | name_file1 | name_file2 | name_file3 |
        </pre>
        <p><strong>Лист "punishment":</strong></p>
        <pre>
| id | number_token | comment | date | file1 | file2 | file3 | issued_by | name_file1 | name_file2 | name_file3 |
        </pre>
        <p>Также создается отдельная папка Exported_Data с подпапками для каждого курсанта,
        содержащими файлы поощрений и наказаний в формате .docx</p>
        """
        text_edit.setHtml(hint_text)
        layout.addWidget(text_edit)

        close_button = QPushButton("Закрыть")
        close_button.setStyleSheet("background-color: #ff9800; color: white; padding: 8px; border-radius: 4px;")
        close_button.clicked.connect(hint_window.close)
        layout.addWidget(close_button, alignment=Qt.AlignCenter)

        hint_window.setLayout(layout)
        self.hint_windows.append(hint_window)  # Сохраняем ссылку на окно
        hint_window.show()

    def show_db_export_hint(self):
        hint_window = QWidget()
        hint_window.setWindowTitle("Подсказка по копированию БД")
        hint_window.setGeometry(300, 300, 600, 400)
        layout = QVBoxLayout()

        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet("""
            background-color: #f9f9f9;
            color: #333;
            font-size: 12px;
            border: 1px solid #ccc;
            padding: 10px;
        """)
        
        hint_text = """
        <h3>Информация о копировании базы данных:</h3>
        <p>При копировании базы данных:</p>
        <ul>
            <li>Создается полная копия текущей базы данных</li>
            <li>Сохраняются все таблицы и данные</li>
            <li>Файл создается с расширением .db</li>
        </ul>
        <p><strong>Важно:</strong></p>
        <ul>
            <li>Убедитесь, что исходная база данных не используется во время копирования</li>
            <li>Рекомендуется делать резервные копии регулярно</li>
        </ul>
        """
        text_edit.setHtml(hint_text)
        layout.addWidget(text_edit)

        close_button = QPushButton("Закрыть")
        close_button.setStyleSheet("background-color: #ff9800; color: white; padding: 8px; border-radius: 4px;")
        close_button.clicked.connect(hint_window.close)
        layout.addWidget(close_button, alignment=Qt.AlignCenter)

        hint_window.setLayout(layout)
        self.hint_windows.append(hint_window)  # Сохраняем ссылку на окно
        hint_window.show()

    def select_export_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Выберите папку для экспорта")
        if folder_path:
            self.export_file_input.setText(folder_path)

    def perform_export(self):
        format_ = self.export_format_combo.currentText()
        folder_path = self.export_file_input.text().strip()

        if not folder_path:
            QMessageBox.warning(self, "Ошибка", "Укажите путь для экспорта!")
            return

        try:
            if format_ == "База данных":
                source_db_path = "bd/disciplin.db"
                if not os.path.exists(source_db_path):
                    raise FileNotFoundError("Исходная база данных не найдена!")

                file_name = QFileDialog.getSaveFileName(
                    self, "Сохранить файл", "", "Database Files (*.db);;All Files (*)"
                )[0]
                if not file_name:
                    return

                if not file_name.endswith(".db"):
                    file_name += ".db"

                import shutil
                shutil.copy2(source_db_path, file_name)
                QMessageBox.information(self, "Успешно", f"Копия базы данных успешно создана в {file_name}")

            elif format_ == "Excel + Word":
                base_folder = os.path.join(folder_path, "Exported_Data")
                os.makedirs(base_folder, exist_ok=True)

                # Экспорт данных в Excel
                excel_file_path = os.path.join(base_folder, "data.xlsx")
                with sqlite3.connect(self.db.db_name) as conn:
                    query_kursant = "SELECT * FROM kursant"
                    df_kursant = pd.read_sql_query(query_kursant, conn)

                    query_promotion = "SELECT * FROM promotion"
                    df_promotion = pd.read_sql_query(query_promotion, conn)

                    query_punishment = "SELECT * FROM punishment"
                    df_punishment = pd.read_sql_query(query_punishment, conn)

                with pd.ExcelWriter(excel_file_path, engine="openpyxl") as writer:
                    df_kursant.to_excel(writer, sheet_name="kursant", index=False)
                    df_promotion.to_excel(writer, sheet_name="promotion", index=False)
                    df_punishment.to_excel(writer, sheet_name="punishment", index=False)

                # Экспорт файлов в Word и Excel
                with sqlite3.connect(self.db.db_name) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT FIO, number_token FROM kursant")
                    kursants = cursor.fetchall()

                    for fio, number_token in kursants:
                        kursant_folder = os.path.join(base_folder, f"{fio}")
                        os.makedirs(kursant_folder, exist_ok=True)

                        # Поощрения
                        cursor.execute("""
                        SELECT 
                            comment, date, issued_by 
                        FROM promotion 
                        WHERE number_token=?
                        """, (number_token,))
                        promotions = cursor.fetchall()
                        self.save_files_to_word(promotions, kursant_folder, "Поощрения")
                        self.save_promotion_to_excel(promotions, kursant_folder, "Поощрения")

                        # Наказания
                        cursor.execute("""
                        SELECT 
                            comment, date, issued_by 
                        FROM punishment 
                        WHERE number_token=?
                        """, (number_token,))
                        punishments = cursor.fetchall()
                        self.save_files_to_word(punishments, kursant_folder, "Наказания")
                        self.save_punishment_to_excel(punishments, kursant_folder, "Наказания")

                QMessageBox.information(self, "Успешно", f"Данные успешно экспортированы в {base_folder}")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")
    
    
    def save_files_to_word(self, files_data, folder_path, folder_name):
        folder = os.path.join(folder_path, folder_name)
        os.makedirs(folder, exist_ok=True)

        for i, record in enumerate(files_data):
            # Добавляем значения по умолчанию для недостающих полей
            file1, file2, file3, name1, name2, name3 = (
                record + (None,) * (6 - len(record))
            )

            for j, (file_data, file_name) in enumerate(zip([file1, file2, file3], [name1, name2, name3])):
                if file_data:
                    try:
                        # Проверяем, является ли file_data строкой
                        if isinstance(file_data, str):
                            text_data = file_data
                        else:
                            text_data = file_data.decode('utf-8')
                        
                        # Сохраняем текстовые данные в файл .docx
                        doc = Document()
                        doc.add_paragraph(text_data)
                        file_path = os.path.join(folder, f"{i + 1}_{j + 1}_{file_name}.docx")
                        doc.save(file_path)
                    except UnicodeDecodeError:
                        # Если данные не являются текстом, сохраняем как бинарный файл
                        file_extension = os.path.splitext(file_name)[-1] or ".bin"
                        file_path = os.path.join(folder, f"{i + 1}_{j + 1}_{file_name}{file_extension}")
                        with open(file_path, "wb") as f:
                            if isinstance(file_data, str):
                                f.write(file_data.encode('utf-8'))  # Преобразуем строку в байты
                            else:
                                f.write(file_data)
                        
    def select_import_file(self):
        options = QFileDialog.Options()
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Открыть файл", "", "Excel Files (*.xlsx);;All Files (*)", options=options
        )
        if file_name:
            self.import_file_input.setText(file_name)

    def perform_import(self):
        format_ = self.import_format_combo.currentText()
        file_path = self.import_file_input.text().strip()

        if not file_path and format_ == "Excel":
            QMessageBox.warning(self, "Ошибка", "Выберите файл для импорта!")
            return

        try:
            if format_ == "Excel":
                df = pd.read_excel(file_path, sheet_name=None)
                required_columns_kursant = {
                    "Курс", "Группа", "ФИО", "Номер жетона", "Место рождения", "Пол", "Категория B", "Дата рождения", "Звание"
                }

                if "kursant" not in df or not required_columns_kursant.issubset(df["kursant"].columns):
                    QMessageBox.critical(self, "Ошибка", "Некорректный формат файла! Отсутствуют обязательные столбцы.")
                    return

                with sqlite3.connect("bd/disciplin.db") as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT number_token FROM kursant")
                    existing_tokens = {row[0] for row in cursor.fetchall()}
                    added_records = 0

                    for _, row in df["kursant"].iterrows():
                        number_token = row["Номер жетона"]
                        if number_token in existing_tokens:
                            continue

                        kursant_data = (
                            row["Курс"],
                            row["Группа"],
                            row["ФИО"],
                            row["Номер жетона"],
                            row.get("Должность"),
                            row["Место рождения"],
                            row["Пол"],
                            row["Категория B"],
                            row["Дата рождения"],
                            row["Звание"]
                        )
                        cursor.execute("""
                        INSERT INTO kursant (kurs, group_number, FIO, number_token, post, birthplace, gender, B_kategory, birthdate, rank)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, kursant_data)
                        added_records += 1

                    conn.commit()
                    QMessageBox.information(self, "Успешно", f"Добавлено новых записей: {added_records}")

            elif format_ == "База данных":
                if not os.path.exists(file_path):
                    QMessageBox.critical(self, "Ошибка", "Файл базы данных не найден!")
                    return

                with sqlite3.connect(file_path) as source_conn, sqlite3.connect("bd/disciplin.db") as target_conn:
                    source_cursor = source_conn.cursor()
                    target_cursor = target_conn.cursor()

                    # Проверяем существующие номера жетонов
                    target_cursor.execute("SELECT number_token FROM kursant")
                    existing_tokens = {row[0] for row in target_cursor.fetchall()}

                    # Импортируем курсантов
                    source_cursor.execute("SELECT kurs, group_number, FIO, number_token, post, birthplace, gender, B_kategory, birthdate, rank FROM kursant")
                    added_records = 0
                    for row in source_cursor.fetchall():
                        number_token = row[3]
                        if number_token in existing_tokens:
                            continue

                        target_cursor.execute("""
                        INSERT INTO kursant (kurs, group_number, FIO, number_token, post, birthplace, gender, B_kategory, birthdate, rank)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, row)
                        added_records += 1

                    # Импортируем поощрения
                    source_cursor.execute("SELECT number_token, comment, date, issued_by, file1, file2, file3, name_file1, name_file2, name_file3 FROM promotion")
                    for row in source_cursor.fetchall():
                        number_token = row[0]
                        if number_token not in existing_tokens:
                            continue

                        target_cursor.execute("""
                        INSERT INTO promotion (number_token, comment, date, issued_by, file1, file2, file3, name_file1, name_file2, name_file3)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, row)

                    # Импортируем наказания
                    source_cursor.execute("SELECT number_token, comment, date, issued_by, file1, file2, file3, name_file1, name_file2, name_file3 FROM punishment")
                    for row in source_cursor.fetchall():
                        number_token = row[0]
                        if number_token not in existing_tokens:
                            continue

                        target_cursor.execute("""
                        INSERT INTO punishment (number_token, comment, date, issued_by, file1, file2, file3, name_file1, name_file2, name_file3)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, row)

                    target_conn.commit()
                    QMessageBox.information(self, "Успешно", f"Добавлено новых записей: {added_records}")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Произошла ошибка: {str(e)}")
    
    def save_promotion_to_excel(self, promotions, folder_path, folder_name):
        if not promotions:
            return

        folder = os.path.join(folder_path, folder_name)
        os.makedirs(folder, exist_ok=True)

        # Создаем DataFrame из данных поощрений
        columns = ["Комментарий", "Дата", "От кого"]
        df = pd.DataFrame(promotions, columns=columns)

        # Сохраняем в Excel
        excel_file_path = os.path.join(folder, "поощрения.xlsx")
        df.to_excel(excel_file_path, index=False)


    def save_punishment_to_excel(self, punishments, folder_path, folder_name):
        if not punishments:
            return

        folder = os.path.join(folder_path, folder_name)
        os.makedirs(folder, exist_ok=True)

        # Создаем DataFrame из данных наказаний
        columns = ["Комментарий", "Дата", "От кого"]
        df = pd.DataFrame(punishments, columns=columns)

        # Сохраняем в Excel
        excel_file_path = os.path.join(folder, "наказания.xlsx")
        df.to_excel(excel_file_path, index=False)
    
    def copy_file(self, file_path, target_dir):
        if not file_path or not os.path.isfile(file_path):
            return None

        os.makedirs(target_dir, exist_ok=True)
        file_name = os.path.basename(file_path)
        target_path = os.path.join(target_dir, file_name)

        shutil.copy2(file_path, target_path)
        with open(target_path, "rb") as f:
            return f.read()

    def back_to_main_menu(self):
        reply = QMessageBox.question(
            self, "Подтверждение", "Вы уверены, что хотите вернуться в главное меню?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.main_window:
                self.main_window.show()
            self.close()


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    window = ExportImportWindow()
    window.show()
    sys.exit(app.exec_())