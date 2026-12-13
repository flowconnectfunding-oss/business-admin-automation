"""Small Business Admin — dependency-free local demo."""
import csv
import io
import json
import sqlite3
import os
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('ADMIN_DB', ROOT / 'demo.sqlite3'))


def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY, customer TEXT NOT NULL, service TEXT NOT NULL,
            cents INTEGER NOT NULL CHECK(cents > 0), status TEXT NOT NULL CHECK(status IN ('Pending','Paid')),
            created TEXT NOT NULL)''')
        con.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY)')
        if not con.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
            con.executemany('INSERT INTO orders(customer,service,cents,status,created) VALUES(?,?,?,?,?)', [
                ('Demo Customer A','Website maintenance',18000,'Paid',date.today().isoformat()),
                ('Demo Customer B','Monthly reporting',12000,'Pending',date.today().isoformat()),
                ('Demo Customer C','Data cleanup',9500,'Paid',date.today().isoformat())])
            con.execute("INSERT INTO settings VALUES ('seeded')")


def validate(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object.')
    customer, service = data.get('customer'), data.get('service')
    cents = data.get('cents')
    status = data.get('status', 'Pending')
    if not isinstance(customer,str) or not customer.strip() or len(customer)>120:
        raise ValueError('Customer is required (max 120 characters).')
    if not isinstance(service,str) or not service.strip() or len(service)>160:
        raise ValueError('Service is required (max 160 characters).')
    if type(cents) is not int or not 1 <= cents <= 100_000_000:
        raise ValueError('Amount must be between 0.01 and 1,000,000.00 SGD.')
    if status not in ('Pending','Paid'):
        raise ValueError('Invalid payment status.')
    return customer.strip(), service.strip(), cents, status, date.today().isoformat()


def list_orders():
    with connect() as con:
        return [dict(row) for row in con.execute('SELECT * FROM orders ORDER BY id DESC')]


def summary(rows):
    paid = sum(r['cents'] for r in rows if r['status']=='Paid')
    pending = sum(r['cents'] for r in rows if r['status']=='Pending')
    return {'paid_cents':paid, 'pending_cents':pending, 'total_cents':paid+pending,
            'orders':len(rows), 'customers':len({r['customer'].casefold() for r in rows})}


def csv_safe(s):
    return "'"+s if s.lstrip().startswith(('=', '+', '-', '@')) or s.startswith(('\t','\r','\n')) else s


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, mime='application/json; charset=utf-8', headers=None):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'")
        for k,v in (headers or {}).items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(body)

    def reply(self,status,data):
        self.respond(status,json.dumps(data).encode())

    def body_json(self):
        if self.headers.get_content_type() != 'application/json':
            raise ValueError('Content-Type must be application/json.')
        size = int(self.headers.get('Content-Length','0'))
        if not 0 < size <= 16384: raise ValueError('Invalid request size.')
        return json.loads(self.rfile.read(size))

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ('/','/app.js','/style.css'):
            name,mime={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}[path]
            return self.respond(200,(ROOT/'static'/name).read_bytes(),mime+'; charset=utf-8')
        if path=='/api/orders': return self.reply(200,list_orders())
        if path=='/api/summary': return self.reply(200,summary(list_orders()))
        if path=='/api/export':
            buf=io.StringIO(); writer=csv.writer(buf)
            writer.writerow(['ID','Customer','Service','Amount (SGD)','Status','Date'])
            for r in list_orders():
                writer.writerow([r['id'],csv_safe(r['customer']),csv_safe(r['service']),f"{r['cents']//100}.{r['cents']%100:02d}",r['status'],r['created']])
            return self.respond(200,buf.getvalue().encode('utf-8-sig'),'text/csv; charset=utf-8',{'Content-Disposition':'attachment; filename="orders.csv"'})
        self.reply(404,{'error':'Not found.'})

    def do_POST(self):
        if urlparse(self.path).path!='/api/orders': return self.reply(404,{'error':'Not found.'})
        try: values=validate(self.body_json())
        except (ValueError,TypeError): return self.reply(400,{'error':'Invalid order. Check customer, service, amount and status.'})
        with connect() as con:
            cur=con.execute('INSERT INTO orders(customer,service,cents,status,created) VALUES(?,?,?,?,?)',values)
            row=dict(con.execute('SELECT * FROM orders WHERE id=?',(cur.lastrowid,)).fetchone())
        self.reply(201,row)

    def do_PATCH(self):
        parts=urlparse(self.path).path.split('/')
        if len(parts)!=4 or parts[1:3]!=['api','orders'] or not parts[3].isdigit() or len(parts[3])>18:
            return self.reply(404,{'error':'Not found.'})
        try:
            data=self.body_json()
            if not isinstance(data,dict) or data.get('status') not in ('Paid','Pending'): raise ValueError()
        except (ValueError,TypeError): return self.reply(400,{'error':'Invalid status.'})
        with connect() as con:
            cur=con.execute('UPDATE orders SET status=? WHERE id=?',(data['status'],int(parts[3])))
            if not cur.rowcount: return self.reply(404,{'error':'Order not found.'})
        self.reply(200,{'ok':True})


if __name__=='__main__':
    init_db()
    port=int(os.environ.get('PORT','8000'))
    print(f'Local demo: http://127.0.0.1:{port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
