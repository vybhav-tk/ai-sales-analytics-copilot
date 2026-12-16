from app.database import check_database_connection


def test_reader_database_connection():
    result = check_database_connection()

    assert result["database_name"] == "sales_copilot"
    assert result["database_user"] == "copilot_reader"
    assert result["transaction_read_only"] == "on"
    assert result["statement_timeout"] == "5s"