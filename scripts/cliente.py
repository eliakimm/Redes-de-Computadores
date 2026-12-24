import socket
import threading

socketTCP= socket.socket(socket.AF_INET, socket.SOCK_STREAM)
socketP2P= socket.socket(socket.AF_INET, socket.SOCK_STREAM)
socketPeer= socket.socket(socket.AF_INET, socket.SOCK_STREAM)


def receber_msg():
    while True:
        msg= socketTCP.recv(1024)
        if(msg):
            msg= msg.decode()
            if(msg.startswith("Porta: ")):
                port= int(msg.split(" ")[1])
                socketPeer.connect("localhost", port)
            print(msg)

def agr_peer(port):
    socketP2P.bind(("localhost", port))
    socketP2P.listen()

    peer, endereco= socketP2P.accept()

    if peer:
        print("Recebendo conexão")

        

def cliente():
    socketTCP.connect(("localhost", 2023))
    dados= input("nome e porta: ").split(" ")
    nome, port= dados
    port= int(port)
    if dados: 
        socketTCP.sendall(str.encode(f"{nome} {port}"))
    tHread_P2P= threading.Thread(target= agr_peer, args= (port,))
    thread_receberMSG= threading.Thread(target=receber_msg)
    tHread_P2P.start()
    thread_receberMSG.start()
    while True:
        send_msg= input()
        if send_msg == "1":
            socketTCP.sendall(send_msg.encode('utf-8'))
            destino= input()
        if(send_msg):
            if(send_msg == "encerrar"):
                print("[conexão encerrada]")
                socketTCP.close()
                break
            socketTCP.sendall(send_msg.encode('utf-8'))
        
    
cliente()
