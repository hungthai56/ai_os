"""Real browser smoke test with local mock Core; no LLM or audio hardware required."""
import os,sys,tempfile,threading
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))
from core import Core,Handler,ThreadingHTTPServer

def main():
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'HUNG_SPEAKER_ONLY':'1'}):
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        server.core=Core(tmp,chat=lambda _:'Xin chào! Tôi là Hùng AI, rất vui được hỗ trợ bạn.')
        server.core.installed=lambda:['qwen2.5:1.5b']
        server.core.loaded=lambda:[]
        server.core.voice_status.update('standby')
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True)
                page=browser.new_page(viewport={'width':1366,'height':768})
                errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                page.wait_for_function("document.querySelector('#status').dataset.connected==='true'")
                page.locator('#text').fill('Xin chào')
                page.locator('form button').click()
                page.locator('#log .ai').filter(has_text='rất vui').wait_for()
                assert page.locator('#chat-page').evaluate("(e)=>e.classList.contains('has-messages')")
                out=ROOT/'ui-screenshots';out.mkdir(exist_ok=True)
                page.screenshot(path=str(out/'01-chat-desktop.png'))
                page.locator('[data-tab=voice]').click()
                page.wait_for_function("document.querySelector('#cfg-tts_engine').value==='piper'")
                page.locator('#cfg-tts_engine').select_option('hoaimy')
                page.locator('#cfg-tts_online_consent').check()
                page.locator('#tts-preview').click()
                page.wait_for_function("document.querySelector('#tts-preview-status').textContent.includes('Đã lưu giọng')")
                assert server.core.cfg['tts_engine']=='hoaimy'
                assert server.core.cfg['tts_online_consent'] is True
                page.screenshot(path=str(out/'02-voice-desktop.png'))
                page.locator('[data-tab=settings]').click()
                page.locator('#cfg-save_history').uncheck()
                page.locator('#cfg-save').click()
                page.wait_for_function("document.querySelector('#cfg-message').textContent.includes('Đã lưu')")
                assert server.core.management.settings()['saved']['save_history'] is False
                assert server.core.management.settings()['saved']['tts_engine']=='hoaimy'
                page.screenshot(path=str(out/'03-settings-desktop.png'))
                for tab in ('home','vision','resources'):
                    page.locator('[data-tab='+tab+']').click()
                    assert page.locator('[data-page='+tab+']').is_visible()
                page.set_viewport_size({'width':390,'height':844})
                page.locator('[data-tab=voice]').click()
                page.locator('#cfg-tts_engine').scroll_into_view_if_needed()
                assert page.locator('.workspace').evaluate("(e)=>e.scrollWidth<=e.clientWidth+2")
                assert page.locator('#cfg-tts_online_consent').evaluate("(e)=>e.getBoundingClientRect().width>=17")
                page.screenshot(path=str(out/'04-voice-mobile.png'))
                page.locator('[data-tab=chat]').click()
                assert page.locator('#text').is_visible()
                page.screenshot(path=str(out/'05-chat-mobile.png'))
                assert not errors,errors
                browser.close()
        finally:
            server.shutdown();server.server_close();thread.join()
if __name__=='__main__':main()
