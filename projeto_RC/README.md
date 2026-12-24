# UNO P2P acadêmico

Implementação em Python 3 usando somente `socket`, `threading`, `json`, `hashlib` e `secrets` (biblioteca padrão).

## Executar

Execute os comandos a partir da raiz do projeto (a pasta que contém `lobby/` e `jogador/`):

```bash
cd /home/eliakim-p/Documentos/RC_2026-2/projeto_RC
```

Terminal 1:

```bash
python3 lobby/servidor.py
```

Em 2 a 4 outros terminais:

```bash
python3 -m jogador.cliente
```

Também é possível executar diretamente pelo arquivo, a partir da raiz do projeto:

```bash
python3 jogador/cliente.py
```

Informe um nome único e uma porta P2P livre. Um jogador cria a partida e os demais entram pelo ID mostrado. No terminal do host, use a opção `4` após pelo menos 3 jogadores.

## Protocolo JSON

Todas as mensagens TCP são objetos JSON separados por `\n`.

- Lobby: `REGISTER`, `REGISTER_OK`, `LIST_GAMES`, `GAMES_LIST`, `CREATE_GAME`, `GAME_CREATED`, `JOIN_GAME`, `JOIN_OK`, `START_GAME`, `START_ACCEPTED`, `ERROR`.
- P2P: `HELLO`, `COMMIT_REQUEST`, `COMMIT`, `REVEAL_REQUEST`, `REVEAL`, `STATE`, `PLAY_CARD`, `DRAW_CARD`, `PASS_TURN`, `ACTION_REJECT`, `SYNC_REQUEST`, `PLAYER_DISCONNECTED`, `PEER_DISCONNECTED`.

`JOIN_OK` contém `name`, `ip` e `port` de todos os jogadores. Cada cliente cria seu listener P2P e conecta aos pares ainda ausentes, formando uma malha completa.

## Commit-reveal e consistência

Antes da distribuição, o host envia `COMMIT_REQUEST`. Cada jogador gera um nonce aleatório e envia `COMMIT = SHA256(nonce)`. Após todos os compromissos, o host pede revelações. Cada jogador envia o nonce; o host verifica o hash e calcula:

`seed = SHA256(concatenar(commit_i || reveal_i))`

O baralho é criado pela mesma função determinística em todos os processos. O host distribui o estado inicial completo em `STATE`.

O host é o coordenador. Ele aceita `PLAY_CARD` ou `DRAW_CARD` somente se o remetente é o turno atual e a carta pertence ao jogador e é compatível. Cada ação aceita recebe uma sequência incrementada no estado e um `STATE{seq}` é reenviado a todos, incluindo mãos, monte e descarte para permitir continuar após troca do coordenador. Duplicatas por `request_id` são ignoradas; `STATE` anterior é ignorado; uma lacuna de sequência gera `SYNC_REQUEST` e o coordenador reenvia o snapshot. Não há apenas ACK textual: o estado autoritativo é a confirmação.

Cartas implementadas: números 0–9, `skip`, `reverse`, `+2` e wild em quatro cores (108 cartas padrão; inclui 4 wild e 4 +4). Ao jogar uma carta wild, o jogador escolhe vermelho, azul, verde ou amarelo. A compra adiciona uma carta e mantém o turno para permitir que ela seja jogada imediatamente; o jogador usa `passar` quando não deseja jogar. O turno avança conforme a carta. +2 compra duas; +4 compra quatro; ambos pulam o próximo turno.

## Desconexão e reconexão

Se uma conexão P2P fechar, ela é removida da malha e o participante é removido uma única vez. As cartas da mão do jogador desconectado são recolocadas no monte de descarte e o turno é recalculado. O coordenador atual publica o novo snapshot; se ele sair, o menor nome restante é eleito deterministicamente e continua a partida com o estado replicado. O lobby só controla o pré-jogo; antes do início, desconexões podem reduzir a lista de participantes e impedir o início até que existam 3 jogadores.

Durante o jogo, a reconexão simples pode ser feita reiniciando o cliente com o mesmo nome, porta e novo lobby; o cliente pode solicitar `SYNC_REQUEST` ao detectar lacuna de sequência. A troca do coordenador é básica e determinística, mas não há recuperação persistente da mesa nem tolerância a particionamentos de rede.

## Limites claros

O projeto é um MVP acadêmico, não um sistema seguro de produção. Não há autenticação, assinatura criptográfica, TLS ou prova robusta contra trapaça. O lobby confia no nome informado e os peers não autenticam identidades. Um peer malicioso pode alterar suas cartas ou desconectar componentes. Há detecção básica de turno, carta duplicada, sequência duplicada/fora de ordem e limite de 4 jogadores, mas não tolerância a falhas Byzantine, split-brain ou perda definitiva do host.

## Testes

```bash
python3 -m unittest discover -s testes -v
python3 -m compileall -q lobby jogador testes
```
