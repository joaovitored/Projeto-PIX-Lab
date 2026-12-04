"""Servidor HTTP local. Não é um serviço bancário real."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
from app.banco import Banco

HTML = Path(__file__).with_name('index.html')


def criar_servidor(banco, porta=0):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Não registrar URL ou corpo de requisições.

        def responder(self, status, dados, tipo='application/json; charset=utf-8'):
            corpo = dados if isinstance(dados, bytes) else json.dumps(dados, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(len(corpo)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(corpo)

        def do_GET(self):
            if self.path == '/':
                self.responder(200, HTML.read_bytes(), 'text/html; charset=utf-8')
            elif self.path == '/api/estado':
                self.responder(200, banco.estado())
            else:
                self.responder(404, {'mensagem': 'Não encontrado.'})

        def do_POST(self):
            rotas = {'/api/revisar': banco.revisar, '/api/confirmar': banco.confirmar}
            if self.path not in rotas:
                self.responder(404, {'mensagem': 'Não encontrado.'})
                return
            try:
                tamanho = int(self.headers.get('Content-Length', '0'))
                if not 0 < tamanho <= 8192:
                    raise ValueError()
                dados = json.loads(self.rfile.read(tamanho))
                if not isinstance(dados, dict):
                    raise ValueError()
            except (ValueError, UnicodeError):
                self.responder(400, {'mensagem': 'JSON inválido.'})
                return
            status, resposta = rotas[self.path](dados)
            self.responder(status, resposta)

    return ThreadingHTTPServer(('127.0.0.1', porta), Handler)


def main():
    parser = argparse.ArgumentParser(description='Simulador local PIX')
    parser.add_argument('--porta', type=int, default=8000)
    parser.add_argument('--hora', default='15:00:00')
    args = parser.parse_args()
    banco = Banco(args.hora, 'logs/manual.jsonl')
    with criar_servidor(banco, args.porta) as servidor:
        print(f'PIX simulado: http://127.0.0.1:{servidor.server_port} | Hora fictícia: {args.hora}', flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
