"""Owned loopback transport into network-disabled native fixture namespaces.

Only carries bytes to the named fixture's fixed localhost port. It supplies no
search/route results and performs no fault injection or response substitution.
"""
import base64
import hashlib
import http.server
import json
import os
import select
import signal
import subprocess
import threading
import time

FORWARD = r'''
import sys,json,base64,urllib.request,urllib.error
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
for line in sys.stdin:
 try:
  assert len(line)<=2<<20
  v=json.loads(line)
  assert v['method'] in ['GET','POST'] and v['path'].startswith('/') and not v['path'].startswith('//')
  body=base64.b64decode(v['body'],validate=True) if v['body'] else None
  assert body is None or len(body)<=1<<20
  req=urllib.request.Request('http://127.0.0.1:'+sys.argv[1]+v['path'],data=body,method=v['method'],headers={'Content-Type':'application/json','Accept':'application/json'})
  try:r=opener.open(req,timeout=3)
  except urllib.error.HTTPError as e:r=e
  with r:
   raw=r.read((4<<20)+1);assert len(raw)<=4<<20
   print(json.dumps({'status':r.status,'content_type':r.headers.get('Content-Type','application/json'),'body':base64.b64encode(raw).decode()}),flush=True)
 except Exception:
  print(json.dumps({'transport_error':'native_http_unavailable'}),flush=True)
'''


class NativeBridge:
    def __init__(self, name, native_port):
        self.name, self.native_port = name, native_port
        self.events = []
        self.lock = threading.Lock()
        self.child = subprocess.Popen(['docker', 'exec', '-i', name, 'python3', '-u', '-c', FORWARD, str(native_port)],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      text=True, bufsize=1, start_new_session=True)
        owner = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                self.forward()

            def do_POST(self):
                self.forward()

            def forward(self):
                at = time.monotonic()
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                    assert 0 <= length <= 1<<20
                    raw = self.rfile.read(length)
                    payload = dict(method=self.command, path=self.path,
                                   body=base64.b64encode(raw).decode())
                    with owner.lock:
                        assert owner.child.poll() is None
                        owner.child.stdin.write(json.dumps(payload)+'\n')
                        owner.child.stdin.flush()
                        assert select.select([owner.child.stdout], [], [], 5)[0]
                        value = json.loads(owner.child.stdout.readline())
                    assert 'transport_error' not in value
                    body = base64.b64decode(value['body'], validate=True)
                    assert len(body) <= 4<<20 and 100 <= value['status'] <= 599
                    self.send_response(value['status'])
                    self.send_header('Content-Type', value['content_type'])
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    owner.events.append(dict(operation='native_fixture_transport', stage='forward',
                                             run_id=owner.name,
                                             elapsed_seconds=time.monotonic()-at, error_kind='none',
                                             status=value['status'], response_bytes=len(body),
                                             unmodified_response_sha256=hashlib.sha256(body).hexdigest()))
                except Exception:
                    owner.events.append(dict(operation='native_fixture_transport', stage='forward',
                                             run_id=owner.name,
                                             elapsed_seconds=time.monotonic()-at,
                                             error_kind='owned_native_transport_unavailable', status=503))
                    body = b'{"code":"OWNED_NATIVE_TRANSPORT_UNAVAILABLE"}\n'
                    try:
                        self.send_response(503)
                        self.send_header('Content-Type', 'application/json')
                        self.send_header('Content-Length', str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                    except OSError:
                        pass

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = 'http://127.0.0.1:'+str(self.server.server_port)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        try:
            self.child.stdin.close()
        except OSError:
            pass
        try:
            self.child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(self.child.pid, signal.SIGTERM)
                self.child.wait(timeout=5)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(self.child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                self.child.wait(timeout=5)
