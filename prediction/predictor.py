"""
第 3 步：用训练好的模型预测明天，并说明"为什么"。

其他同学的界面只需要调用 predict_tomorrow(...) 这一个函数。
"""
import joblib
import pandas as pd
from train import FEATURES

# 中文名字，给界面显示用
NAMES = {
    "sleep_hours": "睡眠",
    "stress": "压力",
    "exercise_min": "运动",
    "temperature": "气温",
    "fatigue": "今天的疲劳",
}

model = joblib.load("models/fatigue_model.joblib")

# 一个"正常的一天"，用来做对比（和 synth_data.py 里的平均值一致）
NORMAL_DAY = {"sleep_hours": 7, "stress": 5, "exercise_min": 30,
              "temperature": 18, "fatigue": 5}


def _predict(day):
    """把一天的数据交给模型，返回预测的明天疲劳度（一个数字）"""
    table = pd.DataFrame([day], columns=FEATURES)  # 模型要的是表格格式
    return float(model.predict(table)[0])


def predict_tomorrow(today):
    """
    today 是一个字典，例如：
      {"sleep_hours": 5, "stress": 8, "exercise_min": 10,
       "temperature": 30, "fatigue": 6}
    返回：预测的明天疲劳度 + 最主要的 3 个原因
    """
    score = _predict(today)

    # 解释：假设某一项"恢复正常"，预测会降多少？降得越多 = 这一项越是原因
    effects = {}
    for name in FEATURES:
        what_if = dict(today)               # 复制一份今天的数据
        what_if[name] = NORMAL_DAY[name]    # 只把这一项改成"正常"
        effects[name] = score - _predict(what_if)

    # 只保留"确实在拉高疲劳"的项，从大到小排
    bad = [n for n in FEATURES if effects[n] > 0.1]
    bad.sort(key=lambda n: effects[n], reverse=True)

    return {
        "tomorrow_fatigue": round(score, 1),
        "top_reasons": [NAMES[n] for n in bad[:3]],
    }


if __name__ == "__main__":
    bad_day = {"sleep_hours": 5, "stress": 8, "exercise_min": 10,
               "temperature": 30, "fatigue": 6}
    good_day = {"sleep_hours": 8, "stress": 2, "exercise_min": 40,
                "temperature": 18, "fatigue": 3}
    print("糟糕的一天 ->", predict_tomorrow(bad_day))
    print("美好的一天 ->", predict_tomorrow(good_day))