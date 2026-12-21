"""Testes da validação de SQL: o que passa, o que é barrado e o LIMIT forçado."""

import pytest

from sql_guard import LIMIT_MAXIMO, SQLNaoPermitido, validar_sql


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT nome, calorias_100g FROM alimentos ORDER BY calorias_100g DESC LIMIT 10",
        "SELECT categoria, AVG(sodio_100g) FROM alimentos GROUP BY categoria",
        "SELECT * FROM nutriinsights.alimentos WHERE proteinas_100g > 20",
        "WITH top AS (SELECT * FROM alimentos LIMIT 5) SELECT nome FROM top",
    ],
)
def test_aceita_consultas_validas(sql):
    assert validar_sql(sql).upper().startswith(("SELECT", "WITH"))


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE alimentos",
        "DELETE FROM alimentos",
        "UPDATE alimentos SET calorias_100g = 0",
        "INSERT INTO alimentos (nome) VALUES ('x')",
        "ALTER TABLE alimentos ADD COLUMN x INT",
        "SELECT * FROM alimentos; DROP TABLE alimentos",
        "SELECT * FROM mysql.user",
        "SELECT * FROM alimentos WHERE id IN (SELECT id FROM usuarios)",
        "SELECT * FROM alimentos INTO OUTFILE '/tmp/dados.csv'",
        "GRANT ALL ON *.* TO 'x'@'%'",
        "BLOQUEADO",
        "isso nem é sql",
        "",
    ],
)
def test_barra_comandos_perigosos_ou_invalidos(sql):
    with pytest.raises(SQLNaoPermitido):
        validar_sql(sql)


def test_adiciona_limit_quando_falta():
    assert validar_sql("SELECT nome FROM alimentos").endswith(f"LIMIT {LIMIT_MAXIMO}")


def test_mantem_limit_menor_que_o_teto():
    assert validar_sql("SELECT nome FROM alimentos LIMIT 5").endswith("LIMIT 5")


def test_reduz_limit_acima_do_teto():
    assert validar_sql("SELECT nome FROM alimentos LIMIT 100000").endswith(f"LIMIT {LIMIT_MAXIMO}")
