from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, secrets, random, re, threading, os
HTML=Path(__file__).with_name('Morfomancia_Salas.html')
CARDS=json.loads(re.search(r'const cards\s*=\s*(\[.*?\]);',HTML.read_text(encoding='utf-8'))[1]); PAIRS=json.loads(re.search(r'const GUT_PAIRS=(.*?);',HTML.read_text(encoding='utf-8'))[1]); rooms={}; lock=threading.Lock()
def advance(s):
 if not s['pending']:
  s['done']=all(x is not None for x in s['board']);s['turn']=1-s['turn']
class Handler(BaseHTTPRequestHandler):
 def send(self,data,status=200,kind='application/json'):
  b=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path.split('?')[0] in ('/','/Morfomancia_Salas.html'):self.send(HTML.read_bytes(),kind='text/html; charset=utf-8')
  else:self.send({'error':'Not found'},404)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length',0));assert 0<n<4096;d=json.loads(self.rfile.read(n));a=self.path.rsplit('/',1)[-1]
   with lock:self.send(self.action(a,d))
  except Exception as e:self.send({'error':str(e) or 'Ação inválida / Invalid action'},400)
 def action(self,a,d):
  if a=='create':
   code=secrets.token_hex(3).upper();t=secrets.token_urlsafe(24);rooms[code]={'tokens':{t:'0'},'rev':0,'started':False,'done':False,'pending':[],'logs':[],'formed':[],'board':[None]*9,'hands':[[],[]],'turn':0};return {'room':code,'token':t,'role':'0'}
  code=d.get('room');s=rooms[code]
  if a=='join':
   p=len(s['tokens']);assert p<2,'Sala cheia / Room full';t=secrets.token_urlsafe(24);s['tokens'][t]=str(p);s['rev']+=1
   if p==1:
    ids=random.sample(range(len(CARDS)),10);s['hands']=[ids[:5],ids[5:]];s['turn']=random.randrange(2);s['started']=True
   return {'room':code,'token':t,'role':str(p)}
  role=s['tokens'][d['token']];p=-1 if role=='teacher' else int(role)
  if a=='state':return {**{k:s[k] for k in ('rev','started','done','pending','board','turn','logs','formed')},'hand':s['hands'][p] if p>=0 else [],'score':[len(s['hands'][i])+sum(b is not None and b['p']==i for b in s['board']) for i in range(2)]}
  assert s['started'] and not s['done']
  if a=='move':
   assert p==s['turn'] and not s['pending'];i=d['i'];cid=d['id'];assert type(i)==int and 0<=i<9 and s['board'][i] is None and cid in s['hands'][p];s['hands'][p].remove(cid);s['board'][i]={'id':cid,'p':p}
   for j,x,y in [(i-3,0,3),(i+3,3,0),(i-1,1,2),(i+1,2,1)]:
    if not 0<=j<9 or (x in (1,2) and i//3!=j//3):continue
    b=s['board'][j]
    if b and b['p']!=p:
     a1,a2=CARDS[cid]['w'][x],CARDS[b['id']]['w'][y]; word=PAIRS.get('|'.join(sorted([a1,a2])))
     if word:
      b['p']=p;s['formed'].append({'a':a1,'b':a2,'word':word,'p':p,'move':sum(x is not None for x in s['board'])})
     s['logs'].insert(0,f'{a1} + {a2}: {word or "sem captura"}')
   advance(s)
  elif a=='judge':
   assert role=='teacher' and s['pending'] and type(d['valid'])==bool;q=s['pending'].pop(0)
   if d['valid']:s['board'][q['j']]['p']=s['turn']
   advance(s)
  else:raise ValueError('Invalid action')
  s['rev']+=1;return {'ok':True}
if __name__=='__main__':
 print('Morfomancia: http://localhost:8000 — compartilhe o IP do computador na rede local, porta 8000. Ctrl+C encerra.')
 ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8000'))),Handler).serve_forever()
