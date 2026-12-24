"""Vietnamese one-shot reminders, local wall clock, no model guesses."""
import datetime as dt
import re
import unicodedata

def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.lower().replace('đ','d')) if unicodedata.category(c)!='Mn')

PREFIX=re.compile(r'^(?:(?:toi can|toi muon|nho|hay|ban|giup toi|vui long|hung ai oi)\s+)*(?:dat\s+(?:loi nhac|bao thuc)|nhac)(?:\s+(?:nho|giup toi|cho toi|toi|minh))?(?:\s*[:,]\s*|\s+|$)')
REL=re.compile(r'\b(?:sau|trong)\s+(\d{1,4})\s*(giay|phut|gio|ngay)\b')
CLOCK=re.compile(r'\b(?:(?:vao|luc|bay gio la)\s+)?(?P<h>\d{1,2})\s*(?:(?P<sep>h|gio|:)\s*(?P<m>\d{1,2})?(?:\s*phut\b)?)(?:\s*(?P<period>sang|trua|chieu|toi|dem|am|pm)\b)?')
DAY=re.compile(r'\b(hom nay|ngay mai|hom sau|ngay kia|mai|nay)\b')
LIST={'liet ke loi nhac','xem loi nhac','loi nhac cua toi','toi co loi nhac nao','cac loi nhac','hom nay co loi nhac gi','ban da dat loi nhac gi'}
def parse(text,now):
    text=unicodedata.normalize('NFC',text.strip()).rstrip(' .!?')
    s=fold(text)
    if len(s)!=len(text):return None
    if s in LIST:return ('list',None,None)
    prefix=PREFIX.match(s)
    if not prefix:return None
    body=text[prefix.end():].strip(); b=fold(body)
    if re.match(r'^(?:lai|den|ve viec|rang)\b',b):return None
    if re.search(r'\b(?:hang ngay|moi ngay|hang tuan|moi tuan|lap lai|hang thang|moi thang)\b',b):
        return ('error','Hiện tôi chỉ hỗ trợ lời nhắc một lần. Bạn muốn nhắc vào thời điểm nào?',None)
    relative=list(REL.finditer(b))
    clocks=list(CLOCK.finditer(b))
    # Relative "sau 2 gio" also resembles an absolute clock. Ignore that overlap.
    clocks=[m for m in clocks if not any(r.start()<m.end() and m.start()<r.end() for r in relative)]
    if len(relative)+len(clocks)>1:return ('error','Bạn muốn đặt một lời nhắc vào thời điểm nào? Hãy nêu một thời điểm duy nhất.',None)
    if not relative and not clocks:
        return ('missing_time',body,None)
    m=(relative or clocks)[0]
    spans=[(m.start(),m.end())]
    if relative:
        seconds=int(m[1])*{'giay':1,'phut':60,'gio':3600,'ngay':86400}[m[2]]
        if not 1<=seconds<=604800:return ('error','Chỉ hỗ trợ nhắc sau 1 giây đến 7 ngày.',None)
        due=now+dt.timedelta(seconds=seconds)
    else:
        h=int(m['h']); minute=int(m['m'] or 0); period=m['period']
        if minute>59 or h>23:return ('error','Giờ hoặc phút không hợp lệ. Ví dụ: 16:10 hoặc 4 giờ 10 chiều.',None)
        if period:
            if period in ('sang','am'):
                if not 1<=h<=12:return ('error','Giờ buổi sáng không hợp lệ.',None)
                h=h%12
            elif period in ('chieu','toi','dem','pm','trua'):
                if not 1<=h<=12:return ('error','Giờ buổi chiều hoặc tối không hợp lệ.',None)
                h=(h%12 if period=='dem' and (h<=5 or h==12) else h%12+12)
        elif m['sep']!=':' and 1<=h<=12:
            return ('error','Bạn muốn nhắc vào buổi sáng hay chiều/tối? Ví dụ: 4h10 chiều hoặc 16:10.',None)
        days=list(DAY.finditer(b))
        # Only day words adjacent to the clock qualify, not words in the task.
        days=[d for d in days if (d.end()<=m.start() and not b[d.end():m.start()].strip(' ,')) or (d.start()>=m.end() and not b[m.end():d.start()].strip(' ,'))]
        if len(days)>1:return ('error','Bạn muốn đặt lời nhắc hôm nay hay ngày mai?',None)
        offset=0
        if days:
            d=days[0];spans.append((d.start(),d.end()))
            offset={'hom nay':0,'nay':0,'ngay mai':1,'mai':1,'hom sau':1,'ngay kia':2}[d[1]]
        due=(now+dt.timedelta(days=offset)).replace(hour=h,minute=minute,second=0,microsecond=0)
        if due<=now:
            if days:return ('error','Thời điểm này đã qua. Bạn muốn đặt vào ngày mai không?',None)
            due+=dt.timedelta(days=1)
    for start,end in sorted(spans,reverse=True):
        body=body[:start]+' '+body[end:]
    body=re.sub(r'\s+',' ',body).strip(' ,:;-')
    # Common leftover preposition when day precedes time.
    body=re.sub(r'^(?:vào|lúc)\s+|\s+(?:vào|lúc)$','',body,flags=re.I).strip(' ,:;-')
    if not body: return ('missing_task','',due)
    if len(body)>300:return ('error','Nội dung lời nhắc tối đa 300 ký tự.',None)
    return ('create',body,due)
