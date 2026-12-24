import socket
import threading
import json
from .protocolo import enviar, receber_linha


class RedeP2P:
    def __init__(self, nome, porta, receptor):
        self.nome = nome
        self.porta = porta
        self.receptor = receptor
        self.conexoes = {}
        self.lock = threading.Lock()
        self.fechando = False
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listener.bind(("0.0.0.0", porta))
        self.listener.listen()
        threading.Thread(target=self._aceitar, daemon=True).start()

    def _aceitar(self):
        while True:
            try:
                conn, _ = self.listener.accept()
                threading.Thread(target=self._ler_conexao, args=(conn, True), daemon=True).start()
            except OSError:
                return

    def _ler_conexao(self, conn, servidor=False):
        arquivo = conn.makefile("r", encoding="utf-8")
        peer = None
        try:
            if servidor:
                primeira = receber_linha(arquivo)
                if not primeira or primeira.get("type") != "HELLO":
                    return
                peer = primeira.get("name")
                enviar(conn, {"type": "HELLO", "name": self.nome})
            with self.lock:
                if peer:
                    self.conexoes[peer] = conn
            while True:
                msg = receber_linha(arquivo)
                if msg is None:
                    break
                if "sender" not in msg and peer:
                    msg["sender"] = peer
                self.receptor(msg)
        except (OSError, json.JSONDecodeError):
            pass
        finally:
            notificar = False
            if peer:
                with self.lock:
                    if self.conexoes.get(peer) is conn:
                        self.conexoes.pop(peer, None)
                        notificar = True
            conn.close()
            if notificar and not self.fechando:
                self.receptor({
                    "type": "PEER_DISCONNECTED",
                    "sender": peer
                })

    def conectar(self, peer):
        if peer["name"] == self.nome:
            return
        with self.lock:
            if peer["name"] in self.conexoes:
                return
        conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        conn.settimeout(3)
        try:
            conn.connect((peer["ip"], peer["port"]))
            conn.settimeout(None)
            enviar(conn, {"type": "HELLO", "name": self.nome})
            arquivo = conn.makefile("r", encoding="utf-8")
            resposta = receber_linha(arquivo)
            if not resposta or resposta.get("type") != "HELLO":
                conn.close()
                return
            with self.lock:
                self.conexoes[peer["name"]] = conn
            threading.Thread(target=self._ler_existente, args=(conn, arquivo, peer["name"]),
                             daemon=True).start()
        except (OSError, ConnectionRefusedError):
            conn.close()

    def _ler_existente(self, conn, arquivo, peer):
        try:
            while True:
                msg = receber_linha(arquivo)
                if msg is None:
                    break
                if "sender" not in msg:
                    msg["sender"] = peer
                self.receptor(msg)
        except (OSError, json.JSONDecodeError):
            pass
        finally:
            notificar = False
            with self.lock:
                if self.conexoes.get(peer) is conn:
                    self.conexoes.pop(peer, None)
                    notificar = True
            conn.close()
            if notificar and not self.fechando:
                self.receptor({
                "type": "PEER_DISCONNECTED",
                "sender": peer
            })

    def conectar_todos(self, peers):
        for peer in peers:
            self.conectar(peer)

    def enviar_para(self, nome, msg):
        with self.lock:
            conn = self.conexoes.get(nome)
        if conn:
            try:
                enviar(conn, msg)
                return True
            except OSError:
                return False
        return False

    def broadcast(self, msg):
        with self.lock:
            conexoes = list(self.conexoes.items())
        for _, conn in conexoes:
            try:
                enviar(conn, msg)
            except OSError:
                pass

    def fechar(self):
        self.fechando = True
        try:
            self.listener.close()
        except OSError:
            pass
        with self.lock:
            for conn in self.conexoes.values():
                conn.close()
