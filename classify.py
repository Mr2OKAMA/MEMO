import csv,collections,re,sys
SRC=[l for l in __import__('glob').glob('/root/.copilot/uploads/*/*.csv')][0]
rows=list(csv.DictReader(open(SRC,encoding='utf-8-sig')))
BASE='ドキュメント\\B01_木曽川右岸管理事務所'
PHOTO={'.jpg','.jpeg','.png','.heic','.mov','.avi','.mp4','.wav','.bmp','.gif'}
SYS={'.dll','.exe','.ini','.lnk','.$td','.gpt','.tmp','.bak','.db','.sys','.msi'}
PERSONAL=['人事考課','年休管理簿','酒気帯び','202.勤務関係','203.人材育成','38.下水道第3種','40. 乗り込み前教育','エンゲージメントサーベイ','お気に入り','Microsoft Teams チャット','41.作業工数','乗り込み前教育修了証']
DEL_PATH=['!処分データ用','universalviewer','Jsoneditsite','\\data移行_とりあえずフォルダ\\27.水処理入力x']
# (target, keywords) matched on relative path+filename, first hit wins
R=[
('99_一時保管・保管庫/03_旧版・廃止文書',['旧書類','旧版','廃止']),
('14_様式・ひな形',['様式','ひな形','雛形','テンプレ','書式']),
('01_契約・要求事項',['101.契約書','契約書','要求水準','特記仕様','技術提案','50.技術提案']),
('06_安全衛生・防災・BCP',['21.安全推進','30.安全衛生','37.中央班','13：過去労働','23.修繕工事安全','35.緊急時','42.事故','緊急事態','204.安全','安全衛生','KY','TBM','ヒヤリ','災害','BCP','防災','避難']),
('08_品質・監査・改善',['206.検査','業務検査','監査','審査','ISO','207.創意','改善','46;故障','故障（修理）']),
('09_顧客・行政・関係者対応',['107.客先','43親子','見学','デジタルサイネージ','協議','打合せ','会議','25.リーダー会議','客先']),
('10_調達・委託・工事',['18：見積','見積','24.薬品発注','薬品購入','発注','委託','入札','購入']),
('02_計画・実績・報告',['102.履行','履行計画','履行関係','月報','年報','実績','報告書','0.引継報告','引継','50.技術提案','業務計画']),
('05_水質・分析・試験',['水質','分析','試験','放流水','17：木曽川右岸→森永','オイル測定','47.環境測定','汚泥界面','濃度']),
('07_環境・法令・許認可',['環境','法令','許可','届出','承認','認定']),
('03_運転・監視管理',['104.運転','7：検針流量計','日報','日誌','運転','監視','36.流入量調整','PAC','4：水処理班','27.水処理入力','29.簡易処理','33.機器運転','中央監視室窓際','1：user→所長','警報','水処理','流量']),
('04_保全・設備管理',['20.年次点検','14：エアレーター','10：小修繕','5：電気班','3：保守班','２：週点検','０．日常点検','34. 日常点検','51.点検表','日常点検','点検','105.設備','設備','修繕','機器台帳','49.完成図書','45.設備','保守','電気','メーカー点検','8：各班']),
('13_技術資料・標準',['メーカー提出図面','図面','マニュアル','要領書','手順書','22.日常点検手順','31.office365','48.テクニカル','完成図書','仕様','取扱説明']),
('12_総務・庶務・資産',['201.事務','19：事務','26.車両','44.備品','備品','車両','SharePoint','事務所']),
('11_組織・人員・教育',['人員','教育','研修','組織']),
('13_技術資料・標準',['6：写真管理','その他','208.班フォルダ','39.中央書類']),
]
def tgt(rel,name):
    s=rel+'\\'+name
    for t,ks in R:
        for k in ks:
            if k.lower() in s.lower(): return t,k
    return '99_一時保管・保管庫/01_受入未整理','該当ルールなし'
out=[];seen={}
def prio(r):
    p=r['親フォルダパス']
    return (0 if '5215木曽川右岸' in p else 1, len(p), p, r['ファイル名'])
order=sorted(range(len(rows)),key=lambda i:prio(rows[i]))
dupe=set()
keep={}
for i in order:
    r=rows[i];k=(r['ファイル名'],r['ファイルサイズ(KB)'],r['最終更新日時'])
    if k in keep: dupe.add(i)
    else: keep[k]=i
res=[]
for i,r in enumerate(rows):
    rel=r['親フォルダパス'].split(BASE)[-1].lstrip('\\')
    name=r['ファイル名'];ext=r['拡張子'].lower();kb=float(r['ファイルサイズ(KB)'].replace(',',''))
    low=(rel+'\\'+name).lower()
    # 削除候補
    why=None
    if name.startswith('~$') or name.lower() in('thumbs.db','desktop.ini','.ds_store') or ext in('.tmp','.bak'): why='一時・システムファイル'
    elif ext in SYS: why='システム/アプリ関連ファイル(%s)'%ext
    elif any(d.lower() in low for d in DEL_PATH): why='処分用/ソフト・Webコード一式フォルダ'
    elif kb==0: why='0KBの空ファイル'
    elif i in dupe: why='重複(同名・同サイズ・同更新日時のファイルが他にもある)'
    if why: res.append((i,'C_削除推奨','-',why));continue
    p=[k for k in PERSONAL if k.lower() in low]
    if p: res.append((i,'B_個人OneDrive','個人OneDrive/'+rel.split('\\')[0],'個人・人事関連(%s)'%p[0]));continue
    if ext in PHOTO:
        t,k=tgt(rel,name);
        res.append((i,'A2_管理対象外','写真・動画(台帳登録なし)','写真・動画は管理対象外'));continue
    t,k=tgt(rel,name)
    if t.startswith('99_一時保管・保管庫/01'): res.append((i,'A3_要確認','99_一時保管・保管庫/01_受入未整理','該当ルールなし'));continue
    if t.startswith('14'): res.append((i,'A2_管理対象外',t,'ひな形・様式は管理対象外(台帳登録なし)'));continue
    series=any(x in low for x in ['日報','日誌','月報','点検','7：検針','記録','pac','分析','警報','報告','運転'])
    res.append((i,'A1_ルール分類可',t,('シリーズ管理' if series else '単発/参考')+f' キーワード:{k}'))
import pickle;pickle.dump((rows,res,BASE),open('/root/output/res.pkl','wb'))
c=collections.Counter((a,b) for _,a,b,_ in res)
for k,v in sorted(c.items()):print(v,k)
print(collections.Counter(a for _,a,_,_ in res))


import os
ROOT=None
def dest(r,a,t):
    p=r['親フォルダパス'];root=p.split('B01_木曽川右岸管理事務所')[0]+'B01_木曽川右岸管理事務所'
    rel=p[len(root):].lstrip('\\');parts=rel.split('\\') if rel else []
    if a.startswith('A2') and t.startswith('写真'): return p+'\\'+r['ファイル名']+'  (移動なし・現在地のまま)'
    if a.startswith('B'): return '【個人OneDrive】\\'+'\\'.join(parts[1:] if len(parts)>1 else parts)+'\\'+r['ファイル名']
    if a.startswith('C'): return root+'\\99_一時保管・保管庫\\05_廃棄予定\\'+r['ファイル名']
    top=t.replace('/','\\')
    sub=parts[1:] if len(parts)>1 else []
    return root+'\\'+top+('\\'+'\\'.join(sub) if sub else '')+'\\'+r['ファイル名']
names={'A1':'A1_ルール分類可','A2':'A2_管理対象外','A3':'A3_要確認','B':'B_個人OneDrive','C':'C_削除推奨'}
tot=len(rows)
L=['木曽川右岸管理事務所 フォルダ整理 分類結果(サマリー)','='*60,f'対象ファイル数: {tot:,} 件','']
cnt=collections.Counter(a for _,a,_,_ in res)
L+=['■ 大分類','  A1 フォルダ整理ルールで分類できる管理文書 : %7d 件 (%.1f%%)'%(cnt['A1_ルール分類可'],cnt['A1_ルール分類可']/tot*100),
'  A2 管理対象外(写真・動画・ひな形/様式)   : %7d 件  ※ルール上は台帳登録しない'%cnt['A2_管理対象外'],
'  A3 ルールで判断できず要確認(受入未整理)   : %7d 件'%cnt['A3_要確認'],
'  B  個人のOneDriveに保存                   : %7d 件'%cnt['B_個人OneDrive'],
'  C  削除したほうがよい                     : %7d 件 (%.1f%%)'%(cnt['C_削除推奨'],cnt['C_削除推奨']/tot*100),'']
def sect(title,key):
    L.append('■ '+title);
    c=collections.Counter((t,d.split(' キーワード')[0] if key=='A1' else d.split('(')[0]) for i,a,t,d in res if a.startswith(key))
    ct=collections.Counter(); 
    for (t,d),v in c.items(): ct[t]+=v
    for t,v in sorted(ct.items()):
        L.append('  %-42s %7d 件'%(t,v))
        if key=='A1':
            for (tt,d),vv in sorted(c.items()):
                if tt==t: L.append('      └ %-14s %7d 件'%(d,vv))
    L.append('')
sect('A1 ルールで分類できるもの(振分先フォルダ別。シリーズ管理=台帳は1行)','A1')
sect('A2 管理対象外','A2')
sect('A3 要確認','A3')
L.append('■ B 個人OneDriveに保存(理由別)')
for k,v in collections.Counter(d for _,a,_,d in res if a=='B_個人OneDrive').most_common():L.append('  %-40s %7d 件'%(k,v))
L.append('')
L.append('■ C 削除推奨(理由別)')
cd=collections.Counter(d.split('(')[0] for _,a,_,d in res if a=='C_削除推奨')
for k,v in cd.most_common():L.append('  %-40s %7d 件'%(k,v))
sz=sum(float(rows[i]['ファイルサイズ(KB)'].replace(',','')) for i,a,_,_ in res if a=='C_削除推奨')/1024/1024
L+=['  削除推奨の合計サイズ: 約 %.1f GB'%sz,'']
L+=['■ 判定の考え方',
'  C: ~$等の一時ファイル/dll・exe・ini・lnkなどのアプリ関連/0KB/処分用・ソフト一式フォルダ/',
'     同名・同サイズ・同更新日時の重複(契約業務フォルダ側を残し、とりあえずフォルダ側を削除候補)',
'  B: 人事考課・年休管理簿・酒気帯び確認・勤務/人材育成・資格試験対策・Teamsチャットファイル・お気に入り等',
'  A2: 写真・動画(jpg/heic/mov/avi/mp4等)とひな形・様式は「管理対象外」(台帳登録なし)',
'  A1: 文書のフォルダ名・ファイル名のキーワードで 01〜13 / 99旧版 に振分。日報・点検・記録など',
'      継続発生するものは「シリーズ管理」(月別フォルダは作らず YYYYMM_ を先頭に付与)',
'  ※キーワード判定のため誤分類の可能性あり。削除前に必ず確認してください(重複は残す側の確認も)。','',
'詳細(1ファイル1行)は同フォルダの 詳細_*.txt を参照']
open('分類結果_サマリー.txt','w',encoding='utf-8-sig').write('\n'.join(L))
fh={}
for i,a,t,d in sorted(res,key=lambda x:(x[1],x[2],rows[x[0]]['親フォルダパス'],rows[x[0]]['ファイル名'])):
    f=fh.get(a)
    if not f:
        f=fh[a]=open('詳細_%s.txt'%a,'w',encoding='utf-8-sig');f.write('No\t振分先\t理由\tファイル名\t移動先フルパス\t元のフルパス\t元の場所(B01_木曽川右岸管理事務所以下)\t更新日時\tサイズKB\n')
    r=rows[i];f.write('\t'.join([r['No'],t,d,r['ファイル名'],dest(r,a,t),r['親フォルダパス']+'\\'+r['ファイル名'],r['親フォルダパス'].split('B01_木曽川右岸管理事務所')[-1].lstrip('\\'),r['最終更新日時'],r['ファイルサイズ(KB)'].replace(',','')])+'\n')
for f in fh.values():f.close()
