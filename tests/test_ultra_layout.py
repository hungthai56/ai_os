import unittest,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class UltraLayoutTests(unittest.TestCase):
    def test_desktop_and_menu(self):
        for name in ('rc.xml','menu.xml'):ET.parse(ROOT/'ultra'/name)
        for name in ('ai','files','wifi','audio','storage','setup','terminal','power'):
            self.assertIn('Exec=',(ROOT/'ultra'/(name+'.desktop')).read_text(encoding='utf-8'))
    def test_storage_guard(self):
        s=(ROOT/'ultra/storage.sh').read_text(encoding='utf-8')
        self.assertIn('[[ -f $img && ! -L $img && ! -b $img ]]',s)
        self.assertEqual(s.count('mkfs.ext4'),1)
        self.assertIn('mkfs.ext4 -F -L HUNGDATA "$img"',s)
        self.assertIn('CREATE-FILE',s)
        self.assertIn('Boot disk cannot be used',s)
        self.assertIn('mount --bind "$store" "$DATA"',s)
    def test_services_nonroot_and_local(self):
        for name in ('hung-ultra-ollama.service','hung-ultra-speaker.service'):
            s=(ROOT/'ultra'/name).read_text(encoding='utf-8')
            self.assertIn('User=hungai',s)
            self.assertIn('ConditionPathIsMountPoint=/var/lib/hung-ai',s)
            self.assertIn('NoNewPrivileges=yes',s)
        self.assertIn('OLLAMA_HOST=127.0.0.1:11434',(ROOT/'ultra/hung-ultra-ollama.service').read_text(encoding='utf-8'))

    def test_live_login_dependencies_and_artifact_gate(self):
        build=(ROOT/'iso/build.sh').read_text(encoding='utf-8')
        self.assertIn('\nuser-setup\n',build)
        self.assertIn('After=live-config.service',build)
        workflow=(ROOT/'.github/workflows/build-iso.yml').read_text(encoding='utf-8')
        self.assertLess(workflow.index('Boot live system in QEMU'),workflow.index('name: HungAI-OS-Ultra-Lite-v0.13-preview-amd64'))
