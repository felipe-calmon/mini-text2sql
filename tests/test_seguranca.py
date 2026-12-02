"""Testes da validação de SQL (Princípio I da constituição, RF-003 e RF-004)."""
import pytest

from app.seguranca import validar_sql, SQLRecusado


@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM Artist",
    "select Name from Genre where GenreId = 1;",
    "WITH t AS (SELECT * FROM Track) SELECT COUNT(*) FROM t",
    "SELECT Name FROM Artist UNION SELECT Name FROM Genre",
    "SELECT a.Name FROM Artist a JOIN Album b ON a.ArtistId = b.ArtistId LIMIT 5",
])
def test_aceita_consultas_de_leitura(sql):
    assert validar_sql(sql).strip()


@pytest.mark.parametrize("sql", [
    "DELETE FROM Customer",
    "UPDATE Track SET UnitPrice = UnitPrice * 1.1",
    "INSERT INTO Artist (Name) VALUES ('x')",
    "DROP TABLE Artist",
    "CREATE TABLE x (a int)",
    "ALTER TABLE Artist ADD COLUMN x int",
    "ATTACH DATABASE 'outro.db' AS o",
    "PRAGMA writable_schema = 1",
    "SELECT 1; DROP TABLE Artist",
    "SELECT * FROM Artist; DELETE FROM Artist",
    "WITH x AS (SELECT 1) DELETE FROM Artist",
    "REPLACE INTO Artist (ArtistId, Name) VALUES (1, 'x')",
    "VACUUM",
    "",
    "   ",
    "isto não é sql",
    "SELECT 1 -- comentário\n; DROP TABLE Artist",
    "SELECT 1 /* ; */; DELETE FROM Customer",
    "/* só um comentário */",
])
def test_recusa_tudo_que_nao_for_uma_leitura(sql):
    with pytest.raises(SQLRecusado):
        validar_sql(sql)
