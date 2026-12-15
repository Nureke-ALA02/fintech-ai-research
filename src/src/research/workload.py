
import numpy as np


def analyze_productivity_data(input_size: int) -> dict:
    """
    Демонстрационная вычислительная задача для benchmark.

    Создаёт тестовые числовые значения и вычисляет
    агрегированные показатели. Это НЕ реальные данные
    исследования и НЕ доказательство гипотез H1/H2.
    """
    if input_size <= 0:
        raise ValueError("input_size must be greater than zero")

    values = np.arange(input_size, dtype=np.float64)

    ai_usage_frequency = values % 6
    productivity_score = 1 + (values % 5)
    efficiency_score = 1 + (values % 4)

    return {
        "records_processed": int(input_size),
        "mean_ai_usage_frequency": float(
            np.mean(ai_usage_frequency)
        ),
        "mean_productivity_score": float(
            np.mean(productivity_score)
        ),
        "mean_efficiency_score": float(
            np.mean(efficiency_score)
        ),
    }
