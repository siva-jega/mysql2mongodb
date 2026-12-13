import os
from contextlib import closing

from flask import Flask
from MySQLdb import _mysql as mysqlclient
from pymongo import MongoClient

app = Flask(__name__)

MYSQL = dict(
    host=os.getenv("MYSQL_HOST", "mysql"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", "password"),
    database=os.getenv("MYSQL_DB", "skills"),
)
MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongo:27017")
MONGO_DB = os.getenv("MONGO_DB", "migration_demo")


@app.route("/")
def hello():
    return "Hello World!"


@app.route("/migrate")
def migrate():
    # The salary row is the stable identity, even if an employee has several records.
    try:
        with closing(mysqlclient.connect(**MYSQL, charset="utf8mb4")) as source:
            source.query(
                "SELECT s.id AS salary_id, e.name, s.salary FROM employee e "
                "JOIN salary s ON e.id = s.employee_id"
            )
            rows = source.store_result().fetch_row(maxrows=0, how=1)
    except Exception:
        app.logger.exception("MySQL read failed")
        return "Could not read from MySQL", 503

    try:
        with closing(MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)) as client:
            employees = client[MONGO_DB].employees
            for row in rows:
                key = f"salary:{int(row['salary_id'])}"
                doc = {k: v.decode("utf-8") if isinstance(v, bytes) else v
                       for k, v in row.items() if k != "salary_id"}
                employees.update_one({"_id": key}, {"$set": doc}, upsert=True)
    except Exception:
        app.logger.exception("MongoDB migration failed")
        return "Could not write to MongoDB", 503

    return f"Migration done for {len(rows)} rows"


if __name__ == "__main__":
    app.run()
