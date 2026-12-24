# Relatorio do Projeto UNO P2P em Python

## 1. Introducao

Este projeto implementa um jogo de cartas inspirado no UNO para tres ou quatro jogadores em uma rede local. A arquitetura combina um servidor central, responsavel pelo lobby, com comunicacao Peer-to-Peer direta entre os participantes durante a partida.

O sistema foi desenvolvido em Python 3 utilizando exclusivamente bibliotecas da biblioteca padrao. Nao utiliza frameworks web, abstracoes de rede, bancos de dados ou bibliotecas externas.

## 2. Objetivo

Os objetivos principais foram:

- Registrar jogadores e descobrir participantes por meio de um servidor de lobby.
- Permitir criar, listar, entrar e iniciar partidas.
- Estabelecer uma malha completa de conexoes P2P.
- Distribuir cartas a partir de um embaralhamento coletivo.
- Manter uma copia coerente do estado da partida.
- Validar turnos e jogadas.
- Tratar compra, descarte, cartas especiais e fim de partida.
- Detectar desconexoes e continuar quando houver jogadores suficientes.
- Manter o lobby fora do fluxo das jogadas apos o inicio.

## 3. Tecnologias e bibliotecas utilizadas

### 3.1 Python 3

Python 3 fornece a linguagem, tipos basicos, colecoes, excecoes e suporte a execucao concorrente. O projeto pode ser executado por modulos ou diretamente pelos arquivos principais.

### 3.2 socket

A biblioteca `socket` implementa as conexoes TCP.

Uso no lobby:

- Criacao de um socket de escuta.
- Vinculacao a `0.0.0.0:2023`.
- Aceitacao de clientes.
- Envio e recebimento de mensagens JSON.

Uso no P2P:

- Criacao de um listener em cada porta P2P.
- Conexao de cada cliente aos demais pares.
- Troca direta de mensagens entre participantes.
- Identificacao de conexoes encerradas.

### 3.3 threading

A biblioteca `threading` permite concorrencia.

- O lobby cria uma thread por cliente.
- Cada cliente P2P cria threads para aceitar conexoes.
- Cada conexao mantem uma thread de leitura.
- A interface de terminal continua separada do recebimento P2P.
- O servidor lobby utiliza `threading.Lock` para proteger o registro de clientes e partidas.

### 3.4 json

A biblioteca `json` converte objetos Python em JSON UTF-8. As mensagens no lobby e no P2P sao objetos JSON separados pelo delimitador `\n`, necessario para distinguir mensagens dentro do fluxo TCP.

### 3.5 hashlib

A biblioteca `hashlib` produz compromissos SHA-256 e gera a semente compartilhada do embaralhamento.

### 3.6 secrets

A biblioteca `secrets` gera numeros aleatorios criptograficamente seguros. Cada participante cria um nonce aleatorio no protocolo commit-reveal.

### 3.7 unittest

O modulo `unittest` implementa os testes unitarios sem dependencias externas.

### 3.8 types

Na recepcao de snapshots P2P, `types.SimpleNamespace` foi usado para transportar temporariamente os campos do estado recebido.

### 3.9 requirements.txt

O arquivo `requirements.txt` esta sem pacotes externos, pois todas as dependencias utilizadas fazem parte da biblioteca padrao do Python.

## 4. Arquitetura do projeto

```text
projeto_RC/
|-- lobby/
|   |-- __init__.py
|   `-- servidor.py
|-- jogador/
|   |-- __init__.py
|   |-- cliente.py
|   |-- protocolo.py
|   |-- p2p.py
|   |-- baralho.py
|   `-- jogo.py
|-- testes/
|   |-- __init__.py
|   `-- test_uno.py
|-- README.md
|-- RELATORIO.md
`-- requirements.txt
```

### 4.1 Arquitetura geral

A arquitetura utilizada e hibrida:

```text
Cliente A <--> Servidor de lobby <--> Cliente B
    |                                   |
    +------------ Cliente C ------------+

Cada cliente mantem conexoes TCP diretas com todos os outros participantes.
```

O servidor e necessario para cadastro, descoberta e inicio. Depois do inicio, as mensagens de jogo sao trocadas diretamente entre clientes. Encerrar o lobby nao deve interromper uma partida ja iniciada.

### 4.2 Servidor lobby

O servidor lobby fornece:

- Registro de nomes e portas P2P.
- Deteccao de nomes duplicados.
- Criacao de partidas.
- Listagem das partidas nao iniciadas.
- Entrada em partidas.
- Limite de quatro participantes.
- Minimo de tres participantes para iniciar.
- Lista de nomes, IPs e portas P2P aos participantes.
- Remocao de registros desconectados.

O lobby nao valida jogadas, embaralha cartas ou encaminha cartas da partida.

### 4.3 Cliente

O cliente combina a interface de terminal, a comunicacao lobby, o listener P2P e o estado local.

As responsabilidades incluem:

- Informar nome e porta P2P.
- Registrar-se no lobby.
- Criar ou entrar em partidas.
- Abrir o socket P2P.
- Conectar-se aos pares.
- Participar do commit-reveal.
- Enviar acoes ao coordenador.
- Receber snapshots completos.
- Exibir turno, sentido, descarte e cartas da propria mao.

### 4.4 Modulo de protocolo

`protocolo.py` encapsula:

- Conversao de um objeto para JSON.
- Adicao do delimitador `\n`.
- Leitura de uma linha completa do fluxo TCP.
- Decodificacao segura com `json.loads`.

### 4.5 Rede P2P

`p2p.py` implementa:

- Listener TCP P2P.
- Handshake `HELLO`.
- Malha completa.
- Broadcast para todos os pares.
- Envio direto para um jogador.
- Threads de recepcao.
- Deteccao local de conexoes encerradas.

### 4.6 Estado do jogo

`jogo.py` implementa o estado autoritativo da partida, incluindo:

- Lista de jogadores.
- Mao de cada jogador.
- Monte de compra.
- Monte de descarte.
- Carta superior.
- Turno.
- Sentido.
- Sequencia.
- Vencedor.
- Remocao de jogadores.

### 4.7 Baralho

`baralho.py` cria as cartas e embaralhamento deterministico.

## 5. Estrutura do baralho

O baralho contem 108 cartas:

| Tipo | Quantidade por cor | Total |
|---|---:|---:|
| Numericas de 0 a 9 | 0 uma vez; 1-9 duas vezes | 19 por cor |
| Bloqueio | 2 por cor | 8 |
| Inverter | 2 por cor | 8 |
| +2 | 2 por cor | 8 |
| Wild | 4 cartas | 4 |
| +4 | 4 cartas | 4 |

Soma por cor: 25 cartas. Quatro cores somam 100. As oito cartas pretas elevam o total a 108.

Cada carta numerica usa:

```json
{"cor": "azul", "valor": "5"}
```

Exemplo de carta especial:

```json
{"cor": "preto", "valor": "wild"}
```

## 6. Regras implementadas

### 6.1 Distribuicao

Cada jogador recebe sete cartas. A primeira carta numerica encontrada no embaralhamento inicial passa a ser a carta superior. As cartas restantes formam o monte de compra.

### 6.2 Jogada valida

Uma carta pode ser jogada quando:

- Possui a mesma cor da carta superior.
- Possui o mesmo numero ou simbolo.
- E uma carta preta `wild` ou `+4`.

### 6.3 Compra

Ao comprar, o jogador recebe uma carta, mas permanece no turno. O jogador pode jogar essa carta ou digitar `passar` para encerrar o turno.

### 6.4 Bloqueio

Uma carta `skip` avanca o turno por dois jogadores.

### 6.5 Inverter

Uma carta `reverse` altera o sentido.

- Em tres ou quatro jogadores, o sentido muda e o turno avanca uma posicao.
- Em duas jogadores, o sentido e tratado como uma rodada especial de dois passos.

### 6.6 +2

O proximo jogador compra duas cartas e perde a vez.

### 6.7 Wild

Antes de enviar a jogada, o usuario escolhe vermelho, azul, verde ou amarelo. Sem uma cor valida, o coordenador rejeita a jogada.

### 6.8 +4

O jogador escolhe a proxima cor e o proximo jogador compra quatro cartas e perde a vez.

### 6.9 Vitoria

O primeiro jogador cuja mao ficar vazia apos uma jogada valida vence a partida.

### 6.10 Reembaralhamento

Quando o monte de compra termina, o projeto tenta reconstruir o monte a partir das cartas descartadas, preservando apenas a carta superior atual.

## 7. Protocolo de lobby

O protocolo utiliza JSON e delimitador `\n`.

### 7.1 REGISTER

Solicita registro.

Campos:

```json
{"type": "REGISTER", "name": "Ana", "port": 30001}
```

Resposta: `REGISTER_OK` ou `ERROR`.

### 7.2 LIST_GAMES

Solicita partidas disponiveis.

Resposta:

```json
{"type": "GAMES_LIST", "games": [{"id": "1", "host": "Ana", "players": 2, "started": false}]}
```

### 7.3 CREATE_GAME

Solicita criacao de partida.

Resposta:

```json
{"type": "GAME_CREATED", "game_id": "1"}
```

### 7.4 JOIN_GAME

Solicita entrada.

```json
{"type": "JOIN_GAME", "game_id": "1"}
```

Resposta `JOIN_OK`:

```json
{
  "type": "JOIN_OK",
  "game_id": "1",
  "players": [
    {"name": "Ana", "ip": "127.0.0.1", "port": 30001},
    {"name": "Beto", "ip": "127.0.0.1", "port": 30002}
  ]
}
```

Tambem pode retornar `ERROR`.

### 7.5 START_GAME

Somente o host pode iniciar. O lobby exige tres participantes.

Resposta:

```json
{"type": "START_ACCEPTED", "game_id": "1", "players": [...]}
```

## 8. Protocolo P2P

### 8.1 HELLO

Handshake realizado antes da troca de estado.

```json
{"type": "HELLO", "name": "Ana"}
```

### 8.2 COMMIT_REQUEST

O host solicita que todos iniciem commit-reveal.

Campos: `game_id` e lista `players`.

### 8.3 COMMIT

Cada jogador envia o hash da semente privada.

```json
{"type": "COMMIT", "sender": "Ana", "commit": "<sha256>"}
```

### 8.4 REVEAL_REQUEST

O host informa que todos podem revelar o nonce.

### 8.5 REVEAL

Cada jogador envia o nonce usado no compromisso.

```json
{"type": "REVEAL", "sender": "Ana", "nonce": "<128-caracteres-hex>"}
```

### 8.6 STATE

O coordenador envia o snapshot completo do estado.

Campos principais:

- `seq`
- `jogadores`
- `hands`
- `deck`
- `discard`
- `topo`
- `turno`
- `direcao`
- `vencedor`
- `deck_count`
- `discard_count`

Receber um novo estado tambem atua como confirmacao da jogada.

### 8.7 PLAY_CARD

Solicita descarte.

Campos:

- `sender`
- `card`
- `chosen_color`
- `request_id`
- `game_id` quando o cliente o inclui

### 8.8 DRAW_CARD

Solicita compra de uma carta.

Campos:

- `sender`
- `request_id`

### 8.9 PASS_TURN

Encerra o turno atual apos comprar ou decidir nao jogar.

### 8.10 ACTION_REJECT

Informa ao solicitante que uma acao foi rejeitada.

Campos:

- `sender`
- `request_id`
- `message`

### 8.11 SYNC_REQUEST

Solicita um snapshot atual quando o cliente percebe lacuna ou perda de sequencia.

### 8.12 PLAYER_DISCONNECTED e PEER_DISCONNECTED

Notificam ou detectam a saida de um participante.

## 9. Distribuicao justa por commit-reveal

Ninguem deve controlar exclusivamente a ordem do baralho. O protocolo implementado e:

1. Cada participante gera um nonce aleatorio com `secrets`.
2. Cada participante envia `SHA256(nonce)`.
3. O host aguarda todos os compromissos.
4. O host solicita revelacoes.
5. Cada participante envia o nonce.
6. O host verifica `SHA256(nonce) == commit`.
7. Os compromissos e revelacoes sao ordenados pelo nome.
8. A semente final e `SHA256(concatenacao(commit_i || nonce_i))`.
9. Todos usam o mesmo algoritmo deterministico para embaralhar o baralho.

A alteracao da semente apos o compromisso e impedida na pratica porque o nonce precisaria produzir o mesmo hash de compromisso enviado antes. Uma alteracao ainda nao detectada so seria possivel se houvesse forca de colisao ou quebra do SHA-256.

Os participantes nao recalculam sozinhos o estado inicial nem escolhem um deck aleatorio exclusivo. O host cria o estado inicial depois da verificacao, mas todos podem aplicar o mesmo algoritmo ao mesmo snapshot.

## 10. Sincronizacao e consistencia

O host atua como coordenador academico.

Regras de validacao:

- A mensagem deve conter um remetente conhecido.
- O remetente precisa ser o jogador do turno.
- `PLAY_CARD` exige que a carta esteja na mao.
- A carta precisa corresponder a cor, valor ou simbolo.
- Cartas pretas exigem `chosen_color`.
- `PASS_TURN` apenas avanca o turno.
- O coordenador rejeita acao invalida.

O estado aumenta `seq` apos uma mudanca aceita. O host envia o snapshot completo a todos, incluindo monte e descarte, para que um coordenador eleito possa continuar validando compras.

O cliente ignora snapshots com `seq` menor ou igual ao estado atual. Quando percebe salto maior que um, envia `SYNC_REQUEST`. O host responde com o snapshot vigente.

Cada `request_id` aceita pelo coordenador e armazenado em `request_ids` evita processar duas vezes a mesma acao, exceto apos reinicializacao do processo.

Este mecanismo nao e um protocolo de consenso distribuido completo. Ele e um acordo centralizado com verificacao academica das regras.

## 11. Desconexao

Ao fechar uma conexao P2P, o cliente remove a conexao da malha e emite uma notificacao local `PEER_DISCONNECTED`.

No estado do jogo:

- As cartas da mao desconectada sao movidas para o monte de descarte.
- O jogador e removido da lista.
- O turno e recalculado.
- Se restar apenas um jogador, ele e declarado vencedor.
- A sequencia recebe uma nova alteracao.
- Um novo snapshot pode ser enviado.

Quando o coordenador sai, o menor nome restante e escolhido como novo coordenador. Cada participante executa a mesma escolha. Um snapshot de sequencia igual tambem pode atualizar o estado local depois da remocao, para convergir quando a notificacao de desconexao e o snapshot chegam em ordens diferentes. Essa eleicao evita uma disputa arbitraria, mas nao implementa um algoritmo robusto de lideranca distribuida.

Erros conhecidos ou limitacoes:

- Reconexao nao preserva maos do processo encerrado.
- A transferencia de coordenador nao possui teste de alcance global completo.
- Mensagens P2P nao possuem assinatura criptografica.
- Uma falha simultanea de varias conexoes pode interromper a partida.
- O snapshot nao possui assinatura nem prova criptografica de autoria.
- O lobby pode ficar indisponivel sem afetar uma partida P2P ja iniciada.

## 12. Interface terminal

O menu permite:

1. Criar partida.
2. Listar partidas.
3. Entrar em uma partida.
4. Iniciar como host.
0. Sair.

Durante o turno, o jogador pode:

- Informar o indice de uma carta.
- Escolher uma cor para cartas wild.
- Comprar uma carta.
- Passar o turno.
- Sair da partida.

A interface mostra:

- Carta superior.
- Jogador atual.
- Sentido implicitamente pela ordem.
- Mao propria.
- Sequencia do estado.
- Vencedor.

## 13. Testes

Os testes unitarios cobrem:

- Quantidade total de 108 cartas.
- Quantidade de cada carta por cor.
- Embaralhamento deterministico.
- Carta valida por cor.
- Carta valida por valor.
- Inicializacao com sete cartas por jogador.
- Rejeicao fora do turno.
- Compra sem avancar automaticamente.
- Passagem de turno.
- Validacao de cor em carta wild.
- Aplicacao da cor escolhida.
- Remocao de jogador com cartas devolvidas ao descarte.
- Incremento de sequencia.

Comandos de validacao:

```bash
python3 -m unittest discover -s testes -v
python3 -m compileall -q lobby jogador testes
```

## 14. Como executar

Na raiz do projeto:

```bash
cd /home/eliakim-p/Documentos/RC_2026-2/projeto_RC
python3 lobby/servidor.py
```

Em outros tres a quatro terminais:

```bash
python3 -m jogador.cliente
```

Alternativa direta:

```bash
python3 jogador/cliente.py
```

Procedimento:

1. Iniciar o lobby.
2. Iniciar tres ou quatro clientes.
3. Cadastrar nome unico e porta P2P livre.
4. Um jogador cria a partida.
5. Os demais entram pelo ID.
6. O host usa a opcao `4`.
7. Aguarde o commit-reveal.
8. Jogue ate restar um vencedor.

O lobby pode ser encerrado apos o inicio, mas o projeto nao oferece reconexao completa apos reiniciar o processo do lobby.

## 15. Analise de seguranca e limites

O projeto foi construida para um ambiente academico controlado.

Nao possui:

- TLS.
- Autenticacao criptografica.
- Assinatura digital das mensagens.
- Autorizacao robusta no lobby.
- Identificadores criptograficos persistentes.
- Tolerancia a falhas Byzantine.
- Consenso distribuido formal.
- Recuperacao persistente de partidas.
- Recuperacao completa do coordenador apos particionamento de rede.

O lobby confia no nome enviado pelo cliente. Os pares nao confirmam que o nome recebido corresponde a uma identidade real. Um participante malicioso pode desconectar componentes ou tentar enviar estados, acoes ou revelacoes invalidas.

As regras basicas de turno e integridade reduzem erros acidentais, mas nao impedem trapaça deliberada sem assinatura, validacao global e identificacao segura.

## 16. Consideracoes finais

O projeto combina TCP, JSON e threads para implementar um jogo P2P hibrido.

Os pontos principais concluidos sao:

- Lobby central para descoberta.
- Entrada e inicio controlados.
- Malha TCP completa entre participantes.
- Embaralhamento deterministico por commit-reveal.
- Distribuicao inicial consistente.
- Coordenacao centralizada das jogadas.
- Numeracao sequencial do estado.
- Deteccao de duplicatas e requisicao de sincronizacao.
- Regras de descarte, compra, especiais e vitoria.
- Escolha de cor para wild e +4.
- Remocao basica de jogadores desconectados.
- Eleicao deterministica de novo coordenador.
- Interface de terminal simples.
- Testes unitarios para baralho e regras.
