import socket
import threading
import json
import sys
import time

# Configurações
HOST = '127.0.0.1'
PORT = 65432

meu_id = None
is_meu_turno = False
jogo_iniciado = False

def contar_territorios(mapa):
    contagem = {0: 0, 1: 0}
    neutros = 0
    for info in mapa.values():
        if info['dono'] is None:
            neutros += 1
        else:
            contagem[info['dono']] += 1
    total = len(mapa)
    return contagem, neutros, total

def receber_mensagens(conn):
    global meu_id, is_meu_turno, jogo_iniciado
    buffer = ""
    while True:
        try:
            conn.settimeout(1.0)
            data = conn.recv(1024).decode()
            if not data:
                break
            buffer += data
            while '\n' in buffer:
                mensagem, buffer = buffer.split('\n', 1)
                if not mensagem.strip():
                    continue
                try:
                    msg = json.loads(mensagem)
                except json.JSONDecodeError as e:
                    print(f"[Cliente] Erro ao decodificar JSON: {e}, Mensagem: {mensagem}")
                    continue
                if msg['type'] == 'bemvindo':
                    meu_id = msg['id']
                    print(f'Você é Jogador {meu_id + 1}. Aguarde o início do jogo.')
                elif msg['type'] == 'inicio':
                    jogo_iniciado = True
                    print('Jogo iniciado! Mapa inicial será exibido em breve.')
                elif msg['type'] == 'estado':
                    print('\n=== Estado Atual do Mapa ===')
                    print('Adjacências: A-B, B-C, C-D, D-A')
                    for terr, info in msg['mapa'].items():
                        dono = f'Jogador {info["dono"] + 1}' if info['dono'] is not None else 'Neutro'
                        print(f'Território {terr}: {dono}, Tropas: {info["tropas"]}')
                    contagem, neutros, total = contar_territorios(msg['mapa'])
                    print(f'\nProgresso para Vitória (dominar todos os {total} territórios):')
                    print(f'Jogador 1 controla {contagem[0]}/{total} territórios')
                    print(f'Jogador 2 controla {contagem[1]}/{total} territórios')
                    if neutros > 0:
                        print(f'{neutros} territórios neutros')
                    print(f'Turno atual: Jogador {msg["turno"] + 1}')
                    is_meu_turno = (msg['turno'] == meu_id and jogo_iniciado)
                    if is_meu_turno:
                        print('\nÉ SUA VEZ! Digite um comando.')
                    if msg['vencedor'] is not None:
                        print(f'\nVencedor: Jogador {msg["vencedor"] + 1}! Jogo encerrado.')
                        sys.exit(0)
                elif msg['type'] == 'vitoria':
                    print(f'\nVencedor: Jogador {msg["vencedor"] + 1}! Jogo encerrado.')
                    sys.exit(0)
                elif msg['type'] == 'desconexao':
                    print(f'Jogador {msg["jogador"] + 1} desconectado.')
                elif msg['type'] == 'fim':
                    print(msg['msg'])
                    sys.exit(0)
                elif msg['type'] == 'erro':
                    print(f'Erro: {msg["msg"]}')
                    if msg['msg'].startswith('Servidor cheio'):
                        sys.exit(0)
                elif msg['type'] == 'heartbeat':
                    conn.sendall(json.dumps({'type': 'heartbeat_resp'}).encode() + b'\n')
                elif msg['type'] == 'sucesso':
                    pass
        except socket.timeout:
            continue
        except Exception as e:
            print(f"[Cliente] Erro na conexão: {e}")
            break
    print('Conexão perdida.')
    sys.exit(0)

def main():
    global is_meu_turno, jogo_iniciado
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.connect((HOST, PORT))
        except Exception as e:
            print(f"Não foi possível conectar ao servidor: {e}")
            return
        print('Conectado ao servidor. Aguarde o outro jogador.')
        threading.Thread(target=receber_mensagens, args=(s,), daemon=True).start()
        while True:
            if jogo_iniciado and is_meu_turno:
                print('\n=== Comandos Disponíveis ===')
                print('Use letras maiúsculas para territórios (A, B, C, D).')
                print('- atacar <de> <para>: Ataca de um território seu (<de>, com >1 tropa) para um inimigo adjacente (<para>).')
                print('  Exemplo: atacar A B (tenta conquistar B a partir de A).')
                print('- mover <de> <para> <qtd>: Move <qtd> tropas de um território seu (<de>) para outro seu adjacente (<para>).')
                print('  Exemplo: mover A B 3 (move 3 tropas de A para B).')
                print('- passar: Passa o turno sem ação.')
                acao = input('Digite o comando: ').strip()
                if not acao:
                    print('Comando vazio. Tente novamente.')
                    continue
                if acao.startswith('atacar'):
                    parts = acao.split()
                    if len(parts) == 3:
                        msg = {'type': 'acao', 'acao': {'tipo': 'atacar', 'de': parts[1].upper(), 'para': parts[2].upper()}}
                    else:
                        print('Formato inválido. Use: atacar <de> <para>')
                        continue
                elif acao.startswith('mover'):
                    parts = acao.split()
                    if len(parts) == 4:
                        try:
                            qtd = int(parts[3])
                            msg = {'type': 'acao', 'acao': {'tipo': 'mover', 'de': parts[1].upper(), 'para': parts[2].upper(), 'qtd': qtd}}
                        except ValueError:
                            print('Quantidade deve ser um número. Exemplo: mover A B 3')
                            continue
                    else:
                        print('Formato inválido. Use: mover <de> <para> <qtd>')
                        continue
                elif acao == 'passar':
                    msg = {'type': 'acao', 'acao': {'tipo': 'passar'}}
                else:
                    print('Comando inválido. Use atacar, mover ou passar.')
                    continue
                s.sendall(json.dumps(msg).encode() + b'\n')
            else:
                time.sleep(0.1)

if __name__ == '__main__':
    main()