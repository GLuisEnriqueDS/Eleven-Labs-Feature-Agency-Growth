import sqlite3

DB_PATH = "db/customers.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.executescript("""
CREATE TABLE IF NOT EXISTS customer_policy (
    id              INTEGER PRIMARY KEY,
    name            TEXT,
    email           TEXT,
    phone           TEXT,
    agency_name     TEXT,
    policy_type     TEXT,
    zip_code        TEXT,
    state           TEXT,
    address         TEXT,
    annual_income   REAL,
    household_size  INTEGER,
    days_to_expire  INTEGER
);

CREATE TABLE IF NOT EXISTS customer_policy_updated (
    id              INTEGER PRIMARY KEY,
    name            TEXT,
    email           TEXT,
    phone           TEXT,
    agency_name     TEXT,
    policy_type     TEXT,
    zip_code        TEXT,
    state           TEXT,
    address         TEXT,
    annual_income   REAL,
    household_size  INTEGER,
    days_to_expire  INTEGER
);

CREATE TABLE IF NOT EXISTS call_log (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id    INTEGER,
    status         TEXT DEFAULT 'initiated',
    updated_fields TEXT,
    initiated_at   TEXT DEFAULT (datetime('now')),
    completed_at   TEXT,
    FOREIGN KEY (customer_id) REFERENCES customer_policy(id)
);
""")

sample_policies = [
    (1, "Juan Perez",  "juan.perez@example.com",  "8095551234",
     "Claro Insurance", "Auto",  "00926", "PR", "Calle Principal 123, San Juan",  45000.0, 3, 25),

    (2, "Maria Gomez", "maria.gomez@example.com", "8095555678",
     "Claro Insurance", "Salud", "00601", "PR", "Av. Independencia 45, Aguadilla", 38000.0, 2, 14),

    (3, "Carlos Diaz", "carlos.diaz@example.com", "8095559999",
     "Claro Insurance", "Hogar", "00680", "PR", "Calle Duarte 88, Mayaguez", 52000.0, 4, 30),

    (4, "Enrique Guerra", "lguerra@example.com", "+584126350242",
     "Claro Insurance", "Hogar", "00680", "PR", "Calle Duarte 88, Mayaguez", 52000.0, 4, 30),

    (5, "Ximena", "ximena@example.com", "+593995416174",
     "Claro Insurance", "ACA", "170516", "EC", "San Salvador E6-49 y Eloy Alfaro", 52000.0, 4, 30),

    (6, "Andres Jaramillo", "jaramillo@example.com", "+12262806001",
     "Claro Insurance", "ACA", "M5X 1A9", "CAN","100 King St W, Toronto, ON M5X 1A9", 52000.0, 3, 30),

    (7, "Manuel Velasquez", "mvelasquez@example.com", "+573026375782",
     "Claro Insurance", "Medicare", "110221", "CO","Calle 72 #10-34, Bogotá Cundinamarca", 52000.0, 4, 30),    
]

cur.executemany(
    "INSERT OR REPLACE INTO customer_policy VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
    sample_policies,
)

conn.commit()
conn.close()
print("BD inicializada: tablas 'customer_policy', 'customer_policy_updated' y 'call_log' creadas con datos de ejemplo.")
