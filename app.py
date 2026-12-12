import hashlib
import json
import os
import secrets
from datetime import date, datetime

import streamlit as st

st.set_page_config(page_title="Demà, millor", page_icon="💚", layout="centered")

USERS_FILE = "users.json"      # 账号 + 每个账号选的语言
DEVICE_FILE = "device.json"    # 这台设备是否已选过语言（模拟"第一次打开"）
RECORDS_FILE = "records.json"  # 每个用户每天的问卷记录

# ------------------------------------------------------------------
# 语言 / 文案
# ------------------------------------------------------------------
LANGS = {
    "ca": ("Català", "加泰罗尼亚语"),
    "es": ("Español", "西班牙语"),
    "en": ("English", "英语"),
    "zh": ("简体中文", "中文"),
}

# 语言选择页（只有选择语言，用中文显示）
LANG_PAGE = {
    "title": "选择语言",
    "sub": "选择你想在 App 里使用的语言。",
    "continue": "继续",
    "note": "之后可在设置中修改语言。",
    "step": "首次设置 1 / 3",
}

GREETING = {
    "ca": "Bon dia! Com et trobes avui?",
    "es": "¡Buenos días! ¿Cómo te encuentras hoy?",
    "en": "Good morning! How are you feeling today?",
    "zh": "早上好！你今天感觉怎么样？",
}

MONTHS = {
    "ca": ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost",
           "setembre", "octubre", "novembre", "desembre"],
    "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
           "septiembre", "octubre", "noviembre", "diciembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
}
WEEKDAYS = {
    "ca": ["Dilluns", "Dimarts", "Dimecres", "Dijous", "Divendres", "Dissabte", "Diumenge"],
    "es": ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "zh": ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"],
}


def date_label(lang):
    d = date.today()
    wd = WEEKDAYS[lang][d.weekday()]
    if lang == "ca":
        m = MONTHS["ca"][d.month - 1]
        prep = "d'" if m[0] in "aeiou" else "de "
        return f"{d.day} {prep}{m} · {wd}"
    if lang == "es":
        return f"{d.day} de {MONTHS['es'][d.month - 1]} · {wd}"
    if lang == "en":
        return f"{MONTHS['en'][d.month - 1]} {d.day} · {wd}"
    return f"{d.month}月{d.day}日 · {wd}"


# 选项的"键"（存进数据库的是键，和语言无关）
SLEEP_KEYS = ["lt5", "5_6", "7_8", "gt8"]
QUALITY_KEYS = ["bad", "fair", "good"]
ACTIVITY_KEYS = ["none", "light", "moderate", "vigorous"]
SYMPTOM_KEYS = ["fatigue", "dizzy", "pain", "weak", "vision", "walking", "none"]

T = {
    "ca": {
        # 登录 / 注册
        "login": "Inicia sessió", "register": "Crea un compte",
        "login_sub": "Inicia sessió per començar a registrar el teu dia a dia.",
        "register_sub": "Crea un compte per començar.",
        "email": "Correu electrònic", "password": "Contrasenya",
        "password_ph": "Introdueix la teva contrasenya",
        "confirm": "Confirma la contrasenya", "forgot": "Has oblidat la contrasenya?",
        "back": "Ja tinc un compte", "step": "Configuració inicial {n} / 3",
        "err_empty": "Omple tots els camps.", "err_login": "Correu o contrasenya incorrectes.",
        "err_exists": "Aquest correu ja està registrat.", "err_match": "Les contrasenyes no coincideixen.",
        "err_short": "La contrasenya ha de tenir almenys 6 caràcters.",
        # Registre
        "reg_title": "Registre diari", "reg_sub": "Fes un registre ràpid de com et sents.",
        "chip_pending": "Per desar", "chip_saved": "Desat",
        "q1": "Quantes hores vas dormir ahir a la nit?",
        "sleep_opts": ["Menys de 5 h", "5–6 h", "7–8 h", "Més de 8 h"],
        "q2": "Com ha estat la qualitat del son?",
        "quality_opts": ["Dolenta", "Regular", "Bona"],
        "q3": "Quin és el teu nivell de fatiga avui?",
        "fatigue_lr": ("0 = Gens cansat", "10 = Molt cansat"),
        "q4": "Quin nivell d'estrès tens avui?",
        "stress_lr": ("0 = Gens estressat", "10 = Molt estressat"),
        "q5": "Com ha estat l'activitat física d'avui?",
        "activity_opts": ["Cap activitat", "Activitat lleu", "Activitat moderada", "Activitat intensa"],
        "q6": "Quins símptomes has tingut avui?", "q6_hint": "Pots triar-ne més d'un",
        "symptom_opts": ["Fatiga", "Mareig", "Dolor", "Debilitat muscular",
                         "Problemes de visió", "Dificultat per caminar", "Cap símptoma destacat"],
        "q7": "Altres notes (opcional)", "notes_ph": "Escriu res d'especial d'avui…",
        "save": "Desa el registre", "saved_msg": "Registre desat.",
        "err_incomplete": "Respon les preguntes 1, 2 i 5 abans de desar.",
        "nav": ["Registre", "Predicció", "Dades", "Despeses"],
    },
    "es": {
        "login": "Iniciar sesión", "register": "Crear cuenta",
        "login_sub": "Inicia sesión para empezar a registrar tu día a día.",
        "register_sub": "Crea una cuenta para empezar.",
        "email": "Correo electrónico", "password": "Contraseña",
        "password_ph": "Introduce tu contraseña",
        "confirm": "Confirmar contraseña", "forgot": "¿Olvidaste tu contraseña?",
        "back": "Ya tengo una cuenta", "step": "Configuración inicial {n} / 3",
        "err_empty": "Rellena todos los campos.", "err_login": "Correo o contraseña incorrectos.",
        "err_exists": "Este correo ya está registrado.", "err_match": "Las contraseñas no coinciden.",
        "err_short": "La contraseña debe tener al menos 6 caracteres.",
        "reg_title": "Registro diario", "reg_sub": "Haz un registro rápido de cómo te sientes.",
        "chip_pending": "Por guardar", "chip_saved": "Guardado",
        "q1": "¿Cuántas horas dormiste anoche?",
        "sleep_opts": ["Menos de 5 h", "5–6 h", "7–8 h", "Más de 8 h"],
        "q2": "¿Cómo ha sido la calidad del sueño?",
        "quality_opts": ["Mala", "Regular", "Buena"],
        "q3": "¿Cuál es tu nivel de fatiga hoy?",
        "fatigue_lr": ("0 = Nada cansado", "10 = Muy cansado"),
        "q4": "¿Cuánto estrés tienes hoy?",
        "stress_lr": ("0 = Nada estresado", "10 = Muy estresado"),
        "q5": "¿Cómo ha sido tu actividad física hoy?",
        "activity_opts": ["Ninguna actividad", "Actividad ligera", "Actividad moderada", "Actividad intensa"],
        "q6": "¿Qué síntomas has tenido hoy?", "q6_hint": "Puedes elegir varios",
        "symptom_opts": ["Fatiga", "Mareo", "Dolor", "Debilidad muscular",
                         "Problemas de visión", "Dificultad para caminar", "Ningún síntoma destacado"],
        "q7": "Otras notas (opcional)", "notes_ph": "Escribe algo especial de hoy…",
        "save": "Guardar registro", "saved_msg": "Registro guardado.",
        "err_incomplete": "Responde las preguntas 1, 2 y 5 antes de guardar.",
        "nav": ["Registro", "Predicción", "Datos", "Gastos"],
    },
    "en": {
        "login": "Log in", "register": "Create account",
        "login_sub": "Log in to start tracking your day-to-day.",
        "register_sub": "Create an account to get started.",
        "email": "Email", "password": "Password",
        "password_ph": "Enter your password",
        "confirm": "Confirm password", "forgot": "Forgot password?",
        "back": "I already have an account", "step": "First-time setup {n} / 3",
        "err_empty": "Please fill in all fields.", "err_login": "Incorrect email or password.",
        "err_exists": "This email is already registered.", "err_match": "Passwords do not match.",
        "err_short": "Password must be at least 6 characters.",
        "reg_title": "Daily log", "reg_sub": "Take a quick log of how you feel.",
        "chip_pending": "Not saved", "chip_saved": "Saved",
        "q1": "How long did you sleep last night?",
        "sleep_opts": ["Less than 5 h", "5–6 h", "7–8 h", "More than 8 h"],
        "q2": "How was your sleep quality?",
        "quality_opts": ["Poor", "Fair", "Good"],
        "q3": "How tired are you today?",
        "fatigue_lr": ("0 = Not tired", "10 = Very tired"),
        "q4": "How stressed are you today?",
        "stress_lr": ("0 = Not stressed", "10 = Very stressed"),
        "q5": "How active were you today?",
        "activity_opts": ["No activity", "Light activity", "Moderate activity", "Vigorous activity"],
        "q6": "Which symptoms did you have today?", "q6_hint": "Select all that apply",
        "symptom_opts": ["Fatigue", "Dizziness", "Pain", "Muscle weakness",
                         "Vision problems", "Difficulty walking", "No notable symptoms"],
        "q7": "Other notes (optional)", "notes_ph": "Write anything special about today…",
        "save": "Save log", "saved_msg": "Log saved.",
        "err_incomplete": "Please answer questions 1, 2 and 5 before saving.",
        "nav": ["Log", "Forecast", "Data", "Expenses"],
    },
    "zh": {
        "login": "登录", "register": "创建账号",
        "login_sub": "登录后即可开始记录你的日常。",
        "register_sub": "创建账号即可开始使用。",
        "email": "电子邮箱", "password": "密码",
        "password_ph": "输入你的密码",
        "confirm": "确认密码", "forgot": "忘记密码?",
        "back": "我已有账号", "step": "首次设置 {n} / 3",
        "err_empty": "请填写所有内容。", "err_login": "邮箱或密码不正确。",
        "err_exists": "该邮箱已注册。", "err_match": "两次输入的密码不一致。",
        "err_short": "密码至少需要 6 位。",
        "reg_title": "每日记录", "reg_sub": "快速记录一下你现在的感受。",
        "chip_pending": "待保存", "chip_saved": "已保存",
        "q1": "你昨晚睡了多久？",
        "sleep_opts": ["少于 5 小时", "5–6 小时", "7–8 小时", "超过 8 小时"],
        "q2": "睡眠质量如何？",
        "quality_opts": ["不好", "一般", "很好"],
        "q3": "今天疲劳程度如何？",
        "fatigue_lr": ("0 = 不疲劳", "10 = 非常疲劳"),
        "q4": "今天压力有多大？",
        "stress_lr": ("0 = 没有压力", "10 = 压力很大"),
        "q5": "今天的活动程度？",
        "activity_opts": ["没有运动", "轻度活动", "中度活动", "高强度活动"],
        "q6": "今天出现了哪些症状？", "q6_hint": "可以多选",
        "symptom_opts": ["疲劳", "头晕", "疼痛", "肌肉无力", "视力问题", "行走困难", "没有明显症状"],
        "q7": "其他备注（可选）", "notes_ph": "写下今天特别的情况……",
        "save": "保存记录", "saved_msg": "记录已保存。",
        "err_incomplete": "保存前请先回答第 1、2、5 题。",
        "nav": ["记录", "预测", "数据", "支出"],
    },
}

# ------------------------------------------------------------------
# 数据存取（简单 JSON 文件；正式上线建议换成数据库）
# ------------------------------------------------------------------
def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return salt, h


def register_user(email, password, lang):
    users = load_json(USERS_FILE, {})
    email = email.strip().lower()
    if email in users:
        return False
    salt, h = hash_password(password)
    users[email] = {"salt": salt, "hash": h, "lang": lang}
    save_json(USERS_FILE, users)
    return True


def check_login(email, password):
    users = load_json(USERS_FILE, {})
    u = users.get(email.strip().lower())
    if not u:
        return None
    _, h = hash_password(password, u["salt"])
    return u["lang"] if secrets.compare_digest(h, u["hash"]) else None


# ------------------------------------------------------------------
# 样式
# ------------------------------------------------------------------
st.markdown(
    """
<style>
:root { --bg:#FAF8F1; --green:#17594A; --dark:#14403A; --mint:#E3EEE5; --line:#e6e3d8; }
.stApp { background: var(--bg); }
#MainMenu, footer, header { visibility: hidden; }
.block-container { max-width: 430px; padding-top: 2rem; padding-bottom: 7rem; }
html, body, [class*="css"] { color: var(--dark); }

.topbar { display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; }
.brand { display:flex; align-items:center; gap:10px; font-weight:700; font-size:17px; color:var(--dark); }
.logo { width:26px; height:26px; background:var(--green); border-radius:8px; color:#fff;
        display:flex; align-items:center; justify-content:center; font-size:14px; }
.pill { background:var(--mint); color:var(--green); font-size:12px; padding:5px 12px;
        border-radius:999px; font-weight:600; }
.title { font-size:34px; font-weight:800; color:var(--dark); margin:6px 0 4px 0; }
.sub { font-size:14px; color:#5d6f69; margin-bottom:18px; }
.note { text-align:center; font-size:12px; color:#5d6f69; margin-top:8px; }

/* 语言选择卡片 */
.st-key-langcard { background:#fff; border:1px solid var(--line); border-radius:22px; padding:6px 18px; }
.st-key-langcard [role="radiogroup"] { width:100%; gap:0; }
.st-key-langcard label { width:100%; padding:12px 0; border-bottom:1px solid #eee; flex-direction:row-reverse;
                         justify-content:space-between; }
.st-key-langcard label:last-child { border-bottom:none; }
.st-key-langcard label p { font-size:13px; color:#6b7c76; line-height:1.3; }
.st-key-langcard label p strong { font-size:17px; color:var(--dark); }

/* 登录表单卡片 */
.st-key-formcard { background:var(--mint); border-radius:22px; padding:12px 16px 4px 16px; }
.st-key-formcard input { background:#fff !important; border-radius:12px; }
.st-key-formcard label p { font-weight:700; font-size:13px; }
.forgot { text-align:right; font-size:13px; font-weight:700; color:var(--green); margin-bottom:10px; }

/* 按钮 */
.stButton > button { width:100%; height:52px; border-radius:16px; font-weight:700; border:none;
                     background:var(--mint); color:var(--dark); }
.stButton > button[kind="primary"] { background:var(--green); color:#fff; }
.stButton > button:hover { filter:brightness(.96); color:inherit; }
.stButton > button[kind="primary"]:hover { color:#fff; }

/* Registre 页：问候卡片 */
.greetcard { background:var(--dark); color:#fff; border-radius:22px; padding:18px 20px; margin:6px 0 14px 0; }
.gtop { display:flex; justify-content:space-between; align-items:center; font-size:13px; }
.gmsg { font-size:26px; font-weight:800; line-height:1.2; margin-top:10px; }
.chip { background:#E3F0A6; color:var(--dark); font-size:12px; font-weight:700;
        padding:4px 12px; border-radius:999px; }
.chip.saved { background:#BFE3C7; }

/* Registre 页：问卷卡片 */
.st-key-regcard { background:#fff; border:1px solid var(--line); border-radius:22px; padding:4px 18px 18px 18px; }
.q { font-weight:700; font-size:15px; margin:16px 0 6px 0; color:var(--dark); }
.hint { font-size:12px; color:#6b7c76; margin:-2px 0 6px 0; }
.scale { display:flex; justify-content:space-between; align-items:center; font-size:12px; color:#6b7c76; }
.scale b { font-size:18px; color:var(--green); }
[data-testid="stSliderThumbValue"], [data-testid="stTickBarMin"], [data-testid="stTickBarMax"] { display:none; }

/* 底部导航栏 */
.navbar { position:fixed; bottom:0; left:50%; transform:translateX(-50%); width:min(100%, 430px);
          background:var(--bg); border-top:1px solid var(--line); z-index:999;
          display:flex; justify-content:space-around; padding:8px 0 14px 0; }
.nav-item { display:flex; flex-direction:column; align-items:center; gap:3px; font-size:12px; color:#4b5d57; }
.nav-item .ico { padding:4px 16px; border-radius:999px; display:flex; }
.nav-item.active { color:var(--green); font-weight:700; }
.nav-item.active .ico { background:var(--mint); }
.nav-item svg { width:24px; height:24px; fill:none; stroke:currentColor; stroke-width:1.8;
                stroke-linecap:round; stroke-linejoin:round; }
</style>
""",
    unsafe_allow_html=True,
)

# 底部 4 个按钮的图标（线条风格）
NAV_ICONS = [
    # Registre：写字板
    '<svg viewBox="0 0 24 24"><rect x="5" y="4" width="14" height="17" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1"/><path d="M9 16l5-5 2 2-5 5H9z"/></svg>',
    # Predicció：云 + 太阳
    '<svg viewBox="0 0 24 24"><circle cx="8" cy="8" r="2.5"/><path d="M8 2.5v1M2.5 8h1M4.1 4.1l.7.7M12.9 4.1l-.7.7"/><path d="M8 20h9a3.5 3.5 0 0 0 0-7 5 5 0 0 0-9.5 1.5A3 3 0 0 0 8 20z"/></svg>',
    # Dades：上升折线
    '<svg viewBox="0 0 24 24"><path d="M3 18l5-5 4 3 8-9"/><path d="M15 7h5v5"/><path d="M3 21h18"/></svg>',
    # Despeses：钱包
    '<svg viewBox="0 0 24 24"><path d="M4 7a2 2 0 0 1 2-2h11v3"/><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M16 13.5h2"/></svg>',
]


def topbar(step_text=""):
    pill = f'<div class="pill">{step_text}</div>' if step_text else ""
    st.markdown(
        f'<div class="topbar"><div class="brand"><div class="logo">∿</div>Demà, millor</div>{pill}</div>',
        unsafe_allow_html=True,
    )


def bottom_nav(active=0):
    labels = T[ss.lang]["nav"]
    items = "".join(
        f'<div class="nav-item{" active" if i == active else ""}">'
        f'<div class="ico">{NAV_ICONS[i]}</div><span>{labels[i]}</span></div>'
        for i in range(4)
    )
    st.markdown(f'<div class="navbar">{items}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
# 初始状态
# ------------------------------------------------------------------
ss = st.session_state
if "page" not in ss:
    device = load_json(DEVICE_FILE, {})
    if device.get("lang") in LANGS:
        ss.lang = device["lang"]   # 这台设备选过语言 → 直接登录
        ss.page = "login"
    else:
        ss.lang = "ca"             # 第一次打开 → 先选语言
        ss.page = "lang"
    ss.user = None
    ss.msg = None
    ss.saved = False
    ss.err = None


def go(page):
    ss.page = page
    ss.msg = None
    st.rerun()


# ------------------------------------------------------------------
# 页面 1：选择语言（只有选择语言）
# ------------------------------------------------------------------
def page_lang():
    topbar(LANG_PAGE["step"])
    st.markdown(f'<div class="title">{LANG_PAGE["title"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub">{LANG_PAGE["sub"]}</div>', unsafe_allow_html=True)

    codes = list(LANGS.keys())
    with st.container(key="langcard"):
        choice = st.radio(
            "language",
            codes,
            index=codes.index(ss.lang),
            format_func=lambda c: f"**{LANGS[c][0]}**  \n{LANGS[c][1]}",
            label_visibility="collapsed",
        )
    ss.lang = choice

    st.write("")
    st.write("")
    if st.button(LANG_PAGE["continue"], type="primary", key="btn_continue"):
        save_json(DEVICE_FILE, {"lang": choice})
        go("login")
    st.markdown(f'<div class="note">{LANG_PAGE["note"]}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------
# 页面 2：登录 / 注册
# ------------------------------------------------------------------
def page_auth(mode):
    t = T[ss.lang]
    topbar(t["step"].format(n=2))
    st.markdown(f'<div class="title">{t[mode]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub">{t[mode + "_sub"]}</div>', unsafe_allow_html=True)

    with st.container(key="formcard"):
        email = st.text_input(t["email"], placeholder="name@example.com", key=f"{mode}_email")
        pwd = st.text_input(t["password"], type="password",
                            placeholder=t["password_ph"], key=f"{mode}_pwd")
        pwd2 = None
        if mode == "register":
            pwd2 = st.text_input(t["confirm"], type="password",
                                 placeholder=t["password_ph"], key="register_pwd2")
        else:
            st.markdown(f'<div class="forgot">{t["forgot"]}</div>', unsafe_allow_html=True)

    if ss.msg:
        st.error(ss.msg)

    st.write("")
    if mode == "login":
        if st.button(t["login"], type="primary", key="btn_login"):
            if not email or not pwd:
                ss.msg = t["err_empty"]
                st.rerun()
            lang = check_login(email, pwd)
            if lang is None:
                ss.msg = t["err_login"]
                st.rerun()
            ss.user = email.strip().lower()
            ss.lang = lang  # 用账号里保存的语言
            go("home")
        if st.button(t["register"], key="btn_to_register"):
            go("register")
    else:
        if st.button(t["register"], type="primary", key="btn_register"):
            if not email or not pwd or not pwd2:
                ss.msg = t["err_empty"]
            elif len(pwd) < 6:
                ss.msg = t["err_short"]
            elif pwd != pwd2:
                ss.msg = t["err_match"]
            elif not register_user(email, pwd, ss.lang):  # 注册时保存所选语言
                ss.msg = t["err_exists"]
            else:
                ss.user = email.strip().lower()
                go("home")
            st.rerun()
        if st.button(t["back"], key="btn_to_login"):
            go("login")


# ------------------------------------------------------------------
# 页面 3：Registre（问候卡片 + 问卷 + 底部导航）
# ------------------------------------------------------------------
def mark_dirty():
    ss.saved = False


def symptom_changed(k):
    """「没有明显症状」与其他症状互斥"""
    ss.saved = False
    if k == "none" and ss.sym_none:
        for s in SYMPTOM_KEYS[:-1]:
            ss[f"sym_{s}"] = False
    elif k != "none" and ss[f"sym_{k}"]:
        ss.sym_none = False


def save_record():
    t = T[ss.lang]
    if not (ss.get("sleep") and ss.get("quality") and ss.get("activity")):
        ss.err = t["err_incomplete"]
        return
    ss.err = None
    record = {
        "sleep": ss.sleep,
        "quality": ss.quality,
        "fatigue": ss.fatigue,
        "stress": ss.stress,
        "activity": ss.activity,
        "symptoms": [k for k in SYMPTOM_KEYS if ss.get(f"sym_{k}")],
        "notes": (ss.get("notes") or "").strip(),
        "saved_at": datetime.now().isoformat(timespec="seconds"),
    }
    records = load_json(RECORDS_FILE, {})
    records.setdefault(ss.user, {})[date.today().isoformat()] = record  # 每天一条，重复保存会覆盖
    save_json(RECORDS_FILE, records)
    ss.saved = True
    st.toast(t["saved_msg"], icon="✅")


def question(n, text, hint=None):
    st.markdown(f'<div class="q">{n}. {text}</div>', unsafe_allow_html=True)
    if hint:
        st.markdown(f'<div class="hint">{hint}</div>', unsafe_allow_html=True)


def radio_q(key, keys, labels, horizontal=False):
    names = dict(zip(keys, labels))
    st.radio(key, keys, index=None, format_func=names.get, key=key,
             horizontal=horizontal, label_visibility="collapsed", on_change=mark_dirty)


def slider_q(key, left, right):
    v = ss.get(key, 0)
    st.markdown(f'<div class="scale"><span>{left}</span><b>{v}/10</b><span>{right}</span></div>',
                unsafe_allow_html=True)
    st.slider(key, 0, 10, 0, key=key, label_visibility="collapsed", on_change=mark_dirty)


def page_log():
    t = T[ss.lang]
    topbar()
    st.markdown(f'<div class="title">{t["reg_title"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub">{t["reg_sub"]}</div>', unsafe_allow_html=True)

    # 问候卡片：日期 + 状态 + 问候语（按所选语言）
    chip = (f'<span class="chip saved">{t["chip_saved"]}</span>' if ss.saved
            else f'<span class="chip">{t["chip_pending"]}</span>')
    st.markdown(
        f'<div class="greetcard"><div class="gtop"><span>{date_label(ss.lang)}</span>{chip}</div>'
        f'<div class="gmsg">{GREETING[ss.lang]}</div></div>',
        unsafe_allow_html=True,
    )

    # 问卷
    with st.container(key="regcard"):
        question(1, t["q1"])
        radio_q("sleep", SLEEP_KEYS, t["sleep_opts"])

        question(2, t["q2"])
        radio_q("quality", QUALITY_KEYS, t["quality_opts"], horizontal=True)

        question(3, t["q3"])
        slider_q("fatigue", *t["fatigue_lr"])

        question(4, t["q4"])
        slider_q("stress", *t["stress_lr"])

        question(5, t["q5"])
        radio_q("activity", ACTIVITY_KEYS, t["activity_opts"])

        question(6, t["q6"], hint=t["q6_hint"])
        for k, label in zip(SYMPTOM_KEYS, t["symptom_opts"]):
            st.checkbox(label, key=f"sym_{k}", on_change=symptom_changed, args=(k,))

        question(7, t["q7"])
        st.text_area("notes", placeholder=t["notes_ph"], key="notes",
                     label_visibility="collapsed", on_change=mark_dirty)

    if ss.err:
        st.warning(ss.err)

    st.write("")
    st.button(f'{t["save"]}  →', type="primary", key="btn_save", on_click=save_record)

    bottom_nav(active=0)  # 其他三个按钮的跳转之后再做


# ------------------------------------------------------------------
# 路由
# ------------------------------------------------------------------
if ss.page == "home" and ss.user:
    page_log()
elif ss.page == "lang":
    page_lang()
elif ss.page == "register":
    page_auth("register")
else:
    page_auth("login")
