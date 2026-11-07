import csv,glob,collections
rows=list(csv.DictReader(open(glob.glob('/root/.copilot/uploads/*/*.csv')[0],encoding='utf-8-sig')))
kb=lambda r:float(r['ファイルサイズ(KB)'].replace(',',''))
G=1048576
tot=sum(map(kb,rows));n=len(rows)
L=['容量レポート(木曽川右岸管理事務所)','='*60,f'総ファイル数: {n:,} 件 / 総容量: {tot/G:.1f} GB','']
def table(title,key,top=25,fmt=lambda x:x):
    c=collections.Counter();s=collections.Counter()
    for r in rows:
        k=key(r);c[k]+=1;s[k]+=kb(r)
    L.append('■ '+title);L.append('  %-44s %9s %10s %6s'%('項目','件数','容量(GB)','割合'))
    for k,v in s.most_common(top):
        L.append('  %-44s %9s %10.2f %5.1f%%'%(fmt(k)[:44],f'{c[k]:,}',v/G,v/tot*100))
    L.append('')
def ext(r):
    e=r['拡張子'].lower()
    return e if e else '(拡張子なし)'
table('拡張子別(容量の大きい順)',ext)
cat={'写真・動画':{'.jpg','.jpeg','.png','.heic','.mov','.avi','.mp4','.wav'},'Office文書':{'.xls','.xlsx','.xlsm','.doc','.docx','.pptx','.ppt'},'PDF':{'.pdf'},'図面・CAD':{'.dwg','.dxf','.tif','.sfc','.dds'},'計測データ':{'.gds','.csv','.71vr','.dad','.fdt','.dat','.xml'},'テキスト':{'.txt'}}
def cg(r):
    e=r['拡張子'].lower()
    for k,v in cat.items():
        if e in v:return k
    return 'その他'
table('種類別',cg)
def top(r):
    p=r['親フォルダパス'].split('B01_木曽川右岸管理事務所')[-1].lstrip('\\').split('\\')
    return '\\'.join(p[:2]) if len(p)>1 else (p[0] or '(直下)')
table('フォルダ別(第2階層・容量順)',top,30)
def sub(r):
    p=r['親フォルダパス'].split('B01_木曽川右岸管理事務所')[-1].lstrip('\\').split('\\')
    return '\\'.join(p[1:3]) if len(p)>2 else '\\'.join(p)
table('フォルダ別(第3階層・容量順)',sub,30)
table('更新年別',lambda r:r['最終更新日時'][:4],40)
def band(r):
    k=kb(r)
    return '1)1MB未満' if k<1024 else '2)1〜10MB' if k<10240 else '3)10〜100MB' if k<102400 else '4)100MB以上'
table('ファイルサイズ帯別',band)
big=sorted(rows,key=kb,reverse=True)[:30]
L.append('■ 大容量ファイル TOP30');
for r in big:L.append('  %8.1f MB  %s  [%s]'%(kb(r)/1024,r['ファイル名'][:50],r['親フォルダパス'].split('B01_木曽川右岸管理事務所')[-1][:60]))
L.append('')
d=collections.defaultdict(list)
for r in rows:d[(r['ファイル名'],r['ファイルサイズ(KB)'],r['最終更新日時'])].append(r)
ex=sum(kb(v[0])*(len(v)-1) for v in d.values() if len(v)>1)
L.append('■ 重複(同名・同サイズ・同更新日時)');L.append(f'  余分なファイル数: {sum(len(v)-1 for v in d.values() if len(v)>1):,} 件 / 削減できる容量: {ex/G:.1f} GB')
open('容量レポート.txt','w',encoding='utf-8-sig').write('\n'.join(L))
