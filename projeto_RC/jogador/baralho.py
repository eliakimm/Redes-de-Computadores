import hashlib
import secrets


CORES = ("vermelho", "azul", "verde", "amarelo")
VALORES_ESPECIAIS = ("skip", "reverse", "+2")


def novo_baralho():
    cartas = []
    for cor in CORES:
        cartas.append({"cor": cor, "valor": "0"})
        for valor in tuple(str(n) for n in range(1, 10)) + VALORES_ESPECIAIS:
            cartas.append({"cor": cor, "valor": valor})
            cartas.append({"cor": cor, "valor": valor})
    for _ in range(4):
        cartas.append({"cor": "preto", "valor": "wild"})
        cartas.append({"cor": "preto", "valor": "+4"})
    return cartas


def hash_compromisso(nonce):
    return hashlib.sha256(nonce.encode("utf-8")).hexdigest()


def novo_nonce():
    return secrets.token_hex(16)


def embaralhar_deterministico(cartas, seed):
    deck = [dict(c) for c in cartas]
    n = len(deck)
    contador = 0
    while n > 1:
        contador += 1
        digest = hashlib.sha256((seed + ":" + str(contador)).encode("utf-8")).digest()
        j = int.from_bytes(digest[:8], "big") % n
        n -= 1
        deck[n], deck[j] = deck[j], deck[n]
    return deck


def carta_texto(carta):
    return "{} {}".format(carta["cor"], carta["valor"])
