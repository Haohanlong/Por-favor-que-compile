"""
第 2 步：训练模型。

任务：看"今天"的情况，预测"明天"的疲劳度。
模型：随机森林（Random Forest）= 很多棵决策树投票取平均。
"""
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error

# 模型用来做判断的"特征"（今天的 5 个数字）
FEATURES = ["sleep_hours", "stress", "exercise_min", "temperature", "fatigue"]


def train():
    df = pd.read_csv("data/laia_history.csv")

    # 目标 = 明天的疲劳度。shift(-1) 的意思是"把整列往上挪一行"
    df["tomorrow_fatigue"] = df["fatigue"].shift(-1)
    df = df.dropna()  # 最后一天没有"明天"，删掉

    X = df[FEATURES]            # 题目
    y = df["tomorrow_fatigue"]  # 答案

    # 80% 拿来学习，20% 拿来考试
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)  # 学习

    # 考试：平均差多少分？
    error = mean_absolute_error(y_test, model.predict(X_test))
    print(f"平均误差：{error:.2f} 分（满分 10 分）")

    joblib.dump(model, "models/fatigue_model.joblib")
    print("模型已保存 -> models/fatigue_model.joblib")


if __name__ == "__main__":
    train()