import socket
import threading
import json

HOST = "0.0.0.0"
PORT = 2023
clientes = {}
partidas = {}
lock = threading.Lock()


def enviar(conn, mensagem):
    try:
        conn.sendall(json.dumps(mensagem, ensure_ascii=False).encode("utf-8") + b"\n")
        return True
    except (BrokenPipeError, ConnectionResetError, OSError):
        return False


def receber(arquivo):
    linha = arquivo.readline()
    if not linha:
        return None
    try:
        return json.loads(linha)
    except json.JSONDecodeError:
        return {"type": "ERROR", "message": "JSON inválido"}


def tratar(conn, endereco):
    nome = None
    arquivo = conn.makefile("r", encoding="utf-8")
    try:
        while True:
            msg = receber(arquivo)
            if msg is None:
                break
            tipo = msg.get("type")
            if tipo == "REGISTER":
                if nome:
                    enviar(conn, {"type": "ERROR", "message": "Jogador já registrado"})
                    continue
                nome_candidato = msg.get("name")
                porta = msg.get("port")
                if not isinstance(nome_candidato, str) or not nome_candidato.strip():
                    enviar(conn, {"type": "ERROR", "message": "Nome inválido"})
                    continue
                nome_candidato = nome_candidato.strip()[:20]
                if not isinstance(porta, int) or not 1 <= porta <= 65535:
                    enviar(conn, {"type": "ERROR", "message": "Porta inválida"})
                    continue
                with lock:
                    if nome_candidato in clientes:
                        enviar(conn, {"type": "ERROR", "message": "Nome já utilizado"})
                        continue
                    nome = nome_candidato
                    clientes[nome] = {"ip": endereco[0], "port": porta, "conn": conn}
                enviar(conn, {"type": "REGISTER_OK", "name": nome})
            elif nome is None:
                enviar(conn, {"type": "ERROR", "message": "Registre-se primeiro"})
            elif tipo == "LIST_GAMES":
                with lock:
                    lista = [{"id": gid, "host": p["host"], "players": len(p["players"]),
                              "started": p["started"]} for gid, p in partidas.items()
                             if len(p["players"]) < 4 and not p["started"]]
                enviar(conn, {"type": "GAMES_LIST", "games": lista})
            elif tipo == "CREATE_GAME":
                with lock:
                    if any(nome in p["players"] for p in partidas.values()):
                        enviar(conn, {"type": "ERROR", "message": "Já participa de uma partida"})
                        continue
                    gid = str(max([int(k) for k in partidas] or [0]) + 1)
                    partidas[gid] = {"host": nome, "players": [nome], "started": False}
                enviar(conn, {"type": "GAME_CREATED", "game_id": gid})
            elif tipo == "JOIN_GAME":
                gid = str(msg.get("game_id"))
                peers = None
                resposta = None
                with lock:
                    p = partidas.get(gid)
                    if p is None:
                        resposta = {"type": "ERROR", "message": "Partida não encontrada"}
                    elif p["started"]:
                        resposta = {"type": "ERROR", "message": "Partida já começou"}
                    elif len(p["players"]) >= 4:
                        resposta = {"type": "ERROR", "message": "Partida cheia"}
                    elif nome in p["players"]:
                        resposta = {"type": "ERROR", "message": "Jogador já está na partida"}
                    elif any(nome in x["players"] for x in partidas.values()):
                        resposta = {"type": "ERROR", "message": "Já participa de uma partida"}
                    else:
                        p["players"].append(nome)
                        peers = [{"name": n, "ip": clientes[n]["ip"], "port": clientes[n]["port"]}
                                 for n in p["players"]]
                        resposta = {"type": "JOIN_OK", "game_id": gid, "players": peers}
                enviar(conn, resposta)
            elif tipo == "START_GAME":
                gid = str(msg.get("game_id"))
                with lock:
                    p = partidas.get(gid)
                    if p is None or p["host"] != nome:
                        enviar(conn, {"type": "ERROR", "message": "Somente o host pode iniciar"})
                    elif len(p["players"]) < 3:
                        enviar(conn, {"type": "ERROR", "message": "São necessários 3 jogadores"})
                    else:
                        p["started"] = True
                        peers = [{"name": n, "ip": clientes[n]["ip"], "port": clientes[n]["port"]}
                                 for n in p["players"]]
                        enviar(conn, {"type": "START_ACCEPTED", "game_id": gid, "players": peers})
            else:
                enviar(conn, {"type": "ERROR", "message": "Operação desconhecida"})
    except (ConnectionResetError, BrokenPipeError, json.JSONDecodeError, OSError):
        pass
    finally:
        with lock:
            if nome:
                clientes.pop(nome, None)
                for gid, p in list(partidas.items()):
                    if nome in p["players"]:
                        p["players"].remove(nome)
                        if not p["players"]:
                            partidas.pop(gid, None)
        conn.close()


def servidor():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen()
    print("[LOBBY] Servidor ativo em {}:{}".format(HOST, PORT))
    while True:
        conn, endereco = s.accept()
        threading.Thread(target=tratar, args=(conn, endereco), daemon=True).start()


if __name__ == "__main__":
    servidor()
