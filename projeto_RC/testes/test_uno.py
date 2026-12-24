import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace

from jogador.baralho import CORES, novo_baralho, embaralhar_deterministico
from jogador.cliente import ClienteUNO
from jogador.jogo import EstadoUNO, pode_jogar


class TesteBaralho(unittest.TestCase):
    def test_baralho_padrao(self):
        cartas = novo_baralho()
        self.assertEqual(len(cartas), 108)

        for cor in CORES:
            self.assertEqual(sum(c["cor"] == cor and c["valor"] == "0" for c in cartas), 1)
            for valor in ("1", "2", "3", "4", "5", "6", "7", "8", "9",
                          "skip", "reverse", "+2"):
                self.assertEqual(sum(c["cor"] == cor and c["valor"] == valor for c in cartas), 2)

    def test_embaralhamento_deterministico(self):
        cartas = novo_baralho()
        primeiro = embaralhar_deterministico(cartas, "semente")
        segundo = embaralhar_deterministico(cartas, "semente")
        self.assertEqual(primeiro, segundo)


class TesteRegras(unittest.TestCase):
    def test_carta_compativel_por_cor_ou_valor(self):
        topo = {"cor": "azul", "valor": "5"}
        self.assertTrue(pode_jogar({"cor": "azul", "valor": "skip"}, topo))
        self.assertTrue(pode_jogar({"cor": "verde", "valor": "5"}, topo))
        self.assertFalse(pode_jogar({"cor": "verde", "valor": "8"}, topo))
        self.assertTrue(pode_jogar({"cor": "preto", "valor": "wild"}, topo))

    def test_distribui_sete_cartas(self):
        estado = EstadoUNO(["A", "B", "C"], "seed")
        self.assertTrue(all(len(estado.hands[nome]) == 7 for nome in estado.jogadores))
        self.assertEqual(estado.seq, 0)

    def test_rejeita_jogada_fora_do_turno(self):
        estado = EstadoUNO(["A", "B"], "seed")
        ok, _ = estado.aplicar("B", "DRAW_CARD")
        self.assertFalse(ok)

    def test_compra_avanca_turno(self):
        estado = EstadoUNO(["A", "B"], "seed")
        ok, _ = estado.aplicar("A", "DRAW_CARD")
        self.assertTrue(ok)
        self.assertEqual(estado.seq, 1)
        self.assertEqual(estado.jogadores[estado.turno], "A")
        self.assertEqual(len(estado.hands["A"]), 8)
        ok, _ = estado.aplicar("A", "PASS_TURN")
        self.assertTrue(ok)
        self.assertEqual(estado.seq, 2)
        self.assertEqual(estado.jogadores[estado.turno], "B")

    def test_wild_exige_cor_e_aplica_cor_escolhida(self):
        estado = EstadoUNO(["A", "B"], "seed")
        carta = {"cor": "preto", "valor": "wild"}
        estado.hands["A"].append(carta)
        estado.topo = {"cor": "azul", "valor": "5"}
        ok, _ = estado.aplicar("A", "PLAY_CARD", carta)
        self.assertFalse(ok)
        ok, _ = estado.aplicar("A", "PLAY_CARD", carta, "verde")
        self.assertTrue(ok)
        self.assertEqual(estado.topo["cor"], "verde")

    def test_saida_remove_cartas_e_mantem_partida(self):
        estado = EstadoUNO(["A", "B", "C"], "seed")
        estado.turno = 1
        cartas_b = list(estado.hands["B"])
        ok = estado.remover_jogador("B")
        self.assertTrue(ok)
        self.assertNotIn("B", estado.jogadores)
        self.assertGreaterEqual(len(estado.discard), len(cartas_b))
        self.assertEqual(estado.jogadores[estado.turno], "C")

    def test_snapshot_preserva_monte_e_descarte_para_novo_coordenador(self):
        estado = EstadoUNO(["A", "B", "C"], "seed")
        estado.comprar("A")
        snapshot = estado.snapshot()
        self.assertEqual(snapshot["deck"], estado.deck)
        self.assertEqual(snapshot["discard"], estado.discard)
        self.assertEqual(snapshot["deck_count"], len(snapshot["deck"]))

    def test_novo_coordenador_consegue_continuar_apos_saida_do_host(self):
        origem = EstadoUNO(["A", "B", "C"], "seed")
        cartas_host = list(origem.hands["A"])
        snapshot = SimpleNamespace(**origem.snapshot())
        cliente = ClienteUNO()
        cliente.name = "B"
        cliente.host = "A"
        with redirect_stdout(StringIO()):
            cliente.aplicar_snapshot(snapshot)

        class RedeFalsa:
            def __init__(self):
                self.mensagens = []

            def broadcast(self, mensagem):
                self.mensagens.append(mensagem)

        cliente.p2p = RedeFalsa()
        with redirect_stdout(StringIO()):
            cliente.receber_p2p({
                "type": "PEER_DISCONNECTED",
                "sender": "A"
            })

        self.assertEqual(cliente.host, "B")
        self.assertTrue(all(carta in cliente.state.discard for carta in cartas_host))
        ok, _ = cliente.state.aplicar("B", "DRAW_CARD")
        self.assertTrue(ok)

    def test_duplicata_de_seq_e_acao(self):
        estado = EstadoUNO(["A", "B"], "seed")
        seq_inicial = estado.seq
        carta = estado.hands["A"][0]
        estado.topo = {"cor": carta["cor"], "valor": "x"}
        ok, _ = estado.aplicar("A", "PLAY_CARD", carta)
        self.assertTrue(ok)
        self.assertEqual(estado.seq, seq_inicial + 1)
        self.assertFalse(carta in estado.hands["A"])


if __name__ == "__main__":
    unittest.main()
