"""Explicit browser intents only. No shell, arbitrary URL, scraping or playback claims."""
import os
import re
import threading
import time
import unicodedata
import webbrowser
from urllib.parse import urlencode,urlsplit,parse_qs

def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.lower().replace('đ','d')) if unicodedata.category(c)!='Mn')

def parse(text):
    original=unicodedata.normalize('NFC',text.strip())
    # Preserve original accent/case in the search query. Each input codepoint maps to
    # a normalized span (handles unusual combining marks without slicing incorrectly).
    chars=[]; mapping=[]
    for i,c in enumerate(original):
        for x in fold(c): chars.append(x);mapping.append(i)
    s=''.join(chars)
    s=s.rstrip(' .!?')
    s=re.sub(r'^(?:hung\s*ai(?:\s+oi)?[,!: ]+|(?:ok(?:ay)?|vang|duoc|roi|hay|giup toi|ban)[,!: ]+)+','',s)
    full=''.join(chars).rstrip(' .!?')
    start=len(full)-len(s)
    s=re.sub(r'\s+(?:cho toi|giup toi|nhe|nha|di)$','',s)
    if s in ('mo youtube','vao youtube','mo trang youtube'):
        return ('youtube','')
    if s in ('mo google','vao google'):
        return ('google','')
    patterns=[
        (r'(?:mo youtube (?:va )?tim(?: kiem)?|tim(?: kiem)?(?: nhac| bai hat| video)? tren youtube|tim(?: kiem)? youtube)\s+(.+)','youtube'),
        (r'(?:mo|vao|bat|phat)\s+(?:giup toi\s+)?(?:trang\s+)?youtube\s+(?:bai(?: hat| nhac)?\s+|ca khuc\s+|video\s+|nhac\s+)?(.+)','youtube'),
        (r'(?:tim(?: kiem)?|mo|bat|phat)\s+giup toi\s+((?:bai nhac|bai hat|ca khuc|nhac|video)(?:\s+.+)?)','youtube'),
        (r'(?:tim(?: kiem)?(?: nhac| bai hat| video)?|mo|bat|phat|cho toi nghe|toi muon nghe)\s+(?:giup toi\s+)?(.+?)\s+(?:tren|trong|o|bang) youtube','youtube'),
        (r'(?:mo|bat|phat|tim(?: kiem)?)\s+(?:nhac|bai hat|bai nhac|ca khuc)(?:\s+(.+))?','youtube'),
        (r'(?:mo|bat|phat)\s+bai\s+(.+)','youtube'),
        (r'(?:cho toi nghe|toi muon nghe|nghe nhac)(?:\s+(.+))?','youtube'),
        (r'(?:tim(?: kiem)? tren google|tim(?: kiem)? google)\s+(.+)','google'),
    ]
    for pattern,site in patterns:
        m=re.fullmatch(pattern,s)
        if not m: continue
        query=''
        if m.lastindex and m.group(1):
            a=start+m.start(1); b=start+m.end(1)-1
            # Retain combining marks following the last mapped character.
            end=mapping[b]+1
            while end<len(original) and unicodedata.combining(original[end]): end+=1
            query=original[mapping[a]:end].strip()
            query=re.sub(r'\s+(?:nhé|nha|đi|giúp tôi)$','',query,flags=re.I).strip()
            # Strip balanced title delimiters, not accents or internal punctuation.
            if len(query)>=2 and (query[0],query[-1]) in {('"','"'),('“','”'),('‘','’'),("'","'"),('«','»')}:
                query=query[1:-1].strip()
        return site,query or ('nhạc' if site=='youtube' else '')
    return None

def url_for(site,query):
    if site=='youtube':
        return 'https://www.youtube.com/results?'+urlencode({'search_query':query}) if query else 'https://www.youtube.com/'
    if site=='google':
        return 'https://www.google.com/search?'+urlencode({'q':query}) if query else 'https://www.google.com/'
    if site=='maps':
        return 'https://www.google.com/maps/search/?'+urlencode({'api':1,'query':query}) if query else 'https://www.google.com/maps'
    if site=='directions':
        return 'https://www.google.com/maps/dir/?'+urlencode({'api':1,'destination':query})
    raise ValueError('unsupported site')

def valid_url(url):
    if not isinstance(url,str) or len(url)>4096: return False
    try:
        p=urlsplit(url)
        if p.scheme!='https' or p.fragment or p.netloc not in ('www.youtube.com','www.google.com'): return False
        if p.path=='/': return not p.query
        if p.netloc=='www.google.com' and p.path=='/maps': return not p.query
        if p.netloc=='www.google.com' and p.path in ('/maps/search/','/maps/dir/'):
            q=parse_qs(p.query)
            if q.get('api')!=['1'] or any(len(v)!=1 for v in q.values()):return False
            if p.path=='/maps/search/':return set(q)=={'api','query'}
            return {'api','destination'}<=set(q)<={'api','destination','origin','travelmode'} and q.get('travelmode',[''])[0] in ('','driving','walking','bicycling','transit')
        key='search_query' if p.netloc=='www.youtube.com' and p.path=='/results' else 'q' if p.netloc=='www.google.com' and p.path=='/search' else None
        return key is not None and set(parse_qs(p.query))=={key}
    except ValueError: return False

class Media:
    def __init__(self,cfg):
        self.enabled=cfg.get('media_actions',True) is True
        self.lock=threading.Lock(); self.pending=None; self.last=None; self.seq=0
    def status(self):
        with self.lock: return {'enabled':self.enabled,'last':self.last}
    def route(self,text):
        request=parse(text)
        if not request: return None
        if not self.enabled: return 'unsupported','Chức năng mở web và tìm nhạc đang tắt trong Thiết lập.'
        return self.open_search(*request)
    def open_search(self,site,query):
        if not self.enabled: return 'unsupported','Chức năng mở web và tìm nhạc đang tắt trong Thiết lập.'
        if site not in ('youtube','google','maps','directions') or not isinstance(query,str): return 'unsupported','Yêu cầu tìm kiếm không hợp lệ.'
        if len(query)>200 or any(ord(c)<32 for c in query):
            return 'unsupported','Tên tìm kiếm quá dài hoặc không hợp lệ.'
        if site=='directions' and not query.strip():return 'clarification','Bạn muốn đi đến đâu?'
        return self.launch(site,query,url_for(site,query))
    def open_directions(self,destination,origin='',mode=''):
        if not self.enabled:return 'unsupported','Mở web đang tắt trong Thiết lập.'
        if not isinstance(destination,str) or not destination.strip() or any(not isinstance(v,str) or len(v)>200 or any(ord(c)<32 for c in v) for v in (destination,origin,mode)):
            return 'clarification','Địa điểm không hợp lệ.'
        if mode not in ('','driving','walking','bicycling','transit'):return 'unsupported','Phương tiện không hợp lệ.'
        params={'api':1,'destination':destination}
        if origin:params['origin']=origin
        if mode:params['travelmode']=mode
        return self.launch('directions',destination,'https://www.google.com/maps/dir/?'+urlencode(params))
    def launch(self,site,query,url):
        if not self.enabled or not valid_url(url):return 'unsupported','Liên kết không được phép.'
        name={'youtube':'YouTube','google':'Google','maps':'Google Maps','directions':'Google Maps chỉ đường'}[site]
        suffix=' Chọn kết quả để phát; cần Internet.' if site=='youtube' else ' Xem kết quả trên trình duyệt; cần Internet.'
        with self.lock:
            self.seq+=1
            self.last={'id':self.seq,'site':site,'query':query,'url':url,'label':name+(': '+query if query else '')}
            if os.name=='nt':
                try: launched=webbrowser.open_new_tab(url)
                except (OSError,ValueError,webbrowser.Error): launched=False
                self.last['state']='requested' if launched else 'link_only'
                return ('action' if launched else 'unavailable'),('Đã gửi yêu cầu mở '+name+(' và tìm '+query if query else '')+'.'+suffix if launched else 'Chưa mở được trình duyệt. Bấm liên kết trong giao diện AI.')
            self.pending=(time.monotonic(),dict(self.last))
            self.last['state']='queued'
            return 'action','Đã chuyển yêu cầu mở '+name+(' và tìm '+query if query else '')+' tới phiên đồ họa. Nếu chưa mở, bấm liên kết trên giao diện. Cần Internet.'
    def take(self):
        with self.lock:
            item=self.pending;self.pending=None
            if item is None or time.monotonic()-item[0]>25: return None
            return item[1]
    def ack(self,i,ok):
        with self.lock:
            if self.last and self.last['id']==i and type(ok) is bool:
                self.last['state']='requested' if ok else 'link_only'
                return True
            return False
