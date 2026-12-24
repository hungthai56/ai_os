"""Offline demo and opt-in local Home Assistant bridge. No LLM-generated commands."""
import ipaddress
import json
import math
import os
import re
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler

DEVICES={
    'ceiling':('Đèn trần',('den tran','den phong','den')),
    'night':('Đèn ngủ',('den ngu',)),
    'fan':('Quạt điện',('quat dien','quat')),
    'ac':('Điều hòa',('dieu hoa','may lanh')),
    'pump':('Bơm tưới cây',('bom tuoi cay','bom nuoc','bom','may bom')),
    'temperature':('Nhiệt độ phòng',()),
    'humidity':('Độ ẩm không khí',()),
    'soil':('Độ ẩm đất',()),
}
DOMAINS={'ceiling':('light','switch'),'night':('light','switch'),'fan':('fan','switch'),'ac':('climate',),'pump':('switch','binary_sensor'),'temperature':('sensor',),'humidity':('sensor',),'soil':('sensor',)}
SWITCHES=('ceiling','night','fan','ac','pump')
SENSORS=('temperature','humidity','soil')

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def local_url(raw):
    p=urlsplit(raw)
    if p.scheme not in ('http','https') or p.username or p.password or p.path not in ('','/') or p.query or p.fragment:
        raise ValueError('Địa chỉ HA phải là URL IP nội bộ, không có đường dẫn.')
    ip=ipaddress.ip_address(p.hostname or '')
    allowed=ip.version==4 and any(ip in ipaddress.ip_network(n) for n in ('127.0.0.0/8','10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
    if not allowed: raise ValueError('Chỉ hỗ trợ IP IPv4 nội bộ.')
    if p.port is not None and not 1<=p.port<=65535: raise ValueError('Cổng không hợp lệ.')
    return raw.rstrip('/')

def number(value):
    try:
        x=float(value)
        return round(x,1) if math.isfinite(x) else None
    except (TypeError,ValueError): return None

class HomeAssistant:
    def __init__(self,cfg):
        self.url=local_url(cfg.get('url',''))
        self.entities={}
        for key,entity in cfg.get('entities',{}).items():
            if key not in DOMAINS: continue
            if not isinstance(entity,str) or not re.fullmatch(r'[a-z_]+\.[a-z0-9_]+',entity) or entity.split('.')[0] not in DOMAINS[key]:
                raise ValueError('Entity ID không hợp lệ: '+key)
            if entity in self.entities.values(): raise ValueError('Không dùng trùng entity.')
            self.entities[key]=entity
        self.token=os.environ.get('HUNG_HA_TOKEN','').strip()
        if not self.token:
            # Token file outside Git, owned by the local runtime user.
            path=Path(os.environ.get('HUNG_HA_TOKEN_FILE',str(Path.home()/'.hung-ai-ha-token')))
            if path.is_file(): self.token=path.read_text(encoding='utf-8').strip()
        if not self.token or '\n' in self.token or '\r' in self.token: raise ValueError('Chưa cấu hình token Home Assistant.')
        self.opener=build_opener(ProxyHandler({}),NoRedirect())
    def request(self,path,data=None):
        req=Request(self.url+'/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Accept':'application/json'})
        with self.opener.open(req,timeout=2.5) as response:
            raw=response.read(262145)
            if len(raw)>262144: raise ValueError('Phản hồi quá lớn.')
            return json.loads(raw)
    def state(self,key):
        entity=self.entities.get(key)
        if not entity: return {'state':'unconfigured'}
        obj=self.request('states/'+entity)
        if not isinstance(obj,dict) or obj.get('entity_id')!=entity: raise ValueError('Sai entity.')
        state=obj.get('state','unknown'); attrs=obj.get('attributes',{})
        if not isinstance(attrs,dict): attrs={}
        if state in ('unknown','unavailable'): return {'state':state}
        if key in SENSORS:
            value=number(state); unit=attrs.get('unit_of_measurement')
            # Reject incompatible units rather than silently relabel them.
            expected='°C' if key=='temperature' else '%'
            if value is None or unit!=expected or (key!='temperature' and not 0<=value<=100):
                return {'state':'unknown'}
            return {'state':'available','value':value,'unit':expected}
        if key=='ac':
            return {'state':state if state in ('off','cool','heat','auto','dry','fan_only','heat_cool') else 'unknown','target':number(attrs.get('temperature'))}
        return {'state':state if state in ('on','off') else 'unknown'}
    def command(self,key,op,value=None):
        if key not in self.entities: raise ValueError('Chưa cấu hình thiết bị.')
        entity=self.entities[key]; domain=entity.split('.')[0]
        if key=='ac' and op=='temperature':
            settings=self.request('config')
            if settings.get('unit_system',{}).get('temperature')!='°C':
                raise ValueError('Home Assistant must use Celsius for AC setpoints.')
            self.request('services/climate/set_temperature',{'entity_id':entity,'temperature':value,'hvac_mode':'cool'})
        else:
            self.request('services/'+domain+'/turn_'+op,{'entity_id':entity})
        # Verify from HA, not from the service response. HA state is not proof of physical actuation.
        for _ in range(3):
            s=self.state(key)
            if matches(key,op,value,s): return s,True
            time.sleep(.25)
        return s,False

def matches(key,op,value,s):
    state=s.get('state')
    if op=='temperature': return state=='cool' and s.get('target')==value
    if key=='ac' and op=='on': return state in ('cool','heat','auto','dry','fan_only','heat_cool')
    return state==op

class SmartHome:
    def __init__(self,cfg):
        self.cfg=cfg.get('smart_home',{})
        if not isinstance(self.cfg,dict): self.cfg={}
        self.lock=threading.RLock()
        self.mode=self.cfg.get('mode','demo')
        if self.mode not in ('demo','home_assistant','disabled'): self.mode='disabled'
        self.error=None; self.ha=None; self.armed_until=0; self.audit=[]
        self.states={}
        if self.mode=='demo':
            self.states={k:{'state':'off'} for k in SWITCHES}
            self.states['ac']['target']=25
            for k,v,u in [('temperature',28,'°C'),('humidity',65,'%'),('soil',42,'%')]:
                self.states[k]={'state':'available','value':v,'unit':u}
        elif self.mode=='home_assistant':
            try: self.ha=HomeAssistant(self.cfg)
            except (OSError,ValueError,TypeError,AttributeError): self.error='Cấu hình Home Assistant hoặc token chưa hợp lệ.'
    def armed(self): return self.mode=='home_assistant' and self.ha is not None and time.monotonic()<self.armed_until
    def snapshot(self):
        with self.lock:
            return {'mode':self.mode,'configured':self.ha is not None,'armed':self.armed(),'arm_remaining_s':max(0,int(self.armed_until-time.monotonic())) if self.armed() else 0,'error':self.error,'devices':[{'id':k,'label':v[0],**self.states.get(k,{'state':'unknown'}),'writable':k in SWITCHES and k!='pump' and (self.mode=='demo' or self.ha is not None and k in self.ha.entities)} for k,v in DEVICES.items()],'events':list(self.audit[-10:])}
    def arm(self,value):
        with self.lock:
            if type(value) is not bool: return {'ok':False,'error':'Giá trị không hợp lệ.'}
            if value and (self.mode!='home_assistant' or not self.ha): return {'ok':False,'error':'Chưa cấu hình thiết bị thật.'}
            self.armed_until=time.monotonic()+300 if value else 0
            return {'ok':True,'armed':self.armed()}
    def read(self,key):
        with self.lock:
            if key not in DEVICES: return {'state':'unknown'}
            if self.mode=='home_assistant' and self.ha:
                try: self.states[key]=self.ha.state(key)
                except (OSError,ValueError,KeyError,TypeError,AttributeError): self.states[key]={'state':'unavailable'}
            return dict(self.states.get(key,{'state':'unknown'}))
    def refresh(self):
        with self.lock:
            for key in DEVICES: self.read(key)
            return self.snapshot()
    def result(self,ok,text):
        prefix='[Mô phỏng] ' if self.mode=='demo' else ''
        result={'ok':ok,'message':prefix+text}
        self.audit.append({'time':int(time.time()),**result}); self.audit=self.audit[-30:]
        return result
    def command(self,key,op,value=None):
        with self.lock:
            if not isinstance(key,str) or key not in SWITCHES or key=='pump':
                return self.result(False,'Thiết bị không hỗ trợ điều khiển. Bơm chỉ được đọc trạng thái.')
            if op not in ('on','off','temperature') or (op=='temperature' and (key!='ac' or type(value) is not int or not 18<=value<=30)):
                return self.result(False,'Lệnh không hợp lệ. Điều hòa chỉ hỗ trợ 18–30°C.')
            if self.mode=='disabled': return self.result(False,'Smart Home đang tắt.')
            if self.mode=='demo':
                s=self.states[key]
                if key=='ac':
                    s['state']='off' if op=='off' else 'cool'
                    if op=='temperature': s['target']=value
                else: s['state']=op
                return self.result(True,DEVICES[key][0]+(' đặt '+str(value)+'°C.' if op=='temperature' else ' đã '+('bật.' if op=='on' else 'tắt.')))
            if not self.armed(): return self.result(False,'Điều khiển thật đang khóa. Mở quyền 5 phút trên dashboard trước.')
            if key not in self.ha.entities: return self.result(False,'Thiết bị chưa được ánh xạ trong Home Assistant.')
            try:
                state,verified=self.ha.command(key,op,value); self.states[key]=state
                if verified: return self.result(True,'Home Assistant báo '+DEVICES[key][0]+' đã ở trạng thái yêu cầu.')
                return self.result(False,'Đã gửi lệnh nhưng chưa xác nhận trạng thái từ Home Assistant.')
            except (OSError,ValueError,KeyError,TypeError,AttributeError):
                self.states[key]={'state':'unavailable'}
                return self.result(False,'Kết nối Home Assistant lỗi; chưa xác nhận kết quả. Kiểm tra thiết bị trước khi thử lại.')
    def summary(self,keys):
        if self.mode=='disabled': return 'unsupported','Smart Home đang tắt.'
        chunks=[]
        for key in keys:
            s=self.read(key); state=s.get('state')
            if state=='available': msg=f"{s['value']:g} {s['unit']}"
            elif state in ('on','off'): msg='bật' if state=='on' else 'tắt'
            elif key=='ac' and state in ('cool','heat','auto','dry','fan_only','heat_cool'):
                msg='đang bật, chế độ '+state+(f", đặt {s['target']:g}°C" if s.get('target') is not None else '')
            else: msg='chưa có dữ liệu xác nhận'
            chunks.append(DEVICES[key][0]+': '+msg)
        return 'action',('[Mô phỏng] ' if self.mode=='demo' else '')+'; '.join(chunks)+'.'
    def route(self,s):
        # Exact local commands; never send arbitrary LLM output to devices.
        s=re.sub(r'^(?:hay |giup toi )','',s)
        s=re.sub(r' (?:nhe|di|giup toi|nha)$','',s)
        if s in ('kiem tra thiet bi','trang thai thiet bi','kiem tra smart home'): return self.summary(tuple(DEVICES))
        if s in ('nhiet do phong','nhiet do phong bao nhieu','phong bao nhieu do','kiem tra nhiet do'): return self.summary(('temperature',))
        if s in ('do am khong khi','do am phong','do am khong khi bao nhieu'): return self.summary(('humidity',))
        if s in ('do am dat','do am dat bao nhieu','kiem tra tuoi cay','cay cua toi the nao','kiem tra cay'): return self.summary(('soil','pump'))
        m=re.fullmatch(r'(?:bat |dat |chinh )?(?:dieu hoa|may lanh) (\d{1,2})\s*(?:do(?: c)?|°c|c)?',s)
        if m: r=self.command('ac','temperature',int(m[1])); return ('action' if r['ok'] else 'unsupported'),r['message']
        for key in SWITCHES:
            for alias in DEVICES[key][1]:
                if s in ('kiem tra '+alias,alias+' dang bat khong',alias+' co bat khong','trang thai '+alias):
                    return self.summary((key,))
                for prefix,op in [('bat ','on'),('tat ','off')]:
                    if s==prefix+alias:
                        r=self.command(key,op); return ('action' if r['ok'] else 'unsupported'),r['message']
        return None
