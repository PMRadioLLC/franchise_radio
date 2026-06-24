import json
import os
import urllib.request
import urllib.parse
import base64
from http.server import HTTPServer, SimpleHTTPRequestHandler

MAILGUN_API_KEY = os.environ['MAILGUN_API_KEY']
MAILGUN_DOMAIN  = 'funasia.net'
TO_EMAIL        = 'franchise@funasia.net'


class Handler(SimpleHTTPRequestHandler):

    def do_OPTIONS(self):
        self._cors()
        self.end_headers()

    def do_POST(self):
        if self.path != '/api/inquiry':
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get('Content-Length', 0))
        try:
            data = json.loads(self.rfile.read(length))
            send_mailgun(data)
            self._json(200, {'success': True})
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            self._json(502, {'success': False, 'error': body})
        except Exception as e:
            self._json(500, {'success': False, 'error': str(e)})

    # ── helpers ──────────────────────────────────────────────────────────────

    def _cors(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin',  '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header('Content-Type',                'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass  # suppress default request logs


def send_mailgun(data):
    first    = data.get('firstName', '').strip()
    last     = data.get('lastName',  '').strip()
    email    = data.get('email',     '').strip()
    phone    = data.get('phone',     '').strip()
    market   = data.get('market',    '').strip()
    language = data.get('language',  '').strip()
    message  = data.get('message',   '').strip()

    text = (
        f"New Franchise Inquiry\n"
        f"{'='*40}\n"
        f"Name:           {first} {last}\n"
        f"Email:          {email}\n"
        f"Phone:          {phone}\n"
        f"Target Market:  {market}\n"
        f"Language Focus: {language}\n\n"
        f"Message:\n{message}\n"
    )

    html = f"""
<h2 style="color:#c0272d;">New Franchise Inquiry — FunAsia Radio</h2>
<table style="font-family:sans-serif;font-size:14px;border-collapse:collapse;">
  <tr><td style="padding:6px 16px 6px 0;color:#888;">Name</td><td><strong>{first} {last}</strong></td></tr>
  <tr><td style="padding:6px 16px 6px 0;color:#888;">Email</td><td><a href="mailto:{email}">{email}</a></td></tr>
  <tr><td style="padding:6px 16px 6px 0;color:#888;">Phone</td><td>{phone}</td></tr>
  <tr><td style="padding:6px 16px 6px 0;color:#888;">Target Market</td><td>{market}</td></tr>
  <tr><td style="padding:6px 16px 6px 0;color:#888;">Language Focus</td><td>{language}</td></tr>
</table>
<h3 style="font-family:sans-serif;margin-top:20px;">Message</h3>
<p style="font-family:sans-serif;font-size:14px;white-space:pre-wrap;">{message}</p>
"""

    params = urllib.parse.urlencode({
        'from':     f'FunAsia Franchise Form <no-reply@{MAILGUN_DOMAIN}>',
        'to':       TO_EMAIL,
        'reply-to': email,
        'subject':  f'New Franchise Inquiry from {first} {last} — {market}',
        'text':     text,
        'html':     html,
    }).encode()

    credentials = base64.b64encode(f'api:{MAILGUN_API_KEY}'.encode()).decode()

    req = urllib.request.Request(
        f'https://api.mailgun.net/v3/{MAILGUN_DOMAIN}/messages',
        data=params,
        headers={
            'Authorization': f'Basic {credentials}',
            'Content-Type':  'application/x-www-form-urlencoded',
        },
        method='POST',
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 3456))
    server = HTTPServer(('', port), Handler)
    print(f'Serving on port {port}')
    server.serve_forever()
