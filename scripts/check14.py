"""Isolated API smoke tests using PostgreSQL WASM, no network."""
import subprocess,sys,re,json,os,contextlib,secrets
sys.path.insert(0,'backend')
os.environ.update(ADMIN_USERNAME='check',ADMIN_PASSWORD=secrets.token_hex(16),AUTH_SECRET=secrets.token_hex(32),DEMO_SEED='0')
import zhuguang_api.db as db
proc=subprocess.Popen(['node','scripts/db-test.mjs'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
class SQL:
 def execute(self,q,args=()):
  vals=[]
  def sub(m):
   vals.append(args[m[1]] if m[1] else args[len(vals)])
   return '$'+str(len(vals))
  q=re.sub(r'%(?:\((\w+)\))?s',sub,q)
  print(json.dumps([q,vals],default=str),file=proc.stdin,flush=True)
  self.rows=json.loads(proc.stdout.readline())
  assert isinstance(self.rows,list),(q,self.rows)
  for row in self.rows:
   if 'updated_at' in row:
    from datetime import datetime
    row['updated_at']=datetime.fromisoformat(row['updated_at'])
  return self
 def fetchone(self):return next(iter(self.rows),None)
 def fetchall(self):return self.rows
@contextlib.contextmanager
def conn():
 c=SQL()
 c.execute('BEGIN')
 try: yield c
 except:
  c.execute('ROLLBACK')
  raise
 else:c.execute('COMMIT')
db.db=conn
db.init_schema=lambda:None
from zhuguang_api.main import app
from fastapi.testclient import TestClient
client=TestClient(app)
def call(path,body=None,status=200,method=None):
 r=client.request(method or ('GET' if body is None else 'POST'),'/api/'+path,json=body)
 assert r.status_code==status,(path,r.status_code,r.text[:250])
 return r.json()
call('leads',status=401)
token=call('auth/login',dict(username='check',password=os.environ['ADMIN_PASSWORD']))['token']
client.headers['Authorization']='Bearer '+token
assert client.get('/ready').status_code==200
lead=call('leads',dict(company_name='Demo-AU'))
path='leads/'+lead['id']
body=dict(company_name='Demo-AU',stage='qualified',expected_version=lead['updated_at'])
call(path,body,method='PATCH')
call(path,body,409,'PATCH')
print('auth, readiness, optimistic lock OK')
for status in ('new','following','quoted','won'):
 call('inquiries',dict(customer_name='Demo-AU',lead_id=lead['id'],status=status,source='Instagram'))
assert len(call('inquiries'))==4
call('marketing',dict(title='Demo',channel='Instagram'))
for a in ['research','acquisition','crm','trade_ops']:
 call('agents/tasks',dict(agent_code=a,title='Demo',task_type=a))
print('inquiries, marketing, four queues OK')
def quote(item,status=200):
 return call('quotes',dict(lead_id=lead['id'],items=[item]),status)
quote(dict(name='Lamp',qty=0,unit_price=12.50),422)
quote(dict(name='Lamp',qty=1),422)
q=quote(dict(name='Lamp',qty=3,unit_price=12.50))
assert float(q['total'])==37.5
path='quotes/'+q['id']
def submit():
 return 'agents/tasks/'+call(path+'/review',{})['id']+'/'
t=submit()
call(t+'simulate',{},409)
call(t+'reject',{})
call(t+'simulate',{},409)
t=submit()
call(t+'approve',{})
call(t+'revoke',{})
call(t+'simulate',{},409)
t=submit()
call(t+'approve',{})
call(path,dict(notes='revised'),method='PATCH')
call(t+'simulate',{},409)
t=submit()
call(t+'approve',{})
assert call(t+'simulate',{})['result']['receipt'].startswith('SIM-')
call(t+'simulate',{},409)
call(path+'/review',{},409)
assert SQL().execute("select count(*)::int as n from audit_logs where action='simulate'").fetchone()['n']==1
print('quote math, validation, rejection, revocation, stale version, duplicate simulation OK')
assert call('analytics')['sources'][0]['rate']==25
print('source rate 25% OK')
