"""Ujian integrasi tempatan. Kandungan PdP dalam ujian ialah lekapan ujian, bukan output AI."""
import tempfile,unittest,uuid,os,json
from pathlib import Path
from fastapi.testclient import TestClient
from docx import Document
from io import BytesIO
from unittest.mock import patch
from app import app
from kurikulum import FILES

client=TestClient(app)
def fixture(subject,year):
 c=client.get(f'/api/curriculum/{subject}/{year}').json();sk=next(s for s in c['sk'] if any(p['parent']==s['code'] for p in c['sp']));sp=next(s for s in c['sp'] if s['parent']==sk['code']);
 steps=[]
 for i,(name,mins) in enumerate([('Set Induksi',5),('Langkah 1',15),('Langkah 2',15),('Langkah 3',20),('Penutup',5)],1):
  steps.append(dict(id=f'L{i}',name=name,activity='Aktiviti lekapan ujian',duration=mins,content='Kandungan ujian',mode='Individu',teacher=['Guru menerangkan tugasan.'],pupils=['Murid menjawab soalan.'],questions=['Apakah maklumat yang diperoleh?'],answers=['Jawapan mengikut isi pelajaran.'],objectives=['O1'] if i==4 else [],materials=['B1'] if i==4 else [],pedagogy=['Soal jawab'],assessment='Lisan' if i==4 else ''))
 criteria=[{'objective_id':'O1','text':'Murid menjawab tiga daripada empat soalan dengan tepat.'}]
 return dict(id=str(uuid.uuid4()),subject=subject,year=year,version=c['version'],group=sk['group'],sk=sk['code'],sp=[sp['code']],basic=dict(teacher='Guru Ujian',school='SK Ujian',date='2025-10-02',start='09:00',end='10:00',boys=12,girls=13,att_boys='',att_girls='',class_='Ujian',theme='Tema ujian',topic='Tajuk ujian',notes='',**{'class':'Ujian'}),objectives=[{'id':'O1','text':'Menjawab sekurang-kurangnya tiga daripada empat soalan dengan betul.'}],criteria=criteria,psa='Andaian untuk ujian.',language='Tatabahasa' if subject=='bm' else '',pbd=['Lisan'],pedagogy={'values':['Kerjasama'],'ki':['Komunikasi'],'modern':['Pembelajaran koperatif']},plan={'steps':steps,'materials':[{'id':'B1','name':'Kad ujian','quantity':25,'unit':'keping','steps':['L4'],'notes':'Satu setiap murid.','guide':'Sediakan 25 kad. Edarkan satu kad kepada setiap murid.'}],'assessments':[{'objective_id':'O1','step_id':'L4','method':'Lisan','instrument':'Senarai semak','evidence':'Tiga daripada empat jawapan betul.'}],'criteria':criteria},reflection={})
class Tests(unittest.TestCase):
 def test_01_combinations(self):
  self.assertEqual(len(client.get('/api/status').json()['available']),8)
  for subject,year in FILES:
   with self.subTest(subject=subject,year=year):
    c=client.get(f'/api/curriculum/{subject}/{year}').json();self.assertGreater(len(c['sk']),0);self.assertGreater(len(c['sp']),0)
    self.assertEqual(len(c['sp']),len({s['code'] for s in c['sp']}))
    r=fixture(subject,year);self.assertEqual(client.post('/api/check',json=r).json()['issues'],[])
    response=client.post('/api/export',json=r);self.assertEqual(response.status_code,200,response.text if response.status_code!=200 else '')
    doc=Document(BytesIO(response.content));self.assertGreaterEqual(len(doc.tables),5);self.assertEqual(len(doc.tables[2].columns),4)
 def test_02_draft(self):
  r=fixture('bm',5);i=r['id'];self.assertEqual(client.put('/api/drafts/'+i,json=r).status_code,200);self.assertEqual(client.get('/api/drafts/'+i).json(),r);self.assertTrue(any(x['id']==i for x in client.get('/api/drafts').json()));client.delete('/api/drafts/'+i);self.assertEqual(client.get('/api/drafts/'+i).status_code,404)
 def test_03_invalid(self):
  r=fixture('bm',5);r['plan']['steps'][0]['duration']=1;self.assertTrue(client.post('/api/check',json=r).json()['issues']);self.assertEqual(client.post('/api/export',json=r).status_code,422)
  r=fixture('sejarah',5);r['sp']=['99.9.9'];self.assertEqual(client.post('/api/export',json=r).status_code,422)
  r=fixture('sejarah',6);r['basic']['att_boys']=99;self.assertEqual(client.post('/api/export',json=r).status_code,422)
  r=fixture('bm',2);r['plan']['materials'][0]['steps']=['L5'];self.assertEqual(client.post('/api/export',json=r).status_code,422)
  r=fixture('bm',3);r['plan']['assessments'][0]['step_id']='L5';self.assertEqual(client.post('/api/export',json=r).status_code,422)
 def test_04_api_missing(self):
  with patch.dict(os.environ,{'OPENAI_API_KEY':'','OPENAI_MODEL':''}):
   r=fixture('bm',5);response=client.post('/api/ai/plan',json={'rph':r});self.assertEqual(response.status_code,400)
 def test_05_settings(self):
  original=client.get('/api/settings').json();client.put('/api/settings',json={'teacher':'Ujian','school':'SK Ujian'});self.assertEqual(client.get('/api/settings').json()['teacher'],'Ujian');client.put('/api/settings',json=original)
if __name__=='__main__':unittest.main(verbosity=2)
