import threading,time,uvicorn,json
from playwright.sync_api import sync_playwright
from decisionlens.server import app
server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=18971,log_level='error'))
threading.Thread(target=server.run,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='C:/Program Files/BraveSoftware/Brave-Browser/Application/brave.exe',headless=True)
    p=browser.new_page()
    p.set_default_timeout(60000)
    p.goto('http://127.0.0.1:18971')
    p.click('#load-demo')
    p.wait_for_function("document.querySelector('#source-count').textContent==='4'")
    p.fill('#question','Compare price and SSO')
    p.click('#ask-submit')
    p.wait_for_selector('.turn summary')
    p.click('.turn summary')
    assert p.locator('.turn .excerpt').count()==4
    with p.expect_download() as dl:p.click('#save-chat')
    a=json.loads(dl.value.path().read_text())[0]
    assert a['probes'] and any(r['difference'] for r in a['rows'])
    print('Demo, adaptive answer, four citations, differences, JSON download passed')
    browser.close()
server.should_exit=True
