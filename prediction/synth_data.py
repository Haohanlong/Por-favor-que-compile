"""
第 1 步：生成虚构病人 Laia 的历史数据（180 天）。

思路（非常简单）：
  每天随机生成：睡眠、压力、运动、气温
  然后用一个"公式"算出当天的疲劳度（0-10）
  睡得少、压力大、天气热 -> 更疲劳；运动适量 -> 更不疲劳
  最后加一点随机噪声，让数据看起来像真的
"""
import numpy as np
import pandas as pd


def make_data(days=180, seed=42):
    # seed 固定 = 每次生成的数据都一样，方便演示
    rng = np.random.default_rng(seed)

    # 1) 日期：从 days 天前到昨天
    dates = pd.date_range(end="2026-12-11", periods=days)

    # 2) 随机生成每天的"原因"
    sleep = rng.normal(7, 1.2, days).clip(3, 10)          # 睡眠小时，平均 7
    stress = rng.integers(1, 11, days)                    # 压力 1-10
    exercise = rng.integers(0, 61, days)                  # 运动分钟 0-60
    # 气温：用 sin 做出"夏热冬冷"的季节变化
    temp = 18 + 10 * np.sin(np.arange(days) / 58) + rng.normal(0, 2, days)

    # 3) 算疲劳度。关键规律：【昨天】的情况决定【今天】的疲劳
    #    （所以模型才有可能"看今天，预测明天"）
    fatigue = np.zeros(days)
    fatigue[0] = 5  # 第一天没有"昨天"，随便给 5
    for i in range(1, days):
        fatigue[i] = (
            5
            - 0.8 * (sleep[i - 1] - 7)           # 昨天多睡 1 小时，疲劳 -0.8
            + 0.4 * (stress[i - 1] - 5)          # 昨天压力高 1 点，疲劳 +0.4
            - 0.02 * exercise[i - 1]             # 昨天运动越多越好
            + 0.15 * max(temp[i - 1] - 20, 0)    # 超过 20 度更累（多发性硬化症常见）
            + 0.3 * (fatigue[i - 1] - 5)         # 疲劳会"拖尾"：昨天很累，今天也有点累
            + rng.normal(0, 0.5)                 # 随机噪声
        )
    fatigue = fatigue.clip(0, 10)  # 限制在 0-10

    # 4) 放进表格
    df = pd.DataFrame({
        "date": dates,
        "sleep_hours": sleep.round(1),
        "stress": stress,
        "exercise_min": exercise,
        "temperature": temp.round(1),
        "fatigue": fatigue.round(1),
    })
    return df


if __name__ == "__main__":
    df = make_data()
    df.to_csv("data/laia_history.csv", index=False)
    print("已生成", len(df), "天的数据 -> data/laia_history.csv")
    print(df.head())