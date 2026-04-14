import sys
import pyodbc
from datetime import datetime, date, timedelta
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

# --- НАСТРОЙКИ ПОДКЛЮЧЕНИЯ ---
class Database:
    def __init__(self):
        self.connection = pyodbc.connect(
            'DRIVER={SQL Server};'
            'SERVER=LEYLOCHKA;'
            'DATABASE=Uchet_dogovorov;'
            'Trusted_Connection=yes;'
        )
    
    def authenticate(self, login, password):
        cursor = self.connection.cursor()
        
        cursor.execute("SELECT Код, ФИО, Должность FROM Администраторы WHERE Логин = ? AND Пароль = ?", 
                     (login, password))
        admin = cursor.fetchone()
        if admin:
            return {'type': 'admin', 'id': admin[0], 'name': admin[1], 'role': admin[2]}
        
        cursor.execute("SELECT Код, Наименование FROM Контрагенты WHERE Логин = ? AND Пароль = ?", 
                     (login, password))
        contractor = cursor.fetchone()
        if contractor:
            return {'type': 'contractor', 'id': contractor[0], 'name': contractor[1]}
        
        cursor.execute("SELECT Код, ФИО FROM Сотрудники WHERE Логин = ? AND Пароль = ?", 
                     (login, password))
        employee = cursor.fetchone()
        if employee:
            return {'type': 'employee', 'id': employee[0], 'name': employee[1]}
        
        return None

DB_CONFIG = {
    'server': r'LEYLOCHKA',
    'database': 'Uchet_dogovorov',
}

def get_db_connection():
    conn_str = (
        f'DRIVER={{ODBC Driver 17 for SQL Server}};'
        f'SERVER={DB_CONFIG["server"]};'
        f'DATABASE={DB_CONFIG["database"]};'
        'Trusted_Connection=yes;'
    )
    return pyodbc.connect(conn_str)

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle('Вход в систему - Учёт договоров')
        self.setFixedSize(400, 280)
        layout = QVBoxLayout()
        
        title = QLabel('Авторизация')
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        layout.addWidget(title)
        
        layout.addSpacing(20)
        form_layout = QFormLayout()
        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText('Введите логин')
        form_layout.addRow('Логин:', self.login_input)
        
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText('Введите пароль')
        self.password_input.setEchoMode(QLineEdit.Password)
        form_layout.addRow('Пароль:', self.password_input)
        layout.addLayout(form_layout)
        
        layout.addSpacing(10)
        login_button = QPushButton('Войти')
        login_button.clicked.connect(self.login)
        login_button.setFixedHeight(40)
        login_button.setStyleSheet("background-color: #3498db; color: white; font-weight: bold;")
        layout.addWidget(login_button)
        self.setLayout(layout)
        
    def login(self):
        login = self.login_input.text()
        password = self.password_input.text()
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = """
                SELECT u.user_id, u.full_name, r.role_name, u.is_active 
                FROM [user] u
                JOIN [user_role] r ON u.role_id = r.role_id
                WHERE u.login = ? AND u.password = ?
            """
            cursor.execute(query, (login, password))
            user = cursor.fetchone()
            conn.close()
            
            if user:
                if not user.is_active:
                    QMessageBox.warning(self, 'Доступ ограничен', 'Ваша учетная запись деактивирована.')
                    return
                self.main_window = MainWindow(user)
                self.main_window.show()
                self.close()
            else:
                QMessageBox.warning(self, 'Ошибка', 'Неверный логин или пароль')
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка БД', f'Не удалось подключиться к серверу LEYLOCHKA:\n{str(e)}')

class NotificationWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.notifications = []
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle('Уведомления')
        self.setFixedSize(450, 350)
        layout = QVBoxLayout()
        
        title = QLabel('🔔 Уведомления о договорах')
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        layout.addWidget(title)
        
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)
        
        btn_close = QPushButton('Закрыть')
        btn_close.clicked.connect(self.hide)
        layout.addWidget(btn_close)
        
        self.setLayout(layout)
    
    def load_notifications(self):
        self.list_widget.clear()
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT c.contract_number, cr.name, c.end_date,
                       DATEDIFF(day, GETDATE(), c.end_date) as days_left
                FROM contract c
                JOIN contractor cr ON c.contractor_id = cr.contractor_id
                WHERE c.end_date >= CAST(GETDATE() AS DATE)
                  AND DATEDIFF(day, GETDATE(), c.end_date) <= 3
                ORDER BY c.end_date
            """
            cursor.execute(query)
            rows = cursor.fetchall()
            
            if not rows:
                self.list_widget.addItem("✅ Нет договоров с истекающим сроком")
            else:
                for row in rows:
                    days_left = row[3]
                    if days_left == 0:
                        text = f"⚠️ СЕГОДНЯ истекает: {row[0]} - {row[1]}"
                        color = QColor("#ff6b6b")
                    elif days_left == 1:
                        text = f"🔴 Завтра истекает: {row[0]} - {row[1]}"
                        color = QColor("#ff8787")
                    else:
                        text = f"🟡 Через {days_left} дня: {row[0]} - {row[1]}"
                        color = QColor("#ffd43b")
                    
                    item = QListWidgetItem(text)
                    item.setForeground(color)
                    self.list_widget.addItem(item)
            
            conn.close()
        except Exception as e:
            self.list_widget.addItem(f"❌ Ошибка загрузки: {str(e)}")

class MainWindow(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.user_id = user_data[0]
        self.full_name = user_data[1]
        self.role_name = user_data[2]
        self.notification_widget = None
        self.initUI()
        self.check_notifications_on_start()
        
    def initUI(self):
        self.setWindowTitle(f'Учёт договоров - {self.full_name}')
        self.setGeometry(100, 100, 1100, 700)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()
        
        # Панель действий
        control_panel = QHBoxLayout()
        self.create_btn = QPushButton('➕ Создать договор')
        self.create_btn.clicked.connect(self.create_contract)
        control_panel.addWidget(self.create_btn)
        
        self.edit_btn = QPushButton('✏️ Редактировать')
        self.edit_btn.clicked.connect(self.edit_contract)
        control_panel.addWidget(self.edit_btn)
        
        self.view_btn = QPushButton('👁️ Просмотр')
        self.view_btn.clicked.connect(self.view_contract)
        control_panel.addWidget(self.view_btn)
        
        self.delete_btn = QPushButton('🗑️ Удалить')
        self.delete_btn.clicked.connect(self.delete_contract)
        control_panel.addWidget(self.delete_btn)
        
        self.contractor_btn = QPushButton('🏢 Контрагенты')
        self.contractor_btn.clicked.connect(self.open_contractor_dialog)
        control_panel.addWidget(self.contractor_btn)
        
        control_panel.addStretch()
        
        # Кнопка уведомлений
        self.notification_btn = QPushButton('🔔')
        self.notification_btn.setFixedSize(40, 40)
        self.notification_btn.setStyleSheet("""
            QPushButton {
                background-color: #ffd43b;
                border-radius: 20px;
                font-size: 18px;
            }
            QPushButton:hover {
                background-color: #ffc107;
            }
        """)
        self.notification_btn.clicked.connect(self.show_notifications)
        control_panel.addWidget(self.notification_btn)
        
        # Кнопка админа
        self.admin_btn = QPushButton('⚙️ Администрирование')
        self.admin_btn.setVisible(self.role_name.lower() == 'администратор')
        self.admin_btn.clicked.connect(self.open_admin_panel)
        control_panel.addWidget(self.admin_btn)
        
        main_layout.addLayout(control_panel)
        
        # Фильтры
        filter_panel = QHBoxLayout()
        filter_panel.addWidget(QLabel('Фильтры:'))
        
        self.type_filter = QComboBox()
        self.type_filter.addItem("Все типы", 0)
        self.load_filter_data("SELECT type_id, type_name FROM contract_type", self.type_filter)
        self.type_filter.currentIndexChanged.connect(self.load_data)
        filter_panel.addWidget(QLabel('Тип:'))
        filter_panel.addWidget(self.type_filter)
        
        self.status_filter = QComboBox()
        self.status_filter.addItem("Все статусы", 0)
        self.load_filter_data("SELECT status_id, status_name FROM contract_status", self.status_filter)
        self.status_filter.currentIndexChanged.connect(self.load_data)
        filter_panel.addWidget(QLabel('Статус:'))
        filter_panel.addWidget(self.status_filter)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText('Поиск по номеру или контрагенту...')
        self.search_input.textChanged.connect(self.load_data)
        filter_panel.addWidget(self.search_input)
        
        main_layout.addLayout(filter_panel)
        
        # Таблица
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            '№ договора', 'Контрагент', 'Тип', 'Начало', 'Окончание'
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self.view_contract)
        
        main_layout.addWidget(self.table)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.load_data()
        central_widget.setLayout(main_layout)
        
    def check_notifications_on_start(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = """
                SELECT COUNT(*) 
                FROM contract 
                WHERE end_date >= CAST(GETDATE() AS DATE)
                  AND DATEDIFF(day, GETDATE(), end_date) <= 3
            """
            cursor.execute(query)
            count = cursor.fetchone()[0]
            conn.close()
            
            if count > 0:
                self.notification_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #ff6b6b;
                        border-radius: 20px;
                        font-size: 18px;
                    }
                    QPushButton:hover {
                        background-color: #ff5252;
                    }
                """)
                self.notification_btn.setToolTip(f'🔔 {count} уведомлений')
        except Exception as e:
            print(f"Ошибка проверки уведомлений: {e}")
        
    def load_filter_data(self, sql, combo):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            for row in cursor:
                combo.addItem(row[1], row[0])
            conn.close()
        except: pass

    def load_data(self):
        self.table.setRowCount(0)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            query = """
                SELECT c.contract_number, cr.name, ct.type_name, 
                       c.start_date, c.end_date, c.contract_id
                FROM contract c
                JOIN contractor cr ON c.contractor_id = cr.contractor_id
                JOIN contract_type ct ON c.type_id = ct.type_id
                JOIN contract_status st ON c.status_id = st.status_id
                WHERE 1=1
            """
            params = []
            
            if self.role_name.lower() != 'администратор':
                query += " AND c.user_id = ?"
                params.append(self.user_id)
            
            if self.type_filter.currentData() != 0:
                query += " AND c.type_id = ?"
                params.append(self.type_filter.currentData())
                
            if self.status_filter.currentData() != 0:
                query += " AND c.status_id = ?"
                params.append(self.status_filter.currentData())
                
            search = self.search_input.text()
            if search:
                query += " AND (c.contract_number LIKE ? OR cr.name LIKE ?)"
                params.extend([f'%{search}%', f'%{search}%'])
            
            query += " ORDER BY c.end_date"

            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            for row_idx, row_data in enumerate(rows):
                self.table.insertRow(row_idx)
                for col_idx in range(5):
                    val = row_data[col_idx]
                    if col_idx in [3, 4] and val:
                        if isinstance(val, date):
                            val = val.strftime('%d.%m.%Y')
                        elif isinstance(val, datetime):
                            val = val.strftime('%d.%m.%Y')
                    item = QTableWidgetItem(str(val) if val is not None else "")
                    
                    if col_idx == 4 and row_data[4]:
                        end_dt = row_data[4]
                        if isinstance(end_dt, datetime):
                            end_dt = end_dt.date()
                        elif isinstance(end_dt, str):
                            end_dt = datetime.strptime(end_dt, '%Y-%m-%d').date()
                        
                        days_diff = (end_dt - date.today()).days
                        if days_diff < 0:
                            item.setBackground(QColor("#ffcccc"))
                            item.setForeground(QColor("#cc0000"))
                        elif days_diff <= 3:
                            item.setBackground(QColor("#fff3cd"))
                            item.setForeground(QColor("#856404"))
                            
                    self.table.setItem(row_idx, col_idx, item)
                self.table.item(row_idx, 0).setData(Qt.UserRole, row_data[5])
            
            conn.close()
            self.status_bar.showMessage(f'Найдено договоров: {len(rows)}')
        except Exception as e:
            print(f"Ошибка загрузки данных: {e}")

    def show_notifications(self):
        if not self.notification_widget:
            self.notification_widget = NotificationWidget()
        self.notification_widget.load_notifications()
        self.notification_widget.show()
        self.notification_widget.raise_()
        self.check_notifications_on_start()

    def create_contract(self):
        dialog = ContractDialog(self, manager_id=self.user_id)
        if dialog.exec_():
            self.load_data()
            self.check_notifications_on_start()

    def edit_contract(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, 'Внимание', 'Выберите договор для редактирования')
            return
        contract_id = self.table.item(row, 0).data(Qt.UserRole)
        dialog = ContractDialog(self, manager_id=self.user_id, contract_id=contract_id)
        if dialog.exec_():
            self.load_data()
            self.check_notifications_on_start()

    def view_contract(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, 'Внимание', 'Выберите договор для просмотра')
            return
        contract_id = self.table.item(row, 0).data(Qt.UserRole)
        print(f"Просмотр договора с ID: {contract_id}")  # Отладка
        dialog = ViewContractDialog(self, contract_id)
        dialog.exec_()

    def delete_contract(self):
        row = self.table.currentRow()
        if row < 0: return
        c_id = self.table.item(row, 0).data(Qt.UserRole)
        
        reply = QMessageBox.question(self, 'Удаление', 'Удалить договор и связанные услуги?', 
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM contract_service WHERE contract_id = ?", (c_id,))
                cursor.execute("DELETE FROM contract WHERE contract_id = ?", (c_id,))
                conn.commit()
                conn.close()
                self.load_data()
                self.check_notifications_on_start()
            except Exception as e:
                QMessageBox.critical(self, 'Ошибка', str(e))

    def open_admin_panel(self):
        dialog = AdminPanelDialog(self)
        dialog.exec_()

    def open_contractor_dialog(self):
        dialog = ContractorManageDialog(self)
        dialog.exec_()

class ContractorManageDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.initUI()
        self.load_contractors()
        
    def initUI(self):
        self.setWindowTitle('Управление контрагентами')
        self.setFixedSize(800, 500)
        layout = QVBoxLayout()
        
        btn_panel = QHBoxLayout()
        self.add_btn = QPushButton('➕ Добавить')
        self.add_btn.clicked.connect(self.add_contractor)
        btn_panel.addWidget(self.add_btn)
        
        self.edit_btn = QPushButton('✏️ Редактировать')
        self.edit_btn.clicked.connect(self.edit_contractor)
        btn_panel.addWidget(self.edit_btn)
        
        self.delete_btn = QPushButton('🗑️ Удалить')
        self.delete_btn.clicked.connect(self.delete_contractor)
        btn_panel.addWidget(self.delete_btn)
        
        btn_panel.addStretch()
        layout.addLayout(btn_panel)
        
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(['ID', 'Наименование', 'ИНН', 'КПП', 'Адрес'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)
        
        btn_close = QPushButton('Закрыть')
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)
        
        self.setLayout(layout)
    
    def load_contractors(self):
        self.table.setRowCount(0)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT contractor_id, name, inn, kpp, legal_address FROM contractor ORDER BY name")
            rows = cursor.fetchall()
            
            for row_idx, row_data in enumerate(rows):
                self.table.insertRow(row_idx)
                for col_idx in range(5):
                    val = row_data[col_idx]
                    item = QTableWidgetItem(str(val) if val is not None else "")
                    self.table.setItem(row_idx, col_idx, item)
                self.table.item(row_idx, 0).setData(Qt.UserRole, row_data[0])
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
    
    def add_contractor(self):
        dialog = ContractorEditDialog(self)
        if dialog.exec_():
            self.load_contractors()
    
    def edit_contractor(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, 'Внимание', 'Выберите контрагента')
            return
        contractor_id = self.table.item(row, 0).data(Qt.UserRole)
        dialog = ContractorEditDialog(self, contractor_id)
        if dialog.exec_():
            self.load_contractors()
    
    def delete_contractor(self):
        row = self.table.currentRow()
        if row < 0: return
        contractor_id = self.table.item(row, 0).data(Qt.UserRole)
        
        reply = QMessageBox.question(self, 'Удаление', 'Удалить контрагента?', 
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM contractor WHERE contractor_id = ?", (contractor_id,))
                conn.commit()
                conn.close()
                self.load_contractors()
            except Exception as e:
                QMessageBox.critical(self, 'Ошибка', f'Невозможно удалить: {str(e)}')

class ContractorEditDialog(QDialog):
    def __init__(self, parent=None, contractor_id=None):
        super().__init__(parent)
        self.contractor_id = contractor_id
        self.initUI()
        if contractor_id:
            self.load_data()
        
    def initUI(self):
        title = 'Редактирование контрагента' if self.contractor_id else 'Новый контрагент'
        self.setWindowTitle(title)
        self.setFixedSize(500, 350)
        layout = QVBoxLayout()
        form = QFormLayout()
        
        self.name_in = QLineEdit()
        form.addRow('Наименование:*', self.name_in)
        
        self.inn_in = QLineEdit()
        self.inn_in.setMaxLength(12)
        form.addRow('ИНН:*', self.inn_in)
        
        self.kpp_in = QLineEdit()
        self.kpp_in.setMaxLength(9)
        form.addRow('КПП:', self.kpp_in)
        
        self.address_in = QTextEdit()
        self.address_in.setMaximumHeight(80)
        form.addRow('Юридический адрес:*', self.address_in)
        
        layout.addLayout(form)
        
        btns = QHBoxLayout()
        btn_ok = QPushButton('Сохранить')
        btn_ok.clicked.connect(self.save)
        btn_ok.setStyleSheet("background-color: #27ae60; color: white;")
        btns.addWidget(btn_ok)
        
        btn_no = QPushButton('Отмена')
        btn_no.clicked.connect(self.reject)
        btns.addWidget(btn_no)
        layout.addLayout(btns)
        
        self.setLayout(layout)
    
    def load_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT name, inn, kpp, legal_address FROM contractor WHERE contractor_id = ?", 
                         (self.contractor_id,))
            row = cursor.fetchone()
            if row:
                self.name_in.setText(row[0])
                self.inn_in.setText(row[1])
                self.kpp_in.setText(row[2] if row[2] else "")
                self.address_in.setText(row[3])
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
    
    def save(self):
        if not self.name_in.text() or not self.inn_in.text() or not self.address_in.toPlainText():
            QMessageBox.warning(self, "Ошибка", "Заполните все обязательные поля")
            return
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            kpp = self.kpp_in.text() if self.kpp_in.text() else None
            
            if self.contractor_id:
                query = """
                    UPDATE contractor 
                    SET name = ?, inn = ?, kpp = ?, legal_address = ?
                    WHERE contractor_id = ?
                """
                cursor.execute(query, (
                    self.name_in.text(),
                    self.inn_in.text(),
                    kpp,
                    self.address_in.toPlainText(),
                    self.contractor_id
                ))
            else:
                query = """
                    INSERT INTO contractor (name, inn, kpp, legal_address)
                    VALUES (?, ?, ?, ?)
                """
                cursor.execute(query, (
                    self.name_in.text(),
                    self.inn_in.text(),
                    kpp,
                    self.address_in.toPlainText()
                ))
            
            conn.commit()
            conn.close()
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка сохранения", str(e))

class ContractDialog(QDialog):
    def __init__(self, parent=None, manager_id=None, contract_id=None):
        super().__init__(parent)
        self.manager_id = manager_id
        self.contract_id = contract_id
        self.initUI()
        if contract_id:
            self.load_contract_data()
        
    def initUI(self):
        title = 'Редактирование договора' if self.contract_id else 'Новый договор'
        self.setWindowTitle(title)
        self.setFixedSize(750, 850)
        layout = QVBoxLayout()
        
        scroll = QScrollArea()
        scroll_widget = QWidget()
        form = QFormLayout()
        
        self.num_in = QLineEdit()
        form.addRow('Номер договора:*', self.num_in)
        
        contractor_layout = QHBoxLayout()
        self.contractor_cb = QComboBox()
        self.contractor_cb.currentIndexChanged.connect(self.on_contractor_changed)
        contractor_layout.addWidget(self.contractor_cb, 1)
        
        self.add_contractor_btn = QPushButton('➕ Новый')
        self.add_contractor_btn.setFixedWidth(80)
        self.add_contractor_btn.clicked.connect(self.add_new_contractor)
        contractor_layout.addWidget(self.add_contractor_btn)
        form.addRow('Контрагент:*', contractor_layout)
        
        self.inn_label = QLabel('')
        form.addRow('ИНН:', self.inn_label)
        
        self.address_label = QLabel('')
        self.address_label.setWordWrap(True)
        form.addRow('Адрес:', self.address_label)
        
        self.load_contractors()
        
        self.date_in = QDateEdit(calendarPopup=True, date=QDate.currentDate())
        form.addRow('Дата заключения:', self.date_in)
        
        self.start_in = QDateEdit(calendarPopup=True, date=QDate.currentDate())
        form.addRow('Начало действия:', self.start_in)
        
        self.end_in = QDateEdit(calendarPopup=True, date=QDate.currentDate().addYears(1))
        form.addRow('Окончание:*', self.end_in)
        
        self.type_cb = QComboBox()
        self.load_data_to_cb("SELECT type_id, type_name FROM contract_type", self.type_cb)
        self.type_cb.currentTextChanged.connect(self.toggle_services)
        form.addRow('Тип договора:*', self.type_cb)
        
        self.serv_group = QGroupBox("Услуги")
        self.serv_layout = QVBoxLayout()
        self.check_boxes = []
        self.load_services()
        self.serv_group.setLayout(self.serv_layout)
        form.addRow(self.serv_group)
        
        self.amount_in = QLineEdit()
        self.amount_in.setReadOnly(True)
        self.amount_in.setStyleSheet("background-color: #f0f0f0;")
        form.addRow('Сумма (рассчитывается):*', self.amount_in)
        
        self.status_cb = QComboBox()
        self.load_data_to_cb("SELECT status_id, status_name FROM contract_status", self.status_cb)
        form.addRow('Статус:*', self.status_cb)
        
        self.desc_in = QTextEdit()
        self.desc_in.setMaximumHeight(80)
        form.addRow('Описание:', self.desc_in)
        
        scroll_widget.setLayout(form)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        btns = QHBoxLayout()
        btn_ok = QPushButton('Сохранить')
        btn_ok.clicked.connect(self.save)
        btn_ok.setStyleSheet("background-color: #27ae60; color: white;")
        btns.addWidget(btn_ok)
        
        btn_no = QPushButton('Отмена')
        btn_no.clicked.connect(self.reject)
        btns.addWidget(btn_no)
        layout.addLayout(btns)
        
        self.setLayout(layout)
        self.toggle_services()
        
        for cb in self.check_boxes:
            cb.stateChanged.connect(self.update_amount)

    def add_new_contractor(self):
        dialog = ContractorEditDialog(self)
        if dialog.exec_():
            self.load_contractors()
            self.contractor_cb.setCurrentIndex(self.contractor_cb.count() - 1)

    def load_contractors(self):
        self.contractor_cb.clear()
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT contractor_id, name, inn, kpp, legal_address FROM contractor ORDER BY name")
            for row in cursor:
                display_text = f"{row[1]} (ИНН: {row[2]})"
                self.contractor_cb.addItem(display_text, row[0])
            conn.close()
        except: pass

    def on_contractor_changed(self):
        contractor_id = self.contractor_cb.currentData()
        if not contractor_id:
            return
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT inn, kpp, legal_address FROM contractor WHERE contractor_id = ?", (contractor_id,))
            row = cursor.fetchone()
            if row:
                inn_text = f"{row[0]}"
                if row[1]:
                    inn_text += f" / КПП: {row[1]}"
                self.inn_label.setText(inn_text)
                self.address_label.setText(row[2])
            conn.close()
        except: pass

    def load_data_to_cb(self, sql, cb):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            for row in cursor:
                cb.addItem(row[1], row[0])
            conn.close()
        except: pass

    def load_services(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT service_id, service_name, price FROM service ORDER BY service_name")
            for row in cursor:
                cb = QCheckBox(f"{row[1]} — {row[2]:,.2f} ₽")
                cb.setProperty("s_id", row[0])
                cb.setProperty("price", row[2])
                self.check_boxes.append(cb)
                self.serv_layout.addWidget(cb)
            conn.close()
        except: pass

    def update_amount(self):
        total = 0
        for cb in self.check_boxes:
            if cb.isChecked():
                total += cb.property("price")
        self.amount_in.setText(f"{total:,.2f}")

    def toggle_services(self):
        is_service = "оказание услуг" in self.type_cb.currentText().lower()
        self.serv_group.setVisible(is_service)
        if not is_service:
            self.amount_in.setText("0.00")
            self.amount_in.setReadOnly(False)

    def load_contract_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT contract_number, contract_date, start_date, end_date, 
                       description, amount, contractor_id, type_id, status_id
                FROM contract WHERE contract_id = ?
            """, (self.contract_id,))
            row = cursor.fetchone()
            
            if row:
                self.num_in.setText(row[0])
                if row[1]:
                    self.date_in.setDate(row[1])
                if row[2]:
                    self.start_in.setDate(row[2])
                if row[3]:
                    self.end_in.setDate(row[3])
                self.desc_in.setText(row[4] if row[4] else "")
                self.amount_in.setText(f"{row[5]:,.2f}")
                
                for i in range(self.contractor_cb.count()):
                    if self.contractor_cb.itemData(i) == row[6]:
                        self.contractor_cb.setCurrentIndex(i)
                        break
                
                for i in range(self.type_cb.count()):
                    if self.type_cb.itemData(i) == row[7]:
                        self.type_cb.setCurrentIndex(i)
                        break
                
                for i in range(self.status_cb.count()):
                    if self.status_cb.itemData(i) == row[8]:
                        self.status_cb.setCurrentIndex(i)
                        break
                
                cursor.execute("""
                    SELECT service_id FROM contract_service WHERE contract_id = ?
                """, (self.contract_id,))
                selected_services = [r[0] for r in cursor.fetchall()]
                
                for cb in self.check_boxes:
                    if cb.property("s_id") in selected_services:
                        cb.setChecked(True)
                
                self.update_amount()
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные: {str(e)}")

    def save(self):
        if not self.num_in.text():
            QMessageBox.warning(self, "Ошибка", "Заполните номер договора")
            return
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            amount_text = self.amount_in.text().replace(',', '').replace(' ', '')
            amount = float(amount_text) if amount_text else 0
            
            if self.contract_id:
                query = """
                    UPDATE contract 
                    SET contract_number = ?, contract_date = ?, start_date = ?, end_date = ?,
                        description = ?, amount = ?, contractor_id = ?, type_id = ?, status_id = ?
                    WHERE contract_id = ?
                """
                cursor.execute(query, (
                    self.num_in.text(),
                    self.date_in.date().toPyDate(),
                    self.start_in.date().toPyDate(),
                    self.end_in.date().toPyDate(),
                    self.desc_in.toPlainText(),
                    amount,
                    self.contractor_cb.currentData(),
                    self.type_cb.currentData(),
                    self.status_cb.currentData(),
                    self.contract_id
                ))
                
                cursor.execute("DELETE FROM contract_service WHERE contract_id = ?", (self.contract_id,))
                new_id = self.contract_id
            else:
                query = """
                    INSERT INTO contract (contract_number, contract_date, start_date, end_date, 
                                         description, amount, contractor_id, user_id, type_id, status_id)
                    OUTPUT INSERTED.contract_id
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
                cursor.execute(query, (
                    self.num_in.text(),
                    self.date_in.date().toPyDate(),
                    self.start_in.date().toPyDate(),
                    self.end_in.date().toPyDate(),
                    self.desc_in.toPlainText(),
                    amount,
                    self.contractor_cb.currentData(),
                    self.manager_id,
                    self.type_cb.currentData(),
                    self.status_cb.currentData()
                ))
                new_id = cursor.fetchone()[0]
            
            if self.serv_group.isVisible():
                for cb in self.check_boxes:
                    if cb.isChecked():
                        cursor.execute("INSERT INTO contract_service (contract_id, service_id) VALUES (?, ?)", 
                                     (new_id, cb.property("s_id")))
            
            conn.commit()
            conn.close()
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка сохранения", str(e))

class ViewContractDialog(QDialog):
    def __init__(self, parent=None, contract_id=None):
        super().__init__(parent)
        self.contract_id = contract_id
        self.initUI()
        self.load_data()
        
    def initUI(self):
        self.setWindowTitle('Просмотр договора')
        self.setFixedSize(700, 500)
        layout = QVBoxLayout()
        
        scroll = QScrollArea()
        scroll_widget = QWidget()
        self.main_layout = QVBoxLayout()
        scroll_widget.setLayout(self.main_layout)
        scroll.setWidget(scroll_widget)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        
        btn_close = QPushButton('Закрыть')
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)
        
        self.setLayout(layout)
        
    def load_data(self):
        # Очищаем предыдущие данные
        while self.main_layout.count():
            item = self.main_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # Основная информация о договоре
            query = """
                SELECT c.contract_number, c.contract_date, c.start_date, c.end_date,
                       c.description, c.amount, ct.type_name, cs.status_name,
                       u.full_name as manager,
                       cr.name as contractor_name, cr.inn, cr.kpp, cr.legal_address
                FROM contract c
                JOIN contractor cr ON c.contractor_id = cr.contractor_id
                JOIN contract_type ct ON c.type_id = ct.type_id
                JOIN contract_status cs ON c.status_id = cs.status_id
                JOIN [user] u ON c.user_id = u.user_id
                WHERE c.contract_id = ?
            """
            cursor.execute(query, (self.contract_id,))
            row = cursor.fetchone()
            
            if row:
                # Основная информация
                main_group = QGroupBox("Основная информация")
                main_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
                main_form = QFormLayout()
                
                main_form.addRow("Номер договора:", QLabel(str(row[0])))
                
                if row[1]:
                    if isinstance(row[1], date):
                        main_form.addRow("Дата заключения:", QLabel(row[1].strftime('%d.%m.%Y')))
                    else:
                        main_form.addRow("Дата заключения:", QLabel(str(row[1])))
                
                if row[2]:
                    if isinstance(row[2], date):
                        main_form.addRow("Начало действия:", QLabel(row[2].strftime('%d.%m.%Y')))
                    else:
                        main_form.addRow("Начало действия:", QLabel(str(row[2])))
                
                if row[3]:
                    if isinstance(row[3], date):
                        main_form.addRow("Окончание действия:", QLabel(row[3].strftime('%d.%m.%Y')))
                    else:
                        main_form.addRow("Окончание действия:", QLabel(str(row[3])))
                
                main_form.addRow("Тип договора:", QLabel(str(row[6])))
                main_form.addRow("Статус:", QLabel(str(row[7])))
                main_form.addRow("Сумма:", QLabel(f"{row[5]:,.2f} ₽"))
                main_form.addRow("Ответственный менеджер:", QLabel(str(row[8])))
                
                main_group.setLayout(main_form)
                self.main_layout.addWidget(main_group)
                
                # Информация о контрагенте
                contractor_group = QGroupBox("Контрагент")
                contractor_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
                contractor_form = QFormLayout()
                
                contractor_form.addRow("Наименование:", QLabel(str(row[9])))
                contractor_form.addRow("ИНН:", QLabel(str(row[10])))
                contractor_form.addRow("КПП:", QLabel(str(row[11]) if row[11] else "—"))
                
                address_label = QLabel(str(row[12]))
                address_label.setWordWrap(True)
                contractor_form.addRow("Юридический адрес:", address_label)
                
                contractor_group.setLayout(contractor_form)
                self.main_layout.addWidget(contractor_group)
                
                # Услуги
                cursor.execute("""
                    SELECT s.service_name, s.price
                    FROM contract_service cs
                    JOIN service s ON cs.service_id = s.service_id
                    WHERE cs.contract_id = ?
                """, (self.contract_id,))
                services = cursor.fetchall()
                
                if services:
                    services_group = QGroupBox("Услуги")
                    services_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
                    services_layout = QVBoxLayout()
                    
                    for service in services:
                        service_label = QLabel(f"• {service[0]} — {service[1]:,.2f} ₽")
                        services_layout.addWidget(service_label)
                    
                    services_group.setLayout(services_layout)
                    self.main_layout.addWidget(services_group)
                
                # Описание
                if row[4]:
                    desc_group = QGroupBox("Описание")
                    desc_group.setFont(QFont("Segoe UI", 10, QFont.Bold))
                    desc_layout = QVBoxLayout()
                    
                    desc_label = QLabel(str(row[4]))
                    desc_label.setWordWrap(True)
                    desc_layout.addWidget(desc_label)
                    
                    desc_group.setLayout(desc_layout)
                    self.main_layout.addWidget(desc_group)
            
            conn.close()
            
            # Добавляем растяжку в конце
            self.main_layout.addStretch()
            
        except Exception as e:
            error_label = QLabel(f"Ошибка загрузки данных: {str(e)}")
            error_label.setStyleSheet("color: red;")
            self.main_layout.addWidget(error_label)
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить данные:\n{str(e)}")

class AdminPanelDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_user_id = parent.user_id
        self.initUI()
        self.load_users()
        
    def initUI(self):
        self.setWindowTitle('Администрирование пользователей')
        self.setFixedSize(900, 600)
        layout = QVBoxLayout()
        
        btn_panel = QHBoxLayout()
        self.add_btn = QPushButton('➕ Добавить')
        self.add_btn.clicked.connect(self.add_user)
        btn_panel.addWidget(self.add_btn)
        
        self.edit_btn = QPushButton('✏️ Редактировать')
        self.edit_btn.clicked.connect(self.edit_user)
        btn_panel.addWidget(self.edit_btn)
        
        self.toggle_btn = QPushButton('🔄 Активировать/Деактивировать')
        self.toggle_btn.clicked.connect(self.toggle_user)
        btn_panel.addWidget(self.toggle_btn)
        
        btn_panel.addStretch()
        layout.addLayout(btn_panel)
        
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(['ID', 'Логин', 'ФИО', 'Роль', 'Активен'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)
        
        btn_close = QPushButton('Закрыть')
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)
        
        self.setLayout(layout)
        
    def load_users(self):
        self.table.setRowCount(0)
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT u.user_id, u.login, u.full_name, r.role_name, u.is_active
                FROM [user] u
                JOIN user_role r ON u.role_id = r.role_id
                ORDER BY u.user_id
            """)
            rows = cursor.fetchall()
            
            for row_idx, row_data in enumerate(rows):
                self.table.insertRow(row_idx)
                for col_idx in range(5):
                    val = row_data[col_idx]
                    if col_idx == 4:
                        val = "Да" if val else "Нет"
                    item = QTableWidgetItem(str(val))
                    self.table.setItem(row_idx, col_idx, item)
                self.table.item(row_idx, 0).setData(Qt.UserRole, row_data[0])
            
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
    
    def add_user(self):
        dialog = UserEditDialog(self)
        if dialog.exec_():
            self.load_users()
    
    def edit_user(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, 'Внимание', 'Выберите пользователя')
            return
        
        user_id = self.table.item(row, 0).data(Qt.UserRole)
        if user_id == self.current_user_id:
            QMessageBox.warning(self, 'Внимание', 'Нельзя редактировать самого себя')
            return
            
        dialog = UserEditDialog(self, user_id)
        if dialog.exec_():
            self.load_users()
    
    def toggle_user(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, 'Внимание', 'Выберите пользователя')
            return
        
        user_id = self.table.item(row, 0).data(Qt.UserRole)
        if user_id == self.current_user_id:
            QMessageBox.warning(self, 'Внимание', 'Нельзя деактивировать самого себя')
            return
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE [user] SET is_active = 1 - is_active WHERE user_id = ?", (user_id,))
            conn.commit()
            conn.close()
            self.load_users()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

class UserEditDialog(QDialog):
    def __init__(self, parent=None, user_id=None):
        super().__init__(parent)
        self.user_id = user_id
        self.initUI()
        if user_id:
            self.load_user_data()
        
    def initUI(self):
        title = 'Редактирование пользователя' if self.user_id else 'Новый пользователь'
        self.setWindowTitle(title)
        self.setFixedSize(500, 350)
        layout = QVBoxLayout()
        form = QFormLayout()
        
        self.login_in = QLineEdit()
        form.addRow('Логин:*', self.login_in)
        
        self.password_in = QLineEdit()
        self.password_in.setEchoMode(QLineEdit.Password)
        form.addRow('Пароль:*', self.password_in)
        
        self.full_name_in = QLineEdit()
        form.addRow('ФИО:*', self.full_name_in)
        
        self.role_cb = QComboBox()
        self.load_roles()
        form.addRow('Роль:*', self.role_cb)
        
        self.active_cb = QCheckBox('Активен')
        self.active_cb.setChecked(True)
        form.addRow('', self.active_cb)
        
        layout.addLayout(form)
        
        btns = QHBoxLayout()
        btn_ok = QPushButton('Сохранить')
        btn_ok.clicked.connect(self.save)
        btn_ok.setStyleSheet("background-color: #27ae60; color: white;")
        btns.addWidget(btn_ok)
        
        btn_no = QPushButton('Отмена')
        btn_no.clicked.connect(self.reject)
        btns.addWidget(btn_no)
        layout.addLayout(btns)
        
        self.setLayout(layout)
    
    def load_roles(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT role_id, role_name FROM user_role ORDER BY role_name")
            for row in cursor:
                self.role_cb.addItem(row[1], row[0])
            conn.close()
        except: pass
    
    def load_user_data(self):
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT login, password, full_name, role_id, is_active
                FROM [user] WHERE user_id = ?
            """, (self.user_id,))
            row = cursor.fetchone()
            if row:
                self.login_in.setText(row[0])
                self.password_in.setText(row[1])
                self.full_name_in.setText(row[2])
                for i in range(self.role_cb.count()):
                    if self.role_cb.itemData(i) == row[3]:
                        self.role_cb.setCurrentIndex(i)
                        break
                self.active_cb.setChecked(row[4])
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
    
    def save(self):
        if not self.login_in.text() or not self.password_in.text() or not self.full_name_in.text():
            QMessageBox.warning(self, "Ошибка", "Заполните все обязательные поля")
            return
            
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            
            if self.user_id:
                query = """
                    UPDATE [user] 
                    SET login = ?, password = ?, full_name = ?, role_id = ?, is_active = ?
                    WHERE user_id = ?
                """
                cursor.execute(query, (
                    self.login_in.text(),
                    self.password_in.text(),
                    self.full_name_in.text(),
                    self.role_cb.currentData(),
                    1 if self.active_cb.isChecked() else 0,
                    self.user_id
                ))
            else:
                query = """
                    INSERT INTO [user] (login, password, full_name, role_id, is_active)
                    VALUES (?, ?, ?, ?, ?)
                """
                cursor.execute(query, (
                    self.login_in.text(),
                    self.password_in.text(),
                    self.full_name_in.text(),
                    self.role_cb.currentData(),
                    1 if self.active_cb.isChecked() else 0
                ))
            
            conn.commit()
            conn.close()
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка сохранения", str(e))

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    login = LoginWindow()
    login.show()
    sys.exit(app.exec_())
