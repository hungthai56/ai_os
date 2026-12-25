"""Merge user-facing Hung AI shortcuts with Debian's complete mouse/focus defaults."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
NS='{http://openbox.org/3.4/rc}'
ET.register_namespace('',NS[1:-1])
def merge(default,custom):
    root=ET.parse(default).getroot()
    extra=ET.parse(custom).getroot()
    for name in ('theme','desktops','applications'):
        new=extra.find(NS+name)
        if new is not None:
            old=root.find(NS+name)
            if old is not None:root.remove(old)
            root.append(new)
    focus=root.find(NS+'focus')
    if focus is None:focus=ET.SubElement(root,NS+'focus')
    for key,value in [('focusNew','yes'),('followMouse','no'),('focusLast','yes'),('raiseOnFocus','no')]:
        el=focus.find(NS+key)
        if el is None:el=ET.SubElement(focus,NS+key)
        el.text=value
    keys=root.find(NS+'keyboard')
    if keys is None:keys=ET.SubElement(root,NS+'keyboard')
    for new in extra.findall(NS+'keyboard/'+NS+'keybind'):
        for old in list(keys):
            if old.tag==NS+'keybind' and old.get('key')==new.get('key'):keys.remove(old)
        keys.append(new)
    # The distribution's complete Client, Frame, Titlebar, etc. bindings are retained.
    mouse=root.find(NS+'mouse')
    if mouse is None or not any(c.get('name')=='Client' for c in mouse):raise ValueError('Missing default Client mouse bindings')
    menu=root.find(NS+'menu')
    if menu is None:menu=ET.SubElement(root,NS+'menu')
    for old in list(menu):
        if old.tag==NS+'file':menu.remove(old)
    ET.SubElement(menu,NS+'file').text='menu.xml'
    return ET.ElementTree(root)
if __name__=='__main__':merge(sys.argv[1],sys.argv[2]).write(sys.argv[3],encoding='utf-8',xml_declaration=True)
