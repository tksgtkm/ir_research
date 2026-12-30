import pytest

from ir_research import services


def test_check_reports_both_services_on_failure(monkeypatch, capsys):
    def unavailable():
        raise ConnectionRefusedError("offline")

    monkeypatch.setattr(services, "check_opensearch", unavailable)
    monkeypatch.setattr(services, "check_postgres", lambda: "16, pgvector 0.8")
    assert services.main() == 1
    captured = capsys.readouterr()
    assert "FAIL OpenSearch" in captured.err
    assert "OK PostgreSQL" in captured.out


@pytest.mark.integration
def test_opensearch():
    assert services.check_opensearch()


@pytest.mark.integration
def test_postgres_and_pgvector():
    assert "pgvector" in services.check_postgres()
