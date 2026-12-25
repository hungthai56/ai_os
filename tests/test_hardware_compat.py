import sys,tempfile,unittest,xml.etree.ElementTree as ET,importlib.util
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
import linux_audio,audio_probe
from management import Management
class HardwareCompat(unittest.TestCase):
    def test_bounded_pcm(self):
        linux_audio.validate_play({'rate':24000,'size':48000})
        for meta in ({'rate':0,'size':2},{'rate':24000,'size':1},{'rate':24000,'size':99999999},{'rate':8000,'size':1500000}):
            with self.assertRaises(ValueError):linux_audio.validate_play(meta)
    def test_probe_lists_default_and_excludes_monitor(self):
        with patch('linux_audio.command',side_effect=['headphones\n','[{"name":"headphones","description":"Headset"}]','[{"name":"headphones.monitor"},{"name":"mic","description":"Mic"}]']):
            r=linux_audio.probe()
        self.assertEqual(r['backend'],'pipewire')
        self.assertEqual(len(r['devices']),2)
        self.assertTrue(r['devices'][0]['default'])
    def test_bridge_probe_in_management(self):
        with tempfile.TemporaryDirectory() as d,patch.dict('os.environ',{'HUNG_AUDIO_BRIDGE':'1'}),patch('management.sys.platform','linux'),patch('linux_audio.request',return_value={'ok':True,'backend':'pipewire','devices':[]}):
            m=Management(d,{},Path(d)/'db')
            self.assertEqual(m.audio()['backend'],'pipewire')
    def test_linux_missing_sd_falls_back(self):
        with patch('audio_probe.platform.system',return_value='Linux'),patch.dict(sys.modules,{'sounddevice':None}),patch('audio_probe.alsa_probe',return_value={'ok':True,'backend':'alsa'}):
            self.assertEqual(audio_probe.detect()['backend'],'alsa')
    def test_openbox_default_mouse_preserved(self):
        spec=importlib.util.spec_from_file_location('merge',ROOT/'ultra/merge-openbox.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            default=Path(d)/'rc.xml'
            default.write_text('<openbox_config xmlns="http://openbox.org/3.4/rc"><mouse><context name="Client"><mousebind button="Left" action="Press"><action name="Focus"/></mousebind></context></mouse><keyboard/></openbox_config>',encoding='utf-8')
            r=mod.merge(default,ROOT/'ultra/rc.xml').getroot()
            self.assertEqual(r.find(mod.NS+'mouse/'+mod.NS+'context').get('name'),'Client')
            self.assertTrue(any(x.get('key')=='W-t' for x in r.findall(mod.NS+'keyboard/'+mod.NS+'keybind')))
    def test_hardware_packages(self):
        b=(ROOT/'iso/build.sh').read_text(encoding='utf-8')
        for name in ('wpasupplicant','pipewire-audio','bluez','alsa-ucm-conf','libinput-tools','firmware-mediatek'):
            self.assertIn('\n'+name+'\n',b)
        self.assertIn('HUNG_AUDIO_BRIDGE=1',b)
