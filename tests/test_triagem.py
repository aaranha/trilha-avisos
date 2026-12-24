import json
import subprocess
import sys
import unittest
from datetime import UTC, date, datetime
from itertools import permutations
from pathlib import Path

from trilha_avisos import Aviso, Motivo, Tipo, ler_lote, organizar


def evento(chave="um", hora="10", **mudancas):
    dados = dict(origem="fonte", id_aviso=chave, referencia="caso_A",
                 instante=f"2025-01-15T{hora}:00:00-03:00", tipo="exigencia")
    return Aviso.de_registro(dados | mudancas)


class Triagem(unittest.TestCase):
    def test_vazio(self):
        self.assertEqual(organizar([]).resumo()["recebidos"], 0)

    def test_retorno_no_mesmo_dia_fora_de_ordem(self):
        a, b, c = evento(), evento("dois", "12", tipo="em_analise"), evento("tres", "15")
        h, = organizar([c, a, b]).historicos
        self.assertEqual(h.eventos, (a, b, c))
        self.assertEqual(h.ultimo, c)

    def test_reenvio_em_fuso_diferente(self):
        r = organizar([evento(), evento(instante="2025-01-15T13:00:00Z")])
        self.assertEqual(r.reenvios, 1)
        self.assertEqual(r.historicos[0].eventos, (evento(),))

    def test_dia_seguinte_em_utc(self):
        a = evento(hora="23")
        b = evento("dois", instante="2025-01-16T01:00:00Z")
        self.assertEqual(a.instante, datetime(2025, 1, 16, 2, tzinfo=UTC))
        self.assertEqual(organizar([a, b]).historicos[0].ultimo, a)

    def test_ids_distintos_preservados(self):
        r = organizar([evento(), evento("dois")])
        self.assertEqual(len(r.historicos[0].eventos), 2)
        self.assertEqual(r.revisoes[0].motivo, Motivo.POSSIVEL_DUPLICATA)
        self.assertIsNone(r.historicos[0].ultimo)

    def test_eventos_simultaneos_sem_escolha_arbitraria(self):
        r = organizar([evento(), evento("dois", tipo="em_analise")])
        self.assertEqual(r.revisoes[0].motivo, Motivo.SIMULTANEOS)
        self.assertIsNone(r.historicos[0].ultimo)

    def test_empate_anterior_ao_ultimo(self):
        fim = evento("tres", "15")
        r = organizar([evento(), evento("dois"), fim])
        self.assertEqual(r.historicos[0].ultimo, fim)
        self.assertEqual(len(r.revisoes), 1)

    def test_empate_misto(self):
        r = organizar([evento(), evento("dois"), evento("tres", tipo="outro")])
        self.assertEqual({m.motivo for m in r.revisoes},
                         {Motivo.SIMULTANEOS, Motivo.POSSIVEL_DUPLICATA})
        self.assertEqual(r.resumo()["recebidos"], 3)

    def test_conflito_retido_inclusive_se_ha_reenvio(self):
        r = organizar([evento(), evento(referencia="caso_B"), evento()])
        self.assertEqual(r.historicos, ())
        self.assertEqual(r.revisoes[0].motivo, Motivo.CONFLITO_DE_ID)
        self.assertEqual(r.resumo()["retidos"], 2)
        self.assertEqual(r.reenvios, 1)

    def test_conflito_por_prazo(self):
        r = organizar([evento(), evento(prazo_informado="2025-02-03")])
        self.assertFalse(r.historicos)
        self.assertEqual(len(r.revisoes[0].avisos), 2)

    def test_sem_referencia(self):
        r = organizar([evento(referencia=None)])
        self.assertFalse(r.historicos)
        self.assertEqual(r.revisoes[0].motivo, Motivo.SEM_VINCULO)

    def test_origens_e_referencias_isoladas(self):
        r = organizar([evento(), evento(origem="outra"), evento("dois", referencia="B")])
        self.assertEqual(len(r.historicos), 3)
        self.assertFalse(r.revisoes)

    def test_sem_prazo_implicito(self):
        a, b = evento(prazo_informado="2025-04-01"), evento("dois", "14")
        self.assertEqual(a.prazo_informado, date(2025, 4, 1))
        self.assertIsNone(organizar([a, b]).historicos[0].ultimo.prazo_informado)

    def test_permutacoes(self):
        lote = [evento(), evento("dois"), evento("tres", "13"),
                evento("tres", "15"), evento(), evento("quatro", referencia=None)]
        esperado = organizar(lote)
        for p in permutations(lote):
            self.assertEqual(organizar(iter(p)), esperado)

    def test_reprocessamento(self):
        lote = [evento(), evento("dois", "14"), evento("tres", referencia=None)]
        a, b = organizar(lote), organizar(lote * 2)
        self.assertEqual(a.historicos, b.historicos)
        self.assertEqual(a.revisoes, b.revisoes)
        self.assertEqual(b.reenvios, 3)


class Contrato(unittest.TestCase):
    def test_rejeita_fusos_ausentes_e_horarios_invalidos(self):
        for valor in ["2025-01-01", "2025-01-01T15:00:00", "2025-01-01T15:00:00-00:00",
                      "2025-01-01T15:00:00+01:90", "2025-02-29T15:00:00Z", None]:
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                evento(instante=valor)

    def test_nao_aceita_dados_livres(self):
        for item in [{"nome": "exemplo"}, {"referencia": "a@b"}, {"id_aviso": ""},
                     {"origem": "a" * 81}, {"tipo": "inexistente"}, {"tipo": []},
                     {"prazo_informado": "2025-02-30"}, {"prazo_informado": ""}]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                evento(**item)

    def test_construtor_direto(self):
        with self.assertRaises(ValueError):
            Aviso("a", "b", datetime(2025, 2, 2), Tipo.OUTRO)
        with self.assertRaises(ValueError):
            Aviso("a", "b", evento().instante, Tipo.OUTRO, prazo_informado=evento().instante)

    def test_json_invalido_ou_ambiguo(self):
        for entrada in ['{}', '[', '[{"a":1,"a":2}]', '[null]', '[{}]']:
            with self.assertRaises(ValueError):
                ler_lote(entrada)

    def test_erro_sem_conteudo_e_sem_resultado_parcial(self):
        valido = dict(origem="fonte", id_aviso="x", tipo="outro", instante="2025-04-04T10:00:00Z")
        with self.assertRaisesRegex(ValueError, "Item 2") as erro:
            ler_lote(json.dumps([valido, valido | {"tipo": "VALOR_RESERVADO"}]))
        self.assertNotIn("VALOR_RESERVADO", str(erro.exception))

    def test_representacao_sem_identificadores(self):
        item = evento("NAO_EXIBIR", referencia="NAO_EXIBIR")
        for objeto in [item, organizar([item]), organizar([item]).resumo()]:
            self.assertNotIn("NAO_EXIBIR", repr(objeto))

    def test_exemplo(self):
        caminho = Path(__file__).resolve().parents[1] / "exemplos" / "avisos.json"
        resumo = organizar(ler_lote(caminho.read_text(encoding="utf-8"))).resumo()
        self.assertEqual([resumo[k] for k in ("recebidos", "eventos_no_historico",
                                             "historicos", "reenvios", "retidos")],
                         [6, 4, 2, 1, 1])

    def test_cli_nao_imprime_entrada(self):
        for entrada, codigo in [(b"[]", 0), (b"NAO_EXIBIR", 2), (b"\xff", 2)]:
            proc = subprocess.run([sys.executable, "-m", "trilha_avisos", "-"],
                                  input=entrada, capture_output=True)
            self.assertEqual(proc.returncode, codigo)
            self.assertNotIn(b"NAO_EXIBIR", proc.stdout + proc.stderr)
            if codigo:
                self.assertEqual(proc.stdout, b"")


if __name__ == "__main__":
    unittest.main()
