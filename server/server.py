import socket
import threading
import json
import time

# Configurações
HOST = '127.0.0.1'
PORT = 65432
MAX_PLAYERS = 2
HEARTBEAT_INTERVAL = 5  # Segundos
HEARTBEAT_TIMEOUT = 10  # Segundos

# Estado inicial do mapa
mapa = {
    'A': {'dono': None, 'tropas': 0},
    'B': {'dono': None, 'tropas': 0},
    'C': {'dono': None, 'tropas': 0},
    'D': {'dono': None, 'tropas': 0}
}

# Adjacências fixas
adjacencias = {
    'A': ['B', 'D'],
    'B': ['A', 'C'],
    'C': ['B', 'D'],
    'D': ['A', 'C']
}

jogadores = {}  # {conn: {'id': 0 ou 1, 'nome': 'JogadorX', 'alive': True}}
turno_atual = 0
jogo_iniciado = False
lock = threading.RLock()

def broadcast(mensagem):
    with lock:
        print(f"[Servidor] Broadcast: {mensagem}")
        for conn in list(jogadores.keys()):
            try:
                conn.sendall(json.dumps(mensagem).encode() + b'\n')
            except Exception as e:
                print(f"[Servidor] Erro ao enviar para um cliente: {e}")
                desconectar_cliente(conn)

def enviar_estado(conn=None):
    estado = {
        'type': 'estado',
        'mapa': mapa,
        'turno': turno_atual,
        'vencedor': verificar_vencedor()
    }
    print(f"[Servidor] Enviando estado: Turno {turno_atual}, Mapa {mapa}")
    if conn:
        try:
            conn.sendall(json.dumps(estado).encode() + b'\n')
        except Exception as e:
            print(f"[Servidor] Erro ao enviar estado para cliente específico: {e}")
    else:
        broadcast(estado)

def verificar_vencedor():
    donos = set([terr['dono'] for terr in mapa.values() if terr['dono'] is not None])
    if len(donos) == 1:
        return list(donos)[0]
    return None

def adicionar_reforcos(jogador_id):
    with lock:
        territorios_controlados = [terr for terr, info in mapa.items() if info['dono'] == jogador_id]
        num_reforcos = len(territorios_controlados)  # 1 tropa por território
        if num_reforcos > 0:
            # Encontrar território com menos tropas
            min_tropas_terr = min(territorios_controlados, key=lambda t: mapa[t]['tropas'])
            mapa[min_tropas_terr]['tropas'] += num_reforcos
            print(f"[Servidor] Adicionado {num_reforcos} tropas para Jogador {jogador_id + 1} em {min_tropas_terr}")

def processar_acao(jogador_id, acao):
    with lock:
        if jogador_id != turno_atual:
            return {'type': 'erro', 'msg': 'Não é seu turno'}
        
        if acao['tipo'] == 'atacar':
            de = acao['de']
            para = acao['para']
            if mapa[de]['dono'] != jogador_id or mapa[de]['tropas'] <= 1:
                return {'type': 'erro', 'msg': 'Ataque inválido: Verifique tropas ou dono.'}
            if mapa[para]['dono'] == jogador_id or para not in adjacencias[de]:
                return {'type': 'erro', 'msg': 'Destino inválido: Deve ser inimigo adjacente.'}
            tropas_atk = mapa[de]['tropas'] - 1
            tropas_def = mapa[para]['tropas']
            if tropas_atk > tropas_def:
                mapa[de]['tropas'] = 1
                mapa[para]['tropas'] = tropas_atk - tropas_def
                mapa[para]['dono'] = jogador_id
            elif tropas_atk < tropas_def:
                mapa[de]['tropas'] = 1
                mapa[para]['tropas'] = tropas_def - tropas_atk
            else:
                mapa[de]['tropas'] = 1
                mapa[para]['tropas'] = 0
                mapa[para]['dono'] = None
            adicionar_reforcos(jogador_id)  # Reforços após ação
            proximo_turno()
            return {'type': 'sucesso'}
        
        elif acao['tipo'] == 'mover':
            de = acao['de']
            para = acao['para']
            qtd = acao['qtd']
            if mapa[de]['dono'] != jogador_id or mapa[para]['dono'] != jogador_id or para not in adjacencias[de]:
                return {'type': 'erro', 'msg': 'Movimento inválido: Territórios devem ser seus e adjacentes.'}
            if qtd < 1 or qtd >= mapa[de]['tropas']:
                return {'type': 'erro', 'msg': 'Quantidade inválida: Deixe pelo menos 1 tropa na origem.'}
            mapa[de]['tropas'] -= qtd
            mapa[para]['tropas'] += qtd
            adicionar_reforcos(jogador_id)
            proximo_turno()
            return {'type': 'sucesso'}
        
        elif acao['tipo'] == 'passar':
            adicionar_reforcos(jogador_id)
            proximo_turno()
            return {'type': 'sucesso'}
        
        return {'type': 'erro', 'msg': 'Ação inválida: Use atacar, mover ou passar.'}

def proximo_turno():
    global turno_atual
    turno_atual = (turno_atual + 1) % MAX_PLAYERS
    enviar_estado()

def desconectar_cliente(conn):
    with lock:
        if conn in jogadores:
            jogador_id = jogadores[conn]['id']
            print(f"[Servidor] Jogador {jogador_id + 1} desconectado")
            del jogadores[conn]
            broadcast({'type': 'desconexao', 'jogador': jogador_id})
            if len(jogadores) < MAX_PLAYERS and jogo_iniciado:
                broadcast({'type': 'fim', 'msg': 'Jogador desconectado. Jogo encerrado.'})

def heartbeat_thread():
    while True:
        time.sleep(HEARTBEAT_INTERVAL)
        with lock:
            for conn, info in list(jogadores.items()):
                if info['alive']:
                    try:
                        conn.sendall(json.dumps({'type': 'heartbeat'}).encode() + b'\n')
                        print(f"[Servidor] Enviado heartbeat para Jogador {info['id'] + 1}")
                        info['last_heartbeat'] = time.time()
                    except:
                        desconectar_cliente(conn)
                if time.time() - info.get('last_heartbeat', 0) > HEARTBEAT_TIMEOUT:
                    desconectar_cliente(conn)

def handle_client(conn, addr):
    global jogo_iniciado
    with lock:
        if len(jogadores) >= MAX_PLAYERS:
            print(f"[Servidor] Rejeitando conexão de {addr}: Servidor cheio")
            try:
                conn.sendall(json.dumps({'type': 'erro', 'msg': 'Servidor cheio (máximo 2 jogadores)'}).encode() + b'\n')
                time.sleep(0.1)
                conn.close()
            except Exception as e:
                print(f"[Servidor] Erro ao rejeitar cliente: {e}")
            return
        jogador_id = len(jogadores)
        jogadores[conn] = {'id': jogador_id, 'nome': f'Jogador{jogador_id+1}', 'alive': True, 'last_heartbeat': time.time()}
        print(f"[Servidor] Jogador {jogador_id + 1} conectado de {addr}")
        try:
            conn.sendall(json.dumps({'type': 'bemvindo', 'id': jogador_id}).encode() + b'\n')
        except Exception as e:
            print(f"[Servidor] Erro ao enviar bem-vindo para Jogador {jogador_id + 1}: {e}")
            desconectar_cliente(conn)
            return
        if len(jogadores) == MAX_PLAYERS:
            print("[Servidor] Dois jogadores conectados, iniciando jogo")
            mapa['A']['dono'] = 0
            mapa['A']['tropas'] = 5
            mapa['B']['dono'] = 0
            mapa['B']['tropas'] = 5
            mapa['C']['dono'] = 1
            mapa['C']['tropas'] = 5
            mapa['D']['dono'] = 1
            mapa['D']['tropas'] = 5
            jogo_iniciado = True
            broadcast({'type': 'inicio'})
            time.sleep(0.5)
            enviar_estado()
    
    while True:
        try:
            conn.settimeout(1.0)
            data = conn.recv(1024)
            if not data:
                break
            msg = json.loads(data.decode())
            print(f"[Servidor] Recebido de Jogador {jogadores[conn]['id'] + 1}: {msg}")
            if msg['type'] == 'heartbeat_resp':
                with lock:
                    jogadores[conn]['last_heartbeat'] = time.time()
            elif msg['type'] == 'acao':
                resp = processar_acao(jogadores[conn]['id'], msg['acao'])
                conn.sendall(json.dumps(resp).encode() + b'\n')
                if resp['type'] == 'sucesso':
                    vencedor = verificar_vencedor()
                    if vencedor is not None:
                        broadcast({'type': 'vitoria', 'vencedor': vencedor})
                    else:
                        enviar_estado()
        except socket.timeout:
            continue
        except Exception as e:
            print(f"[Servidor] Erro na conexão com Jogador {jogadores[conn]['id'] + 1}: {e}")
            break
    desconectar_cliente(conn)
    conn.close()

def main():
    threading.Thread(target=heartbeat_thread, daemon=True).start()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen()
        print(f"[Servidor] Rodando em {HOST}:{PORT}")
        while True:
            try:
                conn, addr = s.accept()
                threading.Thread(target=handle_client, args=(conn, addr)).start()
            except Exception as e:
                print(f"[Servidor] Erro ao aceitar conexão: {e}")
                continue

if __name__ == '__main__':
    main()