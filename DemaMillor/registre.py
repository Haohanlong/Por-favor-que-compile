"""Registro y navegación de Demà, millor. Diseño y formulario del equipo."""
from datetime import timedelta
from html import escape
import re
import sqlite3

import streamlit as st
import demo
import meteo
from diari import Diary
from textos import tr
from escala import LEVELS, MAX, RATINGS
from components_ui import num

ss = st.session_state

LANGS = {
    "ca": ("Català", "加泰罗尼亚语"),
    "es": ("Español", "西班牙语"),
    "en": ("English", "英语"),
    "zh": ("简体中文", "中文"),
}

GREETING = {
    "ca": "Com et trobes avui?",
    "es": "¿Cómo te encuentras hoy?",
    "en": "How are you feeling today?",
    "zh": "你今天感觉怎么样？",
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
    d = today()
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
SLEEP_KEYS = ["lt5", "5_6", "6_7", "7_8", "gt8"]
SYMPTOM_KEYS = ["fatigue", "dizzy", "pain", "weak", "vision", "walking", "none"]
# 注册时的 EM 问卷
MS_TYPE_KEYS = ["rrms", "spms", "ppms", "unknown", "no_answer"]
MS_IMPACT_KEYS = ["mild", "moderate", "important", "very", "unsure"]
MS_EDSS_KEYS = ["unknown", "yes"]
MS_ACTIVE_KEYS = ["active", "inactive", "unknown"]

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
        "sleep_opts": ["<5 h", "5–6 h", "6–7 h", "7–8 h", ">8 h"],
        "q2": "Com ha estat la qualitat del son?",
        "q3": "Quin és el teu nivell de fatiga avui?",
        "q4": "Quin nivell d'estrès tens avui?",
        "q5": "Com ha estat l'activitat física d'avui?",
        "q6": "Quins símptomes has tingut avui?", "q6_hint": "Pots triar-ne més d'un",
        "symptom_opts": ["Fatiga", "Mareig", "Dolor", "Debilitat muscular",
                         "Problemes de visió", "Dificultat per caminar", "Cap símptoma destacat"],
        "q7": "Altres notes (opcional)", "notes_ph": "Vols afegir algun detall d’avui?",
        "save": "Desa el registre", "saved_msg": "Registre desat.",
        "nav": ["Registre", "Predicció", "Dades", "Despeses"],
        "back_lang": "← Idioma",
        "sev_title": "Gravetat",
        "ms_title": "Informació sobre la teva EM",
        "ms_sub": "Ajuda'ns a conèixer la teva situació per registrar i analitzar millor les teves dades.",
        "ms_q1": "Quin tipus d'esclerosi múltiple tens?",
        "ms_type_opts": ["Remitent-recurrent (RRMS)", "Secundària progressiva (SPMS)",
                         "Primària progressiva (PPMS)", "No ho sé", "Prefereixo no respondre"],
        "ms_q2": "Com afecta l’EM al teu dia a dia?",
        "ms_impact_opts": ["Lleuger", "Moderat", "Important", "Molt important", "No ho sé"],
        "ms_q3": "Tens una puntuació EDSS?",
        "ms_edss_opts": ["No ho sé", "Sí, la conec"],
        "ms_edss_hint": "Quina és la teva puntuació EDSS? (0–10)",
        "ms_q4": "El teu metge t'ha indicat si la malaltia està activa?",
        "ms_active_opts": ["Activa", "No activa", "No ho sé"],
        "err_ms": "Respon totes les preguntes sobre l’EM.",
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
        "sleep_opts": ["<5 h", "5–6 h", "6–7 h", "7–8 h", ">8 h"],
        "q2": "¿Cómo ha sido la calidad del sueño?",
        "q3": "¿Cuál es tu nivel de fatiga hoy?",
        "q4": "¿Cuánto estrés tienes hoy?",
        "q5": "¿Cómo ha sido tu actividad física hoy?",
        "q6": "¿Qué síntomas has tenido hoy?", "q6_hint": "Puedes elegir varios",
        "symptom_opts": ["Fatiga", "Mareo", "Dolor", "Debilidad muscular",
                         "Problemas de visión", "Dificultad para caminar", "Ningún síntoma destacado"],
        "q7": "Otras notas (opcional)", "notes_ph": "Escribe algo especial de hoy…",
        "save": "Guardar registro", "saved_msg": "Registro guardado.",
        "nav": ["Registro", "Predicción", "Datos", "Gastos"],
        "back_lang": "← Idioma",
        "sev_title": "Gravedad",
        "ms_title": "Información sobre tu EM",
        "ms_sub": "Ayúdanos a conocer tu situación para registrar y analizar mejor tus datos.",
        "ms_q1": "¿Qué tipo de esclerosis múltiple tienes?",
        "ms_type_opts": ["Remitente-recurrente (EMRR)", "Secundaria progresiva (EMSP)",
                         "Primaria progresiva (EMPP)", "No lo sé", "Prefiero no responder"],
        "ms_q2": "¿Cómo afecta la EM a tu día a día?",
        "ms_impact_opts": ["Leve", "Moderado", "Importante", "Muy importante", "No lo sé"],
        "ms_q3": "¿Tienes una puntuación EDSS?",
        "ms_edss_opts": ["No lo sé", "Sí, la conozco"],
        "ms_edss_hint": "¿Cuál es tu puntuación EDSS? (0–10)",
        "ms_q4": "¿Tu médico te ha indicado si la enfermedad está activa?",
        "ms_active_opts": ["Activa", "No activa", "No lo sé"],
        "err_ms": "Responde todas las preguntas sobre la EM.",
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
        "sleep_opts": ["<5 h", "5–6 h", "6–7 h", "7–8 h", ">8 h"],
        "q2": "How was your sleep quality?",
        "q3": "How tired are you today?",
        "q4": "How stressed are you today?",
        "q5": "How active were you today?",
        "q6": "Which symptoms did you have today?", "q6_hint": "Select all that apply",
        "symptom_opts": ["Fatigue", "Dizziness", "Pain", "Muscle weakness",
                         "Vision problems", "Difficulty walking", "No notable symptoms"],
        "q7": "Other notes (optional)", "notes_ph": "Write anything special about today…",
        "save": "Save log", "saved_msg": "Log saved.",
        "nav": ["Log", "Forecast", "Data", "Expenses"],
        "back_lang": "← Language",
        "sev_title": "Severity",
        "ms_title": "About your MS",
        "ms_sub": "Help us understand your situation so we can track and analyse your data better.",
        "ms_q1": "What type of multiple sclerosis do you have?",
        "ms_type_opts": ["Relapsing-remitting (RRMS)", "Secondary progressive (SPMS)",
                         "Primary progressive (PPMS)", "I don't know", "Prefer not to answer"],
        "ms_q2": "How does MS affect your daily life?",
        "ms_impact_opts": ["Mild", "Moderate", "Significant", "Very significant", "Not sure"],
        "ms_q3": "Do you have an EDSS score?",
        "ms_edss_opts": ["I don't know", "Yes, I know it"],
        "ms_edss_hint": "What is your EDSS score? (0–10)",
        "ms_q4": "Has your doctor told you whether the disease is active?",
        "ms_active_opts": ["Active", "Not active", "I don't know"],
        "err_ms": "Please answer all the MS questions.",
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
        "sleep_opts": ["<5 h", "5–6 h", "6–7 h", "7–8 h", ">8 h"],
        "q2": "睡眠质量如何？",
        "q3": "今天疲劳程度如何？",
        "q4": "今天压力有多大？",
        "q5": "今天的活动程度？",
        "q6": "今天出现了哪些症状？", "q6_hint": "可以多选",
        "symptom_opts": ["疲劳", "头晕", "疼痛", "肌肉无力", "视力问题", "行走困难", "没有明显症状"],
        "q7": "其他备注（可选）", "notes_ph": "写下今天特别的情况……",
        "save": "保存记录", "saved_msg": "记录已保存。",
        "nav": ["记录", "预测", "数据", "支出"],
        "back_lang": "← 语言",
        "sev_title": "严重程度",
        "ms_title": "关于你的多发性硬化症（MS）",
        "ms_sub": "帮助我们了解你的健康情况，以便更好地记录和分析个人数据。",
        "ms_q1": "你患有哪种类型的多发性硬化症？",
        "ms_type_opts": ["复发缓解型 (RRMS)", "继发进展型 (SPMS)", "原发进展型 (PPMS)", "我不知道", "不想回答"],
        "ms_q2": "多发性硬化症对你的日常生活影响有多大？",
        "ms_impact_opts": ["轻微", "中等", "较大", "非常大", "不确定"],
        "ms_q3": "你是否知道医生给你的 EDSS 评分？",
        "ms_edss_opts": ["不知道", "知道"],
        "ms_edss_hint": "你的 EDSS 评分是多少？（0–10）",
        "ms_q4": "医生是否告诉你疾病目前是否处于活动状态？",
        "ms_active_opts": ["活动性", "非活动性", "不知道"],
        "err_ms": "请回答所有关于多发性硬化症的问题。",
    },
}


def aplicar_estilos():
    st.markdown(
        """
    <style>
    :root { --bg:#FAF8F1; --green:#17594A; --dark:#14403A; --mint:#E3EEE5; --line:#e6e3d8; }
    .stApp { background: var(--bg); }
    #MainMenu, footer, header { visibility: hidden; }
    .block-container { max-width: 580px; padding-top: 2rem; padding-bottom: 7rem; }
    html, body, [class*="css"] { color: var(--dark); }

    .topbar { display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; }
    .brand { display:flex; align-items:center; gap:10px; font-weight:700; font-size:17px; color:var(--dark); }
    .logo { width:26px; height:26px; background:var(--green); border-radius:8px; color:#fff;
            display:flex; align-items:center; justify-content:center; font-size:14px; }
    .pill { background:var(--mint); color:var(--green); font-size:12px; padding:5px 12px;
            border-radius:999px; font-weight:600; }
    .title { font-size:34px; font-weight:800; color:var(--dark); margin:6px 0 4px 0; }
    .sub { font-size:14px; color:#5d6f69; margin-bottom:18px; }
    .note { text-align:right; font-size:12px; color:#5d6f69; margin-top:8px; }
    .sec-title { font-size:22px; font-weight:800; color:var(--dark); margin:26px 0 4px 0; }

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

    /* 按钮：key 以 btn_ 开头的全部靠右下角 */
    [class*="st-key-btn_"] { width:100% !important; display:flex !important; justify-content:flex-end !important; }
    [class*="st-key-btn_"] .stButton, [class*="st-key-btn_"] [data-testid="stButton"]
        { width:auto !important; display:flex !important; justify-content:flex-end !important; }
    .stButton button { width:auto; min-width:150px; height:48px; padding:0 28px; border-radius:16px;
                       font-weight:700; border:none; background:var(--mint); color:var(--dark); }
    .stButton button[kind="primary"], .stButton button[data-testid="stBaseButton-primary"]
        { background:var(--green); color:#fff; }
    .stButton button:hover { filter:brightness(.96); color:inherit; }
    .stButton button[kind="primary"]:hover, .stButton button[data-testid="stBaseButton-primary"]:hover { color:#fff; }

    /* 返回按钮：左上角的文字按钮 */
    .st-key-back_lang { justify-content:flex-start !important; margin-bottom:-6px; }
    .st-key-back_lang button { background:transparent !important; color:var(--green) !important; min-width:0;
                               height:auto; padding:4px 0; font-weight:600; }

    /* 右上角设置齿轮 */
    .gear { width:36px; height:36px; border-radius:999px; background:var(--mint); color:var(--green);
            display:flex; align-items:center; justify-content:center; }
    .gear svg { width:20px; height:20px; fill:none; stroke:currentColor; stroke-width:1.8;
                stroke-linecap:round; stroke-linejoin:round; }

    /* Registre 页：问候卡片 */
    .greetcard { background:var(--dark); color:#fff; border-radius:22px; padding:18px 20px; margin:6px 0 14px 0; }
    .gtop { display:flex; justify-content:space-between; align-items:center; font-size:13px; }
    .gmsg { font-size:26px; font-weight:800; line-height:1.2; margin-top:10px; }
    .chip { background:#E3F0A6; color:var(--dark); font-size:12px; font-weight:700;
            padding:4px 12px; border-radius:999px; }
    .chip.saved { background:#BFE3C7; }

    /* Registre 页：问卷卡片 */
    .st-key-regcard, .st-key-mscard { background:#fff; border:1px solid var(--line); border-radius:22px; padding:4px 18px 18px 18px; }
    .q { font-weight:700; font-size:15px; margin:16px 0 6px 0; color:var(--dark); }
    .hint { font-size:12px; color:#6b7c76; margin:-2px 0 6px 0; }
    .scale { display:flex; justify-content:space-between; align-items:center; font-size:12px; color:#6b7c76; }
    /* 数字滑块：隐藏两端刻度，滑动时的数值保持显示；等级滑块保留两端文字 */
    [class*="st-key-num_"] [data-testid="stTickBarMin"], [class*="st-key-num_"] [data-testid="stTickBarMax"] { display:none; }

    /* >>> APP: barra inferior con botones de verdad (se pueden pulsar) */
    .st-key-navbar { position:fixed; bottom:0; left:50%; transform:translateX(-50%); width:min(100%, 540px);
                     background:var(--bg); border-top:1px solid var(--line); z-index:999; padding:6px 8px 12px 8px; }
    .st-key-navbar [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; gap:4px; }
    .st-key-navbar [data-testid="stColumn"], .st-key-navbar [data-testid="column"] {
                     min-width:0 !important; width:auto !important; flex:1 1 0 !important; }
    .st-key-navbar .stButton button { width:100% !important; min-width:0 !important; height:58px; padding:2px;
                     background:transparent; color:#4b5d57; font-size:12px; font-weight:600;
                     flex-direction:column; gap:2px; }
    .st-key-navbar .stButton button[kind="primary"],
    .st-key-navbar .stButton button[data-testid="stBaseButton-primary"] { background:var(--mint); color:var(--green); }
    .st-key-navbar .stButton button p { font-size:12px; }
    </style>
    """,
        unsafe_allow_html=True,
    )


def today():
    return ss.get("demo_day") or meteo.now().date()


def iniciar_estado():
    if "page" not in ss:
        ss.update(lang="ca", page="lang", user=None, msg=None, err=None, saved=False, is_demo=False)


def logout():
    lang = ss.lang
    if "db" in ss:
        ss.db.close()
    ss.clear()
    iniciar_estado()
    ss.lang,ss.page = lang,"login"


def step_day():
    if ss.is_demo and ss.db.entry(ss.user,today()):
        ss.demo_day = today()+timedelta(days=1)
        ss.page = "home"
        ss.err = None
        ss.saved = False


def start_demo():
    ss.is_demo = True
    ss.demo_day = meteo.now().date()
    if "db" in ss:
        ss.db.close()
    ss.db = demo.start(ss.demo_day,ss.lang)
    ss.user,ss.page = demo.USER,"dades"
    ss.msg = ss.err = None


def topbar(step_text="",gear=False):
    logo = ('<div class="brand"><div class="logo"><svg width="26" height="26" viewBox="0 0 30 30" '
            'fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round">'
            '<path d="M3 17h4l3-7 5 12 4-9 2 4h6"/><path d="M19 6h5m-2.5-2.5v5"/>'
            '</svg></div>Demà, millor</div>')
    if not ss.user:
        st.markdown(f'<div class="topbar">{logo}<div class="pill">{escape(step_text)}</div></div>',
                    unsafe_allow_html=True)
        return
    with st.container(key="accountbar"):
        left,right = st.columns([.82,.18],vertical_alignment="center")
        left.markdown(logo,unsafe_allow_html=True)
        with right.popover(":material/manage_accounts:",help=tr("profile")):
            settings()
    if ss.is_demo:
        st.markdown(f'<div class="demo-strip">{tr("demo_tag")} · {today():%d/%m/%Y}</div>',unsafe_allow_html=True)


def settings():
    prof = ss.db.profile(ss.user)
    st.markdown("**"+tr("profile")+"**")
    st.text(ss.user)
    t = T[ss.lang]
    st.caption(tr("type")+" · "+t["ms_type_opts"][MS_TYPE_KEYS.index(prof["ms_type"])])
    lang = st.selectbox(tr("language"),list(LANGS),index=list(LANGS).index(ss.lang),
                        format_func=lambda k:LANGS[k][0],key="pref_lang")
    current = prof["place"]
    if not ss.is_demo:
        query = st.text_input(tr("search"),max_chars=80,key="town_query")
        if st.button(tr("find"),key="find_town",disabled=len(query.strip())<2):
            try:
                ss.results = meteo.search(query,ss.lang)
                if not ss.results:
                    st.caption(tr("notfound"))
                ss.pop("town_choice",None)
            except meteo.ERRORS:
                st.warning(tr("apierror"))
        places = {name:meteo.city(name) for name in meteo.CITIES}
        places[current["name"]] = current
        for found in ss.get("results",[]):
            places[found["name"]] = found
        selected = (ss.results[0]["name"] if ss.get("results") else current["name"])
        current = places[st.selectbox(tr("town"),list(places),index=list(places).index(selected),
                                      key="town_choice")]
        st.caption(tr("place_note"))
    else:
        st.caption(tr("demo_note"))
    if st.button(tr("apply"),key="apply_prefs",type="primary"):
        ss.db.settings(ss.user,current,lang)
        ss.lang = lang
        ss.pop("results",None)
        st.rerun()
    st.button(tr("logout"),key="logout",on_click=logout,icon=":material/logout:")


NAV_PAGES = ["home", "prediccio", "dades", "despeses"]
NAV_MATERIAL = [":material/edit_note:", ":material/partly_cloudy_day:",
                ":material/show_chart:", ":material/account_balance_wallet:"]


def set_page(page):
    if ss.page=="home" and page!="home" and not ss.saved and ss.get("loaded_day")==today():
        ss.draft = (today(), {k:ss[k] for k in log_keys() if k in ss})
    ss.page = page
    ss.msg = None


def bottom_nav(active=0):
    labels = T[ss.lang]["nav"]
    with st.container(key="navbar"):
        cols = st.columns(4)
        for i, col in enumerate(cols):
            col.button(labels[i], key=f"nav_{i}", icon=NAV_MATERIAL[i],
                       type="primary" if i == active else "secondary",
                       on_click=set_page, args=(NAV_PAGES[i],))


def go(page):
    ss.page = page
    ss.msg = None
    st.rerun()


def page_lang():
    topbar("01 / 03")
    st.markdown(f'<div class="title">{tr("language")}</div>'
                '<div class="sub">Català · Español · English · 简体中文</div>',unsafe_allow_html=True)
    codes = list(LANGS)
    with st.container(key="langcard"):
        choice = st.radio("Language",codes,index=codes.index(ss.lang),
                          format_func=lambda c:f"**{LANGS[c][0]}**",key="language",label_visibility="collapsed")
    if choice != ss.lang:
        ss.lang = choice
        st.rerun()
    if st.button(tr("continue"),type="primary",key="btn_continue",width="stretch"):
        go("login")
    demo_button()
    st.caption(tr("later"))


def demo_button():
    with st.container(key="demobox"):
        st.button(tr("demo"),key="demo",icon=":material/auto_graph:",on_click=start_demo,width="stretch")
        st.markdown('<div class="mini-center">'+tr("demo_info")+'</div>',unsafe_allow_html=True)


def question(n, text, hint=None):
    st.markdown(f'<div class="q">{n}. {text}</div>', unsafe_allow_html=True)
    if hint:
        st.markdown(f'<div class="hint">{hint}</div>', unsafe_allow_html=True)


def radio_q(key, keys, labels, horizontal=False, on_change=None):
    names = dict(zip(keys, labels))
    st.radio(key, keys, index=None, format_func=names.get, key=key,
             horizontal=horizontal, label_visibility="collapsed", on_change=on_change)


def ms_form(t):
    """注册时填写的多发性硬化症信息（只填一次，不同于每天的 Registre）"""
    st.markdown(f'<div class="sec-title">{t["ms_title"]}</div><div class="sub">{t["ms_sub"]}</div>',
                unsafe_allow_html=True)
    with st.container(key="mscard"):
        question(1, t["ms_q1"])
        radio_q("ms_type", MS_TYPE_KEYS, t["ms_type_opts"])

        question(2, t["ms_q2"])
        radio_q("ms_impact", MS_IMPACT_KEYS, t["ms_impact_opts"])

        question(3, t["ms_q3"])
        radio_q("ms_edss", MS_EDSS_KEYS, t["ms_edss_opts"])
        if ss.get("ms_edss") == "yes":  # 选"知道"后才出现 EDSS 数值
            st.markdown(f'<div class="hint">{t["ms_edss_hint"]}</div>', unsafe_allow_html=True)
            st.slider("ms_edss_val", 0.0, 10.0, 0.0, step=0.5, format="%.1f",
                      key="ms_edss_val", label_visibility="collapsed")

        question(4, t["ms_q4"])
        radio_q("ms_active", MS_ACTIVE_KEYS, t["ms_active_opts"])


def page_auth(mode):
    t = T[ss.lang]
    if st.button(t["back_lang"], key="back_lang"):  # 返回选择语言
        go("lang")
    topbar("02 / 03" if mode == "login" else "03 / 03")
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

    if mode == "register":
        ms_form(t)
        city_name = st.selectbox(tr("town"),list(meteo.CITIES),key="initial_city")
        st.caption(tr("place_note"))
    st.caption(tr("privacy"))
    if ss.msg:
        st.error(ss.msg)
    if mode=="login":
        if st.button(t["login"],type="primary",key="btn_login",width="stretch"):
            if not email.strip() or not pwd:
                ss.msg = t["err_empty"]
                st.rerun()
            if "db" not in ss:
                ss.db = Diary()
            lang = ss.db.login(email,pwd)
            if not lang:
                ss.msg = t["err_login"]
                st.rerun()
            ss.user = email.strip().lower()
            ss.lang = lang
            go("home")
        if st.button(t["register"],key="btn_to_register",width="stretch"):
            go("register")
        demo_button()
    else:
        if st.button(t["register"],type="primary",key="btn_register",width="stretch"):
            if not email.strip() or not pwd or not pwd2:
                ss.msg = t["err_empty"]
            elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email.strip()):
                ss.msg = tr("mailerror")
            elif len(pwd)<6:
                ss.msg = t["err_short"]
            elif pwd!=pwd2:
                ss.msg = t["err_match"]
            elif not all(ss.get(f"ms_{k}") for k in ("type","impact","edss","active")):
                ss.msg = t["err_ms"]
            else:
                if "db" not in ss:
                    ss.db = Diary()
                profile = dict(type=ss.ms_type,impact=ss.ms_impact,active=ss.ms_active,
                               edss_value=ss.get("ms_edss_val") if ss.ms_edss=="yes" else None)
                if ss.db.register(email,pwd,ss.lang,profile,city_name):
                    ss.user = email.strip().lower()
                    go("home")
                ss.msg = t["err_exists"]
            st.rerun()
        if st.button(t["back"],key="btn_to_login"):
            go("login")


def mark_dirty():
    ss.saved = False
    ss.err = None


def symptom_changed():
    mark_dirty()
    selected = list(ss.get("symptoms") or [])
    if "none" in selected and len(selected)>1:
        if "none" in ss.get("prev_symptoms",[]):
            selected.remove("none")
        else:
            selected = ["none"]
        ss.symptoms = selected
    ss.prev_symptoms = selected.copy()


def weather_for(day):
    old = ss.db.prediction(ss.user,day+timedelta(days=1))
    if ss.is_demo:
        if old:
            return old["weather"]
        info = demo.simulate("DEMO","demo",4357,"rrms",n=1,first=day)[0]
        return demo.dummy_weather(info,day)
    place = ss.db.profile(ss.user)["place"]
    fresh = meteo.forecast(place,day)
    if (fresh["source"]=="offline" and old and old["weather"]["place"]==place["name"]
        and old["weather"]["source"]=="open-meteo"):
        return old["weather"]
    return fresh


def save_record():
    d = today()
    if ss.get("loaded_day")!=d:
        ss.err = tr("day_error")
        return
    for i,k in enumerate(("sleep",*RATINGS),start=1):
        if ss.get(k) is None:
            ss.err = tr("required_log",item=i)
            return
    symptoms = list(ss.get("symptoms") or [])
    levels = {k:ss.get("sev_"+k) if k!="fatigue" else ss.fatigue
              for k in symptoms if k!="none"}
    if any(v is None for v in levels.values()):
        ss.err = tr("intensity_missing")
        return
    ss.err = None
    record = dict(sleep=ss.sleep,quality=ss.quality,fatigue=ss.fatigue,
                  stress=ss.stress,activity=ss.activity,symptoms=symptoms,
                  symptom_severity=levels,notes=(ss.get("notes") or "").strip())
    try:
        w = weather_for(d)
        if d != today():
            ss.err = tr("day_error")
            return
        ss.db.save(ss.user,d,record,w,stamp=d.isoformat()+"T18:00:00" if ss.is_demo else None)
    except (sqlite3.Error,ValueError):
        ss.err = tr("save_error")
        return
    ss.saved = True
    ss.pop("draft",None)
    ss.page = "prediccio"
    ss.just_saved = True


def log_keys():
    return ["sleep",*RATINGS,"notes","symptoms"]+["sev_"+k for k in SYMPTOM_KEYS[1:-1]]


def restore(d):
    if ss.get("loaded_day")==d and "quality" in ss:
        return
    current = ss.db.entry(ss.user,d)
    for key in log_keys():
        ss.pop(key,None)
    ss.loaded_day = d
    ss.old_values = {}
    ss.prev_symptoms = []
    ss.imported = bool(current and current["source_max"]==4)
    draft_day,draft = ss.pop("draft",(None,{}))
    if ss.imported:
        old = {k:current[k] for k in RATINGS}
        old.update({"sev_"+k:v for k,v in current["symptom_severity"].items()})
        ss.old_values = {k:v for k,v in old.items() if not float(v).is_integer()}
    if draft_day==d:
        ss.update(draft)
        ss.prev_symptoms = list(draft.get("symptoms") or [])
        ss.saved = False
        return
    ss.saved = bool(current)
    if current:
        ss.sleep,ss.notes = current["sleep"],current["notes"]
        ss.symptoms = current["symptoms"].copy()
        ss.prev_symptoms = current["symptoms"].copy()
        for k in RATINGS:
            if k not in ss.old_values:
                ss[k] = int(current[k])
        for k,v in current["symptom_severity"].items():
            if k!="fatigue" and "sev_"+k not in ss.old_values:
                ss["sev_"+k] = int(v)


def rating(key, title, left, right, number=None):
    """La primera posición sin contestar queda separada de las once puntuaciones."""
    value = ss.get(key)
    score = f"{value}/{MAX}" if value is not None else "—"
    if key in ss.old_values and value is None:
        score = tr("old_number")+" "+num(ss.old_values[key])
    prefix = f"{number}. " if number else ""
    with st.container(key="rate_"+key):
        st.markdown(f'<div class="scale-title"><span>{prefix}{escape(title)}</span>'
                    f'<b>{score}</b></div>',unsafe_allow_html=True)
        st.select_slider(title,options=[None,*LEVELS],key=key,
                         format_func=lambda value: "—" if value is None else str(value),
                         label_visibility="collapsed",on_change=mark_dirty,width="stretch")
        st.markdown(f'<div class="scale"><span class="unset-mark">—</span><span>0 · {tr(left)}</span>'
                    f'<span>{MAX} · {tr(right)}</span></div>',unsafe_allow_html=True)


def page_log():
    t = T[ss.lang]
    restore(today())
    topbar()
    count = sum(ss.get(k) is not None for k in ("sleep",*RATINGS))
    tag = t["chip_saved"] if ss.saved else tr("pending_count",n=count)
    place = ss.db.profile(ss.user)["place"]["name"]
    source = tr("demo_weather") if ss.is_demo else "Open-Meteo"
    if ss.is_demo and ss.saved:
        last = ss.db.prediction(ss.user,today()+timedelta(days=1))
        if last and last["weather"]["source"]=="open-meteo":
            source = "Open-Meteo"
    st.markdown(
        f'<div class="greetcard"><div class="gtop"><span>{date_label(ss.lang)}</span>'
        f'<span class="chip">{tag}</span></div><div class="gmsg">{GREETING[ss.lang]}</div>'
        f'<div class="reg-place">{escape(place)} · {source}</div>'
        f'<div class="dm-meter"><div style="width:{count*20}%"></div></div></div>',
        unsafe_allow_html=True)
    if ss.imported:
        st.info(tr("scale_old")+" "+tr("confirm_old"))
    elif not ss.saved and ss.db.prediction(ss.user,today()):
        st.caption(tr("pending_today"))
    with st.container(key="regcard"):
        question(1,t["q1"])
        names = dict(zip(SLEEP_KEYS,t["sleep_opts"]))
        st.segmented_control(t["q1"],SLEEP_KEYS,selection_mode="single",format_func=names.get,
                             key="sleep",label_visibility="collapsed",on_change=mark_dirty,width="stretch")
        st.markdown('<div class="score-instruction">'+tr("sub_log")+'</div>',unsafe_allow_html=True)
        rating("quality",t["q2"],"poor","excellent",2)
        rating("fatigue",t["q3"],"low","high",3)
        rating("stress",t["q4"],"low","high_stress",4)
        rating("activity",t["q5"],"no_activity","intense",5)
    with st.container(key="symcard"):
        question(6,t["q6"],hint=tr("secondary_log"))
        labels = dict(zip(SYMPTOM_KEYS,t["symptom_opts"]))
        st.pills(t["q6"],SYMPTOM_KEYS,selection_mode="multi",format_func=labels.get,key="symptoms",
                 label_visibility="collapsed",on_change=symptom_changed,wrap=True)
        for k in ss.symptoms:
            if k=="fatigue":
                st.caption(tr("fatigue_same"))
            elif k!="none":
                rating("sev_"+k,labels[k],"low","high")
    with st.expander(t["q7"],expanded=bool(ss.get("notes"))):
        st.text_area(t["q7"],max_chars=3000,placeholder=t["notes_ph"],key="notes",
                     label_visibility="collapsed",on_change=mark_dirty)
    if ss.err:
        st.warning(ss.err)
    st.button(tr("save_see")+"  →",type="primary",key="btn_save",on_click=save_record,width="stretch")
    bottom_nav(active=0)
