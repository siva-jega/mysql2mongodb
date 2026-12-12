import os

from flask import Flask
from MySQLdb import _mysql as mysqlclient
from pymongo import MongoClient

app = Flask(__name__)

MYSQL = dict(
    host=os.getenv("MYSQL_HOST", "mysql"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    passwd=os.getenv("MYSQL_PASSWORD", "password"),
    db=os.getenv("MYSQL_DB", "skills"),
)
MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongo:27017")
MONGO_DB = os.getenv("MONGO_DB", "migration_demo")


@app.route("/")
def hello():
    return "Hello World!"


@app.route("/migrate")
def migrate():
    # Connect per request so the app can start before MySQL is ready.
    try:
        mysqldb = mysqlclient.connect(**MYSQL)
        mysqldb.query("SELECT e.name, s.salary FROM employee e JOIN salary s ON e.id = s.employee_id")
        rows = mysqldb.store_result().fetch_row(maxrows=0, how=1)
        mysqldb.close()
    except Exception as err:
        return f"Could not read from MySQL: {err}", 503

    collection = MongoClient(MONGO_URL)[MONGO_DB].employees
    count = 0
    for row in rows:
        document = {k: v.decode("ascii") for k, v in row.items()}
        inserted_id = collection.insert_one(document).inserted_id
        app.logger.info("Inserted %s as %s", document, inserted_id)
        count += 1

    return f"Migration done for {count} rows"


if __name__ == "__main__":
    app.run()
