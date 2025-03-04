from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox, QComboBox, QDateEdit, QFileDialog
)
from PyQt5.QtCore import QDate
import sys
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import sqlite3

# Список VALID_ISSUERS
VALID_ISSUERS = [
    "командованием ВАС, гарнизона",
    "командованием факультета",
    "начальником курса",
    "курсовой офицер",
    "старшиной курса",
    "командиром группы",
    "командиром отделения"
]
def create_discipline_report(course, leader, military_rank, FIO_course_leader, date_from, date_to, file_path):
    # Подключаемся к базе данных
    conn = sqlite3.connect("bd/disciplin.db")
    cursor = conn.cursor()

    # Получаем уникальные номера групп для указанного курса
    cursor.execute("SELECT DISTINCT group_number FROM kursant WHERE kurs = ?", (course,))
    groups = [row[0] for row in cursor.fetchall()]
    groups = sorted(groups)

    # Создаем новый документ
    doc = Document()
    section = doc.sections[0]
    section.left_margin = Cm(0.5)
    section.right_margin = Cm(0.5)
    section.top_margin = Cm(0.5)
    section.bottom_margin = Cm(0.5)

    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(14)

    # Добавляем заголовок
    heading = doc.add_heading(f"ВЫПОЛНЕНИЕ ТРЕБОВАНИЙ ПО СОБЛЮДЕНИЮ ВОИНСКОЙ ДИСЦИПЛИНЫ И ПРАВОПОРЯДКА {course} КУРСА", level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in heading.runs:
        run.bold = True
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0, 0, 0)
        run.font.name = 'Times New Roman'

    subheading = doc.add_paragraph(f"с {date_from} г. по {date_to} г.")
    subheading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subheading.style.font.size = Pt(14)
    subheading.style.font.name = 'Times New Roman'

    # Добавляем таблицу
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    num_groups = len(groups)
    num_issuers = len(VALID_ISSUERS)
    table = doc.add_table(rows=num_issuers * 2 + 8, cols=num_groups + 2)  # Увеличиваем количество строк на 2
    table.style = "Table Grid"
    table.autofit = False
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def set_column_width(column, width):
        """Устанавливает ширину столбца таблицы."""
        for cell in column.cells:
            tc = cell._tc
            tcPr = tc.get_or_add_tcPr()
            tcW = OxmlElement('w:tcW')
            tcW.set(qn('w:w'), str(int(width * 567)))  # Преобразуем см в DXA
            tcW.set(qn('w:type'), 'dxa')
            tcPr.append(tcW)

    first_column_width = 4.0
    other_column_width = 1.3
    set_column_width(table.columns[0], first_column_width)
    for i in range(1, len(table.columns)):
        set_column_width(table.columns[i], other_column_width)

    # Заполняем первую строку (заголовки)
    header_row = table.rows[0].cells
    header_row[0].text = "Дисциплинарная практика"
    header_row[0].paragraphs[0].runs[0].bold = True
    header_row[-1].text = "Всего"
    header_row[-1].paragraphs[0].runs[0].bold = True
    for i, group in enumerate(groups):
        header_row[i + 1].text = str(group)
        header_row[i + 1].paragraphs[0].runs[0].bold = True

    # Поощрения
    current_row = 1
    merged_cell_rewards = table.rows[current_row].cells[0].merge(table.rows[current_row].cells[-2])
    merged_cell_rewards.text = "ПОЩРЕНО:"
    merged_cell_rewards.paragraphs[0].runs[0].bold = True
    current_row += 1

    # Словарь для хранения итогов по группам
    group_totals_rewards = {group: 0 for group in groups}

    # Преобразуем даты в формат dd.MM.yyyy
    date_from_formatted = QDate.fromString(date_from, "yyyy-MM-dd").toString("dd.MM.yyyy")
    date_to_formatted = QDate.fromString(date_to, "yyyy-MM-dd").toString("dd.MM.yyyy")

    for issuer in VALID_ISSUERS:
        row = table.rows[current_row].cells
        row[0].text = issuer
        total_rewards = 0
        for i, group in enumerate(groups):
            query = """
                SELECT COUNT(*) FROM promotion p
                JOIN kursant k ON p.number_token = k.number_token
                WHERE k.group_number = ? AND p.issued_by = ? 
                AND strftime('%d.%m.%Y', p.date) BETWEEN ? AND ?
            """
            params = (group, issuer, date_from_formatted, date_to_formatted)
            print(f"Executing query: {query} with params: {params}")  # Логирование
            cursor.execute(query, params)
            count = cursor.fetchone()[0] or 0
            row[i + 1].text = str(count)
            total_rewards += count
            group_totals_rewards[group] += count
        row[-1].text = str(total_rewards)
        current_row += 1
    
    # Добавляем строку "ИТОГО:" для поощрений
    table.rows[current_row].cells[0].text = "ИТОГО:"
    table.rows[current_row].cells[0].paragraphs[0].runs[0].bold = True
    total_all_rewards = sum(int(table.rows[i].cells[-1].text) for i in range(2, current_row))
    table.rows[current_row].cells[-1].text = str(total_all_rewards)

    # Добавляем итоги для каждой группы
    for i, group in enumerate(groups):
        table.rows[current_row].cells[i + 1].text = str(group_totals_rewards[group])
        table.rows[current_row].cells[i + 1].paragraphs[0].runs[0].bold = True

    current_row += 1

    # Пропуск строки
    table.rows[current_row].cells[0].text = ""
    current_row += 1

    # Наказания
    merged_cell_punishments = table.rows[current_row].cells[0].merge(table.rows[current_row].cells[-2])
    merged_cell_punishments.text = "НАКАЗАНО:"
    merged_cell_punishments.paragraphs[0].runs[0].bold = True
    current_row += 1

    # Словарь для хранения итогов по группам
    group_totals_punishments = {group: 0 for group in groups}

    for issuer in VALID_ISSUERS:
        row = table.rows[current_row].cells
        row[0].text = issuer
        total_punishments = 0
        for i, group in enumerate(groups):
            cursor.execute("""
            SELECT COUNT(*) FROM punishment p
            JOIN kursant k ON p.number_token = k.number_token
            WHERE k.group_number = ? AND p.issued_by = ? 
            AND p.date BETWEEN ? AND ?
            """, (group, issuer, date_from, date_to))
            count = cursor.fetchone()[0]
            row[i + 1].text = str(count)
            total_punishments += count
            group_totals_punishments[group] += count  # Добавляем значение в итоги группы
        row[-1].text = str(total_punishments)
        current_row += 1

    # Добавляем строку "ИТОГО:" для наказаний
    table.rows[current_row].cells[0].text = "ИТОГО:"
    table.rows[current_row].cells[0].paragraphs[0].runs[0].bold = True
    total_all_punishments = sum(int(table.rows[i].cells[-1].text) for i in range(current_row - len(VALID_ISSUERS), current_row))
    table.rows[current_row].cells[-1].text = str(total_all_punishments)

    # Добавляем итоги для каждой группы
    for i, group in enumerate(groups):
        table.rows[current_row].cells[i + 1].text = str(group_totals_punishments[group])
        table.rows[current_row].cells[i + 1].paragraphs[0].runs[0].bold = True

    current_row += 1

    # Устанавливаем размер шрифта для всех ячеек таблицы
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)
                    run.font.name = 'Times New Roman'

    # Добавляем текст после таблицы
    signature_left = doc.add_paragraph()
    signature_left.alignment = WD_ALIGN_PARAGRAPH.LEFT
    signature_left.add_run(f"Временно исполняющий обязанности\nначальник курса {leader}\n").bold = False
    signature_left.add_run(f"{military_rank}\n").bold = False
    signature_left.style.font.size = Pt(14)
    signature_left.style.font.name = 'Times New Roman'

    signature_right = doc.add_paragraph()
    signature_right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    signature_right.add_run(f"{FIO_course_leader}\n").bold = False
    signature_right.style.font.size = Pt(14)
    signature_right.style.font.name = 'Times New Roman'

    signature_date = doc.add_paragraph()
    signature_date.alignment = WD_ALIGN_PARAGRAPH.LEFT
    signature_date.add_run(f"«__»	{date_to.split('-')[0]} г.").bold = False
    signature_date.style.font.size = Pt(14)
    signature_date.style.font.name = 'Times New Roman'

    # Сохраняем документ
    doc.save(file_path)
    print(f"Отчет сохранен в '{file_path}'!")
    conn.close()

# Класс для интерфейса
class DisciplineReportApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # Настройка окна
        self.setWindowTitle("Генератор отчета по дисциплине")
        self.setGeometry(100, 100, 400, 300)

        layout = QVBoxLayout()

        # Выпадающий список для выбора курса
        self.course_label = QLabel("Выберите курс:")
        self.course_combo = QComboBox()
        self.load_courses_into_combobox()
        layout.addWidget(self.course_label)
        layout.addWidget(self.course_combo)

        # ФИО начальника курса
        self.leader_label = QLabel("ФИО начальника курса:")
        self.leader_input = QLineEdit()
        layout.addWidget(self.leader_label)
        layout.addWidget(self.leader_input)

        # Воинское звание
        self.rank_label = QLabel("Воинское звание:")
        self.rank_input = QLineEdit()
        layout.addWidget(self.rank_label)
        layout.addWidget(self.rank_input)

        # ФИО временно исполняющего обязанности
        self.fio_label = QLabel("ФИО временно исполняющего обязанности:")
        self.fio_input = QLineEdit()
        layout.addWidget(self.fio_label)
        layout.addWidget(self.fio_input)

        # Дата начала периода
        self.date_from_label = QLabel("Дата начала периода:")
        self.date_from_input = QDateEdit(calendarPopup=True)
        self.date_from_input.setDate(QDate.currentDate())
        layout.addWidget(self.date_from_label)
        layout.addWidget(self.date_from_input)

        # Дата окончания периода
        self.date_to_label = QLabel("Дата окончания периода:")
        self.date_to_input = QDateEdit(calendarPopup=True)
        self.date_to_input.setDate(QDate.currentDate())
        layout.addWidget(self.date_to_label)
        layout.addWidget(self.date_to_input)

        # Кнопка генерации отчета
        self.generate_button = QPushButton("Сгенерировать отчет")
        self.generate_button.clicked.connect(self.generate_report)
        layout.addWidget(self.generate_button)

        self.setLayout(layout)

    def load_courses_into_combobox(self):
        """Загружает уникальные курсы из базы данных в выпадающий список."""
        try:
            conn = sqlite3.connect("bd/disciplin.db")
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT kurs FROM kursant ORDER BY kurs")
            courses = [str(row[0]) for row in cursor.fetchall()]
            self.course_combo.addItems(courses)
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить курсы из базы данных: {e}")

    def generate_report(self):
        course = self.course_combo.currentText()
        leader = self.leader_input.text().strip()
        military_rank = self.rank_input.text().strip()
        FIO_course_leader = self.fio_input.text().strip()
        date_from = self.date_from_input.date().toString("yyyy-MM-dd")
        date_to = self.date_to_input.date().toString("yyyy-MM-dd")

        if not all([leader, military_rank, FIO_course_leader]):
            QMessageBox.warning(self, "Ошибка", "Все поля должны быть заполнены!")
            return

        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить отчет",
            "",
            "Word Documents (*.docx);;All Files (*)",
            options=options
        )

        if file_path:
            create_discipline_report(course, leader, military_rank, FIO_course_leader, date_from, date_to, file_path)
            QMessageBox.information(self, "Успех", f"Отчет успешно создан!\nФайл сохранен в:\n{file_path}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DisciplineReportApp()
    window.show()
    sys.exit(app.exec_())