import socket
import threading
import sys
import hashlib
import os

try:
    from .protocolo import enviar, receber_linha
    from .p2p import RedeP2P
    from .baralho import novo_nonce, hash_compromisso, carta_texto
    from .jogo import EstadoUNO
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from jogador.protocolo import enviar, receber_linha
    from jogador.p2p import RedeP2P
    from jogador.baralho import novo_nonce, hash_compromisso, carta_texto
    from jogador.jogo import EstadoUNO

LOBBY_HOST = "127.0.0.1"
LOBBY_PORT = 2023


class ClienteUNO:
    def __init__(self):
        self.name = None
        self.p2p_port = None
        self.lobby = None
        self.lobby_file = None
        self.p2p = None
        self.peers = []
        self.game_id = None
        self.host = None
        self.state = None
        self.state_lock = threading.Lock()
        self.commits = {}
        self.reveals = {}
        self.nonce = None
        self.request_ids = set()
        self.finished = False

    def registrar(self):
        print("=== UNO P2P acadêmico ===")
        self.name = input("Nome: ").strip()
        self.p2p_port = int(input("Porta P2P local: ").strip())
        self.lobby = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.lobby.connect((LOBBY_HOST, LOBBY_PORT))
        self.lobby_file = self.lobby.makefile("r", encoding="utf-8")
        enviar(self.lobby, {"type": "REGISTER", "name": self.name, "port": self.p2p_port})
        resposta = receber_linha(self.lobby_file)
        if not resposta or resposta.get("type") != "REGISTER_OK":
            print("Registro recusado:", resposta)
            return False
        self.p2p = RedeP2P(self.name, self.p2p_port, self.receber_p2p)
        return True

    def iniciar(self):
        if not self.registrar():
            return
        try:
            while not self.finished:
                print("\n1 Criar partida | 2 Listar | 3 Entrar | 4 Iniciar (host) | 0 Sair")
                opcao = input("Opção: ").strip()
                if opcao == "1":
                    enviar(self.lobby, {"type": "CREATE_GAME"})
                    r = receber_linha(self.lobby_file)
                    print(r)
                    if r and r.get("type") == "GAME_CREATED":
                        self.game_id = r["game_id"]
                        self.host = self.name
                        self.peers = [{"name": self.name, "ip": "127.0.0.1", "port": self.p2p_port}]
                elif opcao == "2":
                    enviar(self.lobby, {"type": "LIST_GAMES"})
                    r = receber_linha(self.lobby_file)
                    print(r)
                elif opcao == "3":
                    gid = input("ID da partida: ").strip()
                    enviar(self.lobby, {"type": "JOIN_GAME", "game_id": gid})
                    r = receber_linha(self.lobby_file)
                    print(r)
                    if r and r.get("type") == "JOIN_OK":
                        self.game_id = gid
                        self.peers = r["players"]
                        self.host = self.peers[0]["name"]
                        self.p2p.conectar_todos(self.peers)
                        self.loop_jogo()
                elif opcao == "4":
                    if not self.game_id:
                        print("Crie uma partida primeiro.")
                        continue
                    enviar(self.lobby, {"type": "START_GAME", "game_id": self.game_id})
                    r = receber_linha(self.lobby_file)
                    print(r)
                    if r and r.get("type") == "START_ACCEPTED":
                        self.peers = r["players"]
                        self.host = self.name
                        self.p2p.conectar_todos(self.peers)
                        nomes = [p["name"] for p in self.peers]
                        self.p2p.broadcast({"type": "COMMIT_REQUEST", "game_id": self.game_id,
                                            "players": nomes})
                        self.iniciar_commit(nomes)
                        self.loop_jogo()
                elif opcao == "0":
                    break
        finally:
            self.p2p.fechar()
            self.lobby.close()

    def iniciar_commit(self, jogadores):
        self.nonce = novo_nonce()
        commit = hash_compromisso(self.nonce)
        self.commits[self.name] = commit
        self.p2p.broadcast({"type": "COMMIT", "sender": self.name, "commit": commit})

    def receber_p2p(self, msg):
        tipo = msg.get("type")
        sender = msg.get("sender")
        if tipo in ("PEER_DISCONNECTED", "PLAYER_DISCONNECTED"):
            desconectado = sender
            with self.state_lock:
                estado = self.state
                if not estado or desconectado not in estado.jogadores:
                    return
                antigo_coordenador = self.host
                removido = estado.remover_jogador(desconectado)
                if removido:
                    novo_coordenador = min(estado.jogadores)
                    self.host = novo_coordenador
                    print("[P2P] {} saiu da partida. Coordenador: {}".format(
                        desconectado, novo_coordenador))
                    if (desconectado != antigo_coordenador and self.name == antigo_coordenador) or (
                            desconectado == antigo_coordenador and self.name == novo_coordenador):
                        self.p2p.broadcast({"type": "STATE", "game_id": self.game_id,
                                            **estado.snapshot()})
                    self.imprimir_estado()
            return
        if tipo == "COMMIT_REQUEST":
            if self.nonce is None:
                self.iniciar_commit(msg.get("players", []))
        elif tipo == "COMMIT":
            if self.name == self.host:
                commit = msg.get("commit")
                if isinstance(commit, str) and sender:
                    self.commits[sender] = commit
                    if len(self.commits) == len(self.peers):
                        if self.nonce and hash_compromisso(self.nonce) == self.commits.get(self.name):
                            self.reveals[self.name] = self.nonce
                            self.p2p.broadcast({
                                "type": "REVEAL",
                                "sender": self.name,
                                "nonce": self.nonce
                            })
                        self.p2p.broadcast({"type": "REVEAL_REQUEST",
                                            "game_id": self.game_id})
        elif tipo == "REVEAL_REQUEST":
            if self.nonce:
                reveal = {"type": "REVEAL", "sender": self.name, "nonce": self.nonce}
                self.p2p.broadcast(reveal)
                if self.name == self.host:
                    if hash_compromisso(self.nonce) == self.commits.get(self.name):
                        self.reveals[self.name] = self.nonce
                    if len(self.reveals) == len(self.peers):
                        partes = []
                        for nome in sorted(self.peers_names()):
                            partes.append(self.commits.get(nome, "") + self.reveals.get(nome, ""))
                        seed = hashlib.sha256("".join(partes).encode("utf-8")).hexdigest()
                        self.state = EstadoUNO(self.peers_names(), seed)
                        self.p2p.broadcast({"type": "STATE", "game_id": self.game_id,
                                            **self.state.snapshot()})
                        self.imprimir_estado()
        elif tipo == "REVEAL":
            if self.name == self.host:
                nonce = msg.get("nonce")
                if sender and isinstance(nonce, str):
                    if hash_compromisso(nonce) == self.commits.get(sender):
                        self.reveals[sender] = nonce
                if len(self.reveals) == len(self.peers):
                    partes = []
                    for nome in sorted(self.peers_names()):
                        partes.append(self.commits.get(nome, "") + self.reveals.get(nome, ""))
                    seed = hashlib.sha256("".join(partes).encode("utf-8")).hexdigest()
                    self.state = EstadoUNO(self.peers_names(), seed)
                    self.p2p.broadcast({"type": "STATE", "game_id": self.game_id,
                                        **self.state.snapshot()})
                    self.imprimir_estado()
        elif tipo == "STATE":
            seq = msg.get("seq")
            if not isinstance(seq, int):
                return
            jogadores_snapshot = msg.get("jogadores")
            if not isinstance(jogadores_snapshot, list) or not jogadores_snapshot or not sender:
                return
            if sender != self.host:
                if self.host in jogadores_snapshot or sender != min(jogadores_snapshot):
                    return
                self.host = sender
            with self.state_lock:
                if self.state is not None and seq < self.state.seq:
                    return
                if self.state is not None and seq > self.state.seq + 1:
                    self.p2p.enviar_para(self.host, {"type": "SYNC_REQUEST",
                                                     "sender": self.name,
                                                     "seq": self.state.seq})
                # Snapshot completo recebido do coordenador
                from types import SimpleNamespace
                estado = SimpleNamespace(**{k: v for k, v in msg.items()
                                            if k not in ("type", "game_id", "sender")})
                self.aplicar_snapshot(estado)
        elif tipo in ("PLAY_CARD", "DRAW_CARD", "PASS_TURN"):
            if self.name == self.host:
                self.processar_acao(msg)
        elif tipo == "ACTION_REJECT":
            if sender == self.name:
                print("[AÇÃO rejeitada]", msg.get("message", "inválida"))
        elif tipo == "SYNC_REQUEST" and self.name == self.host:
            if self.state:
                self.p2p.enviar_para(sender, {"type": "STATE", "game_id": self.game_id,
                                              **self.state.snapshot()})

    def peers_names(self):
        return [p["name"] for p in self.peers]

    def aplicar_snapshot(self, estado):
        if self.state is None:
            self.state = EstadoUNO.__new__(EstadoUNO)
        self.state.seq = estado.seq
        self.state.jogadores = estado.jogadores
        self.state.hands = estado.hands
        self.state.deck = estado.deck
        self.state.discard = estado.discard
        self.state.topo = estado.topo
        self.state.turno = estado.turno
        self.state.direcao = estado.direcao
        self.state.vencedor = estado.vencedor
        self.imprimir_estado()

    def processar_acao(self, msg):
        sender = msg.get("sender")
        request_id = msg.get("request_id")
        with self.state_lock:
            if self.state is None:
                return
            if request_id in self.request_ids:
                return
            self.request_ids.add(request_id)
            ok, reason = self.state.aplicar(
                sender,
                msg["type"],
                msg.get("card"),
                msg.get("chosen_color")
            )
            snapshot = self.state.snapshot() if ok else None
        if not ok:
            self.p2p.enviar_para(sender, {"type": "ACTION_REJECT", "sender": sender,
                                          "request_id": request_id, "message": reason})
            return
        self.p2p.broadcast({"type": "STATE", "game_id": self.game_id,
                            **snapshot})
        self.imprimir_estado()

    def imprimir_estado(self):
        if not self.state:
            return
        print("\n--- Estado da mesa (seq {}) ---".format(self.state.seq))
        print("Topo:", carta_texto(self.state.topo) if self.state.topo else "-")
        print("Turno:", self.state.jogadores[self.state.turno])
        cartas = self.state.hands.get(self.name, []) if self.name in self.state.hands else []
        print("Cartas:", ", ".join("[{}] {}".format(i, carta_texto(c))
                                   for i, c in enumerate(cartas)))
        if self.state.vencedor:
            print("Vencedor:", self.state.vencedor)

    def loop_jogo(self):
        print("Aguardando COMMIT-REVEAL e distribuição...")
        while self.state is None and not self.finished:
            input("") if False else threading.Event().wait(0.1)
        while not self.finished:
            if self.state and self.state.vencedor:
                print("Partida encerrada.")
                break
            if self.state and self.state.jogadores[self.state.turno] == self.name:
                try:
                    comando = input("Sua vez - carta índice, 'comprar', 'passar' ou 'sair': ").strip()
                except EOFError:
                    break
                if comando == "sair":
                    self.p2p.broadcast({
                        "type": "PLAYER_DISCONNECTED",
                        "sender": self.name,
                        "game_id": self.game_id
                    })
                    self.finished = True
                    break
                if comando == "comprar":
                    import secrets
                    rid = "draw-" + secrets.token_hex(8)
                    msg = {"type": "DRAW_CARD", "sender": self.name, "request_id": rid}
                    if self.name == self.host:
                        self.processar_acao(msg)
                    else:
                        self.p2p.broadcast(msg)
                elif comando == "passar":
                    import secrets
                    rid = "pass-" + secrets.token_hex(8)
                    msg = {"type": "PASS_TURN", "sender": self.name, "request_id": rid}
                    if self.name == self.host:
                        self.processar_acao(msg)
                    else:
                        self.p2p.broadcast(msg)
                elif comando.isdigit():
                    idx = int(comando)
                    cartas = self.state.hands.get(self.name, [])
                    if 0 <= idx < len(cartas):
                        import secrets
                        rid = "play-" + secrets.token_hex(8)
                        carta = cartas[idx]
                        chosen_color = None
                        if carta["cor"] == "preto":
                            cores = ("vermelho", "azul", "verde", "amarelo")
                            escolha = input("Escolha a cor (vermelho, azul, verde, amarelo): ").strip().lower()
                            if escolha not in cores:
                                print("Cor inválida.")
                                continue
                            chosen_color = escolha
                        msg = {"type": "PLAY_CARD", "sender": self.name,
                               "card": carta, "chosen_color": chosen_color,
                               "request_id": rid}
                        if self.name == self.host:
                            self.processar_acao(msg)
                        else:
                            self.p2p.broadcast(msg)
                    else:
                        print("Índice inválido.")
                else:
                    print("Use o índice mostrado em 'Cartas'.")
            else:
                threading.Event().wait(0.2)


def cliente():
    ClienteUNO().iniciar()


if __name__ == "__main__":
    cliente()
