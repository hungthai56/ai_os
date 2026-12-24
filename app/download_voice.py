import os
from pathlib import Path
from urllib.request import urlretrieve
from faster_whisper.utils import download_model
data=Path(os.environ.get('HUNG_DATA','/var/lib/hung-ai'))/'models'
data.mkdir(parents=True,exist_ok=True)
download_model('base',output_dir=str(data/'whisper'))
base='https://huggingface.co/rhasspy/piper-voices/resolve/main/vi/vi_VN/vais1000/medium/'
for name in ('vi_VN-vais1000-medium.onnx','vi_VN-vais1000-medium.onnx.json','MODEL_CARD'):
    target=data/name
    if not target.exists():
        tmp=target.with_suffix(target.suffix+'.part')
        urlretrieve(base+name,tmp); tmp.replace(target)
print('Voice models ready.')
