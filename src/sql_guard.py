"""Validação do SQL gerado pela IA antes de ir para o banco.

O prompt pede só SELECT, mas um modelo de linguagem pode ser enganado (prompt
injection) ou simplesmente errar. Por isso o SQL é analisado de verdade, com um
parser, e só passa se:

- for exatamente um comando;
- esse comando for uma consulta (SELECT, inclusive com UNION/WITH);
- não houver nenhum comando de escrita ou DDL escondido em subconsultas;
- ler apenas tabelas permitidas.

Consultas sem LIMIT, ou com LIMIT acima do teto, recebem LIMIT_MAXIMO.
"""

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

TABELAS_PERMITIDAS = frozenset({"alimentos"})
LIMIT_MAXIMO = 100

# Qualquer um destes nós, em qualquer lugar da árvore, reprova a consulta.
NOS_PROIBIDOS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Create,
    exp.Drop,
    exp.Alter,
    exp.Command,  # comandos que o parser não conhece, ex.: GRANT, SET, CALL
    exp.Into,  # SELECT ... INTO OUTFILE / INTO tabela
)


class SQLNaoPermitido(ValueError):
    """O SQL gerado não passou na validação."""


def validar_sql(sql: str) -> str:
    """Valida o SQL e devolve a versão normalizada, com LIMIT garantido."""
    try:
        comandos = [c for c in sqlglot.parse(sql, read="mysql") if c is not None]
    except ParseError as erro:
        raise SQLNaoPermitido(f"SQL inválido: {erro}") from erro

    if len(comandos) != 1:
        raise SQLNaoPermitido("Apenas um comando por vez é permitido.")

    consulta = comandos[0]

    if not isinstance(consulta, exp.Query):
        raise SQLNaoPermitido("Apenas consultas SELECT são permitidas.")

    for no in consulta.walk():
        if isinstance(no, NOS_PROIBIDOS):
            raise SQLNaoPermitido(f"Operação não permitida: {type(no).__name__}.")

    # Nomes definidos em WITH não são tabelas reais.
    ctes = {cte.alias_or_name.lower() for cte in consulta.find_all(exp.CTE)}
    tabelas = {t.name.lower() for t in consulta.find_all(exp.Table)} - ctes
    proibidas = tabelas - TABELAS_PERMITIDAS
    if proibidas:
        raise SQLNaoPermitido(f"Tabela não permitida: {', '.join(sorted(proibidas))}.")

    consulta = _aplicar_limite(consulta)
    return consulta.sql(dialect="mysql")


def _aplicar_limite(consulta: exp.Query) -> exp.Query:
    limite = consulta.args.get("limit")
    if limite is None:
        return consulta.limit(LIMIT_MAXIMO)

    valor = limite.expression
    if isinstance(valor, exp.Literal) and valor.is_int and int(valor.this) <= LIMIT_MAXIMO:
        return consulta
    return consulta.limit(LIMIT_MAXIMO)
