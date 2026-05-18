import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal
from urllib.parse import quote

import altair as alt
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Subscription Tracker", layout="wide", initial_sidebar_state="expanded")

DEFAULT_API_BASE = "http://127.0.0.1:8000/api"

TRANSLATIONS = {
    "English": {
        "app_title": "Subscription Tracker",
        "caption": "Import bank statements, review detected subscriptions, and manage recurring payments",
        "connection": "Connection",
        "theme": "Theme",
        "light_theme": "Light",
        "dark_theme": "Dark",
        "api_base": "Backend API base",
        "username": "Username",
        "password": "Password",
        "login": "Login",
        "logout": "Logout",
        "session_active": "Session active",
        "login_first": "Login first. Use the development account after running create_demo_user.",
        "dashboard": "Dashboard",
        "summary": "Summary",
        "upload": "Upload document",
        "candidates": "Detected candidates",
        "subscriptions": "Subscriptions",
        "assistant": "Assistant",
        "settings": "Settings",
        "logs": "Processing logs",
        "monthly_total": "Monthly total",
        "yearly_total": "Yearly total",
        "active_count": "Active subscriptions",
        "next_payment_card": "Next payment",
        "largest_subscription": "Largest subscription",
        "pending_candidates": "Pending candidates",
        "category_breakdown": "Category breakdown",
        "upcoming_payments": "Upcoming payments",
        "insights": "Spending insights",
        "upload_title": "Upload bank statement, receipt, screenshot, PDF or text file",
        "file": "File",
        "process": "Process document",
        "processed": "Document processed",
        "transactions": "Transactions",
        "detected_candidates": "Detected candidates",
        "other_payments": "Other payments",
        "processing_summary": "Processing summary",
        "no_candidates_doc": "No subscription candidates were detected in this document.",
        "text_preview": "Text preview",
        "possible_subscriptions": "Possible subscriptions found in imported documents",
        "no_candidates": "No candidates yet. Upload a document first.",
        "total": "Total",
        "waiting": "Waiting",
        "saved": "Saved",
        "rejected": "Rejected",
        "status": "Status",
        "search": "Search",
        "confidence": "Confidence",
        "next_payment": "Next payment",
        "source_preview": "Source line preview",
        "accept": "Accept",
        "reject": "Reject",
        "accepted": "Saved as subscription",
        "rejected_msg": "Rejected",
        "duplicate_warning": "A similar active subscription already exists.",
        "duplicate_confirm": "Add it anyway as a separate tracked subscription",
        "manual_add": "Add subscription manually",
        "saved_subs": "Saved subscriptions",
        "no_subs": "No saved subscriptions yet. Add one manually or accept detected candidates.",
        "name": "Name",
        "price": "Price",
        "currency": "Currency",
        "period": "Billing period",
        "next_date": "Next payment date",
        "active": "Active",
        "auto_renews": "Auto-renews",
        "trial": "Trial active",
        "trial_end": "Trial end date",
        "create": "Create subscription",
        "created": "Subscription created",
        "edit": "Edit",
        "save_changes": "Save changes",
        "deactivate": "Deactivate",
        "delete": "Delete",
        "updated": "Updated",
        "deleted": "Deleted",
        "deactivated": "Deactivated",
        "assistant_title": "Ask the subscription assistant",
        "example_question": "Example question",
        "custom_question": "Or type your own question",
        "ask": "Ask assistant",
        "no_logs": "No processing logs yet.",
        "category": "Category",
        "monthly_price": "Monthly price",
        "status_all": "all",
        "pending": "pending",
        "created_error": "Fill name and price before creating a subscription.",
        "export": "Export report",
        "download_csv": "Download CSV",
        "download_pdf": "Download PDF",
        "report_title": "Subscription report",
        "no_export_data": "No subscriptions to export.",
        "notification_settings": "Notification settings",
        "days_before": "Warn before payment, days",
        "email_enabled": "Email reminders enabled",
        "push_enabled": "Push reminders enabled",
        "save_settings": "Save settings",
        "settings_saved": "Settings saved",
        "email_later": "Email delivery can be connected later. This screen already stores reminder preferences.",
        "unknown": "Unknown",
    },
    "Русский": {
        "app_title": "Subscription Tracker",
        "caption": "Загрузка выписок, проверка найденных подписок и управление регулярными платежами",
        "connection": "Подключение",
        "theme": "Тема",
        "light_theme": "Светлая",
        "dark_theme": "Тёмная",
        "api_base": "Backend API base",
        "username": "Логин",
        "password": "Пароль",
        "login": "Войти",
        "logout": "Выйти",
        "session_active": "Сессия активна",
        "login_first": "Сначала войди. Для демо используй аккаунт после create_demo_user.",
        "dashboard": "Панель",
        "summary": "Сводка",
        "upload": "Загрузка документа",
        "candidates": "Найденные кандидаты",
        "subscriptions": "Подписки",
        "assistant": "Помощник",
        "settings": "Настройки",
        "logs": "Логи обработки",
        "monthly_total": "В месяц",
        "yearly_total": "В год",
        "active_count": "Активные подписки",
        "next_payment_card": "Ближайшее списание",
        "largest_subscription": "Самая дорогая подписка",
        "pending_candidates": "Кандидаты на проверке",
        "category_breakdown": "Расходы по категориям",
        "upcoming_payments": "Ближайшие списания",
        "insights": "Наблюдения по расходам",
        "upload_title": "Загрузить банковскую выписку, чек, скриншот, PDF или текстовый файл",
        "file": "Файл",
        "process": "Обработать документ",
        "processed": "Документ обработан",
        "transactions": "Операции",
        "detected_candidates": "Найденные кандидаты",
        "other_payments": "Обычные платежи",
        "processing_summary": "Итог обработки",
        "no_candidates_doc": "В документе не найдены кандидаты в подписки.",
        "text_preview": "Предпросмотр текста",
        "possible_subscriptions": "Возможные подписки из загруженных документов",
        "no_candidates": "Кандидатов пока нет. Сначала загрузи документ.",
        "total": "Всего",
        "waiting": "Ожидают",
        "saved": "Сохранены",
        "rejected": "Отклонены",
        "status": "Статус",
        "search": "Поиск",
        "confidence": "Уверенность",
        "next_payment": "Следующее списание",
        "source_preview": "Строка-источник",
        "accept": "Принять",
        "reject": "Отклонить",
        "accepted": "Сохранено как подписка",
        "rejected_msg": "Отклонено",
        "duplicate_warning": "Похожая активная подписка уже существует.",
        "duplicate_confirm": "Всё равно добавить как отдельную подписку",
        "manual_add": "Добавить подписку вручную",
        "saved_subs": "Сохранённые подписки",
        "no_subs": "Подписок пока нет. Добавь вручную или прими найденного кандидата.",
        "name": "Название",
        "price": "Цена",
        "currency": "Валюта",
        "period": "Период списания",
        "next_date": "Дата следующего списания",
        "active": "Активна",
        "auto_renews": "Автопродление",
        "trial": "Пробный период",
        "trial_end": "Конец пробного периода",
        "create": "Создать подписку",
        "created": "Подписка создана",
        "edit": "Редактировать",
        "save_changes": "Сохранить изменения",
        "deactivate": "Отключить",
        "delete": "Удалить",
        "updated": "Обновлено",
        "deleted": "Удалено",
        "deactivated": "Отключено",
        "assistant_title": "Спросить помощника по подпискам",
        "example_question": "Пример вопроса",
        "custom_question": "Или свой вопрос",
        "ask": "Спросить",
        "no_logs": "Логов обработки пока нет.",
        "category": "Категория",
        "monthly_price": "Цена в месяц",
        "status_all": "все",
        "pending": "ожидает",
        "created_error": "Укажи название и цену перед созданием подписки.",
        "export": "Экспорт отчёта",
        "download_csv": "Скачать CSV",
        "download_pdf": "Скачать PDF",
        "report_title": "Отчёт по подпискам",
        "no_export_data": "Нет подписок для экспорта.",
        "notification_settings": "Настройки уведомлений",
        "days_before": "Предупреждать за, дней",
        "email_enabled": "Email-уведомления включены",
        "push_enabled": "Push-уведомления включены",
        "save_settings": "Сохранить настройки",
        "settings_saved": "Настройки сохранены",
        "email_later": "Email-рассылку можно подключить позже. Сейчас экран уже сохраняет настройки напоминаний.",
        "unknown": "Неизвестно",
    },
    "Latviešu": {
        "app_title": "Subscription Tracker",
        "caption": "Importē bankas izrakstus, pārbauda atrastos abonementus un pārvalda regulāros maksājumus",
        "connection": "Savienojums",
        "theme": "Tēma",
        "light_theme": "Gaiša",
        "dark_theme": "Tumša",
        "api_base": "Backend API base",
        "username": "Lietotājs",
        "password": "Parole",
        "login": "Pieslēgties",
        "logout": "Iziet",
        "session_active": "Sesija aktīva",
        "login_first": "Vispirms pieslēdzies. Demo kontu izveido ar create_demo_user.",
        "dashboard": "Panelis",
        "summary": "Kopsavilkums",
        "upload": "Dokumenta augšupielāde",
        "candidates": "Atrasti kandidāti",
        "subscriptions": "Abonementi",
        "assistant": "Asistents",
        "settings": "Iestatījumi",
        "logs": "Apstrādes žurnāls",
        "monthly_total": "Mēnesī",
        "yearly_total": "Gadā",
        "active_count": "Aktīvie abonementi",
        "next_payment_card": "Nākamais maksājums",
        "largest_subscription": "Lielākais abonements",
        "pending_candidates": "Kandidāti pārbaudei",
        "category_breakdown": "Izmaksas pa kategorijām",
        "upcoming_payments": "Tuvākie maksājumi",
        "insights": "Izmaksu pārskats",
        "upload_title": "Augšupielādē bankas izrakstu, čeku, ekrānuzņēmumu, PDF vai teksta failu",
        "file": "Fails",
        "process": "Apstrādāt dokumentu",
        "processed": "Dokuments apstrādāts",
        "transactions": "Transakcijas",
        "detected_candidates": "Atrasti kandidāti",
        "other_payments": "Citi maksājumi",
        "processing_summary": "Apstrādes kopsavilkums",
        "no_candidates_doc": "Dokumentā abonementu kandidāti netika atrasti.",
        "text_preview": "Teksta priekšskatījums",
        "possible_subscriptions": "Iespējamie abonementi no dokumentiem",
        "no_candidates": "Kandidātu vēl nav. Vispirms augšupielādē dokumentu.",
        "total": "Kopā",
        "waiting": "Gaida",
        "saved": "Saglabāti",
        "rejected": "Noraidīti",
        "status": "Statuss",
        "search": "Meklēt",
        "confidence": "Pārliecība",
        "next_payment": "Nākamais maksājums",
        "source_preview": "Avota rinda",
        "accept": "Apstiprināt",
        "reject": "Noraidīt",
        "accepted": "Saglabāts kā abonements",
        "rejected_msg": "Noraidīts",
        "duplicate_warning": "Līdzīgs aktīvs abonements jau pastāv.",
        "duplicate_confirm": "Pievienot arī kā atsevišķu abonementu",
        "manual_add": "Pievienot abonementu manuāli",
        "saved_subs": "Saglabātie abonementi",
        "no_subs": "Abonementu vēl nav. Pievieno manuāli vai apstiprini atrastu kandidātu.",
        "name": "Nosaukums",
        "price": "Cena",
        "currency": "Valūta",
        "period": "Norēķinu periods",
        "next_date": "Nākamā maksājuma datums",
        "active": "Aktīvs",
        "auto_renews": "Automātiska atjaunošana",
        "trial": "Izmēģinājums",
        "trial_end": "Izmēģinājuma beigas",
        "create": "Izveidot abonementu",
        "created": "Abonements izveidots",
        "edit": "Rediģēt",
        "save_changes": "Saglabāt izmaiņas",
        "deactivate": "Deaktivizēt",
        "delete": "Dzēst",
        "updated": "Atjaunināts",
        "deleted": "Dzēsts",
        "deactivated": "Deaktivizēts",
        "assistant_title": "Jautāt abonementu asistentam",
        "example_question": "Jautājuma piemērs",
        "custom_question": "Vai savs jautājums",
        "ask": "Jautāt",
        "no_logs": "Apstrādes žurnāls vēl ir tukšs.",
        "category": "Kategorija",
        "monthly_price": "Mēneša cena",
        "status_all": "visi",
        "pending": "gaida",
        "created_error": "Pirms izveides ievadi nosaukumu un cenu.",
        "export": "Eksportēt pārskatu",
        "download_csv": "Lejupielādēt CSV",
        "download_pdf": "Lejupielādēt PDF",
        "report_title": "Abonementu pārskats",
        "no_export_data": "Nav abonementu eksportam.",
        "notification_settings": "Paziņojumu iestatījumi",
        "days_before": "Brīdināt pirms maksājuma, dienas",
        "email_enabled": "Email atgādinājumi ieslēgti",
        "push_enabled": "Push atgādinājumi ieslēgti",
        "save_settings": "Saglabāt iestatījumus",
        "settings_saved": "Iestatījumi saglabāti",
        "email_later": "Email sūtīšanu var pieslēgt vēlāk. Šis ekrāns jau saglabā atgādinājumu iestatījumus.",
        "unknown": "Nezināms",
    },
}

PERIOD_OPTIONS = ["monthly", "yearly", "weekly"]
CURRENCY_OPTIONS = ["EUR", "USD", "GBP"]

if "language" not in st.session_state:
    st.session_state.language = "English"
if "theme" not in st.session_state:
    st.session_state.theme = "Light"
if "api_base" not in st.session_state:
    st.session_state.api_base = DEFAULT_API_BASE
if "token" not in st.session_state:
    st.session_state.token = ""
if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = ""


def tr(key):
    return TRANSLATIONS[st.session_state.language].get(key, TRANSLATIONS["English"].get(key, key))


def palette():
    if st.session_state.theme == "Dark":
        return {
            "bg": "#0f172a",
            "panel": "#111827",
            "soft_panel": "#1f2937",
            "text": "#f8fafc",
            "muted": "#cbd5e1",
            "border": "#334155",
            "input_bg": "#0b1220",
            "accent": "#60a5fa",
            "good": "#16a34a",
            "warning": "#f59e0b",
            "danger": "#ef4444",
            "chart": "#60a5fa",
            "chart_grid": "#334155",
        }
    return {
        "bg": "#f8fafc",
        "panel": "#ffffff",
        "soft_panel": "#f1f5f9",
        "text": "#0f172a",
        "muted": "#475569",
        "border": "#dbe3ef",
        "input_bg": "#ffffff",
        "accent": "#2563eb",
        "good": "#15803d",
        "warning": "#d97706",
        "danger": "#dc2626",
        "chart": "#2563eb",
        "chart_grid": "#dbe3ef",
    }


def apply_theme():
    p = palette()
    st.markdown(
        f"""
        <style>
        html, body, .stApp, div[data-testid="stAppViewContainer"], div[data-testid="stMain"] {{
            background: {p['bg']} !important;
            color: {p['text']} !important;
        }}
        header[data-testid="stHeader"], div[data-testid="stHeader"] {{
            background: {p['bg']} !important;
            color: {p['text']} !important;
            box-shadow: none !important;
        }}
        section[data-testid="stSidebar"] {{
            background: {p['panel']} !important;
            border-right: 1px solid {p['border']} !important;
        }}
        section[data-testid="stSidebar"] * {{ color: {p['text']} !important; }}
        .block-container {{ padding-top: 3rem; }}
        h1, h2, h3, h4, h5, h6, p, li, label, span, div, small {{ color: {p['text']} !important; }}
        div[data-testid="stCaptionContainer"] p {{ color: {p['muted']} !important; }}
        div[data-testid="stMetric"], div[data-testid="stExpander"], div[data-testid="stForm"],
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background: {p['panel']} !important;
            border-color: {p['border']} !important;
            border-radius: 12px !important;
        }}
        input, textarea, div[data-baseweb="input"] > div, div[data-baseweb="select"] > div,
        div[data-baseweb="textarea"] > div {{
            background-color: {p['input_bg']} !important;
            color: {p['text']} !important;
            border-color: {p['border']} !important;
        }}
        div[data-baseweb="popover"], div[role="listbox"] {{
            background-color: {p['panel']} !important;
            color: {p['text']} !important;
        }}
        button[kind="primary"], button[kind="secondary"], .stButton > button, .stDownloadButton > button {{
            background: {p['soft_panel']} !important;
            color: {p['text']} !important;
            border: 1px solid {p['border']} !important;
        }}
        div[data-testid="stDataFrame"] {{
            border: 1px solid {p['border']} !important;
            border-radius: 12px !important;
            overflow: hidden !important;
        }}
        .stAlert {{ background: {p['soft_panel']} !important; color: {p['text']} !important; }}
        pre, code, .stCodeBlock {{
            background: {p['soft_panel']} !important;
            color: {p['text']} !important;
            border-radius: 10px !important;
        }}
        .report-card {{
            background: {p['panel']};
            border: 1px solid {p['border']};
            border-radius: 14px;
            padding: 18px 20px;
            min-height: 105px;
        }}
        .report-card-title {{ font-size: 0.92rem; color: {p['muted']} !important; margin-bottom: 8px; }}
        .report-card-value {{ font-size: 1.7rem; font-weight: 700; color: {p['text']} !important; }}
        .report-card-extra {{ font-size: 0.9rem; color: {p['muted']} !important; margin-top: 6px; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def assistant_examples():
    if st.session_state.language == "Русский":
        return [
            "Сколько стоят мои подписки в месяц?",
            "Сколько будут стоить мои подписки за 3 месяца?",
            "К каким категориям относятся мои подписки?",
            "Какие подписки самые дорогие?",
            "Какие подписки были найдены в документах?",
            "Как я могу уменьшить расходы на подписки?",
        ]
    if st.session_state.language == "Latviešu":
        return [
            "Cik maksā mani abonementi mēnesī?",
            "Cik maksās mani abonementi par 3 mēnešiem?",
            "Kādās kategorijās ir mani abonementi?",
            "Kuri abonementi ir visdārgākie?",
            "Kādi abonementi tika atrasti dokumentos?",
            "Kā es varu samazināt abonementu izmaksas?",
        ]
    return [
        "What is my monthly subscription cost?",
        "What is the cost of 3 months for my subscriptions?",
        "What categories do my subscriptions belong to?",
        "What are my most expensive subscriptions?",
        "What subscriptions were detected from documents?",
        "How can I reduce my subscription spending?",
    ]


def show_response_error(response):
    try:
        payload = response.json()
        detail = payload.get("detail") if isinstance(payload, dict) else None
        if response.status_code == 409:
            st.warning(detail or payload)
        else:
            st.error(detail or payload)
    except ValueError:
        text = response.text or "Unknown backend error"
        if "<title>" in text and "OperationalError" in text:
            st.error("Backend database error. Run migrations and restart the server.")
            if "no such column" in text:
                start = text.find("no such column")
                st.code(text[start:start + 200])
        else:
            st.error(safe_text_preview(text, 1200))


def login(username, password):
    response = requests.post(
        f"{st.session_state.api_base}/token/",
        json={"username": username, "password": password},
        timeout=30,
    )
    if response.ok:
        data = response.json()
        st.session_state.token = data["access"]
        st.session_state.refresh_token = data.get("refresh", "")
        return True, "Logged in"
    return False, response.text


def refresh_access_token():
    if not st.session_state.refresh_token:
        return False
    try:
        response = requests.post(
            f"{st.session_state.api_base}/token/refresh/",
            json={"refresh": st.session_state.refresh_token},
            timeout=30,
        )
        if response.ok:
            st.session_state.token = response.json()["access"]
            return True
    except requests.RequestException:
        return False
    return False


def headers():
    return {"Authorization": f"Bearer {st.session_state.token}"}


def api_request(method, path, **kwargs):
    url = f"{st.session_state.api_base}{path}"
    timeout = kwargs.pop("timeout", 120)
    response = requests.request(method, url, headers=headers(), timeout=timeout, **kwargs)
    if response.status_code == 401 and refresh_access_token():
        response = requests.request(method, url, headers=headers(), timeout=timeout, **kwargs)
    return response


def api_get(path):
    return api_request("GET", path, timeout=30)


def api_post(path, **kwargs):
    return api_request("POST", path, timeout=120, **kwargs)


def api_update(path, **kwargs):
    return api_request("PATCH", path, timeout=60, **kwargs)


def api_delete(path):
    return api_request("DELETE", path, timeout=60)


def rerun_page():
    if hasattr(st, "rerun"):
        st.rerun()
    else:
        st.experimental_rerun()


def get_results(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        return payload.get("results", [])
    return []


def safe_text_preview(value, limit=350):
    if not value:
        return ""
    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    text = re.sub(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b", "[account]", text)
    text = re.sub(r"\b\d{4,6}\*{3,}\d{2,6}\b", "[card]", text)
    text = re.sub(r"\b\d{12,}\b", "[number]", text)
    text = re.sub(r"\b\d{8,}\b", "[number]", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def money(value, currency="EUR"):
    if value in [None, "", "None"]:
        return tr("unknown")
    try:
        return f"{float(value):.2f} {currency}"
    except (TypeError, ValueError):
        return f"{value} {currency}"


def confidence_label(value):
    try:
        return f"{round(float(value) * 100)}%"
    except (TypeError, ValueError):
        return tr("unknown")


def status_label(status):
    labels = {
        "pending": tr("waiting"),
        "accepted": tr("saved"),
        "rejected": tr("rejected"),
    }
    return labels.get(status, status or tr("unknown"))


def normalize_name(value):
    text = (value or "").lower().strip()
    text = re.sub(r"[^a-z0-9а-яё]+", "", text)
    return text


def similar_subscription_exists(name, subscriptions):
    target = normalize_name(name)
    if not target:
        return False
    for item in subscriptions:
        if not item.get("is_active", True):
            continue
        existing = normalize_name(item.get("name"))
        if existing and (target == existing or target in existing or existing in target):
            return True
    return False


def parse_date(value, fallback=None):
    if not value:
        return fallback or date.today()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        return fallback or date.today()


def decimal_input_value(value, fallback="0.00"):
    try:
        return float(Decimal(str(value)))
    except Exception:
        return float(Decimal(fallback))


def subscription_payload(name, price, currency, period, next_payment_date, active, auto_renews, has_trial=False, trial_end_date=None, allow_duplicate=False):
    payload = {
        "name": name.strip(),
        "price": f"{price:.2f}",
        "currency": currency,
        "billing_period": period,
        "next_payment_date": next_payment_date.isoformat(),
        "is_active": active,
        "auto_renews": auto_renews,
        "has_trial": has_trial,
        "allow_duplicate": allow_duplicate,
    }
    if has_trial and trial_end_date:
        payload["trial_end_date"] = trial_end_date.isoformat()
    else:
        payload["trial_end_date"] = None
    return payload


def report_rows(subscriptions):
    rows = []
    for item in subscriptions:
        rows.append({
            "name": item.get("name"),
            "price": item.get("price"),
            "currency": item.get("currency"),
            "billing_period": item.get("billing_period"),
            "monthly_price": item.get("monthly_price"),
            "category": item.get("category_guess"),
            "next_payment_date": item.get("next_payment_date"),
            "is_active": item.get("is_active"),
            "auto_renews": item.get("auto_renews"),
        })
    return rows


def make_csv_report(subscriptions):
    output = io.StringIO()
    rows = report_rows(subscriptions)
    if not rows:
        return ""
    writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()



def pdf_text(value):
    return str(value).encode("latin-1", "replace").decode("latin-1")

def make_pdf_report(subscriptions, summary):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 50
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, pdf_text("Subscription report"))
    y -= 30
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, y, pdf_text(f"Monthly total: {summary.get('monthly_total', 0)} EUR"))
    y -= 16
    pdf.drawString(50, y, pdf_text(f"Yearly total: {summary.get('yearly_total', 0)} EUR"))
    y -= 16
    pdf.drawString(50, y, pdf_text(f"Active subscriptions: {summary.get('count', 0)}"))
    y -= 28
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y, pdf_text("Subscriptions"))
    y -= 18
    pdf.setFont("Helvetica", 9)
    for item in subscriptions:
        line = f"{item.get('name')} | {money(item.get('price'), item.get('currency'))} | {item.get('billing_period')} | {item.get('category_guess')} | {item.get('next_payment_date')}"
        if y < 60:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 9)
        pdf.drawString(50, y, pdf_text(line[:115]))
        y -= 14
    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()


def clean_table_rows(rows, columns):
    return pd.DataFrame([{column: row.get(column) for column in columns} for row in rows])


def chart_for_categories(breakdown):
    if not breakdown:
        return
    p = palette()
    df = pd.DataFrame(breakdown)
    chart = (
        alt.Chart(df)
        .mark_bar(color=p["chart"], cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X("category:N", title=tr("category"), sort="-y", axis=alt.Axis(labelColor=p["text"], titleColor=p["text"])),
            y=alt.Y("monthly_total:Q", title=tr("monthly_total"), axis=alt.Axis(labelColor=p["text"], titleColor=p["text"], gridColor=p["chart_grid"])),
            tooltip=["category", "monthly_total", "yearly_total", "count"],
        )
        .properties(height=310, background=p["panel"])
        .configure_view(strokeWidth=0)
        .configure_axis(labelColor=p["text"], titleColor=p["text"], gridColor=p["chart_grid"])
    )
    st.altair_chart(chart, use_container_width=True)


def small_card(title, value, extra=""):
    st.markdown(
        f"""
        <div class="report-card">
            <div class="report-card-title">{title}</div>
            <div class="report-card-value">{value}</div>
            <div class="report-card-extra">{extra}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def candidate_card(item, allow_actions=False, subscriptions=None):
    subscriptions = subscriptions or []
    service = item.get("service_name") or "Unknown service"
    currency = item.get("currency") or "EUR"
    price = money(item.get("price"), currency)
    status = item.get("status") or "unknown"
    evidence = safe_text_preview(item.get("evidence_preview") or item.get("evidence") or "", 420)
    confidence = item.get("confidence") or 0
    duplicate = similar_subscription_exists(service, subscriptions)

    with st.container(border=True):
        top_left, top_right = st.columns([3, 1])
        with top_left:
            st.markdown(f"### {service}")
            st.write(f"{price} · {item.get('billing_period') or 'monthly'} · {status_label(status)}")
        with top_right:
            st.metric(tr("confidence"), confidence_label(confidence))

        detail_cols = st.columns(3)
        detail_cols[0].write(f"**{tr('next_payment')}:** {item.get('next_payment_date') or tr('unknown')}")
        detail_cols[1].write(f"**ID:** {item.get('id')}")
        detail_cols[2].write(f"**{tr('status')}:** {status_label(status)}")

        if duplicate and status == "pending":
            st.warning(tr("duplicate_warning"))

        if evidence:
            st.caption(tr("source_preview"))
            st.code(evidence, language=None)

        if allow_actions and status == "pending":
            allow_duplicate = False
            if duplicate:
                allow_duplicate = st.checkbox(tr("duplicate_confirm"), key=f"duplicate-candidate-{item['id']}")
            action_left, action_right, _ = st.columns([1, 1, 4])
            with action_left:
                if st.button(tr("accept"), key=f"accept-{item['id']}"):
                    response = api_post(f"/ai/candidates/{item['id']}/accept/", json={"allow_duplicate": allow_duplicate})
                    if response.ok:
                        st.success(tr("accepted"))
                        rerun_page()
                    else:
                        show_response_error(response)
            with action_right:
                if st.button(tr("reject"), key=f"reject-{item['id']}"):
                    response = api_post(f"/ai/candidates/{item['id']}/reject/")
                    if response.ok:
                        st.success(tr("rejected_msg"))
                        rerun_page()
                    else:
                        show_response_error(response)


def fetch_subscriptions():
    response = api_get("/subscriptions/")
    if response.ok:
        return get_results(response.json())
    return []


def fetch_candidates():
    response = api_get("/ai/candidates/")
    if response.ok:
        return get_results(response.json())
    return []


with st.sidebar:
    languages = list(TRANSLATIONS.keys())
    current_language_index = languages.index(st.session_state.language) if st.session_state.language in languages else 0
    st.session_state.language = st.selectbox("Language / Язык / Valoda", languages, index=current_language_index)

    theme_options = ["Light", "Dark"]
    current_theme_index = theme_options.index(st.session_state.theme) if st.session_state.theme in theme_options else 0
    st.session_state.theme = st.selectbox(
        tr("theme"),
        theme_options,
        index=current_theme_index,
        format_func=lambda value: tr("light_theme") if value == "Light" else tr("dark_theme"),
    )

    st.header(tr("connection"))
    st.session_state.api_base = st.text_input(tr("api_base"), st.session_state.api_base)
    username = st.text_input(tr("username"), value="demo")
    password = st.text_input(tr("password"), value="demo12345", type="password")

    if st.button(tr("login")):
        try:
            ok, message = login(username, password)
            if ok:
                st.success(message)
            else:
                st.error(message)
        except requests.RequestException as exc:
            st.error(str(exc))

    if st.button(tr("logout")):
        st.session_state.token = ""
        st.session_state.refresh_token = ""
        st.info("Logged out")

    if st.session_state.token:
        st.success(tr("session_active"))

apply_theme()

st.title(tr("app_title"))
st.caption(tr("caption"))

if not st.session_state.token:
    st.warning(tr("login_first"))
    st.stop()

summary_tab, upload_tab, candidates_tab, subs_tab, assistant_tab, settings_tab, logs_tab = st.tabs([
    tr("dashboard"),
    tr("upload"),
    tr("candidates"),
    tr("subscriptions"),
    tr("assistant"),
    tr("settings"),
    tr("logs"),
])

with summary_tab:
    st.subheader(tr("dashboard"))
    response = api_get("/summary/")
    if response.ok:
        data = response.json()
        subscriptions = fetch_subscriptions()
        candidates = fetch_candidates()
        active_subs = [item for item in subscriptions if item.get("is_active")]
        pending_candidates = [item for item in candidates if item.get("status") == "pending"]
        upcoming = data.get("upcoming_payments") or []
        next_payment = upcoming[0] if upcoming else None
        biggest = None
        if active_subs:
            biggest = max(active_subs, key=lambda item: float(item.get("monthly_price") or 0))

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            small_card(tr("monthly_total"), f"{data.get('monthly_total', 0)} EUR", f"{tr('yearly_total')}: {data.get('yearly_total', 0)} EUR")
        with c2:
            if next_payment:
                small_card(tr("next_payment_card"), next_payment.get("name"), next_payment.get("next_payment_date"))
            else:
                small_card(tr("next_payment_card"), tr("unknown"), "")
        with c3:
            if biggest:
                small_card(tr("largest_subscription"), biggest.get("name"), money(biggest.get("monthly_price"), biggest.get("currency")))
            else:
                small_card(tr("largest_subscription"), tr("unknown"), "")
        with c4:
            small_card(tr("pending_candidates"), str(len(pending_candidates)), f"{tr('active_count')}: {data.get('count', 0)}")

        breakdown = data.get("category_breakdown") or []
        if breakdown:
            st.subheader(tr("category_breakdown"))
            chart_for_categories(breakdown)
            st.dataframe(pd.DataFrame(breakdown), use_container_width=True, hide_index=True)

        upcoming = data.get("upcoming_payments") or []
        if upcoming:
            st.subheader(tr("upcoming_payments"))
            st.dataframe(pd.DataFrame(upcoming), use_container_width=True, hide_index=True)

        st.subheader(tr("export"))
        if subscriptions:
            csv_data = make_csv_report(subscriptions)
            e1, e2 = st.columns([1, 1])
            with e1:
                st.download_button(
                    tr("download_csv"),
                    data=csv_data.encode("utf-8"),
                    file_name="subscription_report.csv",
                    mime="text/csv",
                )
            with e2:
                try:
                    pdf_data = make_pdf_report(subscriptions, data)
                    st.download_button(
                        tr("download_pdf"),
                        data=pdf_data,
                        file_name="subscription_report.pdf",
                        mime="application/pdf",
                    )
                except Exception as exc:
                    st.warning(str(exc))
        else:
            st.info(tr("no_export_data"))
    else:
        show_response_error(response)

    st.subheader(tr("insights"))
    response = api_get(f"/ai/insights/?language={quote(st.session_state.language)}")
    if response.ok:
        insights = response.json().get("insights", [])
        if not insights:
            st.info("No insights yet.")
        for insight in insights:
            with st.container(border=True):
                st.markdown(f"**{insight['title']}**")
                st.write(insight["message"])
    else:
        show_response_error(response)

with upload_tab:
    st.subheader(tr("upload_title"))
    uploaded = st.file_uploader(tr("file"), type=["png", "jpg", "jpeg", "webp", "pdf", "txt", "csv", "md"])

    if uploaded and st.button(tr("process")):
        files = {"file": (uploaded.name, uploaded.getvalue(), uploaded.type or "application/octet-stream")}
        response = api_post("/ai/upload/", files=files)
        if response.ok:
            data = response.json()
            transactions = data.get("transactions") or []
            candidates = data.get("candidate_subscriptions") or []
            ordinary_count = len([t for t in transactions if t.get("category") != "subscription_candidate"])

            st.success(tr("processed"))
            m1, m2, m3 = st.columns(3)
            m1.metric(tr("transactions"), len(transactions))
            m2.metric(tr("detected_candidates"), len(candidates))
            m3.metric(tr("other_payments"), ordinary_count)

            if data.get("ai_summary"):
                st.markdown(f"**{tr('processing_summary')}**")
                st.write(data.get("ai_summary"))

            if candidates:
                st.markdown(f"### {tr('detected_candidates')}")
                subscriptions = fetch_subscriptions()
                for candidate in candidates:
                    candidate_card(candidate, allow_actions=False, subscriptions=subscriptions)
            else:
                st.info(tr("no_candidates_doc"))

            preview = data.get("extracted_text_preview") or data.get("extracted_text") or ""
            if preview:
                with st.expander(tr("text_preview")):
                    st.code(safe_text_preview(preview, 2500), language=None)
        else:
            show_response_error(response)

with candidates_tab:
    st.subheader(tr("possible_subscriptions"))
    response = api_get("/ai/candidates/")
    if response.ok:
        results = get_results(response.json())
        subscriptions = fetch_subscriptions()
        if not results:
            st.info(tr("no_candidates"))
        else:
            total = len(results)
            pending = len([item for item in results if item.get("status") == "pending"])
            accepted = len([item for item in results if item.get("status") == "accepted"])
            rejected = len([item for item in results if item.get("status") == "rejected"])
            c1, c2, c3, c4 = st.columns(4)
            c1.metric(tr("total"), total)
            c2.metric(tr("waiting"), pending)
            c3.metric(tr("saved"), accepted)
            c4.metric(tr("rejected"), rejected)

            filter_col, search_col = st.columns([1, 2])
            selected_status = filter_col.selectbox(tr("status"), ["all", "pending", "accepted", "rejected"])
            search = search_col.text_input(tr("search"), "").strip().lower()

            for item in results:
                if selected_status != "all" and item.get("status") != selected_status:
                    continue
                if search and search not in (item.get("service_name") or "").lower():
                    continue
                candidate_card(item, allow_actions=True, subscriptions=subscriptions)
    else:
        show_response_error(response)

with subs_tab:
    st.subheader(tr("manual_add"))
    existing_subscriptions = fetch_subscriptions()
    with st.form("create-subscription-form"):
        c1, c2, c3 = st.columns(3)
        name = c1.text_input(tr("name"))
        price = c2.number_input(tr("price"), min_value=0.0, value=0.0, step=0.5, format="%.2f")
        currency = c3.selectbox(tr("currency"), CURRENCY_OPTIONS)

        c4, c5, c6 = st.columns(3)
        period = c4.selectbox(tr("period"), PERIOD_OPTIONS)
        next_payment = c5.date_input(tr("next_date"), value=date.today())
        active = c6.checkbox(tr("active"), value=True)

        c7, c8, c9 = st.columns(3)
        auto_renews = c7.checkbox(tr("auto_renews"), value=True)
        has_trial = c8.checkbox(tr("trial"), value=False)
        trial_end = c9.date_input(tr("trial_end"), value=date.today())

        duplicate_manual = similar_subscription_exists(name, existing_subscriptions)
        if duplicate_manual and name.strip():
            st.warning(tr("duplicate_warning"))
        allow_duplicate_manual = False
        if duplicate_manual and name.strip():
            allow_duplicate_manual = st.checkbox(tr("duplicate_confirm"), key="manual-duplicate-confirm")

        create_submitted = st.form_submit_button(tr("create"))
        if create_submitted:
            if not name.strip() or price <= 0:
                st.error(tr("created_error"))
            elif duplicate_manual and not allow_duplicate_manual:
                st.warning(tr("duplicate_warning"))
            else:
                payload = subscription_payload(name, price, currency, period, next_payment, active, auto_renews, has_trial, trial_end, allow_duplicate_manual)
                response = api_post("/subscriptions/", json=payload)
                if response.ok:
                    st.success(tr("created"))
                    rerun_page()
                else:
                    show_response_error(response)

    st.subheader(tr("saved_subs"))
    response = api_get("/subscriptions/")
    if response.ok:
        results = get_results(response.json())
        if not results:
            st.info(tr("no_subs"))
        else:
            columns = ["name", "price", "currency", "billing_period", "next_payment_date", "category_guess", "monthly_price", "is_active", "auto_renews"]
            st.dataframe(clean_table_rows(results, columns), use_container_width=True, hide_index=True)

            for item in results:
                title = f"{item.get('name')} — {money(item.get('price'), item.get('currency'))} — {item.get('billing_period')}"
                with st.expander(f"{tr('edit')}: {title}"):
                    st.write(f"**{tr('category')}:** {item.get('category_guess', 'Other')}")
                    with st.form(f"edit-subscription-{item['id']}"):
                        e1, e2, e3 = st.columns(3)
                        edit_name = e1.text_input(tr("name"), value=item.get("name") or "", key=f"name-{item['id']}")
                        edit_price = e2.number_input(
                            tr("price"),
                            min_value=0.0,
                            value=decimal_input_value(item.get("price")),
                            step=0.5,
                            format="%.2f",
                            key=f"price-{item['id']}",
                        )
                        edit_currency = e3.selectbox(
                            tr("currency"),
                            CURRENCY_OPTIONS,
                            index=CURRENCY_OPTIONS.index(item.get("currency")) if item.get("currency") in CURRENCY_OPTIONS else 0,
                            key=f"currency-{item['id']}",
                        )

                        e4, e5, e6 = st.columns(3)
                        current_period = item.get("billing_period") if item.get("billing_period") in PERIOD_OPTIONS else "monthly"
                        edit_period = e4.selectbox(tr("period"), PERIOD_OPTIONS, index=PERIOD_OPTIONS.index(current_period), key=f"period-{item['id']}")
                        edit_next_date = e5.date_input(tr("next_date"), value=parse_date(item.get("next_payment_date")), key=f"date-{item['id']}")
                        edit_active = e6.checkbox(tr("active"), value=bool(item.get("is_active")), key=f"active-{item['id']}")

                        e7, e8, e9 = st.columns(3)
                        edit_auto_renews = e7.checkbox(tr("auto_renews"), value=bool(item.get("auto_renews")), key=f"renew-{item['id']}")
                        edit_trial = e8.checkbox(tr("trial"), value=bool(item.get("has_trial")), key=f"trial-{item['id']}")
                        edit_trial_end = e9.date_input(tr("trial_end"), value=parse_date(item.get("trial_end_date")), key=f"trial-end-{item['id']}")

                        saved = st.form_submit_button(tr("save_changes"))
                        if saved:
                            payload = subscription_payload(
                                edit_name,
                                edit_price,
                                edit_currency,
                                edit_period,
                                edit_next_date,
                                edit_active,
                                edit_auto_renews,
                                edit_trial,
                                edit_trial_end,
                            )
                            response = api_update(f"/subscriptions/{item['id']}/", json=payload)
                            if response.ok:
                                st.success(tr("updated"))
                                rerun_page()
                            else:
                                show_response_error(response)

                    b1, b2, _ = st.columns([1, 1, 5])
                    with b1:
                        if st.button(tr("deactivate"), key=f"deactivate-{item['id']}"):
                            response = api_update(f"/subscriptions/{item['id']}/", json={"is_active": False})
                            if response.ok:
                                st.success(tr("deactivated"))
                                rerun_page()
                            else:
                                show_response_error(response)
                    with b2:
                        if st.button(tr("delete"), key=f"delete-{item['id']}"):
                            response = api_delete(f"/subscriptions/{item['id']}/")
                            if response.status_code == 204:
                                st.success(tr("deleted"))
                                rerun_page()
                            else:
                                show_response_error(response)
    else:
        show_response_error(response)

with assistant_tab:
    st.subheader(tr("assistant_title"))
    examples = assistant_examples()
    question = st.selectbox(tr("example_question"), examples)
    custom_question = st.text_input(tr("custom_question"), value=question)
    if st.button(tr("ask")):
        response = api_post("/ai/chat/", json={"question": custom_question, "language": st.session_state.language})
        if response.ok:
            st.info(response.json()["answer"])
        else:
            show_response_error(response)

with settings_tab:
    st.subheader(tr("notification_settings"))
    st.info(tr("email_later"))
    response = api_get("/notification-settings/")
    existing = get_results(response.json()) if response.ok else []
    current = existing[0] if existing else {}

    with st.form("notification-settings-form"):
        days_before = st.number_input(tr("days_before"), min_value=0, max_value=30, value=int(current.get("days_before", 3)), step=1)
        email_enabled = st.checkbox(tr("email_enabled"), value=bool(current.get("email_enabled", True)))
        push_enabled = st.checkbox(tr("push_enabled"), value=bool(current.get("push_enabled", False)))
        submitted = st.form_submit_button(tr("save_settings"))
        if submitted:
            payload = {"days_before": days_before, "email_enabled": email_enabled, "push_enabled": push_enabled}
            save_response = api_post("/notification-settings/", json=payload)
            if save_response.ok:
                st.success(tr("settings_saved"))
                rerun_page()
            else:
                show_response_error(save_response)

with logs_tab:
    st.subheader(tr("logs"))
    response = api_get("/ai/agent-runs/")
    if response.ok:
        results = get_results(response.json())
        if not results:
            st.info(tr("no_logs"))
        else:
            columns = ["agent_name", "status", "input_summary", "output_summary", "created_at"]
            st.dataframe(clean_table_rows(results, columns), use_container_width=True, hide_index=True)
    else:
        show_response_error(response)
