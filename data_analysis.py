import os
import urllib.request
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

CHARTS_DIR = "charts"
os.makedirs(CHARTS_DIR, exist_ok=True)

# Собираем ссылку по частям, чтобы ничего не обрезалось
HOST = ".".join(["raw", "githubusercontent", "com"])
PATH = "/".join(["mwaskom", "seaborn-data", "master", "penguins.csv"])
DATA_URL = f"https://{HOST}/{PATH}"
LOCAL_CSV = "penguins.csv"


def load_data():
    # Скачиваем таблицу, если ее еще нет в папке проекта
    if not os.path.exists(LOCAL_CSV):
        print("Загружаем датасет...")
        try:
            urllib.request.urlretrieve(DATA_URL, LOCAL_CSV)
        except Exception as err:
            raise RuntimeError(f"Не удалось скачать датасет: {err}")
    return pd.read_csv(LOCAL_CSV)


def clean_and_prepare(df):
    print("\n1. Первичный анализ и очистка данных")
    print(f"Исходный размер таблицы: {df.shape[0]} строк, {df.shape[1]} столбцов")
    print("\nКоличество пропусков по столбцам:")
    print(df.isnull().sum())

    # Убираем дубликаты и строки с пустыми ячейками
    df = df.drop_duplicates().dropna().copy()
    print(f"\nРазмер после очистки: {df.shape[0]} строк")

    # Считаем индекс формы клюва (длина / глубина) через NumPy
    bill_len = df["bill_length_mm"].to_numpy()
    bill_depth = df["bill_depth_mm"].to_numpy()
    df["bill_ratio"] = np.round(bill_len / bill_depth, 2)

    # Делим пингвинов на две группы по массе тела
    df["weight_group"] = np.where(
        df["body_mass_g"] > 4200,
        "Крупные (> 4200 г)",
        "Средние (<= 4200 г)",
    )
    return df


def test_hypothesis(df):
    print("\n2. Описательная статистика (Pandas)")
    cols = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
    print(df[cols].describe().round(2))

    # Проверяем корреляцию между длиной ласт и массой тела
    corr = df["flipper_length_mm"].corr(df["body_mass_g"])
    print("\n3. Проверка статистической гипотезы")
    print("H0: длина ласт не влияет на массу тела пингвина (корреляция ~ 0).")
    print("H1: между длиной ласт и массой тела есть сильная положительная связь.")
    print(f"Коэффициент корреляции Пирсона: {corr:.3f}")

    if corr > 0.7:
        print("Результат: гипотеза H0 отвергается, H1 подтверждена (сильная прямая связь).")
    else:
        print("Результат: связь умеренная или слабая.")

    print("\nСредние показатели по видам:")
    summary = (
        df.groupby("species")[["flipper_length_mm", "body_mass_g", "bill_ratio"]]
        .mean()
        .round(2)
    )
    print(summary)


def make_plots(df):
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"

    # 1. Гистограмма распределения массы тела
    plt.figure(figsize=(8, 5))
    plt.hist(df["body_mass_g"], bins=18, color="#3b82f6", edgecolor="black", alpha=0.8)
    mean_mass = df["body_mass_g"].mean()
    plt.axvline(
        mean_mass,
        color="#ef4444",
        linestyle="--",
        linewidth=1.5,
        label=f"Средняя масса: {mean_mass:.0f} г",
    )
    plt.title("Распределение массы тела пингвинов")
    plt.xlabel("Масса тела (г)")
    plt.ylabel("Количество особей")
    plt.legend()
    plt.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "hist_body_mass.png"), dpi=150)
    plt.close()

    # 2. Диаграмма рассеяния (длина ласт vs масса тела) + линия тренда
    plt.figure(figsize=(8, 5))
    x = df["flipper_length_mm"].to_numpy()
    y = df["body_mass_g"].to_numpy()
    plt.scatter(x, y, alpha=0.6, color="#10b981", label="Наблюдения")

    k, b = np.polyfit(x, y, 1)
    plt.plot(
        x,
        k * x + b,
        color="#ef4444",
        linewidth=2,
        label=f"Линия тренда (y = {k:.1f}x {b:+.0f})",
    )
    plt.title("Зависимость массы тела от длины ласт")
    plt.xlabel("Длина ласт (мм)")
    plt.ylabel("Масса тела (г)")
    plt.legend()
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "scatter_flipper_mass.png"), dpi=150)
    plt.close()

    # 3. Столбчатая диаграмма параметров клюва по видам
    species_means = df.groupby("species")[["bill_length_mm", "bill_depth_mm"]].mean()
    species_names = species_means.index.tolist()
    x_pos = np.arange(len(species_names))
    width = 0.35

    plt.figure(figsize=(8, 5))
    plt.bar(
        x_pos - width / 2,
        species_means["bill_length_mm"],
        width,
        label="Длина клюва (мм)",
        color="#6366f1",
    )
    plt.bar(
        x_pos + width / 2,
        species_means["bill_depth_mm"],
        width,
        label="Глубина клюва (мм)",
        color="#f59e0b",
    )
    plt.title("Средние размеры клюва по видам пингвинов")
    plt.xticks(x_pos, species_names)
    plt.ylabel("Миллиметры (мм)")
    plt.legend()
    plt.grid(axis="y", linestyle=":", alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "bar_species_beak.png"), dpi=150)
    plt.close()

    print(f"\nГотово! Все 3 графика сохранены в папку '{CHARTS_DIR}/'.")


if __name__ == "__main__":
    raw_data = load_data()
    clean_data = clean_and_prepare(raw_data)
    test_hypothesis(clean_data)
    make_plots(clean_data)
