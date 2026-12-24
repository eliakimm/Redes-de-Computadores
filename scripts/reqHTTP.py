import socket

host= "localhost"
porta= 8080

request = "GET /contato.html HTTP/1.1\r\nConnection: close\r\nHost: localhost\r\n\r\n"

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as req:
	req.connect((host,porta))
	req.sendall(request.encode())

	response= b""
	while True: 
		data= req.recv(1024)
		if not data:
			break
		response+= data
		print(response.decode())
