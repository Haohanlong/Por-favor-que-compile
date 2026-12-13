"""Textos de las nuevas pantallas en los cuatro idiomas del equipo."""
import streamlit as st

# ca | es | en | zh
COPY = """poor|Molt dolenta|Muy mala|Very poor|很差
excellent|Excel·lent|Excelente|Excellent|极好
no_activity|Cap activitat|Sin actividad|No activity|无活动
intense|Molt intensa|Muy intensa|Very intense|非常剧烈
low|Gens|Nada|None|无
high|Màxima|Máxima|Maximum|最高
high_stress|Màxim|Máximo|Maximum|最高
sub_log|Arrossega o toca la barra per triar de 0 a 10. «—» vol dir que encara no has respost.|Arrastra o toca la barra para elegir de 0 a 10. «—» indica que falta responder.|Drag or tap the bar to choose from 0 to 10. “—” means unanswered.|拖动或轻点滑条选择 0 到 10 分。“—”表示尚未作答。
required_log|Et falta respondre l’apartat {item}.|Te falta responder el apartado {item}.|Please complete item {item}.|请完成第 {item} 项。
intensity_missing|Tria la intensitat de cada símptoma marcat.|Elige la intensidad de cada síntoma marcado.|Choose the intensity of each selected symptom.|请选择每个已选症状的强度。
fatigue_same|Fem servir la fatiga de la pregunta 3.|Usamos la fatiga de la pregunta 3.|We use the fatigue level from question 3.|使用第 3 题的疲劳评分。
secondary_log|Opcional · Pots triar més d’un símptoma.|Opcional · Puedes elegir varios síntomas.|Optional · Choose all that apply.|选填 · 可多选。
scale_old|Valor anterior convertit a 0–10. La previsió original es conserva.|Valor anterior convertido a 0–10. Se conserva la previsión original.|Previous value converted to 0–10. The original forecast is preserved.|旧数据已转换为 0 至 10 分，原预测保留。
confirm_old|En editar, tria un enter per als valors amb decimals.|Al editar, elige un entero para los valores con decimales.|When editing, choose whole numbers for fractional ratings.|编辑时请将小数评分重新选为整数。
old_number|Abans|Antes|Previous|原评分
pending_count|{n} de 5 respostes|{n} de 5 respuestas|{n} of 5 answers|已填 {n}/5
view_list|Taula del període|Tabla del periodo|Period table|期间明细
period_avg|Mitjana registrada|Media registrada|Recorded average|记录均值
unit|punts|puntos|points|分
direction|Canvi des d’ahir|Cambio desde ayer|Change since yesterday|较昨日变化
language|Tria l’idioma|Elige el idioma|Choose a language|选择语言
start|Comença|Empezar|Start|开始
later|Pots canviar-lo des del teu perfil.|Puedes cambiarlo en tu perfil.|You can change it in your profile.|你可以在个人设置中更改语言。
continue|Continua|Continuar|Continue|继续
demo|Explora la demo|Explorar la demo|Explore the demo|体验演示
demo_info|21 dies ficticis · Sense compte|21 días ficticios · Sin cuenta|21 simulated days · No account needed|21 天模拟记录 · 无需注册
demo_tag|Demo · Dades fictícies|Demo · Datos ficticios|Demo · Simulated data|演示 · 模拟数据
demo_next|Simula el dia següent|Simular el día siguiente|Simulate next day|模拟下一天
demo_note|Pots activar Open-Meteo a Predicció per al dia real.|Puedes activar Open-Meteo en Predicción para el día real.|You can enable Open-Meteo in Forecast for the real date.|实际日期可在预测页启用 Open-Meteo。
live|Utilitza Open-Meteo per a Barcelona|Usar Open-Meteo para Barcelona|Use Open-Meteo for Barcelona|使用巴塞罗那实时天气
reason|Què influeix en el càlcul?|¿Qué influye en el cálculo?|What affects this estimate?|哪些因素影响预测？
explain|Canvi de la fatiga estimada si només substituïm aquest valor. És una simulació, sense relació causal demostrada.|Cambio de la fatiga estimada al sustituir solo ese valor. Es una simulación sin relación causal demostrada.|Change in estimated fatigue when replacing only this value. This simulation does not establish cause and effect.|仅替换此值时预测疲劳的变化。模拟结果不能证明因果关系。
privacy|Prototip local. Utilitza dades fictícies.|Prototipo local. Usa datos ficticios.|Local prototype. Use fictional data.|本地原型，请使用虚构数据。
logout|Tanca la sessió|Cerrar sesión|Sign out|退出登录
profile|Perfil|Perfil|Profile|个人设置
town|Municipi|Municipio|Town or city|城市
search|Cerca un altre municipi|Buscar otro municipio|Find another town|搜索其他城市
find|Cerca|Buscar|Search|搜索
notfound|No hi ha resultats. Prova un altre nom.|Sin resultados. Prueba otro nombre.|No results. Try another name.|无结果，请尝试其他名称。
apierror|No s’ha pogut connectar. Torna-ho a provar.|No se ha podido conectar. Vuelve a intentarlo.|Connection failed. Please try again.|连接失败，请重试。
place_note|Open-Meteo rep el municipi que cerques o les seves coordenades. Horari de Madrid.|Open-Meteo recibe el municipio que buscas o sus coordenadas. Horario de Madrid.|Open-Meteo receives the town you search for or its coordinates. Madrid time.|Open-Meteo 仅接收城市名或坐标。使用马德里时间。
apply|Desa els canvis|Guardar cambios|Save changes|保存
type|Tipus d’EM|Tipo de EM|MS type|多发性硬化类型
mailerror|Comprova el correu electrònic.|Revisa el correo electrónico.|Check your email address.|请检查邮箱地址。
save_error|No s’ha pogut desar. Revisa el registre i torna-ho a provar.|No se pudo guardar. Revisa el registro y vuelve a intentarlo.|Could not save. Check the entry and try again.|保存失败，请检查后重试。
day_error|Ha canviat el dia. Revisa les dades d’avui.|Ha cambiado el día. Revisa los datos de hoy.|It is a new day. Check today's entry.|日期已变，请核对今天的记录。
forecast_sub|Una estimació per preparar el teu dia.|Una estimación para preparar tu día.|An estimate to help you plan your day.|为明天做准备。
history_sub|Compara el que vam preveure amb el que has anotat.|Compara lo que previmos con lo que anotaste.|Compare your forecasts with your daily entries.|对比预测和每日记录。
forecast|Previsió|Previsión|Forecast|预测
actual|Registre|Registro|Recorded|实测
diff|Diferència|Diferencia|Difference|差值
fatigue|Fatiga|Fatiga|Fatigue|疲劳
peak|Intensitat dels símptomes|Intensidad de los síntomas|Symptom intensity|症状强度
peak_note|Intensitat màxima entre els símptomes marcats. Si no respons, el dia queda sense comparar per a aquesta mesura.|Intensidad máxima entre los síntomas marcados. Si no respondes, ese día queda sin comparar para esta medida.|The highest severity you selected. A skipped answer is excluded from this comparison.|取已选症状中的最高强度，跳过时该项不参与对比。
sleep|Hores de son|Horas de sueño|Hours of sleep|睡眠时长
quality|Qualitat del son|Calidad del sueño|Sleep quality|睡眠质量
stress|Estrès|Estrés|Stress|压力
activity|Activitat física|Actividad física|Physical activity|体力活动
symptoms|Símptomes|Síntomas|Symptoms|症状
notes|Notes|Notas|Notes|备注
unknown|Sense resposta|Sin respuesta|Not answered|未填写
today|Avui|Hoy|Today|今天
tomorrow|Demà|Mañana|Tomorrow|明天
issued|Emesa el {day}|Emitida el {day}|Issued on {day}|生成于 {day}
pending|Pendent de registre|Pendiente de registro|Waiting for entry|待记录
skipped|Sense registre|Sin registro|No entry|无记录
first|Sense previsió prèvia|Sin previsión previa|No prior forecast|无历史预测
cta|Fes el registre d’avui|Registrar el día de hoy|Log today|填写今天的记录
open_history|Compara a Dades|Comparar en Datos|Compare in Data|查看对比
empty|Desa el registre d’avui per veure la primera previsió. Demà podràs comparar-la amb com et trobis.|Guarda el registro de hoy para ver la primera previsión. Mañana podrás compararla con cómo te encuentres.|Save today's entry for your first forecast. Tomorrow you can compare it with how you feel.|保存今天的记录后即可查看预测，明天可对比实际情况。
needtoday|Desa el registre d’avui per obtenir la previsió de demà.|Guarda el registro de hoy para obtener la previsión de mañana.|Save today's entry for tomorrow's forecast.|先完成今天的记录，即可查看明天的预测。
medical|Model entrenat amb dades sintètiques. No detecta brots ni pseudobrots i no serveix per prendre decisions mèdiques.|Modelo entrenado con datos sintéticos. No detecta brotes ni pseudobrotes y no sirve para tomar decisiones médicas.|Trained on synthetic data. This does not detect relapses or pseudo-relapses and must not guide medical decisions.|模型基于模拟数据，无法识别复发或假性复发，不能用于医疗决策。
weather|El temps de demà|El tiempo de mañana|Tomorrow’s weather|明日天气
max|Màxima|Máxima|High|最高温
min|Mínima|Mínima|Low|最低温
change|Canvi de màxima|Cambio de máxima|Change in high|最高温变化
humidity|Humitat mitjana|Humedad media|Mean humidity|平均湿度
rain|Prob. de pluja|Prob. de lluvia|Rain chance|降水概率
offline|Sense previsió meteorològica. Hem utilitzat valors de referència per fer el càlcul.|Sin previsión meteorológica. Usamos valores de referencia para el cálculo.|Weather unavailable. The calculation uses reference values.|天气暂不可用，计算使用参考值。
retry|Actualitza el temps i recalcula|Actualizar el tiempo y recalcular|Refresh weather and recalculate|刷新天气并重新计算
demo_weather|Temps simulat|Tiempo simulado|Simulated weather|模拟天气
adapt|Com s’adapta a tu?|¿Cómo se adapta a ti?|How does it adapt to you?|如何个性化？
pooled|Model general|Modelo general|General model|通用模型
model|Model|Modelo|Model|模型
personal|Ajust personal|Ajuste personal|Personal adjustment|个性化调整
learning|Cada cop que compares una previsió amb el registre del dia, el model ajusta les estimacions següents només per a tu.|Cuando hay una previsión y un registro para la misma fecha, el modelo ajusta las próximas estimaciones solo para ti.|When a forecast and an entry match on the same date, the model adjusts future estimates for you only.|同一天有预测和记录后，模型将根据差值调整你之后的预测。
matches|Comparacions|Comparaciones|Comparisons|对比次数
base|Base|Base|Base|基础
final|Ajustada|Ajustada|Adjusted|调整后
window|Període|Periodo|Period|时间范围
week|7 dies|7 días|7 days|7 天
month|30 dies|30 días|30 days|30 天
all|Tot|Todo|All|全部
date|Data|Fecha|Date|日期
trend|Evolució|Evolución|Trend|变化趋势
mae|Error mitjà absolut|Error medio absoluto|Mean absolute error|平均绝对误差
mae_hint|En punts sobre 10. Com més a prop de zero, més s’assembla la previsió al registre.|En puntos sobre 10. Cuanto más cerca de cero, más se parece la previsión al registro.|In points out of 10. Closer to zero means the forecast was closer to your entry.|满分 10 分，数值越接近零代表预测越接近记录。
none_yet|Quan hi hagi dos dies seguits podràs veure el primer error.|Con dos días seguidos podrás ver el primer error.|Log two days in a row to see the first difference.|连续记录两天后可查看首次误差。
daily|Dia a dia|Día a día|Daily history|每日详情
select|Tria una data|Elige una fecha|Select date|选择日期
detail|El teu registre|Tu registro|Your entry|你的记录
for_day|Temps previst per a aquest dia|Tiempo previsto para este día|Weather forecast for this day|当天天气预测
signed|Diferència = registre − previsió|Diferencia = registro − previsión|Difference = recorded − forecast|差值 = 记录 − 预测
export|Descarrega tot el diari · CSV|Descargar diario completo · CSV|Download full diary · CSV|下载完整记录 · CSV
export_note|Inclou les notes personals. Desa el fitxer en un lloc privat.|Incluye las notas personales. Guarda el archivo en un lugar privado.|Includes personal notes. Keep the file private.|包含个人备注，请妥善保管。
try|Prova altres valors|Probar otros valores|Try other values|模拟其他数值
try_info|Simulació sense desar. No afecta el teu historial ni l’aprenentatge.|Simulación sin guardar. No afecta al historial ni al aprendizaje.|Unsaved simulation. Does not affect history or learning.|此模拟不会保存，也不影响学习和记录。
save_see|Desa i mira la previsió|Guardar y ver previsión|Save and view forecast|保存并查看预测
edit|Edita el registre|Editar el registro|Edit entry|修改记录
pending_today|Avui hi ha una previsió per comparar.|Hoy tienes una previsión para comparar.|There is a forecast to compare today.|今天有预测可对比。
""".strip()
LOCALES = ("ca","es","en","zh")
STRINGS = {}
for line in COPY.splitlines():
    key,*values = line.split("|")
    assert len(values)==4 and key not in STRINGS
    STRINGS[key] = dict(zip(LOCALES,values))


def tr(key, **params):
    return STRINGS[key][st.session_state.lang].format(**params)
