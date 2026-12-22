"""Servidor local dos apps (só neste computador, 127.0.0.1), no padrão dos apps de contenção."""
from __future__ import annotations

import json
import mimetypes
import threading
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

COMUM = Path(__file__).parent
RESULTADOS = COMUM.parents[1] / "resultados"
LIMITE = 20_000_000
TRAVA = threading.Lock()  # o Matplotlib não é seguro entre threads


class TratadorBase(BaseHTTPRequestHandler):
    """Cada app define a pasta da interface e as funções de GET e POST."""
    interface: Path
    GET: dict = {}
    POST: dict = {}

    def log_message(self, *a):
        pass

    def _enviar(self, dados, tipo, codigo=200, anexo=None):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if anexo:
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{urllib.parse.quote(anexo)}")
        self.end_headers()
        self.wfile.write(dados)

    def _json(self, d, codigo=200):
        self._enviar(json.dumps(d, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", codigo)

    def _arquivo(self, base, rel):
        alvo = (base / urllib.parse.unquote(rel)).resolve()
        if base.resolve() not in alvo.parents or not alvo.is_file():
            return self.send_error(404)
        tipo = {".js": "text/javascript", ".css": "text/css"}.get(alvo.suffix) or mimetypes.guess_type(alvo.name)[0] or "application/octet-stream"
        if tipo.startswith("text/"):
            tipo += "; charset=utf-8"
        self._enviar(alvo.read_bytes(), tipo, anexo=alvo.name if alvo.suffix in (".docx", ".csv", ".json") else None)

    def _local(self):
        """Recusa pedidos vindos de outros sites abertos no navegador."""
        porta = self.server.server_address[1]
        donos = {f"127.0.0.1:{porta}", f"localhost:{porta}"}
        origem = self.headers.get("Origin")
        if self.headers.get("Host") in donos and (not origem or origem.removeprefix("http://") in donos):
            return True
        self.send_error(403)
        return False

    def do_GET(self):
        if not self._local():
            return None
        c = urllib.parse.urlparse(self.path).path
        if c in ("/", "/index.html"):
            return self._arquivo(self.interface, "index.html")
        if c.startswith("/static/"):
            return self._arquivo(COMUM if c == "/static/estilo.css" else self.interface, c[8:])
        if c.startswith("/resultados/"):
            return self._arquivo(RESULTADOS, c[12:])
        return self._json(self.GET[c]()) if c in self.GET else self.send_error(404)

    def do_POST(self):
        if not self._local():
            return None
        f = self.POST.get(urllib.parse.urlparse(self.path).path)
        n = int(self.headers.get("Content-Length") or 0)
        if not f or n > LIMITE:
            return self.send_error(404 if not f else 413)
        try:
            d = json.loads(self.rfile.read(n))
            with TRAVA:
                r = f(d)
            return self._json(r)
        except PermissionError:
            return self._json({"erro": "Não consegui gravar a memória. Feche o PDF ou o Word desta obra e tente de novo."}, 400)
        except ValueError as e:
            return self._json({"erro": str(e)}, 400)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._json({"erro": f"Erro inesperado: {type(e).__name__}. Os detalhes estão na janela preta."}, 500)


class Servidor(ThreadingHTTPServer):
    """Porta exclusiva: se já estiver em uso, tenta a próxima."""
    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        import socket
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def servir(tratador, porta, abrir=True):
    """Abre a interface no navegador e atende até a janela ser fechada."""
    for p in range(porta, porta + 20):
        try:
            srv = Servidor(("127.0.0.1", p), tratador)
            break
        except OSError:
            continue
    else:
        raise SystemExit("Nenhuma porta livre para a interface.")
    url = f"http://127.0.0.1:{p}/"
    print(f"Programa aberto em {url}\nDeixe esta janela aberta. Para sair, feche a janela.")
    if abrir:
        threading.Timer(.8, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
