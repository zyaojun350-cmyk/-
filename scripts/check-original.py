import zipfile
from playwright.sync_api import sync_playwright
z=zipfile.ZipFile(__import__('sys').argv[1])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('os').getenv('CHROME') or None,args=['--no-sandbox','--disable-gpu'],timeout=4500)
 for f in ["lighting-offline.html","lighting-lead-system.html"]:
  t=b.new_page()
  t.on("pageerror",lambda e: print(e))
  t.route('**/*',lambda r:r.fulfill(content_type='text/html;charset=utf-8',body=z.read(f)))
  t.goto('https://test.invalid/')
  t.set_default_timeout(1800)
  t.locator('#nav').get_by_text('客戶').click()
  t.get_by_placeholder('客戶名稱或公司').fill('Demo-AU')
  t.get_by_text('新增客戶',exact=True).click()
  t.reload()
  t.locator('#nav').get_by_text('客戶').click()
  assert t.locator("#app").inner_text().count("Demo-AU")==1
  print(f,"Demo-AU x1 OK")
