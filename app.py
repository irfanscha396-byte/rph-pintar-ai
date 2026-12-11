import json,os,re,uuid,datetime,hmac,hashlib,secrets
from urllib.parse import urlsplit
from pathlib import Path
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,Response,JSONResponse
from fastapi.staticfiles import StaticFiles
from jsonschema import validate
from kurikulum import connect,ROOT,FILES
from ai import generate,SCHEMAS,PLAN
from exporter import export,minutes
app=FastAPI(title='RPH Pintar',docs_url=None,redoc_url=None)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
def session_token():
 secret=os.getenv('SECRET_KEY','local-development-change-me').encode()
 password=os.getenv('RPH_APP_PASSWORD','')
 return hmac.new(secret,password.encode(),hashlib.sha256).hexdigest()
@app.middleware('http')
async def security_gate(request:Request,call_next):
 # Aplikasi boleh digunakan tanpa kata laluan ketika pembangunan setempat.
 protected=request.url.path.startswith('/api/') and request.url.path not in ('/api/auth','/api/login')
 password=os.getenv('RPH_APP_PASSWORD','')
 if protected and password:
  supplied=request.cookies.get('rph_session','')
  if not hmac.compare_digest(supplied,session_token()):return JSONResponse({'detail':'Sesi tamat. Log masuk semula.'},401)
 if request.method not in ('GET','HEAD','OPTIONS'):
  origin=request.headers.get('origin')
  if origin and urlsplit(origin).netloc.lower()!=request.headers.get('host','').lower():
   return JSONResponse({'detail':'Permintaan rentas laman ditolak.'},403)
 return await call_next(request)
@app.get('/')
def home():return FileResponse(ROOT/'static'/'index.html')
@app.get('/health')
def health():return {'ok':True}
@app.get('/api/auth')
def auth_status(request:Request):
 required=bool(os.getenv('RPH_APP_PASSWORD'))
 return {'required':required,'authenticated':not required or hmac.compare_digest(request.cookies.get('rph_session',''),session_token())}
@app.post('/api/login')
def login(payload:dict):
 password=os.getenv('RPH_APP_PASSWORD','')
 if not password:return {'ok':True}
 if not secrets.compare_digest(str(payload.get('password','')),password):raise HTTPException(401,'Kata laluan tidak tepat.')
 response=JSONResponse({'ok':True})
 response.set_cookie('rph_session',session_token(),httponly=True,secure=os.getenv('COOKIE_SECURE','true').lower()=='true',samesite='strict',max_age=60*60*24*14)
 return response
@app.post('/api/logout')
def logout():
 response=JSONResponse({'ok':True});response.delete_cookie('rph_session');return response
@app.get('/api/status')
def status():
 c=connect();rows=c.execute('SELECT subject,year FROM curriculum').fetchall();usage=c.execute('SELECT calls,tokens FROM usage WHERE day=?',(datetime.date.today().isoformat(),)).fetchone();c.close();return {'available':[dict(x) for x in rows],'ai':bool(os.getenv('OPENAI_API_KEY') and os.getenv('OPENAI_MODEL')),'usage':dict(usage) if usage else {'calls':0,'tokens':0}}
def curriculum(subject,year):
 c=connect();r=c.execute('SELECT content FROM curriculum WHERE subject=? AND year=?',(subject,year)).fetchone();c.close()
 if not r:raise HTTPException(404,'Data DSKP belum disediakan. Jalankan kurikulum.py dahulu.')
 return json.loads(r['content'])
@app.get('/api/curriculum/{subject}/{year}')
def get_curriculum(subject:str,year:int):
 d=curriculum(subject,year);return {k:v for k,v in d.items() if k!='pages'}
@app.get('/api/drafts')
def list_drafts():
 c=connect();r=c.execute('SELECT id,title,updated,content FROM drafts ORDER BY updated DESC').fetchall();c.close();return [{'id':x['id'],'title':x['title'],'updated':x['updated'],'subject':json.loads(x['content']).get('subject'),'year':json.loads(x['content']).get('year'),'date':json.loads(x['content']).get('basic',{}).get('date'),'generated':bool(json.loads(x['content']).get('plan',{}).get('steps'))} for x in r]
@app.get('/api/drafts/{id}')
def get_draft(id:str):
 c=connect();r=c.execute('SELECT content FROM drafts WHERE id=?',(id,)).fetchone();c.close()
 if not r:raise HTTPException(404,'Draf tidak ditemui.')
 return json.loads(r['content'])
@app.put('/api/drafts/{id}')
def save_draft(id:str,r:dict):
 if not re.fullmatch(r'[a-f0-9-]{36}',id):raise HTTPException(400,'ID tidak sah.')
 r['id']=id;title=r.get('title') or r.get('basic',{}).get('topic') or 'RPH tanpa tajuk';c=connect();c.execute('INSERT OR REPLACE INTO drafts VALUES(?,?,?,?)',(id,str(title)[:250],datetime.datetime.now().isoformat(timespec='seconds'),json.dumps(r,ensure_ascii=False)));c.commit();c.close();return {'id':id}
@app.delete('/api/drafts/{id}')
def delete(id:str):
 c=connect();c.execute('DELETE FROM drafts WHERE id=?',(id,));c.commit();c.close();return {'ok':True}
@app.get('/api/settings')
def settings():
 c=connect();r=c.execute("SELECT value FROM settings WHERE key='profile'").fetchone();c.close();return json.loads(r['value']) if r else {}
@app.put('/api/settings')
def save_settings(r:dict):
 c=connect();c.execute("INSERT OR REPLACE INTO settings VALUES('profile',?)",(json.dumps({k:str(r.get(k,''))[:250] for k in ['teacher','school']},ensure_ascii=False),));c.commit();c.close();return {'ok':True}
def core(r):
 issues=[];b=r.get('basic',{});d=curriculum(r.get('subject'),r.get('year'));sk=next((s for s in d['sk'] if s['code']==r.get('sk')),None);sps=[s for s in d['sp'] if s['code'] in r.get('sp',[]) and s['parent']==r.get('sk')]
 if not sk:issues.append('Pilih SK yang tersedia dalam DSKP.')
 if not sps or set(x['code'] for x in sps)!=set(r.get('sp',[])):issues.append('Pilih SP yang sah dan berada di bawah SK berkenaan.')
 if r.get('version')!=d['version']:issues.append('Versi kurikulum berubah. Pilih semula SK dan SP.')
 for k,l in [('teacher','Nama guru'),('school','Sekolah'),('class','Kelas'),('date','Tarikh'),('topic','Tajuk'),('theme','Tema')]:
  if not str(b.get(k,'')).strip():issues.append(l+' belum diisi.')
 try:datetime.date.fromisoformat(b['date']);duration=minutes(b['end'])-minutes(b['start']);assert 0<duration<=360
 except Exception:duration=0;issues.append('Tarikh atau tempoh PdP tidak sah (1–360 minit).')
 try:
  n=sum(int(b.get(k) or 0) for k in ['boys','girls']);assert n>0
  for k,a in [('boys','att_boys'),('girls','att_girls')]:assert int(b.get(k) or 0)>=0 and (b.get(a) in ['',None] or 0<=int(b[a])<=int(b.get(k) or 0))
 except Exception:n=0;issues.append('Bilangan murid atau kehadiran tidak sah.')
 return issues,d,sk,sps,duration,n

def checks(r,require_plan=True):
 issues,d,sk,sps,duration,n=core(r);o=r.get('objectives',[]);c=r.get('criteria',[]);plan=r.get('plan',{});steps=plan.get('steps',[]);bbm=plan.get('materials',[]);ass=plan.get('assessments',[])
 try:
  validate(o,SCHEMAS['objectives']);validate(c,SCHEMAS['criteria']);ids={x['id'] for x in o}
  if not o or len(ids)!=len(o) or any(not x['text'].strip() or not x['id'].strip() for x in o):issues.append('Objektif kosong atau ID berulang.')
  if {x['objective_id'] for x in c}!=ids or any(not x['text'].strip() for x in c):issues.append('Setiap objektif memerlukan kriteria kejayaan.')
  if require_plan:
   validate(plan,PLAN);stids={s['id'] for s in steps};bids={x['id'] for x in bbm}
   if len(stids)!=len(steps) or len(bids)!=len(bbm):issues.append('ID langkah atau BBM berulang.')
   if not steps or sum(s['duration'] for s in steps)!=duration or any(s['duration']<=0 for s in steps):issues.append('Jumlah masa langkah tidak sepadan dengan tempoh PdP.')
   if steps and ('induksi' not in steps[0]['name'].lower() or 'penutup' not in steps[-1]['name'].lower()):issues.append('Struktur mesti bermula set induksi dan berakhir penutup.')
   for s in steps:
    if not set(s['objectives'])<=ids or not set(s['materials'])<=bids:issues.append('Rujukan objektif atau BBM tidak sah: '+s['name'])
   for x in bbm:
    if x['quantity']<1 or not set(x['steps'])<=stids or set(x['steps'])!={s['id'] for s in steps if x['id'] in s['materials']}:issues.append('Semak kuantiti dan pautan BBM: '+x['name'])
   for a in ass:
    if a['objective_id'] not in ids or a['step_id'] not in stids or not a['evidence'].strip() or not any(s['id']==a['step_id'] and a['objective_id'] in s['objectives'] for s in steps):issues.append('Pemetaan pentaksiran tidak sah.')
   if {a['objective_id'] for a in ass}!=ids or set().union(*(set(s['objectives']) for s in steps))!=ids:issues.append('Setiap objektif perlu aktiviti dan pentaksiran.')
 except Exception:issues.append('Struktur objektif, kriteria atau pelan tidak menepati skema.')
 return list(dict.fromkeys(issues))
@app.post('/api/check')
def check(r:dict):return {'issues':checks(r)}
@app.post('/api/ai/{kind}')
def ai(kind:str,req:dict):
 r=req.get('rph',{});issues,d,sk,sps,duration,n=core(r)
 if issues:raise HTTPException(422,'; '.join(issues))
 if kind in ('plan','step','material'):
  issues=checks(r,False)
  if issues:raise HTTPException(422,'; '.join(issues))
 if kind not in SCHEMAS:raise HTTPException(400,'Fungsi AI tidak sah.')
 # Jangan hantar nama guru, sekolah, nama kelas, tarikh, kehadiran atau refleksi.
 b=r['basic'];context={'subject':r['subject'],'year':r['year'],'theme':b.get('theme'),'topic':b.get('topic'),'duration':duration,'pupils':n,'sk':sk,'sp':sps,'tp':[x for x in d['tp'] if (x.get('sk')==r['sk'] if r['subject']=='sejarah' else x['group']==sk['group'])],'constraints':r.get('constraints',''),'target':req.get('target'),'instruction':req.get('instruction','')}
 for k in ['objectives','criteria','psa','language','pbd','pedagogy','plan']:context[k]=r.get(k)
 try:return {'result':generate(kind,context)}
 except ValueError as e:raise HTTPException(400,str(e))
 except Exception as e:raise HTTPException(502,'Penjanaan AI gagal atau output tidak sah. Semak konfigurasi, sambungan dan had API; cuba semula. ('+type(e).__name__+')')
@app.post('/api/export')
def download(r:dict):
 issues=checks(r)
 if issues:raise HTTPException(422,'; '.join(issues))
 try:data=export(r,curriculum(r['subject'],r['year']))
 except Exception:raise HTTPException(500,'Penjanaan Word gagal. Semak data RPH.')
 name='RPH_'+('BahasaMelayu' if r['subject']=='bm' else 'Sejarah')+'_Tahun'+str(r['year'])+'_'+re.sub(r'[^a-zA-Z0-9_-]','_',r['basic']['class'])+'_'+r['basic']['date']+'.docx';return Response(data,media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':f'attachment; filename="{name}"'})
if __name__=='__main__':
 import uvicorn
 uvicorn.run(app,host='0.0.0.0',port=int(os.getenv('PORT','8000')))
