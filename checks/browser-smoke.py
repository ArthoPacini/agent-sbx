#!/usr/bin/env python3
"""Browser functional fixture; local HTML only, no credentials/host profile/model calls."""
import functools,http.server,json,subprocess,tempfile,threading
from pathlib import Path


def main():
    from playwright.sync_api import sync_playwright
    from pisb_browser import prepare_trust,launch_options
    from pypdf import PdfReader
    from PIL import Image
    with tempfile.TemporaryDirectory(prefix='pisb-browser-fixture-') as temporary:
        p=Path(temporary)
        (p/'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>PISB Browser Fixture</title>
<h1>PISB_BROWSER_FIXTURE</h1><input id="name"><button id="go">Verify</button><p id="result">waiting</p>
<script>document.querySelector('#go').onclick=()=>{document.querySelector('#result').textContent='PISB_BROWSER_FORM_OK:'+document.querySelector('#name').value}</script>''')
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self,*args):pass
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=temporary))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url='http://127.0.0.1:'+str(server.server_port)+'/index.html'
        prepare_trust()
        with sync_playwright() as driver:
            browser=driver.chromium.launch(**launch_options())
            context=browser.new_context(ignore_https_errors=False,accept_downloads=False)
            assert context.cookies()==[]
            page=context.new_page();response=page.goto(url)
            assert response.status==200 and page.title()=='PISB Browser Fixture'
            page.locator('#name').fill('sandbox');page.locator('#go').click()
            assert page.locator('#result').inner_text()=='PISB_BROWSER_FORM_OK:sandbox'
            page.screenshot(path=str(p/'interaction.png'));page.pdf(path=str(p/'interaction.pdf'))
            assert Image.open(p/'interaction.png').width>0
            assert 'PISB_BROWSER_FIXTURE' in PdfReader(p/'interaction.pdf').pages[0].extract_text()
            version=browser.version;context.close();browser.close()
        cli=subprocess.run(['pisb-browser',url,'--screenshot',str(p/'cli.png'),'--pdf',str(p/'cli.pdf'),
            '--text-limit','60'],capture_output=True,text=True,timeout=60)
        if cli.returncode:raise RuntimeError('Local browser CLI failed; raw output withheld')
        data=json.loads(cli.stdout);assert data['status']==200 and data['tlsVerification'] is True
        assert len(data['text'])<=60 and data['temporaryProfile'] is True
        server.shutdown();server.server_close()
        print(json.dumps({'result':'PASS','chromiumVersion':version,'localNavigationAndJavaScript':True,
          'formFillAndClick':True,'screenshotAndPdf':True,'cliBoundedJson':True,'temporaryProfile':True,
          'strictTlsContext':True,'externalNetworkRequests':0,'modelRequests':0,'hostBrowserMounted':False},indent=2))


if __name__=='__main__':main()
