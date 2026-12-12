"""
适配器：把队友问卷（app.py）存下来的"一天记录"，翻译成我们模型需要的 5 个数字。

为什么需要它？
  问卷里睡眠是"选项"（少于5小时 / 5-6小时 ...），运动也是"选项"，
  而我们的模型吃的是"具体数字"。所以中间要有一个翻译。
"""

# 每个选项，用一个"代表数字"来代替（取这个区间的中间值）
SLEEP_HOURS = {"lt5": 4.0, "5_6": 5.5, "7_8": 7.5, "gt8": 9.0}
ACTIVITY_MIN = {"none": 0, "light": 15, "moderate": 30, "vigorous": 50}


def record_to_today(record, temperature=20):
    """
    record：问卷保存的一天，例如
      {"sleep": "5_6", "fatigue": 7, "stress": 8, "activity": "light", ...}
    temperature：当天气温。问卷不问这一项，由天气那边提供；
                 暂时没有的话，先用 20 度当默认值。
    返回：模型要的字典（和 predict_tomorrow 的输入一样）
    """
    return {
        "sleep_hours": SLEEP_HOURS[record["sleep"]],
        "stress": record["stress"],
        "exercise_min": ACTIVITY_MIN[record["activity"]],
        "temperature": temperature,
        "fatigue": record["fatigue"],
    }