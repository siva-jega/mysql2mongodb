"""Exercise the Flask endpoint using an in-memory MongoDB and a fake MySQL result."""

from unittest.mock import Mock

import mongomock

from app import main


def setup_databases(monkeypatch):
    source = Mock()
    rows = source.store_result.return_value.fetch_row
    rows.return_value = (
        {"salary_id": b"1", "name": "Renée".encode(), "salary": b"10.00"},
        {"salary_id": b"2", "name": b"Sam", "salary": None},
    )
    monkeypatch.setattr(main.mysqlclient, "connect", Mock(return_value=source))
    target = mongomock.MongoClient()
    monkeypatch.setattr(main, "MongoClient", Mock(return_value=target))
    return source, rows, target[main.MONGO_DB].employees


def test_repeat_updates_without_duplicates(monkeypatch):
    source, rows, collection = setup_databases(monkeypatch)
    client = main.app.test_client()
    assert client.get("/migrate").text == "Migration done for 2 rows"
    rows.return_value[0]["salary"] = b"30.00"
    assert client.get("/migrate").status_code == 200
    assert source.close.call_count == 2
    assert set(main.mysqlclient.connect.call_args.kwargs) == {
        "host", "port", "user", "password", "database", "charset",
    }
    assert collection.count_documents({}) == 2
    assert collection.find_one({"_id": "salary:1"}) == {"_id": "salary:1", "name": "Renée", "salary": "30.00"}
    assert collection.find_one({"_id": "salary:2"})["salary"] is None


def test_source_error_closes_connection(monkeypatch):
    source, _, collection = setup_databases(monkeypatch)
    source.query.side_effect = RuntimeError("internal failure")
    result = main.app.test_client().get("/migrate")
    assert result.status_code == 503 and "internal failure" not in result.text
    source.close.assert_called_once()
    assert collection.count_documents({}) == 0


def test_target_error_is_retryable(monkeypatch):
    setup_databases(monkeypatch)
    main.MongoClient.side_effect = RuntimeError("temporary failure")
    result = main.app.test_client().get("/migrate")
    assert result.status_code == 503 and "temporary failure" not in result.text
