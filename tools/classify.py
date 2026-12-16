import csv,json,re,sys,collections,hashlib
src=sys.argv[1]; out=sys.argv[2]
idm={'American Express The Platinum Card':'c01','아시아나 Air 1.5':'c02','KB국민 Liiv Mate카드':'c03','BEV IX(베브9) 대한항공 카드':'c04','씨티프리미어마일대한항공':'c05','삼성 BIZ iD BENEFIT 카드':'c06','하나골드클럽멤버스II':'c07','the Green':'c08','RPM Platinum#':'c09','The CLASSIC-S':'c10','대한항공카드 the First':'c11','쿠팡 와우 카드':'c12','The LADY BEST':'c13','배민 밥친구':'c14'}
# (패턴, 상황, 태그)  태그: V=업체 대금(사업경비), X=실적 제외 추정, A=광고·구독 등 사업경비
R=[
 (r'국세|건강보험공단|금융결제원|세외수입|법원행정처|지방세',            'biz','X','세금·4대보험·지로'),
 (r'카카오선물하기|상품권',                                              'daily','X','상품권'),
 (r'티머니',                                                            'daily','X','교통카드 충전'),
 (r'의약품|제약|케어캠프|싱클레어|바임|VAIM|의료기기|애브비|엘러간|주사기|유벤타|메디테크|스마트로|KCP\(결제대행\)|명정라이팅', 'biz','V','병원 업체 대금'),
 (r'KT텔레캅|LG전자 구독|SK인텔릭스',                                    'biz','A','병원 운영(보안·렌탈)'),
 (r'주차|파킹',                                                          'daily','',''),
 (r'KT통신|KT유선|SK텔레콤|헬로 모바일',                          'biz','','통신'),
 (r'하나생명보험',                                                       'biz','','보험료'),
 (r'아파트관리비',                                                       'biz','','관리비'),
 (r'^대한항공$|대한항공\s*(직판|홈페이지|모바일|인터넷)|KOREAN\s*AIR',              'kaldirect','',''),
 (r'(?<!대한)항공(?!카드)|여행사|하나투어|모두투어|노랑풍선|인터파크투어|트립닷컴|아고다|부킹닷컴|익스피디아',   'kal','',''),
 (r'컨트리클럽|골프',                                                    'golf','',''),
 (r'면세점',                                                            'dutyfree','',''),
 (r'인터컨티넨탈|아난티|호텔',                                           'hotel','',''),
 (r'쿠팡',                                                              'coupang','',''),
 (r'배달의민족',                                                         'baemin','',''),
 (r'주유소|GS칼텍스|S-OIL|SK에너지',                                     'fuel','',''),
 (r'스타벅스|커피|요아정|그라찌에|뚜레쥬르|파리바게뜨|베이커리',                 'coffee','',''),
 (r'병원|의원|약국|서울병원$',                                           'hospital','',''),
 (r'아울렛|올리브영|코스트코|홈플러스|백화점',                           'shopping','',''),
 (r'11번가|구글플레이|APPLESTORE|이니시스|토스페이먼츠|웰컴페이먼츠|LLC코리아|카카오|토스프라임|공구마켓|스토리웨이|넷플릭스|유심사|옥션', 'online','',''),
 (r'쌈밥|괭이부리|짱구|한우|요리|스시|갈매기|동어동락|오베로|닭갈비|솥고집|수산|떡볶이|만두|맷돌|샹끄발레르|허그런치|씨브웨이|버거킹|붕어빵|청년|송도만두|에프엔플레이스|치떡', 'dining','',''),
]
rows=list(csv.DictReader(open(src,encoding='utf-8')))
seq=collections.Counter(); tx=[]; review=[]
for r in rows:
    m=r['가맹점'].strip(); note=r['비고']; card=idm[r['카드']]
    mon,day=r['날짜'].split('-'); d=f"2026-{mon}-{day}"
    fx=re.search(r'해외\s*([\d.]+)\s*([A-Z]{3})',note)
    sid,tag,lab='daily','',''
    for p,s,t,l in R:
        if re.search(p,m): sid,tag,lab=s,t,l; break
    if fx or '해외' in note:
        if tag!='X': sid='overseas'
        if re.search(r'페이스북|CLAUDE|VERCEL|노션',m): tag,lab='A','광고·업무 구독'
    cx='취소' in note
    key=f"{d}|{card}|{m}|{r['금액']}|{int(cx)}"; seq[key]+=1
    tid=hashlib.sha1(f"{key}|{seq[key]}".encode()).hexdigest()[:12]
    t={'id':tid,'d':d,'c':card,'m':m,'a':int(r['금액']),'s':sid}
    if cx and re.search(r'대한항공카드간편결제|Refund',m): t['rf']=1
    elif cx: t['cx']=1
    if tag=='X':t['x']=1
    if tag in('V','A'):t['b']=1
    if lab:t['l']=lab
    if fx:t['fx']=f"{fx.group(1)} {fx.group(2)}"
    tx.append(t)
    if sid=='daily' and not cx: review.append(m)
tx.sort(key=lambda t:(t['d'],t['id']))
cov={}
for t in tx: cov.setdefault(t['d'][:7],set()).add(t['c'])
allc=sorted(set(idm.values()))
payload={'kind':'cardmaster-tx','v':1,'src':'토스 화면 녹화','cov':{k:allc for k in cov},'tx':tx}
json.dump(payload,open(out,'w',encoding='utf-8'),ensure_ascii=False)
c=collections.Counter(t['s'] for t in tx if not t.get('cx'));print('refunds',[(t['m'],t['a']) for t in tx if t.get('rf')])
print(len(tx),dict(c))
print('daily:',sorted(collections.Counter(review).items()))
print('X:',sorted(set(t['m'] for t in tx if t.get('x'))))
print('V/A:',sorted(set(t['m'] for t in tx if t.get('b'))))
