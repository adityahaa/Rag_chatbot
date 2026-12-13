import subprocess,sys,tempfile,time,urllib.request,os
from playwright.sync_api import sync_playwright
from pathlib import Path
url='http://127.0.0.1:18973'
def start():
    proc=subprocess.Popen([sys.executable,'-c',"from decisionlens import storage;from pathlib import Path;import os,uvicorn;storage.DB=Path(os.environ['TEST_DB']);uvicorn.run('decisionlens.server:app',host='127.0.0.1',port=18973,log_level='error')"],creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(60):
        try:
            urllib.request.urlopen(url,timeout=1).close()
            return proc
        except OSError:time.sleep(.25)
    proc.terminate()
    raise RuntimeError('server failed')
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    os.environ['TEST_DB']=str(Path(tmp)/'test.sqlite')
    b=pw.chromium.launch(executable_path='C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe',headless=True)
    p=b.new_page()
    p.set_default_timeout(60000)
    p.on('dialog',lambda d:d.accept())
    proc=start()
    try:
        p.goto(url)
        p.click('#load-demo')
        p.locator('#source-count',has_text='4').wait_for()
        p.click('#persist')
        p.get_by_text('Remove saved copy').wait_for()
        proc.terminate();proc.wait()
        proc=start()
        p.reload()
        p.locator('#source-count',has_text='4').wait_for()
        p.fill('#question','Compare price and SSO')
        p.click('#ask-submit')
        p.click('.turn summary')
        assert p.locator('.turn .excerpt').count()==4
        p.click('[data-vote=true]')
        p.get_by_text('Feedback recorded locally.').wait_for()
        p.click('[data-view=performance]')
        p.wait_for_selector('#measurements tbody tr')
        assert p.locator('#measurements tbody tr').count()==8
        before=p.inner_text('#cost-result')
        p.locator('#assumptions input').nth(1).fill('10000')
        assert p.inner_text('#cost-result')!=before
        print('PASS restart, four citations, feedback, dashboard, workload change')
    finally:
        proc.terminate();proc.wait();b.close()