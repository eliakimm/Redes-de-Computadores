import json
import socket


def enviar(conn, mensagem):
    dados = json.dumps(mensagem, ensure_ascii=False).encode("utf-8") + b"\n"
    conn.sendall(dados)


def receber_linha(arquivo):
    linha = arquivo.readline()
    if not linha:
        return None
    try:
        return json.loads(linha)
    except json.JSONDecodeError:
        return None
