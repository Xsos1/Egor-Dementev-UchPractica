import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "db" / "tropa.db"
SCHEMA_PATH = BASE_DIR / "db" / "schema.sql"
CSV_DIR = BASE_DIR / "data" / "csv"


def get_or_create(cursor, table, name):
    """Вспомогательная функция: ищет ID по названию, если нет — создает."""
    cursor.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute(f"INSERT INTO {table} (name) VALUES (?)", (name,))
    return cursor.lastrowid


def build_database():
    # 1. Удаляем старую БД, если она есть, и создаем новую
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")  # Включаем проверку внешних ключей
    cursor = conn.cursor()

    # 2. Применяем схему из schema.sql
    print("Применение схемы базы данных...")
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        cursor.executescript(f.read())

    # 3. Загружаем Роли (из users.csv)
    print("Загрузка ролей...")
    users_df = pd.read_csv(CSV_DIR / "users.csv")
    for role in users_df["role_name"].dropna().unique():
        get_or_create(cursor, "roles", role)

    # 4. Загружаем Пользователей (users)
    print("Загрузка пользователей...")
    for _, row in users_df.iterrows():
        cursor.execute("SELECT id FROM roles WHERE name = ?", (row["role_name"],))
        role_id = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO users (last_name, first_name, middle_name, login, role_id) VALUES (?, ?, ?, ?, ?)",
            (row["last_name"], row["first_name"], row["middle_name"], row["login"], role_id)
        )

    # 5. Загружаем Товары (products, категории, подкатегории, материалы, производители)
    print("Загрузка каталога товаров...")
    products_df = pd.read_csv(CSV_DIR / "products.csv")

    # Заменяем NaN на пустые строки для текстовых полей, чтобы не было ошибок
    products_df = products_df.fillna("")

    for _, row in products_df.iterrows():
        cat_id = get_or_create(cursor, "categories", row["category_name"])

        # Подкатегория привязана к категории
        cursor.execute("SELECT id FROM subcategories WHERE name = ? AND category_id = ?",
                       (row["subcategory_name"], cat_id))
        subcat_row = cursor.fetchone()
        if subcat_row:
            subcat_id = subcat_row[0]
        else:
            cursor.execute("INSERT INTO subcategories (name, category_id) VALUES (?, ?)",
                           (row["subcategory_name"], cat_id))
            subcat_id = cursor.lastrowid

        man_id = get_or_create(cursor, "manufacturers", row["manufacturer_name"])
        mat_id = get_or_create(cursor, "materials", row["material_name"])

        cursor.execute(
            """INSERT INTO products (article, name, description, image_path, base_price, category_id, subcategory_id, manufacturer_id, material_id) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (row["article"], row["product_name"], row["description"], row["image_path"], row["base_price"], cat_id,
             subcat_id, man_id, mat_id)
        )

    # 6. Загружаем Исполнения (variants)
    print("Загрузка вариантов исполнений...")
    variants_df = pd.read_csv(CSV_DIR / "variants.csv")
    for variant in variants_df["variant_name"].dropna().unique():
        cursor.execute("INSERT INTO variants (name) VALUES (?)", (variant,))

    # 7. Загружаем остатки (product_variants)
    print("Загрузка остатков (модель + исполнение)...")
    stock_df = pd.read_csv(CSV_DIR / "stock_items.csv")
    for _, row in stock_df.iterrows():
        # Находим ID товара по имени
        cursor.execute("SELECT id FROM products WHERE name = ?", (row["product_name"],))
        prod_id = cursor.fetchone()[0]
        # Находим ID исполнения по имени
        cursor.execute("SELECT id FROM variants WHERE name = ?", (row["variant_name"],))
        var_id = cursor.fetchone()[0]

        cursor.execute(
            "INSERT INTO product_variants (product_id, variant_id, stock_qty) VALUES (?, ?, ?)",
            (prod_id, var_id, row["stock_quantity"])
        )

    # 8. Загружаем Клиентов (customers) и Заказы (orders)
    print("Загрузка клиентов и заказов...")
    orders_df = pd.read_csv(CSV_DIR / "orders.csv")
    orders_df = orders_df.fillna("")

    # Собираем уникальных клиентов
    unique_customers = orders_df["customer_full_name"].unique()
    customer_ids = {}
    for full_name in unique_customers:
        parts = str(full_name).split()
        last_name = parts[0] if len(parts) > 0 else ""
        first_name = parts[1] if len(parts) > 1 else ""
        middle_name = parts[2] if len(parts) > 2 else ""

        cursor.execute(
            "INSERT INTO customers (last_name, first_name, middle_name) VALUES (?, ?, ?)",
            (last_name, first_name, middle_name)
        )
        customer_ids[full_name] = cursor.lastrowid

    # Загружаем заказы (группируем по номеру заказа, так как в CSV одна строка = одна позиция)
    grouped = orders_df.groupby("order_number")
    for order_num, group in grouped:
        first_row = group.iloc[0]
        cust_id = customer_ids[first_row["customer_full_name"]]
        order_date = str(first_row["order_date"]).split()[0]  # Берем только дату (YYYY-MM-DD)

        cursor.execute(
            "INSERT INTO orders (order_number, order_date, customer_id) VALUES (?, ?, ?)",
            (order_num, order_date, cust_id)
        )
        order_id = cursor.lastrowid

        # 9. Загружаем позиции заказа (order_items)
        for _, item in group.iterrows():
            # Находим product_variant_id по названию товара и названию исполнения
            cursor.execute(
                """SELECT pv.id FROM product_variants pv
                   JOIN products p ON pv.product_id = p.id
                   JOIN variants v ON pv.variant_id = v.id
                   WHERE p.name = ? AND v.name = ?""",
                (item["product_name"], item["variant_name"])
            )
            pv_row = cursor.fetchone()
            if pv_row:
                pv_id = pv_row[0]
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_variant_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
                    (order_id, pv_id, item["quantity"], item["unit_price"])
                )
            else:
                print(f"ВНИМАНИЕ: Не найдено исполнение для товара {item['product_name']} ({item['variant_name']})")

    conn.commit()
    conn.close()
    print("База данных успешно создана и заполнена!")


if __name__ == "__main__":
    build_database()