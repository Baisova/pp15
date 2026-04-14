"""
Веб-приложение "Учёт договоров"
Запуск: python app.py
Открыть в браузере: http://127.0.0.1:5000
"""

import sys
import os
from datetime import datetime, date, timedelta
from flask import Flask, render_template_string, request, jsonify, session, redirect, url_for
import pyodbc
import json
from functools import wraps

# --- НАСТРОЙКИ ---
DB_CONFIG = {
    'server': r'LEYLOCHKA',
    'database': 'Uchet_dogovorov',
}

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-this-in-production'

def get_db_connection():
    conn_str = (
        f'DRIVER={{ODBC Driver 17 for SQL Server}};'
        f'SERVER={DB_CONFIG["server"]};'
        f'DATABASE={DB_CONFIG["database"]};'
        'Trusted_Connection=yes;'
    )
    return pyodbc.connect(conn_str)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role_name', '').lower() != 'администратор':
            return jsonify({'error': 'Доступ запрещен'}), 403
        return f(*args, **kwargs)
    return decorated_function

# --- HTML ШАБЛОН ---
MAIN_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Учёт договоров</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }
        
        body {
            background: #f5f7fa;
            min-height: 100vh;
        }
        
        .container {
            max-width: 100%;
            padding: 10px;
            padding-bottom: 70px;
        }
        
        /* Карточки */
        .card {
            background: white;
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }
        
        .card-title {
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 12px;
            color: #2c3e50;
        }
        
        /* Формы */
        .form-group {
            margin-bottom: 16px;
        }
        
        .form-group label {
            display: block;
            font-size: 13px;
            color: #7f8c8d;
            margin-bottom: 5px;
        }
        
        .form-control {
            width: 100%;
            padding: 12px 14px;
            border: 1px solid #ddd;
            border-radius: 10px;
            font-size: 15px;
            transition: border 0.2s;
            background: #fafafa;
        }
        
        .form-control:focus {
            outline: none;
            border-color: #3498db;
            background: white;
        }
        
        select.form-control {
            appearance: none;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%237f8c8d' d='M6 9L1 4h10z'/%3E%3C/svg%3E");
            background-repeat: no-repeat;
            background-position: right 14px center;
        }
        
        textarea.form-control {
            min-height: 80px;
            resize: vertical;
        }
        
        /* Кнопки */
        .btn {
            padding: 12px 18px;
            border: none;
            border-radius: 10px;
            font-size: 15px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
            text-align: center;
            display: inline-block;
            text-decoration: none;
        }
        
        .btn-primary {
            background: #3498db;
            color: white;
        }
        
        .btn-primary:hover {
            background: #2980b9;
        }
        
        .btn-success {
            background: #27ae60;
            color: white;
        }
        
        .btn-danger {
            background: #e74c3c;
            color: white;
        }
        
        .btn-warning {
            background: #f39c12;
            color: white;
        }
        
        .btn-outline {
            background: transparent;
            border: 1px solid #ddd;
            color: #2c3e50;
        }
        
        .btn-block {
            width: 100%;
            display: block;
        }
        
        .btn-small {
            padding: 8px 12px;
            font-size: 13px;
        }
        
        /* Таблица (список договоров) */
        .contract-list {
            list-style: none;
        }
        
        .contract-item {
            background: white;
            border-radius: 12px;
            padding: 14px;
            margin-bottom: 8px;
            box-shadow: 0 1px 4px rgba(0,0,0,0.06);
            cursor: pointer;
            transition: transform 0.1s;
            border-left: 4px solid #3498db;
        }
        
        .contract-item.expired {
            border-left-color: #e74c3c;
            background: #fff5f5;
        }
        
        .contract-item.expiring {
            border-left-color: #f39c12;
            background: #fffbf0;
        }
        
        .contract-number {
            font-weight: 600;
            font-size: 16px;
            color: #2c3e50;
        }
        
        .contract-contractor {
            font-size: 14px;
            color: #34495e;
            margin-top: 4px;
        }
        
        .contract-meta {
            display: flex;
            justify-content: space-between;
            margin-top: 8px;
            font-size: 12px;
            color: #7f8c8d;
        }
        
        .contract-type {
            background: #ecf0f1;
            padding: 3px 10px;
            border-radius: 15px;
        }
        
        /* Нижняя панель навигации */
        .bottom-nav {
            position: fixed;
            bottom: 0;
            left: 0;
            right: 0;
            background: white;
            display: flex;
            justify-content: space-around;
            padding: 10px 0;
            box-shadow: 0 -2px 10px rgba(0,0,0,0.1);
            z-index: 100;
        }
        
        .nav-item {
            text-align: center;
            color: #95a5a6;
            text-decoration: none;
            font-size: 12px;
            flex: 1;
            cursor: pointer;
        }
        
        .nav-item.active {
            color: #3498db;
        }
        
        .nav-icon {
            font-size: 22px;
            display: block;
            margin-bottom: 3px;
        }
        
        /* Фильтры */
        .filter-bar {
            display: flex;
            gap: 8px;
            margin-bottom: 12px;
            flex-wrap: wrap;
        }
        
        .filter-bar select, .filter-bar input {
            flex: 1;
            min-width: 120px;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 10px;
            background: white;
            font-size: 14px;
        }
        
        /* Модальные окна */
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0,0,0,0.5);
            z-index: 1000;
            overflow-y: auto;
            padding: 20px;
        }
        
        .modal.active {
            display: flex;
            align-items: flex-start;
            justify-content: center;
        }
        
        .modal-content {
            background: white;
            border-radius: 16px;
            max-width: 600px;
            width: 100%;
            margin: 20px 0;
            max-height: 90vh;
            overflow-y: auto;
        }
        
        .modal-header {
            padding: 18px;
            border-bottom: 1px solid #eee;
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: sticky;
            top: 0;
            background: white;
            z-index: 1;
        }
        
        .modal-header h3 {
            font-size: 18px;
            font-weight: 600;
        }
        
        .modal-close {
            font-size: 26px;
            cursor: pointer;
            color: #95a5a6;
        }
        
        .modal-body {
            padding: 18px;
        }
        
        .modal-footer {
            padding: 18px;
            border-top: 1px solid #eee;
            display: flex;
            gap: 10px;
            position: sticky;
            bottom: 0;
            background: white;
        }
        
        /* Уведомления */
        .notification-badge {
            background: #e74c3c;
            color: white;
            border-radius: 10px;
            padding: 2px 6px;
            font-size: 11px;
            margin-left: 5px;
        }
        
        /* Чекбоксы услуг */
        .service-checkbox {
            display: block;
            padding: 12px 0;
            border-bottom: 1px solid #f0f0f0;
        }
        
        .service-checkbox input {
            margin-right: 10px;
            transform: scale(1.2);
        }
        
        /* Детали */
        .detail-row {
            display: flex;
            padding: 10px 0;
            border-bottom: 1px solid #f0f0f0;
        }
        
        .detail-label {
            width: 45%;
            color: #7f8c8d;
            font-size: 14px;
        }
        
        .detail-value {
            width: 55%;
            font-weight: 500;
            color: #2c3e50;
        }
        
        /* Заголовок страницы */
        .page-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 0 15px;
        }
        
        .page-header h1 {
            font-size: 22px;
            font-weight: 600;
            color: #2c3e50;
        }
        
        .user-info {
            color: #7f8c8d;
            font-size: 13px;
        }
        
        /* Утилиты */
        .text-center { text-align: center; }
        .mt-2 { margin-top: 10px; }
        .mt-3 { margin-top: 15px; }
        .mb-2 { margin-bottom: 10px; }
        .mb-3 { margin-bottom: 15px; }
        .flex { display: flex; gap: 10px; }
        .flex-between { display: flex; justify-content: space-between; align-items: center; }
        .hidden { display: none !important; }
        
        /* Страница логина */
        .login-container {
            max-width: 400px;
            margin: 50px auto;
            padding: 20px;
        }
        
        /* Строка поиска */
        .search-box {
            position: relative;
            margin-bottom: 15px;
        }
        
        .search-box input {
            width: 100%;
            padding: 14px 14px 14px 45px;
            border: 1px solid #ddd;
            border-radius: 25px;
            font-size: 15px;
            background: white;
        }
        
        .search-box::before {
            content: "🔍";
            position: absolute;
            left: 16px;
            top: 14px;
            font-size: 16px;
            opacity: 0.6;
        }
        
        /* Сумма */
        .amount-display {
            font-size: 20px;
            font-weight: 600;
            color: #27ae60;
        }
        
        /* Стили для таблицы админки */
        .admin-table {
            width: 100%;
            border-collapse: collapse;
        }
        
        .admin-table th, .admin-table td {
            padding: 12px 8px;
            text-align: left;
            border-bottom: 1px solid #eee;
            font-size: 13px;
        }
        
        .admin-table th {
            background: #f8f9fa;
            font-weight: 600;
            color: #2c3e50;
        }
        
        /* Адаптивность */
        @media (max-width: 480px) {
            .container { padding: 8px; padding-bottom: 70px; }
            .card { padding: 12px; }
            .btn { padding: 10px 14px; }
        }
    </style>
</head>
<body>
    <div id="app">
        <!-- Страница логина -->
        <div id="loginPage" class="login-container">
            <div class="card">
                <h2 style="text-align: center; margin-bottom: 25px; color: #2c3e50;">Авторизация</h2>
                <form id="loginForm">
                    <div class="form-group">
                        <label>Логин</label>
                        <input type="text" id="loginInput" class="form-control" placeholder="Введите логин" required>
                    </div>
                    <div class="form-group">
                        <label>Пароль</label>
                        <input type="password" id="passwordInput" class="form-control" placeholder="Введите пароль" required>
                    </div>
                    <button type="submit" class="btn btn-primary btn-block">Войти</button>
                </form>
                <div id="loginError" style="color: #e74c3c; margin-top: 15px; text-align: center;"></div>
            </div>
        </div>
        
        <!-- Основное приложение (скрыто до входа) -->
        <div id="mainApp" style="display: none;">
            <!-- Шапка -->
            <div class="container">
                <div class="page-header">
                    <div>
                        <h1>Договоры</h1>
                        <span class="user-info" id="userInfo"></span>
                    </div>
                    <div style="display: flex; gap: 10px;">
                        <button class="btn btn-outline btn-small" onclick="showNotifications()">
                            🔔 <span id="notificationCount" class="notification-badge" style="display: none;">0</span>
                        </button>
                        <button class="btn btn-outline btn-small" onclick="logout()">🚪</button>
                    </div>
                </div>
                
                <!-- Фильтры -->
                <div class="filter-bar">
                    <select id="typeFilter" onchange="loadContracts()">
                        <option value="0">Все типы</option>
                    </select>
                    <select id="statusFilter" onchange="loadContracts()">
                        <option value="0">Все статусы</option>
                    </select>
                </div>
                
                <!-- Поиск -->
                <div class="search-box">
                    <input type="text" id="searchInput" placeholder="Поиск по номеру или контрагенту" oninput="loadContracts()">
                </div>
                
                <!-- Кнопки действий -->
                <div class="flex mb-3" style="flex-wrap: wrap;">
                    <button class="btn btn-primary" onclick="showCreateContractModal()">➕ Создать</button>
                    <button class="btn btn-outline" onclick="showContractorsModal()">🏢 Контрагенты</button>
                    <button id="adminBtn" class="btn btn-outline" onclick="showAdminModal()" style="display: none;">⚙️ Админ</button>
                </div>
            </div>
            
            <!-- Список договоров -->
            <div class="container" id="contractListContainer">
                <div class="text-center" style="padding: 30px; color: #95a5a6;">Загрузка...</div>
            </div>
            
            <!-- Нижняя навигация -->
            <div class="bottom-nav">
                <a class="nav-item active" onclick="loadContracts()">
                    <span class="nav-icon">📋</span>
                    Договоры
                </a>
                <a class="nav-item" onclick="showContractorsModal()">
                    <span class="nav-icon">🏢</span>
                    Контрагенты
                </a>
                <a class="nav-item" onclick="showNotifications()">
                    <span class="nav-icon">🔔</span>
                    Уведомления
                </a>
            </div>
        </div>
        
        <!-- Модальное окно создания/редактирования договора -->
        <div id="contractModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h3 id="contractModalTitle">Новый договор</h3>
                    <span class="modal-close" onclick="closeModal('contractModal')">&times;</span>
                </div>
                <div class="modal-body">
                    <form id="contractForm">
                        <input type="hidden" id="contractId">
                        <div class="form-group">
                            <label>Номер договора *</label>
                            <input type="text" id="contractNumber" class="form-control" required>
                        </div>
                        <div class="form-group">
                            <label>Контрагент *</label>
                            <div style="display: flex; gap: 8px;">
                                <select id="contractorSelect" class="form-control" style="flex: 1;" onchange="onContractorChange()"></select>
                                <button type="button" class="btn btn-outline btn-small" onclick="showQuickContractorModal()">➕</button>
                            </div>
                        </div>
                        <div id="contractorDetails" style="font-size: 12px; color: #7f8c8d; margin-top: -10px; margin-bottom: 10px;"></div>
                        <div class="flex">
                            <div class="form-group" style="flex: 1;">
                                <label>Дата заключения</label>
                                <input type="date" id="contractDate" class="form-control">
                            </div>
                        </div>
                        <div class="flex">
                            <div class="form-group" style="flex: 1;">
                                <label>Начало действия</label>
                                <input type="date" id="startDate" class="form-control">
                            </div>
                            <div class="form-group" style="flex: 1;">
                                <label>Окончание *</label>
                                <input type="date" id="endDate" class="form-control">
                            </div>
                        </div>
                        <div class="form-group">
                            <label>Тип договора *</label>
                            <select id="typeSelect" class="form-control" onchange="toggleServices()"></select>
                        </div>
                        <div id="servicesGroup" style="display: none;">
                            <label>Услуги</label>
                            <div id="servicesList" style="max-height: 250px; overflow-y: auto; border: 1px solid #eee; border-radius: 10px; padding: 10px;"></div>
                        </div>
                        <div class="form-group">
                            <label>Сумма</label>
                            <input type="text" id="amountInput" class="form-control" readonly style="background: #f0f0f0;">
                        </div>
                        <div class="form-group">
                            <label>Статус *</label>
                            <select id="statusSelect" class="form-control"></select>
                        </div>
                        <div class="form-group">
                            <label>Описание</label>
                            <textarea id="descriptionInput" class="form-control"></textarea>
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-success" style="flex: 1;" onclick="saveContract()">Сохранить</button>
                    <button type="button" class="btn btn-outline" style="flex: 1;" onclick="closeModal('contractModal')">Отмена</button>
                </div>
            </div>
        </div>
        
        <!-- Модальное окно просмотра договора -->
        <div id="viewContractModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h3>Просмотр договора</h3>
                    <span class="modal-close" onclick="closeModal('viewContractModal')">&times;</span>
                </div>
                <div class="modal-body" id="viewContractContent"></div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-primary" style="flex: 1;" onclick="editCurrentContract()">✏️ Редактировать</button>
                    <button type="button" class="btn btn-danger" style="flex: 1;" onclick="deleteCurrentContract()">🗑️ Удалить</button>
                    <button type="button" class="btn btn-outline" style="flex: 1;" onclick="closeModal('viewContractModal')">Закрыть</button>
                </div>
            </div>
        </div>
        
        <!-- Модальное окно контрагентов -->
        <div id="contractorsModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h3>Контрагенты</h3>
                    <span class="modal-close" onclick="closeModal('contractorsModal')">&times;</span>
                </div>
                <div class="modal-body">
                    <button class="btn btn-primary btn-block mb-3" onclick="showContractorEditModal()">➕ Добавить контрагента</button>
                    <div id="contractorsList"></div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-outline btn-block" onclick="closeModal('contractorsModal')">Закрыть</button>
                </div>
            </div>
        </div>
        
        <!-- Модальное окно редактирования контрагента -->
        <div id="contractorEditModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h3 id="contractorEditTitle">Новый контрагент</h3>
                    <span class="modal-close" onclick="closeModal('contractorEditModal')">&times;</span>
                </div>
                <div class="modal-body">
                    <form id="contractorForm">
                        <input type="hidden" id="editContractorId">
                        <div class="form-group">
                            <label>Наименование *</label>
                            <input type="text" id="contractorName" class="form-control" required>
                        </div>
                        <div class="form-group">
                            <label>ИНН *</label>
                            <input type="text" id="contractorInn" class="form-control" maxlength="12" required>
                        </div>
                        <div class="form-group">
                            <label>КПП</label>
                            <input type="text" id="contractorKpp" class="form-control" maxlength="9">
                        </div>
                        <div class="form-group">
                            <label>Юридический адрес *</label>
                            <textarea id="contractorAddress" class="form-control" required></textarea>
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-success" style="flex: 1;" onclick="saveContractor()">Сохранить</button>
                    <button type="button" class="btn btn-outline" style="flex: 1;" onclick="closeModal('contractorEditModal')">Отмена</button>
                </div>
            </div>
        </div>
        
        <!-- Модальное окно уведомлений -->
        <div id="notificationsModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h3>🔔 Уведомления</h3>
                    <span class="modal-close" onclick="closeModal('notificationsModal')">&times;</span>
                </div>
                <div class="modal-body" id="notificationsContent"></div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-outline btn-block" onclick="closeModal('notificationsModal')">Закрыть</button>
                </div>
            </div>
        </div>
        
        <!-- Модальное окно администрирования -->
        <div id="adminModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h3>Администрирование</h3>
                    <span class="modal-close" onclick="closeModal('adminModal')">&times;</span>
                </div>
                <div class="modal-body">
                    <button class="btn btn-primary btn-block mb-3" onclick="showUserEditModal()">➕ Добавить пользователя</button>
                    <div id="usersList"></div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-outline btn-block" onclick="closeModal('adminModal')">Закрыть</button>
                </div>
            </div>
        </div>
        
        <!-- Модальное окно редактирования пользователя -->
        <div id="userEditModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h3 id="userEditTitle">Новый пользователь</h3>
                    <span class="modal-close" onclick="closeModal('userEditModal')">&times;</span>
                </div>
                <div class="modal-body">
                    <form id="userForm">
                        <input type="hidden" id="editUserId">
                        <div class="form-group">
                            <label>Логин *</label>
                            <input type="text" id="userLogin" class="form-control" required>
                        </div>
                        <div class="form-group">
                            <label>Пароль *</label>
                            <input type="password" id="userPassword" class="form-control" required>
                        </div>
                        <div class="form-group">
                            <label>ФИО *</label>
                            <input type="text" id="userFullName" class="form-control" required>
                        </div>
                        <div class="form-group">
                            <label>Роль *</label>
                            <select id="userRole" class="form-control"></select>
                        </div>
                        <div class="form-group">
                            <label>
                                <input type="checkbox" id="userActive" checked> Активен
                            </label>
                        </div>
                    </form>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-success" style="flex: 1;" onclick="saveUser()">Сохранить</button>
                    <button type="button" class="btn btn-outline" style="flex: 1;" onclick="closeModal('userEditModal')">Отмена</button>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        // Глобальные переменные
        let currentUser = null;
        let currentContractId = null;
        let services = [];
        let contractTypes = [];
        
        // Инициализация при загрузке
        document.addEventListener('DOMContentLoaded', function() {
            checkSession();
        });
        
        // Обработчик формы логина
        document.getElementById('loginForm').addEventListener('submit', function(e) {
            e.preventDefault();
            login();
        });
        
        // === API ЗАПРОСЫ ===
        
        async function apiRequest(endpoint, method = 'GET', data = null) {
            const options = {
                method: method,
                headers: {'Content-Type': 'application/json'},
            };
            if (data) {
                options.body = JSON.stringify(data);
            }
            
            const response = await fetch(endpoint, options);
            return await response.json();
        }
        
        async function checkSession() {
            try {
                const result = await apiRequest('/api/check_session');
                if (result.authenticated) {
                    currentUser = result.user;
                    showMainApp();
                } else {
                    showLoginPage();
                }
            } catch (e) {
                showLoginPage();
            }
        }
        
        async function login() {
            const login = document.getElementById('loginInput').value;
            const password = document.getElementById('passwordInput').value;
            
            try {
                const result = await apiRequest('/api/login', 'POST', {login, password});
                if (result.success) {
                    currentUser = result.user;
                    showMainApp();
                } else {
                    document.getElementById('loginError').textContent = result.message || 'Ошибка входа';
                }
            } catch (e) {
                document.getElementById('loginError').textContent = 'Ошибка соединения';
            }
        }
        
        async function logout() {
            await apiRequest('/api/logout', 'POST');
            currentUser = null;
            showLoginPage();
        }
        
        function showLoginPage() {
            document.getElementById('loginPage').style.display = 'block';
            document.getElementById('mainApp').style.display = 'none';
        }
        
        async function showMainApp() {
            document.getElementById('loginPage').style.display = 'none';
            document.getElementById('mainApp').style.display = 'block';
            document.getElementById('userInfo').textContent = currentUser.full_name;
            
            if (currentUser.role_name.toLowerCase() === 'администратор') {
                document.getElementById('adminBtn').style.display = 'block';
            }
            
            await loadFilters();
            await loadContracts();
            await checkNotifications();
        }
        
        async function loadFilters() {
            try {
                const types = await apiRequest('/api/contract_types');
                const statuses = await apiRequest('/api/contract_statuses');
                
                const typeSelect = document.getElementById('typeFilter');
                const contractTypeSelect = document.getElementById('typeSelect');
                typeSelect.innerHTML = '<option value="0">Все типы</option>';
                contractTypeSelect.innerHTML = '';
                
                types.forEach(t => {
                    typeSelect.innerHTML += `<option value="${t.type_id}">${t.type_name}</option>`;
                    contractTypeSelect.innerHTML += `<option value="${t.type_id}">${t.type_name}</option>`;
                });
                
                const statusSelect = document.getElementById('statusFilter');
                const contractStatusSelect = document.getElementById('statusSelect');
                statusSelect.innerHTML = '<option value="0">Все статусы</option>';
                contractStatusSelect.innerHTML = '';
                
                statuses.forEach(s => {
                    statusSelect.innerHTML += `<option value="${s.status_id}">${s.status_name}</option>`;
                    contractStatusSelect.innerHTML += `<option value="${s.status_id}">${s.status_name}</option>`;
                });
            } catch (e) {
                console.error('Ошибка загрузки фильтров:', e);
            }
        }
        
        async function loadContracts() {
            const typeId = document.getElementById('typeFilter').value;
            const statusId = document.getElementById('statusFilter').value;
            const search = document.getElementById('searchInput').value;
            
            try {
                const contracts = await apiRequest(
                    `/api/contracts?type_id=${typeId}&status_id=${statusId}&search=${encodeURIComponent(search)}`
                );
                
                const container = document.getElementById('contractListContainer');
                if (contracts.length === 0) {
                    container.innerHTML = '<div class="text-center" style="padding: 30px; color: #95a5a6;">Договоров не найдено</div>';
                    return;
                }
                
                let html = '<div class="contract-list">';
                contracts.forEach(c => {
                    const endDate = new Date(c.end_date);
                    const today = new Date();
                    today.setHours(0, 0, 0, 0);
                    const daysDiff = Math.ceil((endDate - today) / (1000 * 60 * 60 * 24));
                    
                    let itemClass = 'contract-item';
                    if (daysDiff < 0) itemClass += ' expired';
                    else if (daysDiff <= 3) itemClass += ' expiring';
                    
                    html += `
                        <div class="${itemClass}" onclick="viewContract(${c.contract_id})">
                            <div class="contract-number">${c.contract_number}</div>
                            <div class="contract-contractor">${c.contractor_name}</div>
                            <div class="contract-meta">
                                <span class="contract-type">${c.type_name}</span>
                                <span>${formatDate(c.start_date)} - ${formatDate(c.end_date)}</span>
                            </div>
                        </div>
                    `;
                });
                html += '</div>';
                container.innerHTML = html;
            } catch (e) {
                console.error('Ошибка загрузки договоров:', e);
            }
        }
        
        async function viewContract(id) {
            try {
                const contract = await apiRequest(`/api/contract/${id}`);
                currentContractId = id;
                
                let html = `
                    <div class="card">
                        <h4 style="margin-bottom: 15px;">Основная информация</h4>
                        <div class="detail-row"><span class="detail-label">Номер договора:</span><span class="detail-value">${contract.contract_number}</span></div>
                        <div class="detail-row"><span class="detail-label">Дата заключения:</span><span class="detail-value">${formatDate(contract.contract_date)}</span></div>
                        <div class="detail-row"><span class="detail-label">Начало действия:</span><span class="detail-value">${formatDate(contract.start_date)}</span></div>
                        <div class="detail-row"><span class="detail-label">Окончание:</span><span class="detail-value">${formatDate(contract.end_date)}</span></div>
                        <div class="detail-row"><span class="detail-label">Тип:</span><span class="detail-value">${contract.type_name}</span></div>
                        <div class="detail-row"><span class="detail-label">Статус:</span><span class="detail-value">${contract.status_name}</span></div>
                        <div class="detail-row"><span class="detail-label">Сумма:</span><span class="detail-value amount-display">${formatMoney(contract.amount)} ₽</span></div>
                        <div class="detail-row"><span class="detail-label">Менеджер:</span><span class="detail-value">${contract.manager_name}</span></div>
                    </div>
                    <div class="card">
                        <h4 style="margin-bottom: 15px;">Контрагент</h4>
                        <div class="detail-row"><span class="detail-label">Наименование:</span><span class="detail-value">${contract.contractor_name}</span></div>
                        <div class="detail-row"><span class="detail-label">ИНН:</span><span class="detail-value">${contract.inn}</span></div>
                        <div class="detail-row"><span class="detail-label">КПП:</span><span class="detail-value">${contract.kpp || '—'}</span></div>
                        <div class="detail-row"><span class="detail-label">Адрес:</span><span class="detail-value">${contract.legal_address}</span></div>
                    </div>
                `;
                
                if (contract.services && contract.services.length > 0) {
                    html += `<div class="card"><h4 style="margin-bottom: 15px;">Услуги</h4>`;
                    contract.services.forEach(s => {
                        html += `<div class="detail-row"><span class="detail-label">${s.service_name}</span><span class="detail-value">${formatMoney(s.price)} ₽</span></div>`;
                    });
                    html += `</div>`;
                }
                
                if (contract.description) {
                    html += `<div class="card"><h4 style="margin-bottom: 15px;">Описание</h4><p>${contract.description}</p></div>`;
                }
                
                document.getElementById('viewContractContent').innerHTML = html;
                showModal('viewContractModal');
            } catch (e) {
                alert('Ошибка загрузки договора');
            }
        }
        
        async function showCreateContractModal() {
            document.getElementById('contractModalTitle').textContent = 'Новый договор';
            document.getElementById('contractId').value = '';
            document.getElementById('contractForm').reset();
            
            const today = new Date().toISOString().split('T')[0];
            const nextYear = new Date();
            nextYear.setFullYear(nextYear.getFullYear() + 1);
            
            document.getElementById('contractDate').value = today;
            document.getElementById('startDate').value = today;
            document.getElementById('endDate').value = nextYear.toISOString().split('T')[0];
            
            await loadContractorsForSelect();
            await loadServices();
            
            showModal('contractModal');
        }
        
        async function loadContractorsForSelect() {
            try {
                const contractors = await apiRequest('/api/contractors');
                const select = document.getElementById('contractorSelect');
                select.innerHTML = '<option value="">Выберите контрагента</option>';
                contractors.forEach(c => {
                    select.innerHTML += `<option value="${c.contractor_id}" data-inn="${c.inn}" data-kpp="${c.kpp || ''}" data-address="${c.legal_address}">${c.name} (ИНН: ${c.inn})</option>`;
                });
            } catch (e) {
                console.error('Ошибка загрузки контрагентов:', e);
            }
        }
        
        async function loadServices() {
            try {
                services = await apiRequest('/api/services');
                const container = document.getElementById('servicesList');
                container.innerHTML = '';
                services.forEach(s => {
                    container.innerHTML += `
                        <label class="service-checkbox">
                            <input type="checkbox" value="${s.service_id}" data-price="${s.price}" onchange="calculateAmount()">
                            ${s.service_name} — ${formatMoney(s.price)} ₽
                        </label>
                    `;
                });
            } catch (e) {
                console.error('Ошибка загрузки услуг:', e);
            }
        }
        
        function onContractorChange() {
            const select = document.getElementById('contractorSelect');
            const option = select.options[select.selectedIndex];
            if (option.value) {
                const inn = option.dataset.inn;
                const kpp = option.dataset.kpp;
                const address = option.dataset.address;
                document.getElementById('contractorDetails').innerHTML = `
                    ИНН: ${inn}${kpp ? ' / КПП: ' + kpp : ''}<br>
                    Адрес: ${address}
                `;
            } else {
                document.getElementById('contractorDetails').innerHTML = '';
            }
        }
        
        function toggleServices() {
            const typeSelect = document.getElementById('typeSelect');
            const typeName = typeSelect.options[typeSelect.selectedIndex]?.text || '';
            const servicesGroup = document.getElementById('servicesGroup');
            const amountInput = document.getElementById('amountInput');
            
            if (typeName.toLowerCase().includes('оказание услуг')) {
                servicesGroup.style.display = 'block';
                amountInput.readOnly = true;
            } else {
                servicesGroup.style.display = 'none';
                amountInput.readOnly = false;
                amountInput.value = '0.00';
            }
        }
        
        function calculateAmount() {
            const checkboxes = document.querySelectorAll('#servicesList input[type="checkbox"]:checked');
            let total = 0;
            checkboxes.forEach(cb => {
                total += parseFloat(cb.dataset.price);
            });
            document.getElementById('amountInput').value = total.toFixed(2);
        }
        
        async function saveContract() {
            const id = document.getElementById('contractId').value;
            const typeSelect = document.getElementById('typeSelect');
            const typeName = typeSelect.options[typeSelect.selectedIndex]?.text || '';
            const isService = typeName.toLowerCase().includes('оказание услуг');
            
            let amount = 0;
            const selectedServices = [];
            
            if (isService) {
                const checkboxes = document.querySelectorAll('#servicesList input[type="checkbox"]:checked');
                checkboxes.forEach(cb => {
                    selectedServices.push(parseInt(cb.value));
                    amount += parseFloat(cb.dataset.price);
                });
            } else {
                amount = parseFloat(document.getElementById('amountInput').value) || 0;
            }
            
            const data = {
                contract_number: document.getElementById('contractNumber').value,
                contract_date: document.getElementById('contractDate').value,
                start_date: document.getElementById('startDate').value,
                end_date: document.getElementById('endDate').value,
                contractor_id: document.getElementById('contractorSelect').value,
                type_id: document.getElementById('typeSelect').value,
                status_id: document.getElementById('statusSelect').value,
                amount: amount,
                description: document.getElementById('descriptionInput').value,
                services: selectedServices
            };
            
            try {
                const endpoint = id ? `/api/contract/${id}` : '/api/contracts';
                const method = id ? 'PUT' : 'POST';
                const result = await apiRequest(endpoint, method, data);
                
                if (result.success) {
                    closeModal('contractModal');
                    loadContracts();
                } else {
                    alert(result.error || 'Ошибка сохранения');
                }
            } catch (e) {
                alert('Ошибка сохранения');
            }
        }
        
        async function editCurrentContract() {
            closeModal('viewContractModal');
            await editContract(currentContractId);
        }
        
        async function editContract(id) {
            try {
                const contract = await apiRequest(`/api/contract/${id}`);
                await loadContractorsForSelect();
                await loadServices();
                
                document.getElementById('contractModalTitle').textContent = 'Редактирование договора';
                document.getElementById('contractId').value = id;
                document.getElementById('contractNumber').value = contract.contract_number;
                document.getElementById('contractDate').value = formatDateForInput(contract.contract_date);
                document.getElementById('startDate').value = formatDateForInput(contract.start_date);
                document.getElementById('endDate').value = formatDateForInput(contract.end_date);
                document.getElementById('contractorSelect').value = contract.contractor_id;
                document.getElementById('typeSelect').value = contract.type_id;
                document.getElementById('statusSelect').value = contract.status_id;
                document.getElementById('descriptionInput').value = contract.description || '';
                
                onContractorChange();
                toggleServices();
                
                if (contract.services) {
                    const checkboxes = document.querySelectorAll('#servicesList input[type="checkbox"]');
                    const serviceIds = contract.services.map(s => s.service_id);
                    checkboxes.forEach(cb => {
                        cb.checked = serviceIds.includes(parseInt(cb.value));
                    });
                    calculateAmount();
                }
                
                showModal('contractModal');
            } catch (e) {
                alert('Ошибка загрузки договора');
            }
        }
        
        async function deleteCurrentContract() {
            if (!confirm('Удалить договор?')) return;
            
            try {
                await apiRequest(`/api/contract/${currentContractId}`, 'DELETE');
                closeModal('viewContractModal');
                loadContracts();
            } catch (e) {
                alert('Ошибка удаления');
            }
        }
        
        async function showContractorsModal() {
            await loadContractors();
            showModal('contractorsModal');
        }
        
        async function loadContractors() {
            try {
                const contractors = await apiRequest('/api/contractors');
                let html = '<div class="contract-list">';
                contractors.forEach(c => {
                    html += `
                        <div class="contract-item" style="cursor: default;">
                            <div style="display: flex; justify-content: space-between;">
                                <div>
                                    <div class="contract-number">${c.name}</div>
                                    <div style="font-size: 13px; color: #7f8c8d;">ИНН: ${c.inn}${c.kpp ? ' / КПП: ' + c.kpp : ''}</div>
                                    <div style="font-size: 12px; color: #95a5a6; margin-top: 5px;">${c.legal_address}</div>
                                </div>
                                <div>
                                    <button class="btn btn-outline btn-small" onclick="editContractor(${c.contractor_id})">✏️</button>
                                    <button class="btn btn-danger btn-small" onclick="deleteContractor(${c.contractor_id})">🗑️</button>
                                </div>
                            </div>
                        </div>
                    `;
                });
                html += '</div>';
                document.getElementById('contractorsList').innerHTML = html;
            } catch (e) {
                console.error('Ошибка загрузки контрагентов:', e);
            }
        }
        
        function showQuickContractorModal() {
            showContractorEditModal(null, true);
        }
        
        function showContractorEditModal(id = null, isQuick = false) {
            document.getElementById('contractorEditTitle').textContent = id ? 'Редактирование контрагента' : 'Новый контрагент';
            document.getElementById('editContractorId').value = id || '';
            
            if (id) {
                apiRequest(`/api/contractor/${id}`).then(c => {
                    document.getElementById('contractorName').value = c.name;
                    document.getElementById('contractorInn').value = c.inn;
                    document.getElementById('contractorKpp').value = c.kpp || '';
                    document.getElementById('contractorAddress').value = c.legal_address;
                });
            } else {
                document.getElementById('contractorForm').reset();
            }
            
            showModal('contractorEditModal');
        }
        
        async function saveContractor() {
            const id = document.getElementById('editContractorId').value;
            const data = {
                name: document.getElementById('contractorName').value,
                inn: document.getElementById('contractorInn').value,
                kpp: document.getElementById('contractorKpp').value,
                legal_address: document.getElementById('contractorAddress').value
            };
            
            try {
                const endpoint = id ? `/api/contractor/${id}` : '/api/contractors';
                const method = id ? 'PUT' : 'POST';
                const result = await apiRequest(endpoint, method, data);
                
                if (result.success) {
                    closeModal('contractorEditModal');
                    if (document.getElementById('contractorsModal').classList.contains('active')) {
                        loadContractors();
                    }
                    if (document.getElementById('contractModal').classList.contains('active')) {
                        loadContractorsForSelect();
                    }
                } else {
                    alert(result.error || 'Ошибка сохранения');
                }
            } catch (e) {
                alert('Ошибка сохранения');
            }
        }
        
        async function editContractor(id) {
            showContractorEditModal(id);
        }
        
        async function deleteContractor(id) {
            if (!confirm('Удалить контрагента?')) return;
            
            try {
                await apiRequest(`/api/contractor/${id}`, 'DELETE');
                loadContractors();
            } catch (e) {
                alert('Ошибка удаления');
            }
        }
        
        async function showNotifications() {
            try {
                const notifications = await apiRequest('/api/notifications');
                let html = '';
                
                if (notifications.length === 0) {
                    html = '<div class="text-center" style="padding: 20px; color: #7f8c8d;">✅ Нет уведомлений</div>';
                } else {
                    html = '<div class="contract-list">';
                    notifications.forEach(n => {
                        let color = '#f39c12';
                        let icon = '🟡';
                        if (n.days_left === 0) { color = '#e74c3c'; icon = '⚠️'; }
                        else if (n.days_left === 1) { color = '#ff8787'; icon = '🔴'; }
                        
                        html += `
                            <div class="contract-item" style="border-left-color: ${color};">
                                <div>${icon} ${n.days_left === 0 ? 'СЕГОДНЯ' : (n.days_left === 1 ? 'Завтра' : `Через ${n.days_left} дня`)} истекает:</div>
                                <div style="font-weight: 600; margin-top: 5px;">${n.contract_number}</div>
                                <div style="font-size: 13px; color: #7f8c8d;">${n.contractor_name}</div>
                            </div>
                        `;
                    });
                    html += '</div>';
                }
                
                document.getElementById('notificationsContent').innerHTML = html;
                showModal('notificationsModal');
            } catch (e) {
                console.error('Ошибка загрузки уведомлений:', e);
            }
        }
        
        async function checkNotifications() {
            try {
                const notifications = await apiRequest('/api/notifications');
                const count = notifications.length;
                const badge = document.getElementById('notificationCount');
                if (count > 0) {
                    badge.textContent = count;
                    badge.style.display = 'inline';
                } else {
                    badge.style.display = 'none';
                }
            } catch (e) {}
        }
        
        async function showAdminModal() {
            await loadUsers();
            showModal('adminModal');
        }
        
        async function loadUsers() {
            try {
                const users = await apiRequest('/api/users');
                let html = '<table class="admin-table"><tr><th>ID</th><th>Логин</th><th>ФИО</th><th>Роль</th><th>Активен</th><th></th></tr>';
                users.forEach(u => {
                    html += `
                        <tr>
                            <td>${u.user_id}</td>
                            <td>${u.login}</td>
                            <td>${u.full_name}</td>
                            <td>${u.role_name}</td>
                            <td>${u.is_active ? 'Да' : 'Нет'}</td>
                            <td>
                                <button class="btn btn-outline btn-small" onclick="editUser(${u.user_id})">✏️</button>
                                <button class="btn btn-warning btn-small" onclick="toggleUser(${u.user_id})">🔄</button>
                            </td>
                        </tr>
                    `;
                });
                html += '</table>';
                document.getElementById('usersList').innerHTML = html;
            } catch (e) {
                console.error('Ошибка загрузки пользователей:', e);
            }
        }
        
        async function showUserEditModal(id = null) {
            document.getElementById('userEditTitle').textContent = id ? 'Редактирование пользователя' : 'Новый пользователь';
            document.getElementById('editUserId').value = id || '';
            
            try {
                const roles = await apiRequest('/api/roles');
                const select = document.getElementById('userRole');
                select.innerHTML = '';
                roles.forEach(r => {
                    select.innerHTML += `<option value="${r.role_id}">${r.role_name}</option>`;
                });
                
                if (id) {
                    const user = await apiRequest(`/api/user/${id}`);
                    document.getElementById('userLogin').value = user.login;
                    document.getElementById('userPassword').value = user.password;
                    document.getElementById('userFullName').value = user.full_name;
                    document.getElementById('userRole').value = user.role_id;
                    document.getElementById('userActive').checked = user.is_active;
                } else {
                    document.getElementById('userForm').reset();
                    document.getElementById('userActive').checked = true;
                }
            } catch (e) {
                console.error('Ошибка:', e);
            }
            
            showModal('userEditModal');
        }
        
        async function saveUser() {
            const id = document.getElementById('editUserId').value;
            const data = {
                login: document.getElementById('userLogin').value,
                password: document.getElementById('userPassword').value,
                full_name: document.getElementById('userFullName').value,
                role_id: document.getElementById('userRole').value,
                is_active: document.getElementById('userActive').checked
            };
            
            try {
                const endpoint = id ? `/api/user/${id}` : '/api/users';
                const method = id ? 'PUT' : 'POST';
                const result = await apiRequest(endpoint, method, data);
                
                if (result.success) {
                    closeModal('userEditModal');
                    loadUsers();
                } else {
                    alert(result.error || 'Ошибка сохранения');
                }
            } catch (e) {
                alert('Ошибка сохранения');
            }
        }
        
        async function editUser(id) {
            showUserEditModal(id);
        }
        
        async function toggleUser(id) {
            try {
                await apiRequest(`/api/user/${id}/toggle`, 'PUT');
                loadUsers();
            } catch (e) {
                alert('Ошибка');
            }
        }
        
        // Вспомогательные функции
        function showModal(id) {
            document.getElementById(id).classList.add('active');
        }
        
        function closeModal(id) {
            document.getElementById(id).classList.remove('active');
        }
        
        function formatDate(dateStr) {
            if (!dateStr) return '';
            const d = new Date(dateStr);
            return d.toLocaleDateString('ru-RU');
        }
        
        function formatDateForInput(dateStr) {
            if (!dateStr) return '';
            const d = new Date(dateStr);
            return d.toISOString().split('T')[0];
        }
        
        function formatMoney(amount) {
            return parseFloat(amount).toLocaleString('ru-RU', {minimumFractionDigits: 2, maximumFractionDigits: 2});
        }
    </script>
</body>
</html>
'''

# === СТРАНИЦЫ ===

@app.route('/')
def index():
    if 'user_id' in session:
        return render_template_string(MAIN_TEMPLATE)
    return render_template_string(MAIN_TEMPLATE)

@app.route('/login')
def login_page():
    return render_template_string(MAIN_TEMPLATE)

# === API АВТОРИЗАЦИЯ ===

@app.route('/api/check_session', methods=['GET'])
def check_session():
    if 'user_id' in session:
        return jsonify({
            'authenticated': True,
            'user': {
                'user_id': session['user_id'],
                'full_name': session['full_name'],
                'role_name': session['role_name']
            }
        })
    return jsonify({'authenticated': False})

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    login = data.get('login')
    password = data.get('password')
    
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
                return jsonify({'success': False, 'message': 'Учетная запись деактивирована'})
            
            session['user_id'] = user[0]
            session['full_name'] = user[1]
            session['role_name'] = user[2]
            
            return jsonify({
                'success': True,
                'user': {
                    'user_id': user[0],
                    'full_name': user[1],
                    'role_name': user[2]
                }
            })
        else:
            return jsonify({'success': False, 'message': 'Неверный логин или пароль'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

# === API ДОГОВОРЫ ===

@app.route('/api/contracts', methods=['GET'])
@login_required
def get_contracts():
    type_id = request.args.get('type_id', '0')
    status_id = request.args.get('status_id', '0')
    search = request.args.get('search', '')
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT c.contract_id, c.contract_number, cr.name, ct.type_name, 
                   c.start_date, c.end_date
            FROM contract c
            JOIN contractor cr ON c.contractor_id = cr.contractor_id
            JOIN contract_type ct ON c.type_id = ct.type_id
            WHERE 1=1
        """
        params = []
        
        if session['role_name'].lower() != 'администратор':
            query += " AND c.user_id = ?"
            params.append(session['user_id'])
        
        if type_id != '0':
            query += " AND c.type_id = ?"
            params.append(type_id)
        
        if status_id != '0':
            query += " AND c.status_id = ?"
            params.append(status_id)
        
        if search:
            query += " AND (c.contract_number LIKE ? OR cr.name LIKE ?)"
            params.extend([f'%{search}%', f'%{search}%'])
        
        query += " ORDER BY c.end_date"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        contracts = []
        for row in rows:
            contracts.append({
                'contract_id': row[0],
                'contract_number': row[1],
                'contractor_name': row[2],
                'type_name': row[3],
                'start_date': row[4].isoformat() if row[4] else None,
                'end_date': row[5].isoformat() if row[5] else None
            })
        
        return jsonify(contracts)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contract/<int:id>', methods=['GET'])
@login_required
def get_contract(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            SELECT c.contract_number, c.contract_date, c.start_date, c.end_date,
                   c.description, c.amount, c.contractor_id, c.type_id, c.status_id,
                   ct.type_name, cs.status_name, u.full_name,
                   cr.name, cr.inn, cr.kpp, cr.legal_address
            FROM contract c
            JOIN contractor cr ON c.contractor_id = cr.contractor_id
            JOIN contract_type ct ON c.type_id = ct.type_id
            JOIN contract_status cs ON c.status_id = cs.status_id
            JOIN [user] u ON c.user_id = u.user_id
            WHERE c.contract_id = ?
        """
        cursor.execute(query, (id,))
        row = cursor.fetchone()
        
        if not row:
            return jsonify({'error': 'Договор не найден'}), 404
        
        contract = {
            'contract_number': row[0],
            'contract_date': row[1].isoformat() if row[1] else None,
            'start_date': row[2].isoformat() if row[2] else None,
            'end_date': row[3].isoformat() if row[3] else None,
            'description': row[4],
            'amount': float(row[5]),
            'contractor_id': row[6],
            'type_id': row[7],
            'status_id': row[8],
            'type_name': row[9],
            'status_name': row[10],
            'manager_name': row[11],
            'contractor_name': row[12],
            'inn': row[13],
            'kpp': row[14],
            'legal_address': row[15]
        }
        
        cursor.execute("""
            SELECT s.service_id, s.service_name, s.price
            FROM contract_service cs
            JOIN service s ON cs.service_id = s.service_id
            WHERE cs.contract_id = ?
        """, (id,))
        services = []
        for s in cursor.fetchall():
            services.append({
                'service_id': s[0],
                'service_name': s[1],
                'price': float(s[2])
            })
        contract['services'] = services
        
        conn.close()
        return jsonify(contract)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contracts', methods=['POST'])
@login_required
def create_contract():
    data = request.json
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            INSERT INTO contract (contract_number, contract_date, start_date, end_date, 
                                 description, amount, contractor_id, user_id, type_id, status_id)
            OUTPUT INSERTED.contract_id
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor.execute(query, (
            data['contract_number'],
            data['contract_date'],
            data['start_date'],
            data['end_date'],
            data.get('description', ''),
            data['amount'],
            data['contractor_id'],
            session['user_id'],
            data['type_id'],
            data['status_id']
        ))
        new_id = cursor.fetchone()[0]
        
        for service_id in data.get('services', []):
            cursor.execute("INSERT INTO contract_service (contract_id, service_id) VALUES (?, ?)", (new_id, service_id))
        
        conn.commit()
        conn.close()
        return jsonify({'success': True, 'contract_id': new_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/contract/<int:id>', methods=['PUT'])
@login_required
def update_contract(id):
    data = request.json
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        query = """
            UPDATE contract 
            SET contract_number = ?, contract_date = ?, start_date = ?, end_date = ?,
                description = ?, amount = ?, contractor_id = ?, type_id = ?, status_id = ?
            WHERE contract_id = ?
        """
        cursor.execute(query, (
            data['contract_number'],
            data['contract_date'],
            data['start_date'],
            data['end_date'],
            data.get('description', ''),
            data['amount'],
            data['contractor_id'],
            data['type_id'],
            data['status_id'],
            id
        ))
        
        cursor.execute("DELETE FROM contract_service WHERE contract_id = ?", (id,))
        for service_id in data.get('services', []):
            cursor.execute("INSERT INTO contract_service (contract_id, service_id) VALUES (?, ?)", (id, service_id))
        
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/contract/<int:id>', methods=['DELETE'])
@login_required
def delete_contract(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM contract_service WHERE contract_id = ?", (id,))
        cursor.execute("DELETE FROM contract WHERE contract_id = ?", (id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# === API КОНТРАГЕНТЫ ===

@app.route('/api/contractors', methods=['GET'])
@login_required
def get_contractors():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT contractor_id, name, inn, kpp, legal_address FROM contractor ORDER BY name")
        rows = cursor.fetchall()
        conn.close()
        
        contractors = []
        for row in rows:
            contractors.append({
                'contractor_id': row[0],
                'name': row[1],
                'inn': row[2],
                'kpp': row[3],
                'legal_address': row[4]
            })
        return jsonify(contractors)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contractor/<int:id>', methods=['GET'])
@login_required
def get_contractor(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name, inn, kpp, legal_address FROM contractor WHERE contractor_id = ?", (id,))
        row = cursor.fetchone()
        conn.close()
        return jsonify({
            'name': row[0],
            'inn': row[1],
            'kpp': row[2],
            'legal_address': row[3]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contractors', methods=['POST'])
@login_required
def create_contractor():
    data = request.json
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO contractor (name, inn, kpp, legal_address) VALUES (?, ?, ?, ?)",
                      (data['name'], data['inn'], data.get('kpp'), data['legal_address']))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/contractor/<int:id>', methods=['PUT'])
@login_required
def update_contractor(id):
    data = request.json
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE contractor SET name = ?, inn = ?, kpp = ?, legal_address = ? WHERE contractor_id = ?",
                      (data['name'], data['inn'], data.get('kpp'), data['legal_address'], id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/contractor/<int:id>', methods=['DELETE'])
@login_required
def delete_contractor(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM contractor WHERE contractor_id = ?", (id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# === API СПРАВОЧНИКИ ===

@app.route('/api/contract_types', methods=['GET'])
@login_required
def get_contract_types():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT type_id, type_name FROM contract_type ORDER BY type_name")
        rows = cursor.fetchall()
        conn.close()
        return jsonify([{'type_id': r[0], 'type_name': r[1]} for r in rows])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contract_statuses', methods=['GET'])
@login_required
def get_contract_statuses():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT status_id, status_name FROM contract_status ORDER BY status_name")
        rows = cursor.fetchall()
        conn.close()
        return jsonify([{'status_id': r[0], 'status_name': r[1]} for r in rows])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/services', methods=['GET'])
@login_required
def get_services():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT service_id, service_name, price FROM service ORDER BY service_name")
        rows = cursor.fetchall()
        conn.close()
        return jsonify([{'service_id': r[0], 'service_name': r[1], 'price': float(r[2])} for r in rows])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# === API УВЕДОМЛЕНИЯ ===

@app.route('/api/notifications', methods=['GET'])
@login_required
def get_notifications():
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
        """
        
        if session['role_name'].lower() != 'администратор':
            query += " AND c.user_id = ?"
            cursor.execute(query, (session['user_id'],))
        else:
            cursor.execute(query)
        
        rows = cursor.fetchall()
        conn.close()
        
        notifications = []
        for row in rows:
            notifications.append({
                'contract_number': row[0],
                'contractor_name': row[1],
                'end_date': row[2].isoformat() if row[2] else None,
                'days_left': row[3]
            })
        return jsonify(notifications)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# === API АДМИНИСТРИРОВАНИЕ ===

@app.route('/api/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.user_id, u.login, u.full_name, r.role_name, u.is_active, u.role_id
            FROM [user] u
            JOIN user_role r ON u.role_id = r.role_id
            ORDER BY u.user_id
        """)
        rows = cursor.fetchall()
        conn.close()
        
        users = []
        for row in rows:
            users.append({
                'user_id': row[0],
                'login': row[1],
                'full_name': row[2],
                'role_name': row[3],
                'is_active': row[4],
                'role_id': row[5]
            })
        return jsonify(users)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/user/<int:id>', methods=['GET'])
@login_required
@admin_required
def get_user(id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT login, password, full_name, role_id, is_active FROM [user] WHERE user_id = ?", (id,))
        row = cursor.fetchone()
        conn.close()
        return jsonify({
            'login': row[0],
            'password': row[1],
            'full_name': row[2],
            'role_id': row[3],
            'is_active': row[4]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/users', methods=['POST'])
@login_required
@admin_required
def create_user():
    data = request.json
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO [user] (login, password, full_name, role_id, is_active) VALUES (?, ?, ?, ?, ?)",
                      (data['login'], data['password'], data['full_name'], data['role_id'], 1 if data['is_active'] else 0))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/user/<int:id>', methods=['PUT'])
@login_required
@admin_required
def update_user(id):
    data = request.json
    
    if id == session['user_id']:
        return jsonify({'success': False, 'error': 'Нельзя редактировать самого себя'}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE [user] 
            SET login = ?, password = ?, full_name = ?, role_id = ?, is_active = ?
            WHERE user_id = ?
        """, (data['login'], data['password'], data['full_name'], data['role_id'], 1 if data['is_active'] else 0, id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/user/<int:id>/toggle', methods=['PUT'])
@login_required
@admin_required
def toggle_user(id):
    if id == session['user_id']:
        return jsonify({'success': False, 'error': 'Нельзя деактивировать самого себя'}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE [user] SET is_active = 1 - is_active WHERE user_id = ?", (id,))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/roles', methods=['GET'])
@login_required
def get_roles():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT role_id, role_name FROM user_role ORDER BY role_name")
        rows = cursor.fetchall()
        conn.close()
        return jsonify([{'role_id': r[0], 'role_name': r[1]} for r in rows])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# === ЗАПУСК ===

if __name__ == '__main__':
    print("=" * 50)
    print("Веб-приложение 'Учёт договоров' запущено!")
    print("Откройте браузер и перейдите по адресу: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=True)
