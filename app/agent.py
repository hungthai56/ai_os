"""Native Ollama tools with bounded, validated dispatch. Never execute model text."""
import re
import unicodedata
from media import fold
from natural_voice import STYLES
from urllib.parse import urlencode

def schema(name,description,props,required):
    return {'type':'function','function':{'name':name,'description':description,'parameters':{'type':'object','properties':props,'required':required,'additionalProperties':False}}}
S={'type':'string'}
TOOLS=[
    schema('search_youtube','Open YouTube search results for requested song, artist or video. Does not play video.',{'query':S},['query']),
    schema('search_google','Open Google web search results. Does not read results.',{'query':S},['query']),
    schema('search_maps','Open Google Maps search for a place or category.',{'query':S},['query']),
    schema('directions','Open Google Maps directions. Destination required; optional origin only if user supplied it. Do not invent location.',{'destination':S,'origin':S,'mode':{'type':'string','enum':['driving','walking','bicycling','transit']}},['destination']),
    schema('local_time','Read local computer date and time.',{},[]),
    schema('local_ram','Read available RAM.',{},[]),
]
NAMES={t['function']['name'] for t in TOOLS}
WEB={'search_youtube','search_google','search_maps','directions'}
INSTRUCTIONS=(
    'Bạn là Hung AI, trợ lý tiếng Việt. Dùng công cụ khi người dùng thực sự yêu cầu hành động hoặc tra cứu. '
    'Dựa vào câu trước để hiểu địa điểm/bài hát được nhắc tới. Nếu thiếu tên địa điểm hãy hỏi lại, không bịa. '
    'Câu hỏi về khả năng của bạn chỉ cần giải thích, không tự mở web. '
    'Công cụ web chỉ mở kết quả, không đọc kết quả, không phát nhạc, không biết vị trí hiện tại, khoảng cách hay thời gian đi. '
    'Không tự gửi dữ liệu riêng tư, không tự thực thi lệnh ngoài các công cụ. '
    'Trả lời ngắn gọn bằng tiếng Việt. Nếu người dùng chỉ hỏi thông tin, không nói rằng đã thực hiện thao tác.'
)

def bounded(value):
    return isinstance(value,str) and 0<len(value.strip())<=200 and not any(ord(c)<32 for c in value)

def wants_web(text):
    s=fold(text).strip()
    if re.search(r'\b(?:khong muon|dung mo|khong duoc mo|khong can mo|khong tim|cam mo|khong tra)\b',s):return False
    if re.search(r'\b(?:co kha nang|co the lam gi|lam duoc gi|la gi|tai sao|vi sao)\b',s):return False
    if re.search(r'\b(?:mat khau|password|token|api key|so the|cccd)\b',s):return False
    return bool(re.search(r'\b(?:mo|tim|tra cuu|tra|chi duong|duong den|dan duong|di den|di toi|nghe|phat|bat nhac|xem ban do|bao xa|di bao lau|o dau|gan day|dia chi)\b',s) or re.fullmatch(r'(?:ok|vang|duoc|roi)?[ ,]*(?:lam di|mo di|tim di|tra di|cho toi xem)[.! ]*',s))

def maps_direct(text):
    """Only a few clear fast paths; native tools handle flexible wording."""
    t=unicodedata.normalize('NFC',text.strip()).rstrip(' .!?')
    s=fold(t)
    if not wants_web(t):return None
    if s in ('mo maps','mo google maps','mo ban do'):return ('maps','')
    # Normalized Vietnamese NFC preserves character positions for ordinary text.
    if len(s)!=len(t):return None
    for pattern,site in [
        (r'(?:tim duong|chi duong|dan duong)\s+(?:den|toi)\s+(.+)','directions'),
        (r'(?:tim|tra cuu|tra)\s+(.+?)\s+(?:tren|trong|bang)\s+(?:google )?maps','maps'),
        (r'(?:mo|tim|tra)\s+(?:google )?maps\s+(.+)','maps')]:
        m=re.fullmatch(pattern,s)
        if m:return site,t[m.start(1):m.end(1)].strip()
    return None

def execute(core,name,args,user):
    if name not in NAMES or not isinstance(args,dict):return 'unsupported','Công cụ không hợp lệ.'
    if name in WEB:
        if not wants_web(user):return 'clarification','Bạn có muốn tôi mở kết quả trên trình duyệt không?'
        if not core.media.enabled:return 'unsupported','Mở web đang tắt trong Thiết lập.'
    if name in ('local_time','local_ram'):
        if args:return 'unsupported','Tham số công cụ không hợp lệ.'
        return core.action('Mấy giờ rồi?' if name=='local_time' else 'Kiểm tra RAM')
    if name in ('search_youtube','search_google','search_maps'):
        if set(args)!={'query'} or not bounded(args['query']):return 'clarification','Bạn muốn tìm nội dung hoặc địa điểm nào?'
        return core.media.open_search({'search_youtube':'youtube','search_google':'google','search_maps':'maps'}[name],args['query'].strip())
    if name=='directions':
        if set(args)-{'destination','origin','mode'} or not bounded(args.get('destination')):return 'clarification','Bạn muốn đi đến đâu?'
        origin=args.get('origin','')
        mode=args.get('mode','')
        # Do not trust invented origin; use only literal user text or omit it.
        if origin and (not bounded(origin) or fold(origin) not in fold(user)):origin=''
        if mode not in ('','driving','walking','bicycling','transit'):return 'unsupported','Phương tiện không hợp lệ.'
        return core.media.open_directions(args['destination'].strip(),origin.strip(),mode)
    return 'unsupported','Công cụ chưa hỗ trợ.'

def run(core,messages,request):
    """One inference round, one external browser action maximum.
    Return verified dispatcher outcome rather than model-generated success claims.
    """
    user=messages[-1]['content']
    # Exclude saved notes from tool-selection prompt. Bound history to save context.
    prompt=[{'role':'system','content':INSTRUCTIONS+' '+STYLES.get(core.cfg.get('tts_style'),'')}]
    for m in messages[1:-1][-6:]:
        prompt.append({'role':m['role'],'content':m['content'][:350]})
    prompt.append({'role':'user','content':user})
    obj=request(prompt,TOOLS)
    msg=obj.get('message',{})
    if not isinstance(msg,dict):raise ValueError('invalid agent response')
    calls=msg.get('tool_calls') or []
    if not isinstance(calls,list):raise ValueError('invalid tool calls')
    if not calls:
        answer=msg.get('content','')
        if not isinstance(answer,str) or not answer.strip():raise ValueError('empty agent answer')
        return 'chat',answer
    if len(calls)>2:return 'clarification','Bạn muốn tôi thực hiện việc nào trước?'
    parsed=[]
    for call in calls:
        fn=call.get('function',{}) if isinstance(call,dict) else {}
        if not isinstance(fn,dict) or not isinstance(fn.get('name'),str) or not isinstance(fn.get('arguments'),dict):
            return 'unsupported','AI tạo yêu cầu công cụ không hợp lệ. Chưa thực hiện.'
        parsed.append((fn['name'],fn['arguments']))
    if sum(n in WEB for n,_ in parsed)>1:
        return 'clarification','Tôi chỉ mở một kết quả web mỗi lượt. Bạn muốn mở kết quả nào trước?'
    if any(n not in NAMES for n,_ in parsed):return 'unsupported','AI chọn công cụ chưa được hỗ trợ. Chưa thực hiện.'
    results=[execute(core,n,a,user) for n,a in parsed]
    kind=results[0][0] if len(results)==1 else ('action' if all(k=='action' for k,_ in results) else 'unavailable')
    return kind,' '.join(t for _,t in results)
