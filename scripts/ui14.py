from check14 import *
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
def serve(route):
 r=route.request
 u=urlsplit(r.url)
 if u.path.startswith('/api/'):
  resp=TestClient(app).request(r.method,u.path+('?' + u.query if u.query else ''),headers={k:v for k,v in r.headers.items() if k in ('authorization','content-type')},content=r.post_data_buffer)
  route.fulfill(status=resp.status_code,body=resp.content,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'})
 else:
  f=Path('frontend/dist')/(u.path.strip('/') or 'index.html')
  if f.is_file():route.fulfill(path=f)
  else:route.abort()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.getenv('CHROME') or None,args=['--disable-gpu'])
 for width in [1366,390]:
  t=browser.new_page(viewport=dict(width=width,height=844))
  t.set_default_timeout(4500)
  t.route('**/*',serve)
  t.on('pageerror',lambda e:print(e))
  t.goto('http://localhost:8000')
  t.locator('input').first.fill('check')
  t.locator('input').last.fill(os.environ['ADMIN_PASSWORD'])
  t.locator('form button').click()
  for name,txt in [('客户 CRM','Demo-AU'),('报价管理',q['quote_no']),('审批中心','模拟已完成'),('数据分析','25%')]:
   if width==390:
    t.locator('.mobileMenu').click()
    t.locator('.mobileChoices button',has_text=name).click()
   else:t.locator('nav button',has_text=name).click()
   if name=='报价管理':t.locator('.tabs button').last.click()
   t.get_by_text(txt,exact=False).first.wait_for()
   print(width,name,t.evaluate('document.documentElement.scrollWidth'))
  t.close()
