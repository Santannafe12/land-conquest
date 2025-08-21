# Land Conquest (Conquista de Terras)

## Descrição

**Land Conquest** é um jogo de estratégia multiplayer por turnos, inspirado em War/Risk, desenvolvido em Python para demonstrar conceitos de redes de computadores. Dois jogadores competem pelo controle de um mapa com quatro territórios (A, B, C, D) através de ações como atacar, mover tropas ou passar turno. O objetivo é dominar todos os territórios, com reforços automáticos (1 tropa por território controlado por turno) garantindo progressão e vitórias dinâmicas. O jogo utiliza sockets TCP em um modelo cliente-servidor, com foco em concorrência, sincronização e monitoramento de conexões.

### Funcionalidades
- **Jogadores**: Suporte para exatamente 2 jogadores.
- **Mapa**: 4 territórios (A, B, C, D) com adjacências fixas (A-B, B-C, C-D, D-A).
- **Ações**:
  - **Atacar**: De um território próprio (>1 tropa) para um inimigo adjacente.
  - **Mover**: Transfere tropas entre territórios próprios adjacentes.
  - **Passar**: Encerra o turno.
- **Reforços**: 1 tropa por território controlado, adicionada automaticamente ao território com menos tropas após cada turno.
- **Vitória**: Dominar todos os 4 territórios.
- **Rede**:
  - Sockets TCP para comunicação confiável.
  - Threads com `RLock` para concorrência e sincronização.
  - Heartbeat (5s intervalo, 10s timeout) para detectar desconexões.
  - Broadcast de estados para sincronização em tempo real.
- **Interface**: Console com prompts claros, exibição de estado (territórios, tropas, progresso) e console silencioso durante espera.

## Requisitos
- Python 3.6 ou superior.
- Bibliotecas padrão: `socket`, `threading`, `json`, `time` (sem dependências externas).

## Instalação
1. Clone o repositório:
   ```bash
   git clone <https://github.com/Santannafe12/land-conquest>
   cd land-conquest
   ```
2. Certifique-se de ter Python 3 instalado:
   ```bash
   python --version
   ```

## Como Executar
1. **Iniciar o Servidor**:
   - Inicie um terminal na pasta server do projeto.
   - Execute:
     ```bash
     python server.py
     ```
   - O servidor roda em `127.0.0.1:65432` e aguarda dois jogadores.

2. **Iniciar os Clientes**:
   - Abra dois terminais na pasta client do projeto.
   - Em cada terminal, execute:
     ```bash
     python client.py
     ```
   - O primeiro cliente será Jogador 1, o segundo Jogador 2. O jogo inicia automaticamente após a conexão do segundo jogador.

3. **Jogando**:
   - **Mapa Inicial**: Jogador 1 controla A e B (5 tropas cada); Jogador 2 controla C e D (5 tropas cada).
   - **Comandos** (digite no turno do jogador, usando letras maiúsculas para territórios):
     - `atacar A B`: Ataca de A para B (se válido).
     - `mover A B 3`: Move 3 tropas de A para B (se válido).
     - `passar`: Passa o turno.
   - Após cada turno, o jogador recebe reforços (1 tropa por território controlado).
   - O estado do mapa (territórios, tropas, progresso) é exibido após cada ação.
   - O console permanece limpo durante a espera pelo turno.

4. **Encerrar**:
   - Feche os terminais ou vença dominando todos os territórios.
   - Desconexão de um jogador encerra o jogo.

## Exemplos de Saída
**Servidor**:
```
[Servidor] Rodando em 127.0.0.1:65432
[Servidor] Jogador 1 conectado de (127.0.0.1, X)
[Servidor] Jogador 2 conectado de (127.0.0.1, Y)
[Servidor] Dois jogadores conectados, iniciando jogo
[Servidor] Broadcast: {'type': 'inicio'}
[Servidor] Enviando estado: Turno 0, Mapa {...}
```

**Cliente (Jogador 1)**:
```
Conectado ao servidor. Aguarde o outro jogador.
Você é Jogador 1. Aguarde o início do jogo.
Jogo iniciado! Mapa inicial será exibido em breve.
=== Estado Atual do Mapa ===
Adjacências: A-B, B-C, C-D, D-A
Território A: Jogador 1, Tropas: 5
Território B: Jogador 1, Tropas: 5
Território C: Jogador 2, Tropas: 5
Território D: Jogador 2, Tropas: 5
Progresso para Vitória (dominar todos os 4 territórios):
Jogador 1 controla 2/4 territórios
Jogador 2 controla 2/4 territórios
Turno atual: Jogador 1
É SUA VEZ! Digite um comando.
```

## Conceitos de Redes Implementados
- **Sockets TCP**: Comunicação confiável com mensagens JSON separadas por `\n`.
- **Concorrência**: Threads para múltiplos clientes; `RLock` para sincronização reentrante.
- **Sincronização**: Broadcast de estados após ações; validação de turno no cliente.
- **Detecção de Desconexão**: Exceções de socket e heartbeat identificam inatividade.
- **Heartbeat**: Pings a cada 5s; timeout após 10s; silencioso no cliente.

## Estruturas de Dados
- **Mapa**: Dicionário `{territorio: {'dono': id or None, 'tropas': int}}` (acesso O(1)).
- **Adjacências**: Dicionário `{territorio: [adjacentes]}` (verificação O(1)).
- **Jogadores**: Dicionário `{conn: {'id': int, 'nome': str, 'alive': bool, 'last_heartbeat': float}}` (acesso O(1)).
- **Mensagens**: Buffer no cliente processa JSON em O(n) por mensagem.
- **Reforços**: Calculados em O(n), n=4, adicionados ao território mais fraco (O(1)).

## Testes Realizados
- **Reforços**: 1 tropa por território controlado adicionada corretamente; evita impasses e permite vitórias.
- **Inicialização**: Jogo inicia com dois jogadores; mapa exibido.
- **Ações**: Ataques, movimentos e passar processados; estado sincronizado.
- **Desconexão**: Fechar cliente encerra jogo.
- **Heartbeat**: Desconexão em ~10s para cliente inativo; sem logs no cliente.
- **Terceiro Jogador**: Rejeitado com mensagem clara.
- **Usabilidade**: Console limpo durante espera; comandos claros.