import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
import app

class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();app.DB=Path(cls.tmp.name)/'test.sqlite3';app.init_db()
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.tmp.cleanup()
    def call(self,path,method='GET',data=None):
        req=Request(self.base+path,data=None if data is None else json.dumps(data).encode(),method=method,headers={'Content-Type':'application/json'})
        try:
            with urlopen(req,timeout=5) as response: return response.status,response.read()
        except HTTPError as e: return e.code,e.read()
    def test_dashboard_and_assets(self):
        for path in ('/','/app.js','/style.css'): self.assertEqual(self.call(path)[0],200)
        self.assertIn(b'Small Business Admin',self.call('/')[1])
    def test_create_and_update(self):
        before=json.loads(self.call('/api/summary')[1]);status,body=self.call('/api/orders','POST',{'customer':'Test','service':'Service','cents':1234,'status':'Pending'});self.assertEqual(status,201)
        row=json.loads(body);self.assertEqual(row['cents'],1234)
        self.assertEqual(self.call('/api/orders/'+str(row['id']),'PATCH',{'status':'Paid'})[0],200)
        after=json.loads(self.call('/api/summary')[1]);self.assertEqual(after['paid_cents'],before['paid_cents']+1234);self.assertEqual(after['orders'],before['orders']+1)
    def test_reject_invalid(self):
        for cents in (0,-1,1.5,True,'100'):
            self.assertEqual(self.call('/api/orders','POST',{'customer':'A','service':'B','cents':cents})[0],400)
        self.assertEqual(self.call('/api/orders','POST',{'customer':' ','service':'B','cents':1})[0],400)
        self.assertEqual(self.call('/api/orders/1','PATCH',{'status':'Unknown'})[0],400)
    def test_missing_order(self): self.assertEqual(self.call('/api/orders/999999','PATCH',{'status':'Paid'})[0],404)
    def test_csv_export(self):
        self.assertEqual(self.call('/api/orders','POST',{'customer':'=1+1','service':'Demo','cents':1})[0],201)
        status,body=self.call('/api/export');self.assertEqual(status,200);self.assertIn(b'Amount (SGD)',body);self.assertIn(b"'=1+1",body)
    def test_seed_idempotency(self):
        before=len(app.list_orders());app.init_db();self.assertEqual(len(app.list_orders()),before)
    def test_totals(self):
        s=app.summary([{'customer':'A','status':'Paid','cents':100},{'customer':'a','status':'Pending','cents':250}]);self.assertEqual(s,{'paid_cents':100,'pending_cents':250,'total_cents':350,'orders':2,'customers':1})
    def test_persistence(self):
        code,body=self.call('/api/orders','POST',{'customer':'Persistence','service':'Test','cents':111});self.assertEqual(code,201)
        with app.connect() as con: self.assertEqual(con.execute('SELECT cents FROM orders WHERE id=?',(json.loads(body)['id'],)).fetchone()['cents'],111)

if __name__=='__main__': unittest.main(verbosity=2)
