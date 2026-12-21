"""Testes da limpeza: a tradução é trocada por uma função local para não depender da rede."""

import pandas as pd
import pytest

import clean

NUTRIENTES = [
    "calorias_100g",
    "proteinas_100g",
    "gorduras_100g",
    "gordura_sat_100g",
    "carboidratos_100g",
    "acucar_100g",
    "sodio_100g",
    "fibras_100g",
]


@pytest.fixture(autouse=True)
def sem_traducao(monkeypatch):
    monkeypatch.setattr(clean, "traduzir_texto", lambda texto: f"pt:{texto}")


def linha(nome="Apple", calorias=50.0, **outros):
    valores = {col: 1.0 for col in NUTRIENTES}
    valores.update({"calorias_100g": calorias, **outros})
    return {"nome": nome, "categoria": " fruits ", "pais": " united states ", **valores}


def test_remove_linhas_sem_nome():
    df = pd.DataFrame([linha(nome="Apple"), linha(nome="  ")])
    assert len(clean.limpar_dados(df)) == 1


def test_remove_linhas_sem_nenhum_nutriente():
    vazia = linha(nome="Vazio", **{col: None for col in NUTRIENTES})
    df = pd.DataFrame([linha(), vazia])
    resultado = clean.limpar_dados(df)
    assert list(resultado["nome"]) == ["pt:Apple"]


def test_preenche_nulos_com_a_mediana():
    df = pd.DataFrame(
        [linha(nome="A", proteinas_100g=2.0), linha(nome="B", proteinas_100g=4.0), linha(nome="C", proteinas_100g=None)]
    )
    resultado = clean.limpar_dados(df)
    assert resultado.loc[resultado["nome"] == "pt:C", "proteinas_100g"].item() == 3.0


def test_remove_calorias_acima_de_1000():
    df = pd.DataFrame([linha(nome="Normal", calorias=900.0), linha(nome="Absurdo", calorias=1500.0)])
    assert list(clean.limpar_dados(df)["nome"]) == ["pt:Normal"]


def test_padroniza_e_traduz_textos():
    resultado = clean.limpar_dados(pd.DataFrame([linha()]))
    assert resultado["categoria"].item() == "pt:Fruits"
    assert resultado["pais"].item() == "United States"


def test_remove_coluna_inserido_em():
    df = pd.DataFrame([{**linha(), "inserido_em": "2026-01-01"}])
    assert "inserido_em" not in clean.limpar_dados(df).columns
