FROM python:3.11-slim

# mysqlclient needs the MySQL client headers and a compiler
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir flask pymongo mysqlclient

WORKDIR /app
