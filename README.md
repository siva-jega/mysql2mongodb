# mysql2mongodb

> **Archived learning project (2020).** Kept for reference; see my [current work](https://github.com/siva-jega).

A small Flask service that copies rows from MySQL into MongoDB. It joins `employee` and `salary` and inserts one document per row. Everything runs with Docker Compose.

## Run

```bash
docker compose up --build
```

MySQL loads [`sample.sql`](sample.sql) automatically the first time its volume is created (four employees with salaries). Then:

- <http://localhost:5000/> returns `Hello World!`
- <http://localhost:5000/migrate> copies the rows and returns `Migration done for 4 rows`

Each salary row gets a stable MongoDB ID. Repeating a migration updates the same documents and can resume a partially failed run. Documents produced by earlier versions with generated IDs are left untouched. Deleting a source row does not delete its copy.

Run the isolated tests with Python 3.11 and the MySQL client development headers installed.

~~~bash
python -m pip install flask pymongo mysqlclient mongomock pytest
python -m pytest -q
~~~

Check the result in MongoDB:

```bash
docker compose exec mongo mongosh migration_demo --eval "db.employees.find()"
```

Stop and remove everything, including data: `docker compose down -v`.

## Configuration

`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`, `MONGO_URL` and `MONGO_DB` are read from the environment. The defaults match `docker-compose.yml`. The passwords are local-only defaults.
