#!/usr/bin/env python3
import http.server
import socketserver
import urllib.parse

INDEX_HTML = """<!doctype html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TB371FC Jelly Scheme Test</title>
<style>html,body{margin:0;padding:0;height:100%;} a{display:flex;align-items:center;justify-content:center;height:25vh;width:100vw;font-size:28px;font-family:sans-serif;border-bottom:2px solid #ccc;box-sizing:border-box;}</style>
</head>
<body>
  <a id="manual-baidu" href="baiduboxapp://utils?src=manual">1. Manual Click: baiduboxapp://utils?src=manual</a>
  <a id="intent-valid" href="intent://utils#Intent;scheme=baiduboxapp;package=com.baidu.searchbox.nonexistent;S.browser_fallback_url=http%3A%2F%2F127.0.0.1%3A18080%2Ffallback_ok.html;end">2. Intent Valid HTTP Fallback</a>
  <a id="intent-invalid" href="intent://utils#Intent;scheme=baiduboxapp;package=com.baidu.searchbox.nonexistent;S.browser_fallback_url=javascript%3Aalert(1);end">3. Intent Invalid JS Fallback</a>
  <a id="http-redir" href="/redirect302">4. Normal HTTP 302 Redirect</a>
  <script>
    setTimeout(function() {
      window.location.href = "baiduboxapp://utils?src=auto";
    }, 500);
  </script>
</body>
</html>
"""

FALLBACK_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>Fallback OK</title></head>
<body style="font-family:sans-serif;font-size:24px;padding:24px;">
  <h2>INTENT_HTTP_FALLBACK_OK</h2>
  <p>Valid HTTP browser_fallback_url loaded cleanly.</p>
</body></html>
"""

REDIR_TARGET_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>Redirect OK</title></head>
<body style="font-family:sans-serif;font-size:24px;padding:24px;">
  <h2>NORMAL_HTTP_302_REDIRECT_OK</h2>
  <p>Normal HTTP 302 redirect works cleanly.</p>
</body></html>
"""

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(INDEX_HTML.encode("utf-8"))
        elif path == "/redirect302":
            self.send_response(302)
            self.send_header("Location", "/redirect_target.html")
            self.end_headers()
        elif path == "/redirect_target.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(REDIR_TARGET_HTML.encode("utf-8"))
        elif path == "/fallback_ok.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(FALLBACK_HTML.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, fmt, *args):
        print(f"TEST_HTTP {self.address_string()} - {fmt % args}", flush=True)

with socketserver.TCPServer(("127.0.0.1", 18080), Handler) as httpd:
    print("SERVING http://127.0.0.1:18080", flush=True)
    httpd.serve_forever()
