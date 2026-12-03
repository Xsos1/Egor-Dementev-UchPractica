import pandas as pd
from pathlib import Path

# Определяем пути относительно расположения скрипта
BASE_DIR = Path(__file__).resolve().parent.parent
EXCEL_FILE = BASE_DIR / "data" / "result.xlsx"
OUTPUT_DIR = BASE_DIR / "data" / "csv"

# Создаем папку для CSV, если ее нет
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Словарь переименования колонок для соответствия snake_case (латиница)
RENAME_MAP = {
    "Номер заказа": "order_number",
    "Дата заказа": "order_date",
    "ФИО": "customer_full_name",
    "Категория": "category_name",
    "Наименование товара": "product_name",
    "Производитель": "manufacturer_name",
    "Исполнение": "variant_name",
    "Количество": "quantity",
    "Цена за единицу": "unit_price",
    "Артикул": "article",
    "Подкатегория": "subcategory_name",
    "Изображение": "image_path",
    "Описание": "description",
    "Материал": "material_name",
    "Цена": "base_price",
    "Фамилия": "last_name",
    "Имя": "first_name",
    "Отчество": "middle_name",
    "Логин": "login",
    "Роль": "role_name",
    "Количество доступное для заказа": "stock_quantity"
}


def process_excel():
    print(f"Чтение файла: {EXCEL_FILE}")

    # Читаем все листы из Excel
    xls = pd.ExcelFile(EXCEL_FILE)

    for sheet_name in xls.sheet_names:
        # Пропускаем лист "variants", так как он состоит из одного столбца без заголовка,
        # либо обработаем его отдельно
        if sheet_name == "variants":
            df = xls.parse(sheet_name)
            df.columns = ["variant_name"]  # Принудительно задаем имя колонки
        else:
            df = xls.parse(sheet_name)
            # Переименовываем колонки, если они есть в словаре, иначе переводим в нижний регистр
            df = df.rename(columns=RENAME_MAP)
            # Для оставшихся колонок делаем нижний регистр и заменяем пробелы
            df.columns = [str(c).lower().replace(" ", "_") for c in df.columns]

        # Сохраняем в CSV
        output_file = OUTPUT_DIR / f"{sheet_name}.csv"
        df.to_csv(output_file, index=False, encoding="utf-8")
        print(f"Сохранено: {output_file.name} ({len(df)} строк)")


if __name__ == "__main__":
    process_excel()
    print("Готово! Все CSV файлы созданы.")