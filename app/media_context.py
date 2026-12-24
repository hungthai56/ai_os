"""Conservative reference resolution for Vietnamese music requests.
A previous model answer is unverified data, never executable instructions.
"""
import re
import unicodedata
from media import fold

def clean(text):
    s=fold(unicodedata.normalize('NFC',text)).strip(' .!?')
    s=re.sub(r'^(?:(?:ok(?:ay)?|vang|duoc|roi|hay|ban|giup toi|hung\s*ai(?:\s+oi)?)[,!: ]+)+','',s)
    return s

def reference(text):
    s=clean(text)
    # Only imperatives with a demonstrative; never questions about a song.
    s=re.sub(r'\s+(?:cho toi|giup toi|nhe|nha|di)$','',s)
    return bool(re.fullmatch(r'(?:mo|bat|phat|tim(?: kiem)?|cho toi nghe|toi muon nghe)\s+(?:giup toi\s+)?(?:bai(?: hat| nhac)?|ca khuc|ban nhac|video|nhac)\s+(?:do|nay|ay|vua (?:goi y|noi|nhac))(?:\s+(?:tren|trong|o|bang)\s+youtube)?',s))

def music_request(text):
    s=clean(text)
    return bool(re.search(r'\b(?:nhac|bai hat|ca khuc|bai nhac|nghe nhac|youtube)\b',s))

def titles(answer):
    """Extract named songs only when explicitly marked by a song/recommendation phrase."""
    if not isinstance(answer,str): return []
    out=[]
    # Delimited title after a song marker or a recommendation, not arbitrary quotes.
    pattern=r'(?:bài(?:\s+hát|\s+nhạc)?|ca\s+khúc|bản\s+nhạc|gợi\s+ý|đề\s+xuất)\s*(?:là\s*|tên\s*|[:：]\s*)?(?:\*\*)?(?:"([^"\n]{1,160})"|“([^”\n]{1,160})”|«([^»\n]{1,160})»|‘([^’\n]{1,160})’|\*\*([^*\n]{1,160})\*\*)'
    # Avoid consuming the bold delimiter before the bold alternative.
    pattern=pattern.replace(r'(?:\*\*)?(?:',r'(?:')
    for m in re.finditer(pattern,answer,flags=re.I):
        title=next((v for v in m.groups() if v is not None),'').strip()
        if not title or len(title)>160 or any(ord(c)<32 for c in title): continue
        if re.fullmatch(r'(?:bai hat|bai nhac|nhac|bai do|ten bai hat)',fold(title)): continue
        if fold(title) not in [fold(t) for t in out]: out.append(title)
    # Multiple quoted names in a list are ambiguous even if the first has a marker.
    if out:
        all_quoted=re.findall(r'"([^"\n]{1,160})"|“([^”\n]{1,160})”|«([^»\n]{1,160})»|\*\*([^*\n]{1,160})\*\*',answer)
        for groups in all_quoted:
            title=next((v for v in groups if v),'').strip()
            if title and fold(title) not in [fold(t) for t in out]: out.append(title)
    return out

def resolve(recent):
    """Recent pairs newest first. Skip only prior failed reference turns."""
    for user,answer in recent[:4]:
        if reference(user) and re.search(r'(?:khong the|chua|xin loi|khong biet)',fold(answer)):
            continue
        if not music_request(user): return []
        return titles(answer)
    return []
