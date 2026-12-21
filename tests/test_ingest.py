"""Testes da extração: rodam sem rede, com respostas da API montadas à mão."""

import pytest

from ingest import extrair_calorias, extrair_campos


def nutriente(nome, valor, unidade="G"):
    return {"nutrientName": nome, "value": valor, "unitName": unidade}


def alimento(descricao="Apple, raw", nutrientes=None, categoria="Fruits"):
    return {
        "description": descricao,
        "foodCategory": categoria,
        "foodNutrients": nutrientes if nutrientes is not None else [],
    }


class TestExtrairCalorias:
    def test_prefere_kcal_quando_kj_vem_depois(self):
        # Era o bug: o kJ, vindo por último, sobrescrevia o kcal.
        nutrientes = [nutriente("Energy", 52, "KCAL"), nutriente("Energy", 218, "kJ")]
        assert extrair_calorias(nutrientes) == 52

    def test_prefere_kcal_quando_kj_vem_antes(self):
        nutrientes = [nutriente("Energy", 218, "kJ"), nutriente("Energy", 52, "KCAL")]
        assert extrair_calorias(nutrientes) == 52

    def test_converte_kj_quando_nao_ha_kcal(self):
        assert extrair_calorias([nutriente("Energy", 418.4, "kJ")]) == pytest.approx(100.0)

    def test_sem_energia_devolve_none(self):
        assert extrair_calorias([nutriente("Protein", 1.0)]) is None


class TestExtrairCampos:
    def test_mapeia_nutrientes_para_colunas_do_banco(self):
        dados = extrair_campos(
            [
                alimento(
                    nutrientes=[
                        nutriente("Energy", 52, "KCAL"),
                        nutriente("Energy", 218, "kJ"),
                        nutriente("Protein", 0.3),
                        nutriente("Sodium, Na", 1, "MG"),
                    ]
                )
            ]
        )

        assert len(dados) == 1
        registro = dados[0]
        assert registro["nome"] == "Apple, raw"
        assert registro["categoria"] == "Fruits"
        assert registro["calorias_100g"] == 52
        assert registro["proteinas_100g"] == 0.3
        assert registro["sodio_100g"] == 1
        assert registro["fibras_100g"] is None

    def test_ignora_alimento_sem_nome(self):
        assert extrair_campos([alimento(descricao="   ", nutrientes=[nutriente("Protein", 1)])]) == []

    def test_ignora_alimento_sem_nenhum_nutriente(self):
        assert extrair_campos([alimento(nutrientes=[])]) == []

    def test_remove_espacos_do_nome(self):
        dados = extrair_campos([alimento(descricao="  Banana  ", nutrientes=[nutriente("Protein", 1)])])
        assert dados[0]["nome"] == "Banana"
