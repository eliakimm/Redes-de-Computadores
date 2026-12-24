from .baralho import CORES, novo_baralho, embaralhar_deterministico


def pode_jogar(carta, topo):
    if carta["cor"] == "preto":
        return True
    return carta["cor"] == topo["cor"] or carta["valor"] == topo["valor"]


class EstadoUNO:
    def __init__(self, jogadores, seed):
        self.jogadores = list(jogadores)
        self.hands = {nome: [] for nome in jogadores}
        self.deck = embaralhar_deterministico(novo_baralho(), seed)
        self.discard = []
        self.turno = 0
        self.direcao = 1
        self.seq = 0
        self.vencedor = None
        for _ in range(7):
            for nome in jogadores:
                if self.deck:
                    self.hands[nome].append(self.deck.pop())
        while self.deck:
            carta = self.deck.pop()
            if carta["valor"] in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9"):
                self.discard.append(carta)
                break
            self.discard.append(carta)
        self.topo = self.discard[-1] if self.discard else None

    def snapshot(self):
        return {
            "seq": self.seq,
            "jogadores": self.jogadores,
            "hands": self.hands,
            "deck": self.deck,
            "discard": self.discard,
            "topo": self.topo,
            "turno": self.turno,
            "direcao": self.direcao,
            "vencedor": self.vencedor,
            "deck_count": len(self.deck),
            "discard_count": len(self.discard),
        }

    def comprar(self, nome):
        if not self.deck:
            if len(self.discard) > 1:
                self.deck = list(reversed(self.discard[:-1]))
                self.discard = [self.discard[-1]]
        if self.deck:
            self.hands[nome].append(self.deck.pop())
            return True
        return False

    def remover_jogador(self, nome):
        if nome not in self.jogadores:
            return False
        indice = self.jogadores.index(nome)
        turno_antigo = self.turno
        cartas = self.hands.pop(nome, [])
        self.discard.extend(cartas)
        self.jogadores.remove(nome)
        self.seq += 1

        if len(self.jogadores) == 1:
            self.vencedor = self.jogadores[0]
            self.turno = 0
            return True

        if indice < turno_antigo:
            self.turno = turno_antigo - 1
        elif indice == turno_antigo:
            if self.direcao >= 0:
                self.turno = indice % len(self.jogadores)
            else:
                self.turno = (indice - 1) % len(self.jogadores)
        self.turno %= len(self.jogadores)
        return True

    def avancar(self, passos=1):
        self.turno = (self.turno + passos * self.direcao) % len(self.jogadores)

    def aplicar(self, nome, tipo, carta=None, chosen_color=None):
        if nome not in self.jogadores:
            return False, "Jogador desconhecido"
        if self.vencedor:
            return False, "Partida encerrada"
        if nome != self.jogadores[self.turno]:
            return False, "Não é o seu turno"

        if tipo == "DRAW_CARD":
            if not self.comprar(nome):
                return False, "Deck vazio"
            self.seq += 1
            return True, "Carta comprada; jogue-a ou passe"

        if tipo == "PASS_TURN":
            self.seq += 1
            self.avancar()
            return True, "Turno passado"

        if tipo != "PLAY_CARD" or not isinstance(carta, dict):
            return False, "Ação inválida"
        if carta not in self.hands[nome]:
            return False, "Carta não pertence ao jogador"
        if not pode_jogar(carta, self.topo):
            return False, "Carta incompatível"

        if carta["cor"] == "preto":
            if chosen_color not in CORES:
                return False, "Escolha uma cor"
            carta_jogada = dict(carta)
            carta_jogada["cor"] = chosen_color
        else:
            carta_jogada = dict(carta)

        self.hands[nome].remove(carta)
        self.discard.append(carta_jogada)
        self.topo = carta_jogada
        self.seq += 1
        if not self.hands[nome]:
            self.vencedor = nome
            return True, "{} venceu".format(nome)

        if carta["valor"] == "skip":
            self.avancar(2)
        elif carta["valor"] == "reverse":
            self.direcao *= -1
            if len(self.jogadores) == 2:
                self.avancar(2)
            else:
                self.avancar(1)
        elif carta["valor"] == "+2":
            alvo = (self.turno + self.direcao) % len(self.jogadores)
            nome_alvo = self.jogadores[alvo]
            self.comprar(nome_alvo)
            self.comprar(nome_alvo)
            self.avancar(2)
        elif carta["valor"] == "+4":
            alvo = (self.turno + self.direcao) % len(self.jogadores)
            nome_alvo = self.jogadores[alvo]
            for _ in range(4):
                self.comprar(nome_alvo)
            self.avancar(2)
        else:
            self.avancar()
        return True, "Carta jogada"
