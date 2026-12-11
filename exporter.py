from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from io import BytesIO
from datetime import date
DAYS=['Isnin','Selasa','Rabu','Khamis','Jumaat','Sabtu','Ahad']
LABELS={'emk':'EMK','kbat':'KBAT','values':'Nilai murni','ki':'Kemahiran Insaniah','strategy':'Strategi','approach':'Pendekatan','method':'Kaedah dan teknik','modern':'Pedagogi masa kini','kps':'KPS','citizenship':'Dimensi kewarganegaraan','filling':'Pengisian kurikulum'}
def minutes(t):h,m=map(int,t.split(':'));return 60*h+m
def clock(m):return f'{m//60:02d}:{m%60:02d}'
def text(v):
 if isinstance(v,list):return '\n'.join(str(x) for x in v)
 return str(v or '')
def export(r,cur):
 d=Document();sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=Cm(2.1);sec.bottom_margin=Cm(2);sec.left_margin=Cm(1.45);sec.right_margin=Cm(1.45)
 st=d.styles['Normal'];st.font.name='Arial';st.font.size=Pt(10);st.font.color.rgb=RGBColor(0,0,0);st.paragraph_format.space_after=Pt(3);st.paragraph_format.line_spacing=1.1
 bm=r['subject']=='bm';color='B8EEA9' if bm else 'A6C5CA';subject='Bahasa Melayu' if bm else 'Sejarah';b=r['basic'];p=r.get('pedagogy',{});plan=r.get('plan',{});steps=plan.get('steps',[]);bbm=plan.get('materials',[]);objectives=r.get('objectives',[]);criteria=r.get('criteria',[])
 def title(s):
  x=d.add_paragraph();x.alignment=WD_ALIGN_PARAGRAPH.CENTER;x.add_run(s).bold=True;x.paragraph_format.keep_with_next=True
 def cell(c,s,shade=False):
  c.text=''
  for i,line in enumerate(str(s or '').split('\n')):
   par=c.paragraphs[0] if i==0 else c.add_paragraph()
   par.add_run(line).bold=shade
   par.paragraph_format.space_after=Pt(2)
   par.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY if not shade and len(line)>110 and c.width and c.width>Cm(6) else WD_ALIGN_PARAGRAPH.LEFT
  if shade:
   e=OxmlElement('w:shd');e.set(qn('w:fill'),color);c._tc.get_or_add_tcPr().append(e)
 def table(headers,rows,widths):
  t=d.add_table(rows=0,cols=len(widths));t.style='Table Grid';t.autofit=False
  for c,w in zip(t.columns,widths):c.width=Cm(w)
  for idx,vals in enumerate(([headers] if headers else [])+rows):
   row=t.add_row();
   if headers and idx==0:
    e=OxmlElement('w:tblHeader');row._tr.get_or_add_trPr().append(e)
   for j,(c,s,w) in enumerate(zip(row.cells,vals,widths)):c.width=Cm(w);cell(c,s,(headers is not None and idx==0) or (headers is None and j==0))
  return t
 sk=next(x for x in cur['sk'] if x['code']==r['sk']);sps=[x for x in cur['sp'] if x['code'] in r['sp']];focus=cur['groups'].get(sk['group'],'')
 title(f'RANCANGAN PENGAJARAN HARIAN TAHUN {r["year"]}\n{subject.upper()} {b.get("school", "").upper()}'+(f' ({focus.upper()})' if bm else ''))
 n=int(b.get('boys') or 0);g=int(b.get('girls') or 0);a=b.get('att_boys');z=b.get('att_girls');att='__/{}'.format(n+g) if a in ['',None] or z in ['',None] else f'{int(a)+int(z)}/{n+g}'
 rows=[['MATA PELAJARAN',subject],['NAMA GURU',b.get('teacher','')],['KELAS',f'{r["year"]} {b.get("class", "")}'],['TARIKH (HARI)',b['date']+' ('+DAYS[date.fromisoformat(b['date']).weekday()]+')'],['MASA (MINIT)',f'{b["start"]} – {b["end"]} ({minutes(b["end"])-minutes(b["start"])} minit)'],['BILANGAN MURID',f'{att} orang ({a if a not in [None,""] else "__"}/{n} Lelaki, {z if z not in [None,""] else "__"}/{g} Perempuan)'],['TEMA',b.get('theme','')],['TAJUK',b.get('topic','')]]
 if bm:rows.append(['KEMAHIRAN / FOKUS',focus])
 rows += [['STANDARD KANDUNGAN',sk['code']+' '+sk['text']],['STANDARD PEMBELAJARAN','\n'.join(s['code']+' '+s['text'] for s in sps)],['OBJEKTIF/HASIL PEMBELAJARAN','Pada akhir PdP, murid dapat:\n'+'\n'.join(f'{i+1}. {v["text"]}' for i,v in enumerate(objectives))]]
 if not bm or r.get('include_criteria',True):rows.append(['KRITERIA KEJAYAAN','\n'.join(f'{v["objective_id"]}: {v["text"]}' for v in criteria)])
 if bm:rows += [['SISTEM BAHASA',r.get('language','')],['PENTAKSIRAN',text(r.get('pbd',[]))]]
 else:rows.append(['RINGKASAN AKTIVITI','\n'.join(f'{s["name"]}: {s["activity"]} — {s["content"]}' for s in steps)])
 for k,l in LABELS.items():
  if (bm and k in ['kps','citizenship']) or (not bm and k=='filling') or k in ['ki','modern']:continue
  if p.get(k):rows.append([l.upper(),text(p[k])])
 if not bm:rows.append(['PENTAKSIRAN PBD',text(r.get('pbd',[]))])
 rows.extend([['BAHAN BANTU MENGAJAR','\n'.join(f'{x["name"]} ({x["quantity"]} {x["unit"]})' for x in bbm)],['PENGETAHUAN SEDIA ADA',r.get('psa','')]])
 table(None,rows,[4.2,13.9]);title('BUTIRAN GURU');table(None,[[LABELS[k],text(p.get(k,[]))] for k in ['ki','modern']],[4.2,13.9]);title('STRUKTUR PELAKSANAAN PdP')
 start=minutes(b['start']);rows=[]
 for s in steps:
  stop=start+s['duration'];time=f'{s["name"]}\n{clock(start)} – {clock(stop)}\n({s["duration"]} minit)';start=stop
  activities=[]
  # Tindakan guru dan murid ditulis berasingan untuk mengekalkan urutan asal setiap senarai.
  for label,items in [('Tindakan guru',s['teacher']),('Tindakan murid',s['pupils'])]:
   activities.append(label+':\n'+'\n'.join(f'{i+1}. {v}' for i,v in enumerate(items)))
  if s['questions']:activities.append('Soalan: '+text(s['questions']))
  if s['answers']:activities.append('Jangkaan jawapan: '+text(s['answers']))
  activity=s['activity']+' ('+s['mode']+')\n'+'\n'.join(activities);notes='BBM: '+', '.join(x['name'] for x in bbm if x['id'] in s['materials'])+'\nPBD: '+s['assessment']+'\nObjektif: '+', '.join(s['objectives'])
  ped=text(s['pedagogy']);rows.append([time,s['content'],activity,ped+'\n'+notes] if bm else [time,s['content']+'\n'+activity,ped,notes])
 table(['Langkah/Masa','Isi Pelajaran','Aktiviti Pengajaran dan Pembelajaran','Catatan'] if bm else ['Langkah/Masa','Aktiviti','EMK','Catatan'],rows,[3.0,3.5,7.3,4.3] if bm else [3.0,7.4,3.9,3.8]);title('SENARAI BAHAN BANTU MENGAJAR');table(['Bil.','Bahan','Jumlah','Langkah','Catatan'],[[str(i+1),x['name'],f'{x["quantity"]} {x["unit"]}',', '.join(x['steps']),x['notes']] for i,x in enumerate(bbm)],[1.2,5.2,2.5,3,6.2]);title('PEMETAAN PENTAKSIRAN');table(['Objektif','Langkah','Kaedah / instrumen','Bukti'],[[a['objective_id'],a['step_id'],a['method']+' / '+a['instrument'],a['evidence']] for a in plan.get('assessments',[])],[2.5,2.5,6.1,7.0]);
 if not bm or r.get('include_reflection',False):
  for name in ['Kekuatan','Kelemahan','Cadangan Penambahbaikan','Tindakan Penambahbaikan','Catatan Guru Pembimbing','Catatan Pensyarah Penyelia']:
   title(name);rp=d.add_paragraph(r.get('reflection',{}).get(name,'') or '\n'.join(['_'*82]*4));rp.paragraph_format.keep_together=True
 if bbm:
  title('LAMPIRAN — PANDUAN PENYEDIAAN BBM')
  for x in bbm:title(x['name']);d.add_paragraph(x['guide'])
 out=BytesIO();d.save(out);return out.getvalue()
