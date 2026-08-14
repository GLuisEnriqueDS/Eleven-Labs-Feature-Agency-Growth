import sqlite3

conn = sqlite3.connect("db/customers.db")
conn.execute("UPDATE customers SET phone=? WHERE id=?", ("+584126350242", 3))
conn.commit()
conn.close()
print("Teléfono actualizado.")
