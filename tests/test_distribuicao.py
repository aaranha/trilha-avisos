"""Verificações de privacidade e de uso do terminal com dados inventados."""

import json
import subprocess
import sys
import unittest
from dataclasses import asdict

from trilha_avisos import Aviso, organizar


class Privacidade(unittest.TestCase):
    def test_argumento_extra_sem_eco(self):
        p = subprocess.run(
            [sys.executable, "-m", "trilha_avisos", "-", "ANEXO_FICTICIO.txt"],
            input=b"[]", capture_output=True,
        )
        self.assertEqual(p.returncode, 2)
        self.assertNotIn(b"ANEXO_FICTICIO", p.stderr + p.stdout)

    def test_metadados_fora_do_repr_e_do_resumo(self):
        item = Aviso.de_registro(dict(
            origem="DEMO", referencia="CASO_X", id_aviso="AVISO_X",
            instante="2025-04-02T10:15:00Z", tipo="exigencia",
            prazo_informado="2025-04-08",
        ))
        self.assertEqual(asdict(item)["referencia"], "CASO_X")
        saida = repr(item) + json.dumps(organizar([item]).resumo())
        for dado in ["CASO_X", "AVISO_X", "DEMO", "2025", "exigencia", "EXIGENCIA"]:
            self.assertNotIn(dado, saida)

    def test_tamanho_do_lote_no_terminal(self):
        limite = 8 * 1024 * 1024
        lote = b"[]".ljust(limite)
        for dados, codigo in [(lote, 0), (lote + b" ", 2)]:
            p = subprocess.run(
                [sys.executable, "-m", "trilha_avisos", "-"],
                input=dados, capture_output=True,
            )
            self.assertEqual(p.returncode, codigo)
            if codigo:
                self.assertFalse(p.stdout)
            else:
                self.assertEqual(json.loads(p.stdout)["recebidos"], 0)
