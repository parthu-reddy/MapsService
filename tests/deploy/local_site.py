"""A keep-alive HTTP server on 127.0.0.1 standing in for the public hostname, so connection reuse, drops and concurrency
are real. Patch http.client.HTTPSConnection with `site.connect`."""
import http.client
import http.server
import threading


class LocalSite:
    """answer(handler) -> (status, headers, body), or None to drop the connection without a byte. `asked` lists every
    request path as received and `accepted` counts connections."""

    def __init__(self, answer, timeout=10):
        self.asked, self.accepted, self.made, self.timeout = [], 0, [], timeout
        site = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.1'
            timeout = 10

            def setup(self):
                super().setup()
                site.accepted += 1  # one server thread accepts at a time; handlers of one test do not race on this

            def do_GET(self):
                site.asked.append(self.path)
                answered = answer(self)
                if answered is None:
                    self.close_connection = True
                    return
                status, headers, body = answered
                self.send_response(status)
                for name, value in headers.items():
                    self.send_header(name, value)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        class Server(http.server.ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, *_):
                pass  # a client that closed on purpose

        self.server = Server(('127.0.0.1', 0), Handler)

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()

    def connect(self, host, port, context=None, timeout=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_address[1], timeout=self.timeout)
        self.made.append(connection)
        return connection
