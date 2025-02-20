import sys
from PyQt5 import QtWidgets, QtCore, QtGui
from cadet_data import MainWindow as CadetManagerWindow  # Импортируем класс MainWindow из cadet_data.py
from export import ExportImportWindow  # Импортируем класс ExportImportWindow из export_import.py
from generator_otchet import DisciplineReportApp  # Импортируем класс для генерации отчетов

# Класс для UI
class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.setEnabled(True)
        MainWindow.resize(642, 495)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Minimum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(MainWindow.sizePolicy().hasHeightForWidth())
        MainWindow.setSizePolicy(sizePolicy)
        MainWindow.setMinimumSize(QtCore.QSize(642, 495))
        MainWindow.setMaximumSize(QtCore.QSize(642, 549))
        # Настройка палитры цветов
        palette = QtGui.QPalette()
        brush = QtGui.QBrush(QtGui.QColor(255, 255, 255))
        brush.setStyle(QtCore.Qt.SolidPattern)
        palette.setBrush(QtGui.QPalette.Active, QtGui.QPalette.Base, brush)
        palette.setBrush(QtGui.QPalette.Inactive, QtGui.QPalette.Base, brush)
        palette.setBrush(QtGui.QPalette.Disabled, QtGui.QPalette.Base, brush)
        MainWindow.setPalette(palette)
        MainWindow.setContextMenuPolicy(QtCore.Qt.PreventContextMenu)
        MainWindow.setTabShape(QtWidgets.QTabWidget.Rounded)
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        # Надпись "Система управления дисциплинарной практикой"
        self.monthStatLabel = QtWidgets.QLabel(self.centralwidget)
        self.monthStatLabel.setGeometry(QtCore.QRect(10, 10, 351, 141))
        self.monthStatLabel.setObjectName("monthStatLabel")
        # Кнопка "Данные о курсантах"
        self.logShowButton = QtWidgets.QPushButton(self.centralwidget)
        self.logShowButton.setGeometry(QtCore.QRect(20, 300, 221, 71))
        self.logShowButton.setObjectName("logShowButton")
        # Кнопка "Создать отчет..."
        self.createLogReportButton = QtWidgets.QPushButton(self.centralwidget)
        self.createLogReportButton.setGeometry(QtCore.QRect(20, 380, 221, 61))
        self.createLogReportButton.setObjectName("createLogReportButton")
        # Кнопка "Экспорт/Импорт"
        self.exportImportButton = QtWidgets.QPushButton(self.centralwidget)
        self.exportImportButton.setGeometry(QtCore.QRect(20, 230, 221, 61))
        self.exportImportButton.setObjectName("exportImportButton")
        # Кнопка "Выйти"
        self.exitButton = QtWidgets.QPushButton(self.centralwidget)
        self.exitButton.setGeometry(QtCore.QRect(410, 380, 221, 61))
        icon = QtGui.QIcon.fromTheme("application-exit")
        self.exitButton.setIcon(icon)
        self.exitButton.setObjectName("exitButton")
        # Надпись версии программы
        self.versionLabel = QtWidgets.QLabel(self.centralwidget)
        self.versionLabel.setGeometry(QtCore.QRect(20, 450, 91, 16))
        font = QtGui.QFont()
        font.setFamily("Bahnschrift SemiCondensed")
        self.versionLabel.setFont(font)
        self.versionLabel.setObjectName("versionLabel")
        # Логотип ВАС
        self.VASLogo = QtWidgets.QLabel(self.centralwidget)
        self.VASLogo.setGeometry(QtCore.QRect(460, 10, 120, 149))
        self.VASLogo.setText("")
        self.VASLogo.setPixmap(QtGui.QPixmap("img/VAS.svg"))
        self.VASLogo.setScaledContents(True)
        self.VASLogo.setObjectName("VASLogo")
        # Название академии
        self.VASName = QtWidgets.QLabel(self.centralwidget)
        self.VASName.setGeometry(QtCore.QRect(410, 160, 221, 101))
        font = QtGui.QFont()
        font.setFamily("Bahnschrift SemiBold")
        font.setPointSize(10)
        font.setBold(True)
        font.setWeight(75)
        self.VASName.setFont(font)
        self.VASName.setObjectName("VASName")
        MainWindow.setCentralWidget(self.centralwidget)
        # Подключение переводов
        self.retranslateUi(MainWindow)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "Система управления дисциплинарной практикой - Главная"))
        # Текст надписей
        self.monthStatLabel.setText(_translate("MainWindow", "<html><head/><body><p><span style=\" font-size:18pt;\">СИСТЕМА УПРАВЛЕНИЯ</span></p><p><span style=\" font-size:18pt;\"> ДИСЦИПЛИНАРНОЙ </span></p><p><span style=\" font-size:18pt;\">ПРАКТИКОЙ </span></p></body></html>"))
        self.logShowButton.setText(_translate("MainWindow", "Данные о курсантах"))
        self.createLogReportButton.setText(_translate("MainWindow", "Создать отчет..."))
        self.exportImportButton.setText(_translate("MainWindow", "Экспорт/Импорт"))
        self.exitButton.setText(_translate("MainWindow", "Выйти"))
        self.versionLabel.setText(_translate("MainWindow", "СУД v0.0alpha"))
        self.VASName.setText(_translate("MainWindow", "<html><head/><body><p align=\"center\"><span style=\" font-size:11pt;\">Военная академия связи </span></p><p align=\"center\"><span style=\" font-size:11pt;\">им. А. М. Буденного</span></p><p align=\"center\"><span style=\" font-size:11pt;\">2 факультет</span></p></body></html>"))

# Основной класс приложения
class MainApp(QtWidgets.QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)  # Настроить UI
        # Обработчики событий
        self.exitButton.clicked.connect(self.close)  # Закрыть главное окно
        self.logShowButton.clicked.connect(self.open_cadet_manager)  # Открыть окно управления курсантами
        self.exportImportButton.clicked.connect(self.open_export_import)  # Открыть окно экспорта и импорта
        self.createLogReportButton.clicked.connect(self.open_report_generator)  # Добавляем обработчик для кнопки "Создать отчет..."

    def open_cadet_manager(self):
        """Открывает окно управления курсантами."""
        self.cadet_manager_window = CadetManagerWindow(main_window=self)  # Передаем ссылку на главное окно
        self.cadet_manager_window.show()  # Показываем окно
        self.close()  # Закрываем главное окно

    def open_export_import(self):
        """Открывает окно экспорта и импорта."""
        self.export_import_window = ExportImportWindow(main_window=self)  # Передаем ссылку на главное окно
        self.export_import_window.show()  # Показываем окно
        self.close()  # Закрываем главное окно

    def open_report_generator(self):
        """Открывает окно генерации отчета."""
        self.report_generator_window = DisciplineReportApp()  # Создаем экземпляр окна генерации отчета
        self.report_generator_window.show()  # Показываем окно
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    main_window = MainApp()  # Создаем экземпляр главного окна
    main_window.show()
    sys.exit(app.exec_())