import unittest

from jogador.baralho import novo_baralho, embaralhar_deterministico, novo_nonce, hash_compromisso
from jogador.jogo import EstadoUNO, pode_jogar


class TestBaralho(unittest.TestCase):
    def test_baralho_tem_108_cartas(self):
        deck = novo_baralho()
        self.assertEqual(len(deck), 108)

    def test_embaralhamento_deterministico(self):
        deck = novo_baralho()
        a = embaralhar_deterministico(deck, "seed")
        b = embaralhar_deterministico(deck, "seed")
        self.assertEqual(a, b)
        self.assertNotEqual(a, deck)

    def test_compromisso_hash(self):
        nonce = novo_nonce()
        self.assertEqual(hash_compromisso(nonce), hash_compromisso(nonce))
        self.assertEqual(len(hash_compromisso(nonce)), 64)


class TestRegras(unittest.TestCase):
    def test_cor_ou_valor(self):
        topo = {"cor": "azul", "valor": "5"}
        self.assertTrue(pode_jogar({"cor": "azul", "valor": "8"}, topo))
        self.assertTrue(pode_jogar({"cor": "verde", "valor": "5"}, topo))
        self.assertFalse(pode_jogar({"cor": "verde", "valor": "9"}, topo))

    def test_turno_avanca(self):
        estado = EstadoUNO(["ana", "bia"], "seed")
        estado.topo = {"cor": "azul", "valor": "1"}
        estado.hands["ana"] = [{"cor": "azul", "valor": "2"},
                               {"cor": "verde", "valor": "7"}]
        ok, _ = estado.aplicar("ana", "PLAY_CARD", {"cor": "azul", "valor": "2"})
        self.assertTrue(ok)
        self.assertEqual(estado.turno, 1)

    def test_fora_de_turno_rejeita(self):
        estado = EstadoUNO(["ana", "bia"], "seed")
        estado.topo = {"cor": "azul", "valor": "1"}
        estado.hands["ana"] = [{"cor": "azul", "valor": "2"}]
        ok, motivo = estado.aplicar("bia", "PLAY_CARD", {"cor": "azul", "valor": "2"})
        self.assertFalse(ok)
        self.assertIn("turno", motivo)

    def test_draw_avanca(self):
        estado = EstadoUNO(["ana", "bia"], "seed")
        antes = len(estado.hands["ana"])
        ok, _ = estado.aplicar("ana", "DRAW_CARD")
        self.assertTrue(ok)
        self.assertEqual(len(estado.hands["ana"]), antes + 1)
        self.assertEqual(estado.turno, 1)


if __name__ == "__main__":
    unittest.main()
