"""
第 4 步：一个简单的网页，负责"收到用户的信息 -> 预测"。

运行方法：  streamlit run demo_app.py
"""
import streamlit as st
from predictor import predict_tomorrow

# 页面标题
st.title("Demà, millor：明天的疲劳预测")
st.write("填写今天的情况，我们来预测明天会有多累。")

# 1) 收集用户输入：5 个滑块
sleep = st.slider("昨晚睡了几个小时？", 3.0, 10.0, 7.0, step=0.5)
stress = st.slider("今天的压力（1 = 很轻松，10 = 很大）", 1, 10, 5)
exercise = st.slider("今天运动了多少分钟？", 0, 60, 30)
temperature = st.slider("今天的气温（摄氏度）", 0, 40, 20)
fatigue = st.slider("今天的疲劳程度（0 = 精力充沛，10 = 非常累）", 0, 10, 5)

# 2) 点按钮后，把输入交给预测函数
if st.button("预测明天"):
    today = {
        "sleep_hours": sleep,
        "stress": stress,
        "exercise_min": exercise,
        "temperature": temperature,
        "fatigue": fatigue,
    }
    result = predict_tomorrow(today)
    score = result["tomorrow_fatigue"]

    # 3) 显示结果
    st.subheader(f"预测明天的疲劳：{score} / 10")

    if score >= 7:
        st.error("明天可能会很累，建议提前安排休息。")
    elif score >= 4:
        st.warning("明天疲劳程度中等，注意节奏。")
    else:
        st.success("明天状态应该不错！")

    # 4) 显示主要原因
    if result["top_reasons"]:
        st.write("主要原因：" + "、".join(result["top_reasons"]))
    else:
        st.write("今天的各项指标都比较正常，没有明显的拉高因素。")