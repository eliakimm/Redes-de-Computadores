import socket
import threading

clientes= []
lock= threading.Lock()

def tratar_cliente(conn, endereco):
    try:
        dados= conn.recv(1024)
        dados= dados.decode('utf-8')
        nome, port= dados.split(" ")

        if not dados:
            return

        with lock:
            if nome not in clientes:
                clientes.append((nome, port, conn))

        mensagem= (f"[Conectado ao servidor]\n"
                   f"Online agora: {len(clientes)}\n"
                   f"Opção 1: conectar a peer"
                   )
        conn.sendall(mensagem.encode('utf-8'))

        while True:
            dados= conn.recv(1024)

            if not dados:
                break
            
            mensagem= dados.decode()
            if(mensagem == "1"):
                    print("opção 1 selecionada")
                    conn.sendall(str.encode("nome do detinatário:"))
                    dados= conn.recv(1024)
                    mensagem= dados.decode()
                    for cliente, porta, conexao in clientes:
                        if cliente == mensagem:
                            conexao.sendall(str.encode(f"Porta: {porta}"))
                    


            print(f"{nome}: {mensagem}")

            for cliente, porta, conexao in clientes:
                if cliente != nome:
                    conexao.sendall(str.encode(f"{nome}: {mensagem}"))

    except ConnectionResetError:
        print(f"[Cliente desconectou- {nome}")

    finally:
        with lock:
            if nome in clientes:
                clientes.remove(nome)

        print("[Conexão encerrada]")
        conn.close()



def servidor(): 
    # criando o socket:
    socketTCP= socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # implementando o bind:
    socketTCP.bind(("localhost", 2023))
    socketTCP.listen()
    print("Servidor tá ON")

    while True:
        conn, endereco= socketTCP.accept()

        # Threads concorrentes:
        thread_cliente= threading.Thread(target=tratar_cliente,args=(conn, endereco))

        thread_cliente.start()

    

servidor()
