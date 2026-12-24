import os

ip= "192.168.1."
lista_hosts= []

for n in range(0, 20):
	new_ip= ip + str(n)
	resposta= os.system(f"ping -c 1 -W 1 {new_ip} > /dev/null 2>&1")
	if resposta == 0:
		lista_hosts.append(new_ip)


if(len(lista_hosts) > 0):
	for ips in lista_hosts:
		print(f"ip: {ips}")
else:
	print("nenhum host encontrado")
