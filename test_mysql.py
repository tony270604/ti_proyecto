import pymysql

combos = [
    ("root",  "admin$"),
    ("root",  "Admin$"),
    ("root",  "admin$."),
    ("root",  "Admin$."),
    ("root",  "admin$1"),
    ("root",  "admin"),
    ("root",  "admin1"),
    ("root",  "mysql"),
    ("root",  "mysql$"),
    ("admin", "admin$"),
    ("admin", "admin"),
]

for user, pwd in combos:
    try:
        conn = pymysql.connect(host="localhost", port=3306,
                               user=user, password=pwd, charset="utf8mb4")
        print(f"✅ FUNCIONA  user={user!r}  password={pwd!r}")
        conn.close()
    except pymysql.err.OperationalError as e:
        print(f"❌  user={user!r}  password={pwd!r}  → {e.args[1]}")
