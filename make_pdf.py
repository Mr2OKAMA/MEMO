import csv,glob,collections,runpy
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing,Rect,String
pdfmetrics.registerFont(TTFont('JP','/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'))
ns=runpy.run_path('classify.py')
rows,res=ns['rows'],ns['res']
kb=lambda r:float(r['ファイルサイズ(KB)'].replace(',',''))
G=1048576
tot=sum(map(kb,rows));n=len(rows)
cat=collections.Counter();csz=collections.Counter()
for i,a,t,d in res:
    cat[a]+=1;csz[a]+=kb(rows[i])
NAVY=colors.HexColor('#1F3A5F');LG=colors.HexColor('#EEF2F7')
H1=ParagraphStyle('h1',fontName='JP',fontSize=14,leading=20,textColor=NAVY,spaceBefore=10,spaceAfter=6)
H2=ParagraphStyle('h2',fontName='JP',fontSize=11,leading=16,textColor=NAVY,spaceBefore=6,spaceAfter=3)
B=ParagraphStyle('b',fontName='JP',fontSize=9.5,leading=15)
S=ParagraphStyle('s',fontName='JP',fontSize=8,leading=11,textColor=colors.grey)
C=ParagraphStyle('c',fontName='JP',fontSize=8.5,leading=11)
T=ParagraphStyle('t',fontName='JP',fontSize=22,leading=30,textColor=NAVY,alignment=1)
def P(x,s=B):return Paragraph(x,s)
def tbl(data,widths,right=()):
    HC=ParagraphStyle('hd',parent=C,textColor=colors.white)
    data=[[P(str(c),HC) for c in data[0]]]+[[P(str(c),C) for c in r] for r in data[1:]]
    t=Table(data,colWidths=[w*mm for w in widths],repeatRows=1)
    st=[('BACKGROUND',(0,0),(-1,0),NAVY),('GRID',(0,0),(-1,-1),0.3,colors.grey),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LG])]
    t.setStyle(TableStyle(st))
    return t
def bar(items,total,w=170,color=NAVY):
    h=14*len(items)+4;d=Drawing(w*mm,h)
    mx=max(v for _,v in items)
    for k,(name,v) in enumerate(items):
        y=h-14*(k+1)
        d.add(String(0,y+3,name[:20],fontName='JP',fontSize=8))
        L=(v/mx)*70*mm
        d.add(Rect(48*mm,y+1,L,10,fillColor=color,strokeColor=None))
        d.add(String(48*mm+L+3,y+3,'%.1f GB (%.1f%%)'%(v/G,v/total*100),fontName='JP',fontSize=8))
    return d
def fx(rows_,key,top):
    c=collections.Counter();s=collections.Counter()
    for r in rows_:
        k=key(r);c[k]+=1;s[k]+=kb(r)
    return c,s,s.most_common(top)
cats={'写真・動画':{'.jpg','.jpeg','.png','.heic','.mov','.avi','.mp4','.wav','.wmv'},'Office文書':{'.xls','.xlsx','.xlsm','.doc','.docx','.pptx','.ppt'},'PDF':{'.pdf'},'図面・CAD':{'.dwg','.dxf','.tif','.sfc','.dds'},'計測データ':{'.gds','.csv','.71vr','.dad','.fdt','.dat','.xml'}}
def cg(r):
    e=r['拡張子'].lower()
    for k,v in cats.items():
        if e in v:return k
    return 'その他'
cc,cs,ct=fx(rows,cg,10)
ec,es,et=fx(rows,lambda r:r['拡張子'].lower() or '(なし)',8)
def top(r):
    p=r['親フォルダパス'].split('B01_木曽川右岸管理事務所')[-1].lstrip('\\').split('\\')
    return '\\'.join(p[1:2]) if len(p)>1 else '(直下)'
fc,fs,ft=fx(rows,top,10)
sz=collections.Counter();sc=collections.Counter()
def band(r):
    k=kb(r);return '1MB未満' if k<1024 else '1〜10MB' if k<10240 else '10〜100MB' if k<102400 else '100MB以上'
bc,bs,_=fx(rows,band,4)
yc,ys,_=fx(rows,lambda r:r['最終更新日時'][:4],40)
old=sum(v for k,v in yc.items() if int(k)<=2015);olds=sum(v for k,v in ys.items() if int(k)<=2015)
d=collections.defaultdict(list)
for r in rows:d[(r['ファイル名'],r['ファイルサイズ(KB)'],r['最終更新日時'])].append(r)
dn=sum(len(v)-1 for v in d.values() if len(v)>1);dg=sum(kb(v[0])*(len(v)-1) for v in d.values() if len(v)>1)
vid={'.avi','.mov','.mp4','.wmv'}
vn=sum(1 for r in rows if r['拡張子'].lower() in vid);vs=sum(kb(r) for r in rows if r['拡張子'].lower() in vid)
a1=collections.Counter(t for i,a,t,dd in res if a.startswith('A1'))
ser=sum(1 for i,a,t,dd in res if a.startswith('A1') and 'シリーズ' in dd)
tmp=sum(1 for r in rows if r['拡張子'].lower() in ('.jpg','.jpeg','.png','.heic','.mov','.avi','.mp4','.wav'))
def f(x):return f'{x:,}'
story=[Spacer(1,40*mm),P('フォルダ整理前 現状確認報告書',T),Spacer(1,6*mm),
P('B01_木曽川右岸管理事務所　共有ドキュメント',ParagraphStyle('x',parent=B,alignment=1,fontSize=12)),Spacer(1,4*mm),
P('作成日：2026年11月7日　　対象データ：整理前ファイル一覧（%s件）'%f(n),ParagraphStyle('y',parent=B,alignment=1)),Spacer(1,50*mm)]
story.append(tbl([['項目','内容'],['目的','フォルダ整理の実施にあたり、整理前の状態を数値で把握し、整理方針と期待効果を共有する'],['対象','B01_木曽川右岸管理事務所（契約業務・運営業務・データ移行_とりあえずフォルダ ほか）'],['データ','ファイル一覧CSV（ファイル名・拡張子・フォルダパス・最終更新日時・サイズ）'],['整理ルール','「フォルダ整理ルール」（管理文書のみ台帳管理／14分類／シリーズ管理 ほか）'],['注意','分類は、フォルダ名・ファイル名のキーワードによる機械判定（ファイルの中身は未確認）']],[30,140]))
story.append(PageBreak())
story+=[P('1. 要約',H1),
P(f'・対象は <b>{f(n)}件・{tot/G:.1f}GB</b>。このうち <b>写真・動画が{f(cc["写真・動画"])}件・{cs["写真・動画"]/G:.1f}GB（容量の{cs["写真・動画"]/tot*100:.0f}%）</b>を占める。'),
P(f'・動画（avi/mov/mp4/wmv）は{f(vn)}件だが<b>{vs/G:.1f}GB</b>（{vs/tot*100:.0f}%）あり、容量への影響が最も大きい。'),
P(f'・同名・同サイズ・同更新日時の<b>重複が{f(dn)}件（約{dg/G:.1f}GB）</b>ある。'),
P(f'・ルールで分類できる管理文書は<b>{f(cat["A1_ルール分類可"])}件</b>（全体の{cat["A1_ルール分類可"]/n*100:.0f}%）。うち{f(ser)}件は定期文書（シリーズ管理＝台帳1行）。'),
P(f'・写真・ひな形など管理対象外が{f(cat["A2_管理対象外"])}件、削除推奨が{f(cat["C_削除推奨"])}件（{csz["C_削除推奨"]/G:.1f}GB）、個人OneDrive保管が{f(cat["B_個人OneDrive"])}件、要確認が{f(cat["A3_要確認"])}件。'),
P(f'・更新が2015年以前のファイルが{f(old)}件（{olds/G:.1f}GB）あり、旧版・完了年度保管の候補となる。'),
P('2. 現状',H1),P('2-1. 種類別の容量',H2),
bar([(k,v) for k,v in ct if True],tot),Spacer(1,3*mm),
tbl([['種類','件数','容量(GB)','割合']]+[[k,f(cc[k]),'%.2f'%(v/G),'%.1f%%'%(v/tot*100)] for k,v in ct],[50,40,40,40]),
P('2-2. 拡張子別（容量上位）',H2),
tbl([['拡張子','件数','容量(GB)','割合']]+[[k,f(ec[k]),'%.2f'%(v/G),'%.1f%%'%(v/tot*100)] for k,v in et],[50,40,40,40]),
P('2-3. フォルダ別（第2階層・容量上位）',H2),
tbl([['フォルダ','件数','容量(GB)','割合']]+[[k,f(fc[k]),'%.2f'%(v/G),'%.1f%%'%(v/tot*100)] for k,v in ft],[80,30,30,30]),
P('2-4. ファイルサイズ帯別',H2),
tbl([['サイズ帯','件数','容量(GB)','割合']]+[[k,f(bc[k]),'%.2f'%(bs[k]/G),'%.1f%%'%(bs[k]/tot*100)] for k in ['1MB未満','1〜10MB','10〜100MB','100MB以上']],[50,40,40,40]),
Spacer(1,2*mm),P(f'100MB以上のファイルは{f(bc["100MB以上"])}件で全容量の{bs["100MB以上"]/tot*100:.0f}%を占める（最大は約2.7GBの動画）。',S),
P('3. 現状の課題',H1),
P('① 「データ移行_とりあえずフォルダ」に大半が集中し、新ルールの14分類になっていない。'),
P('② 写真・動画が約8万件のカメラ初期名（IMGP1234.JPGなど）で、名前から内容が分からず、保存場所も散在している。'),
P(f'③ 重複が{f(dn)}件、システム・アプリ関連ファイル（dll/exe/ini等）が約{f(sum(1 for i,a,t,dd in res if a=="C_削除推奨" and "アプリ" in dd))}件混在している。'),
P('④ 人事考課・年休管理簿など、個人情報を含むファイルが共有領域に置かれている。'),
P('⑤ 月別フォルダや年度別の重複した階層があり、文書の探索に時間がかかる。'),
P('4. 整理方針と分類結果',H1),
P('整理ルール（管理文書のみ台帳管理／写真・ひな形等は管理対象外／定期文書はシリーズ管理）に基づき、全ファイルを5区分に分けた。',B),Spacer(1,2*mm)]
names={'A1_ルール分類可':'A1 ルールで分類できる管理文書','A2_管理対象外':'A2 管理対象外（写真・動画・ひな形）','A3_要確認':'A3 要確認（受入未整理へ）','B_個人OneDrive':'B 個人OneDriveに保存','C_削除推奨':'C 削除したほうがよい'}
act={'A1_ルール分類可':'01〜13／99旧版へ移動。定期文書はシリーズ管理','A2_管理対象外':'台帳登録なし。ひな形は14へ、写真は現地または写真ルールに従う','A3_要確認':'99_一時保管/01_受入未整理に置き、担当者が判断','B_個人OneDrive':'共有領域から個人OneDriveへ移す','C_削除推奨':'99_一時保管/05_廃棄予定に移し、確認後に削除'}
story.append(tbl([['区分','件数','容量(GB)','処理']]+[[names[k],f(cat[k]),'%.1f'%(csz[k]/G),act[k]] for k in names],[55,22,22,71]))
story+=[Spacer(1,3*mm),P('4-1. A1：振分先フォルダ別件数',H2),
tbl([['振分先','件数']]+[[k,f(v)] for k,v in sorted(a1.items())],[110,40]),
P('C（削除推奨）の内訳：重複 %s件、システム・アプリ関連 %s件、一時ファイル %s件、処分用・ソフト一式フォルダ %s件、0KB %s件。'%tuple(f(sum(1 for i,a,t,dd in res if a=="C_削除推奨" and k in dd)) for k in ['重複','アプリ','一時','処分用','0KB']),B),
P('5. 期待される整理効果',H1),
tbl([['項目','効果']]+[
['容量削減',f'削除推奨分で約{csz["C_削除推奨"]/G:.1f}GB（全体の{csz["C_削除推奨"]/tot*100:.0f}%）を削減可能。さらに動画の別保管で最大{vs/G:.0f}GBを軽減'],
['管理負荷',f'台帳対象を管理文書に限定。定期文書{f(ser)}件はシリーズ単位で管理し、台帳は1シリーズ1行'],
['検索性','14分類＋YYYYMM先頭の命名で、時系列に並び、探す時間を短縮'],
['情報管理','個人情報を含むファイルを共有領域から分離（%s件）'%f(cat['B_個人OneDrive'])],
['移行の安全性','削除前に廃棄予定フォルダへ移して一定期間確認する運用で、誤削除を防止']],[30,140]),
P('6. 写真・動画の保管ルール（案）',H1),
P(f'写真・動画は{f(cc["写真・動画"])}件・{cs["写真・動画"]/G:.1f}GBあり、最優先で扱うべき対象である。',B),
P('・原則、台帳登録しない。作成者は決められた場所に保存するだけとする。'),
P('・業務に紐づく写真は、元の文書の案件フォルダ内の「写真」フォルダへ。単独の写真は13_技術資料・標準\\写真の年度フォルダへ。'),
P('・新規分の命名は「YYYYMMDD_場所or設備_内容_連番」。月別フォルダは作らない。'),
P('・保存期間（工事・修繕写真＝完成図書と同じ、日常記録＝5年、不要写真＝最長1年）を過ぎたものは04_完了年度保管へ移し、年度末に確認して05_廃棄予定へ。'),
P('・重複と連写の類似画像は削除。大容量動画（1GB超など）は別の保管先へ移す。'),
P('・既存の約10万件は一括で改名せず、年度フォルダ単位で移動する。新規分から命名ルールを適用する。'),
P('7. 実施計画（案）',H1),
tbl([['手順','内容']]+[['①','関係者へ本報告書を共有し、分類・削除基準を確認する'],['②','Bの個人情報ファイルを個人OneDriveへ移す（共有領域のリスクを先に解消）'],['③','Cを廃棄予定フォルダへ移し、一定期間後に削除。重複は残す側を確認'],['④','A1を14分類へ移動し、定期文書をシリーズ登録'],['⑤','A2・写真・動画を新ルールで整理（年度単位・動画は別保管）'],['⑥','A3を担当者が判断し、年度末に台帳と保管状況を確認']],[20,150]),
P('8. 確認・判断が必要な事項',H1),
P('・保存期間の年数（会社の文書管理規程との整合）'),P('・大容量動画の保管先（SharePoint容量・外部保管の可否）'),P('・個人OneDriveの保存先と、担当者への引き継ぎ方法'),P('・重複ファイルで残す側の決め方（現案：契約業務・運営業務フォルダ側を残す）'),P('・第2階層フォルダ名の確定（現案は既存フォルダ名を流用）'),
Spacer(1,4*mm),P('※本書の数値は、ファイル一覧CSV（ファイル名・フォルダパス・更新日時・サイズ）からの自動集計・判定による。ファイルの中身は確認していないため、分類は実施前に目視確認を行うこと。',S)]
def foot(c,doc):
    c.setFont('JP',8);c.setFillColor(colors.grey);c.drawCentredString(A4[0]/2,10*mm,'フォルダ整理前 現状確認報告書  -  %d'%doc.page)
SimpleDocTemplate('フォルダ整理前_現状確認報告書.pdf',pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=16*mm,bottomMargin=18*mm,title='フォルダ整理前 現状確認報告書').build(story,onFirstPage=foot,onLaterPages=foot)
