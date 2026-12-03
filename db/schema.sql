PRAGMA foreign_keys = ON;

CREATE TABLE roles (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE users (
    id          INTEGER PRIMARY KEY,
    last_name   TEXT NOT NULL,
    first_name  TEXT NOT NULL,
    middle_name TEXT NOT NULL,
    login       TEXT NOT NULL UNIQUE,
    role_id     INTEGER NOT NULL REFERENCES roles(id)
);

CREATE TABLE customers (
    id          INTEGER PRIMARY KEY,
    last_name   TEXT NOT NULL,
    first_name  TEXT NOT NULL,
    middle_name TEXT NOT NULL
);

CREATE TABLE categories (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE subcategories (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    UNIQUE(name, category_id)
);

CREATE TABLE manufacturers (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE materials (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE products (
    id              INTEGER PRIMARY KEY,
    article         TEXT NOT NULL UNIQUE,
    name            TEXT NOT NULL UNIQUE,
    description     TEXT,
    image_path      TEXT,
    base_price      NUMERIC(10,2) NOT NULL CHECK (base_price >= 0),
    category_id     INTEGER NOT NULL REFERENCES categories(id),
    subcategory_id  INTEGER NOT NULL REFERENCES subcategories(id),
    manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id),
    material_id     INTEGER NOT NULL REFERENCES materials(id)
);

CREATE TABLE variants (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE product_variants (
    id         INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    variant_id INTEGER NOT NULL REFERENCES variants(id),
    stock_qty  INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    UNIQUE(product_id, variant_id)
);

CREATE TABLE orders (
    id           INTEGER PRIMARY KEY,
    order_number INTEGER NOT NULL UNIQUE,
    order_date   TEXT NOT NULL,           -- ISO 'YYYY-MM-DD'
    customer_id  INTEGER NOT NULL REFERENCES customers(id),
    user_id      INTEGER REFERENCES users(id)   -- кто оформил (сотрудник)
);

CREATE TABLE order_items (
    id                 INTEGER PRIMARY KEY,
    order_id           INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_variant_id INTEGER NOT NULL REFERENCES product_variants(id),
    quantity           INTEGER NOT NULL CHECK (quantity > 0),
    unit_price         NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0)
);