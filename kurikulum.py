"""Import sekali sahaja daripada salinan DSKP yang dibekalkan oleh pemilik."""
import re, json, sqlite3, hashlib, argparse
from pathlib import Path
import fitz
ROOT=Path(__file__).parent
DB=ROOT/'data'/'rph.sqlite3'
FILES={('bm',2):'01 DSKP KSSR SEMAKAN 2017 BAHASA MELAYU TAHUN 2 v2.PDF',('bm',3):'001 DSKP KSSR SEMAKAN 2017 BAHASA MELAYU TAHUN 3.PDF',('bm',4):'DSKP BM TAHUN 4 SK_LATEST.PDF',('bm',5):'005_DSKP_KSSR_Semakan_2017_BM_SK_Thn5 print.PDF',('bm',6):'DSKP KSSR (SEMAKAN 2017) BAHASA MELAYU TAHUN 6.PDF',('sejarah',4):'DSKP-KSSR-Sejarah-Tahun-4.PDF',('sejarah',5):'016_DSKP KSSR Semakan 2017 SEjarah TAHUN 5_10 Sep 2019 Print.PDF',('sejarah',6):'DSKP KSSR (SEMAKAN 2017) SEJARAH TAHUN 6.PDF'}
FIELDS=['Kemahiran Mendengar dan Bertutur','Kemahiran Membaca','Kemahiran Menulis','Aspek Seni Bahasa','Aspek Tatabahasa']
RANGES={('bm',2):(41,52,12),('bm',3):(41,54,12),('bm',4):(43,55,14),('bm',5):(41,54,12),('bm',6):(40,50,12),('sejarah',4):(36,51,10),('sejarah',5):(39,54,13),('sejarah',6):(38,50,12)}
CODE=re.compile(r'^K\.?\d+\.\d+\.\d+|^\d+\.\d+\.\d+')
def connect():
 DB.parent.mkdir(exist_ok=True); c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
 c.executescript('CREATE TABLE IF NOT EXISTS curriculum(subject TEXT, year INTEGER, version TEXT, content TEXT, PRIMARY KEY(subject,year)); CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY, title TEXT, updated TEXT, content TEXT); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY,calls INTEGER,tokens INTEGER);');return c

def lines(words):
 # Rekonstruksi baris secara geometri, tanpa menukar ejaan atau kandungan.
 rows=[]
 for w in sorted(words,key=lambda a:(a[1],a[0])):
  if rows and abs(w[1]-rows[-1][0])<3:rows[-1][1].append(w)
  else:rows.append((w[1],[w]))
 return [(y,' '.join(w[4] for w in sorted(ws,key=lambda a:a[0]))) for y,ws in rows]
def split_records(rows,pattern):
 out=[]
 for y,s in rows:
  m=pattern.match(s)
  if m:out.append({'code':m.group().strip(),'text':s[m.end():].strip(),'y':y})
  elif out and s.strip():out[-1]['text']+=' '+s.strip()
 return out

def extract(path,subject,year):
 start,end,offset=RANGES[subject,year]; sk={}; sp=[]; tp=[]; warnings=[]; group=''; groups={}; pages=[]; current_sk=''
 with fitz.open(path) as d:
  for i,p in enumerate(d):
   p.set_cropbox(p.mediabox); t=p.get_text(); pages.append({'page':i+1,'printed':i+1-offset if i+1>offset else None,'text':t})
   if not start<=i+1<=end:continue
   ws=p.get_text('words'); all_lines=lines(ws)
   if subject=='sejarah':
    m=re.search(r'TAJUK\s+(\d+)\s*:\s*([^\n]+)',t,re.I)
    if m:groups[m[1]]=m.group(2).strip(); group=m[1]
   else:
    m=re.search(r'(?m)^\s*([1-5])\.0\s+',t)
    if m:group=m[1]
   if not re.search(r'Standard\s+Pembelajaran',t,re.I) and not (subject=='bm' and year==2 and i+1==50):
    if subject=='bm' and re.search(r'TAHAP\s+PENGUASAAN',t,re.I) and group:
     # Simpan deskriptor prestasi sebagai petikan setempat, bukan TP murid.
     tp.append({'group':group,'page':i+1,'printed':i+1-offset,'text':t})
    continue
   codes=[w for w in ws if CODE.fullmatch(w[4])]
   if not codes:continue
   sx=min(w[0] for w in codes)
   # Had bawah berdasarkan nombor halaman sebenar, bukan saiz paparan.
   foot=[w[1] for w in ws if w[4]==str(i+1-offset) and 260<w[0]<350 and w[1]>max(c[1] for c in codes)]
   if foot:bottom=min(foot)-2
   else:bottom=max(w[3] for w in ws if w[1]<650)
   upper=min(w[1] for w in codes)-40
   notes=[w[1] for w in ws if w[4].upper().startswith('CATATAN:') and w[0]<sx and w[1]>max(c[1] for c in codes)]
   if notes:bottom=min(bottom,min(notes)-2)
   # SK boleh berada sedikit di atas kod SP. Header bukan rekod.
   verticals=sorted({round(dr['rect'].x0,1) for dr in p.get_drawings() if dr['rect'].height>25 and dr['rect'].width<2 and dr['rect'].y1>min(w[1] for w in codes)})
   boundary=max([x for x in verticals if x<sx-1],default=sx-9)
   left=[w for w in ws if w[0]<boundary and upper<=w[1]<bottom]
   rightlimit=1000
   if subject=='sejarah':
    # sempadan kolum prestasi dikesan dari koordinat nombor TP.
    tpnums=[w for w in ws if re.fullmatch('[1-6]',w[4]) and sx+100<w[0]<380 and upper<w[1]<bottom]
    rightlimit=min([x for x in verticals if x>sx+60],default=min([w[0] for w in tpnums],default=sx+158)-8)
    if tpnums:
     x=min(w[0] for w in tpnums); endx= min([z for z in verticals if z>x+80],default=x+150)
     tp.append({'group':group,'sk':codes[0][4].lstrip('K.').rsplit('.',1)[0],'page':i+1,'printed':i+1-offset,'text':'\n'.join(s for _,s in lines([w for w in ws if rightlimit<=w[0]<endx and upper<w[1]<bottom]))})
   right=[w for w in ws if boundary<=w[0]<rightlimit and upper<=w[1]<bottom]
   for r in split_records([(y,re.sub(r'^(\d+\.)\s+(\d+)(?=\s)',r'\1\2',v)) for y,v in lines(left)],re.compile(r'^\d+\.[1-9]\d*(?![\d.])')):
    r.pop('y');r.update(page=i+1,printed=i+1-offset,group=r['code'].split('.')[0]);sk[r['code']]=r;current_sk=r['code']
   # A continuation at top of a BM table belongs to previous SP if parent matches.
   rows=lines(right); rr=split_records(rows,CODE)
   if subject=='bm' and sp and rr:
    before=[v for y,v in rows if y<rr[0]['y'] and not re.search(r'STANDARD|Murid boleh',v,re.I)]
    if before and re.match(r'^\([ivx]+\)',before[0],re.I):sp[-1]['text']+=' '+' '.join(before);sp[-1]['continuation_page']=i+1
   if subject=='bm' and year==2 and i+1==52:
    # Kod SK tidak dicetak pada sumber; asingkan daripada rekod rasmi.
    if '5.2' in sk:sk['5.2']['text']=' '.join(v for y,v in lines(left) if 103<=y<210).removeprefix('5.2').strip()
   for r in rr:
    r.pop('y');parent=r['code'].lstrip('K.').rsplit('.',1)[0];r.update(parent=parent,page=i+1,printed=i+1-offset,group=parent.split('.')[0],citizenship=r['code'].startswith('K'));sp.append(r)
   found={r['code'] for r in rr};expected={w[4] for w in codes}
   if found!=expected:warnings.append({'page':i+1,'issue':'Kod tidak sepadan','missing':sorted(expected-found),'extra':sorted(found-expected)})
 for r in sp:
  if r['parent'] not in sk:warnings.append({'page':r['page'],'issue':'SK tidak ditemui','code':r['parent']})
 for r in list(sk.values())+sp:
  if not r['text'] or '�' in r['text']:warnings.append({'page':r['page'],'issue':'Teks perlu disemak','code':r['code']})
 if subject=='bm':groups={str(i+1):s for i,s in enumerate(FIELDS)}
 return {'subject':subject,'year':year,'source':path.name,'version':hashlib.sha256(path.read_bytes()).hexdigest(),'groups':groups,'sk':list(sk.values()),'sp':sp,'tp':tp,'warnings':warnings,'pages':pages,'status':'ekstrak automatik; semakan guru diperlukan'}

def seed(folder):
 c=connect(); reports=[]
 for (subject,year),name in FILES.items():
  path=Path(folder)/name
  if not path.exists():raise FileNotFoundError(str(path))
  d=extract(path,subject,year); c.execute('INSERT OR REPLACE INTO curriculum VALUES(?,?,?,?)',(subject,year,d['version'],json.dumps(d,ensure_ascii=False))); reports.append({'subject':subject,'year':year,'sk':len(d['sk']),'sp':len(d['sp']),'tp_pages':len(d['tp']),'warnings':d['warnings']})
 c.commit();c.close();return reports
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder');a=p.parse_args();print(json.dumps(seed(a.folder),ensure_ascii=False,indent=2))
