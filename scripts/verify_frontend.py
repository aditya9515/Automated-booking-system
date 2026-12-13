from argparse import Namespace
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json,os,secrets,socket,subprocess,sys,time,urllib.request
from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect,text
from sqlalchemy.engine import make_url
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0, str(Path.cwd()))
from app.core.database import create_database_engine,create_session_factory
from app.services.auth import provision_admin

ROOT=Path.cwd().parent
url=make_url(os.environ['TEST_DATABASE_URL'])
assert (url.database,url.username)==('booking_test','booking_test_user')
engine=create_database_engine(url)
config=Config('alembic.ini');config.cmd_opts=Namespace(x=['database=test'])
with engine.connect() as c:
    start=MigrationContext.configure(c).get_current_revision() or 'base'
    before={t:c.execute(text('SELECT count(*) FROM "'+t+'"')).scalar_one() for t in inspect(c).get_table_names()}
    assert all(n==0 for n in before.values()),'Integration requires an empty isolated test database'
backend=None;frontend=None;pw=None;browser=None
password=secrets.token_urlsafe(28)
admin_email='frontend-admin-'+secrets.token_hex(5)+'@example.com'
customer_email='frontend-customer-'+secrets.token_hex(5)+'@example.com'
stage='migration'
ledger=[]
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def wait(url):
    deadline=time.monotonic()+50
    while time.monotonic()<deadline:
        try:
            with urllib.request.urlopen(url,timeout=2) as r:
                if r.status==200:return
        except Exception:time.sleep(.2)
    raise RuntimeError('Server startup timeout')
def expect_text(page,role,name):expect(page.get_by_role(role,name=name,exact=True)).to_be_visible(timeout=15000)
def login(page,email):
    page.get_by_label('Email address',exact=True).fill(email)
    page.get_by_label('Password',exact=True).fill(password)
    with page.expect_response(lambda r:r.url.endswith('/api/auth/login') and r.request.method=='POST') as response:
        page.get_by_role('button',name='Sign in',exact=True).click()
    result=response.value.json()
    expect_text(page,'button','Log out')
    return result['access_token']
def create(page,name,category,venue,price,seats,days):
    page.get_by_role('button',name='Create event',exact=True).click()
    form=page.get_by_role('form',name='Create event',exact=True)
    starts=(datetime.now(timezone(timedelta(hours=5,minutes=30)))+timedelta(days=days)).replace(hour=18,minute=30,second=0,microsecond=0).strftime('%Y-%m-%dT%H:%M')
    for label,value in [('Event code','FE-'+secrets.token_hex(4)),('Event name',name),('Venue',venue),('Category',category),('Starts at',starts),('Ticket price (INR)',price),('Available seats',str(seats))]:form.get_by_label(label,exact=True).fill(value)
    with page.expect_response(lambda r:r.url.endswith('/api/events') and r.request.method=='POST') as response:form.get_by_role('button',name='Save event',exact=True).click()
    assert response.value.status==201
    expect(page.get_by_role('status').filter(has_text='Event created.')).to_be_visible()
    expect_text(page,'heading',name)
    return response.value.json()
def article(page,name):return page.locator('article').filter(has=page.get_by_role('heading',name=name,exact=True))
try:
    command.upgrade(config,'head')
    provision_admin(create_session_factory(engine),email=admin_email,password=password)
    backend_port,frontend_port=port(),port()
    while frontend_port==backend_port:frontend_port=port()
    api_url=f'http://127.0.0.1:{backend_port}'
    site=f'http://127.0.0.1:{frontend_port}'
    env=os.environ.copy();env['DATABASE_URL']=os.environ['TEST_DATABASE_URL'];env['JWT_SIGNING_SECRET']=secrets.token_hex(32);env['API_PROXY_TARGET']=api_url
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    backend_log=open(Path(os.environ['TEMP'])/'incubyte-browser-backend.log','w')
    frontend_log=open(Path(os.environ['TEMP'])/'incubyte-browser-frontend.log','w')
    backend=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(backend_port),'--no-access-log'],env=env,stdout=backend_log,stderr=subprocess.STDOUT,creationflags=flags)
    real_node=subprocess.check_output(['node','-p','process.execPath'],text=True).strip()
    frontend=subprocess.Popen([real_node,str(ROOT/'frontend/node_modules/vite/bin/vite.js'),'preview','--host','127.0.0.1','--port',str(frontend_port)],cwd=ROOT/'frontend',env=env,stdout=frontend_log,stderr=subprocess.STDOUT,creationflags=flags)
    stage='backend startup';wait(api_url+'/health');stage='frontend startup';wait(site)
    pw=sync_playwright().start();browser=pw.chromium.launch(channel='msedge',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1100},timezone_id='Asia/Kolkata')
    page=context.new_page()
    page.on('response',lambda r:ledger.append((r.request.method,r.url.split('/api',1)[-1],r.status)) if '/api/' in r.url else None)
    stage='customer registration and login'
    page.goto(site+'/register')
    page.get_by_label('Email address',exact=True).fill(customer_email)
    page.get_by_label('Password',exact=True).fill(password)
    page.get_by_role('button',name='Create account',exact=True).click()
    expect_text(page,'heading','Welcome back.')
    customer_token=login(page,customer_email)
    expect_text(page,'heading','No events found.')
    stage='customer administrator guard'
    page.evaluate("history.pushState({}, '', '/admin'); window.dispatchEvent(new PopStateEvent('popstate'))")
    expect(page.get_by_role('alert')).to_contain_text('Administrator access required.')
    forbidden=page.request.post(site+'/api/events',headers={'Authorization':'Bearer '+customer_token},data={})
    assert forbidden.status==403
    page.get_by_role('button',name='Log out',exact=True).click()
    stage='administrator event creation'
    login(page,admin_email)
    page.get_by_role('link',name='Manage events',exact=True).click()
    first=create(page,'The Midnight Sessions','concert','The Courtyard, Bengaluru','1250.50',50,7)
    second=create(page,'Ideas in Motion','conference','Design District, Mumbai','750.00',120,9)
    third=create(page,'Sunday on the Field','sports','Riverside Grounds, Pune','450.00',32,13)
    stage='administrator seat addition'
    card=article(page,first['name']);card.get_by_role('button',name='Add seats',exact=True).click()
    card.get_by_label('Seats to add').fill('5')
    card.get_by_role('button',name='Confirm seat addition',exact=True).click()
    expect(page.get_by_role('status').filter(has_text='Seats added.')).to_be_visible()
    expect(card.get_by_text('55',exact=True)).to_be_visible()
    stage='administrator metadata update'
    card.get_by_role('button',name='Edit event',exact=True).click()
    form=page.get_by_role('form',name='Edit event',exact=True)
    assert form.get_by_label('Available seats',exact=True).count()==0
    form.get_by_label('Venue',exact=True).fill('The Courtyard, Bengaluru')
    form.get_by_role('button',name='Save event',exact=True).click()
    expect(page.get_by_role('status').filter(has_text='Event updated.')).to_be_visible()
    images=ROOT/'docs/images';images.mkdir(parents=True,exist_ok=True)
    page.screenshot(path=str(images/'frontend-admin.png'),full_page=True)
    stage='customer event discovery and responsive layout'
    page.get_by_role('button',name='Log out',exact=True).click();customer_token=login(page,customer_email)
    expect_text(page,'heading',first['name'])
    page.screenshot(path=str(images/'frontend-events-desktop.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),'Mobile horizontal overflow'
    page.screenshot(path=str(images/'frontend-events-mobile.png'),full_page=True)
    page.set_viewport_size({'width':1440,'height':1100})
    stage='all event search filters'
    for label,value in [('Event name','Midnight'),('Venue','Courtyard'),('Category','concert'),('From date and time',datetime.now().strftime('%Y-%m-%dT00:00')),('To date and time',(datetime.now()+timedelta(days=20)).strftime('%Y-%m-%dT23:59')),('Minimum price','1000'),('Maximum price','1500')]:page.get_by_label(label,exact=True).fill(value)
    page.get_by_role('button',name='Search events',exact=True).click()
    expect(page.locator('.event-card')).to_have_count(1)
    stage='ticket booking'
    page.get_by_label('Tickets for '+first['name'],exact=True).fill('2')
    page.get_by_role('button',name='Book tickets',exact=True).click()
    expect(page.get_by_role('status').filter(has_text='Booking confirmed!')).to_be_visible()
    expect(page.get_by_text('53 seats available',exact=True)).to_be_visible()
    stage='private booking history'
    page.get_by_role('link',name='My bookings',exact=True).first.click()
    expect_text(page,'heading',first['name'])
    expect(page.get_by_text('₹2,501.00',exact=True)).to_be_visible()
    stage='eligible cancellation'
    page.get_by_role('button',name='Cancel booking',exact=True).click()
    expect(page.get_by_role('status').filter(has_text='Booking cancelled.')).to_be_visible()
    expect(page.get_by_role('button',name='Already cancelled',exact=True)).to_be_disabled()
    page.screenshot(path=str(images/'frontend-bookings.png'),full_page=True)
    page.get_by_role('link',name='Discover events',exact=True).click()
    expect(page.get_by_text('55 seats available',exact=True)).to_be_visible()
    stage='booking-dependent administrator restrictions'
    page.get_by_role('button',name='Log out',exact=True).click();login(page,admin_email)
    page.get_by_role('link',name='Manage events',exact=True).click()
    card=article(page,first['name']);card.get_by_role('button',name='Delete event',exact=True).click();card.get_by_role('button',name='Confirm deletion',exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('booking history')
    card.get_by_role('button',name='Keep event',exact=True).click()
    card.get_by_role('button',name='Edit event',exact=True).click()
    form=page.get_by_role('form',name='Edit event',exact=True)
    form.get_by_label('Starts at',exact=True).fill('2099-01-01T18:30')
    form.get_by_role('button',name='Save event',exact=True).click()
    expect(page.get_by_role('alert')).to_contain_text('cannot be rescheduled')
    page.get_by_role('button',name='Close editor',exact=True).click()
    stage='eligible event deletion'
    card=article(page,third['name']);card.get_by_role('button',name='Delete event',exact=True).click()
    with page.expect_response(lambda r:r.request.method=='DELETE' and r.url.endswith('/api/events/'+str(third['id']))) as response:card.get_by_role('button',name='Confirm deletion',exact=True).click()
    assert response.value.status==204
    expect_text(page,'heading',second['name'])
    expect(page.get_by_role('heading',name=third['name'],exact=True)).to_have_count(0)
    stage='logout and reload'
    page.get_by_role('button',name='Log out',exact=True).click();expect_text(page,'heading','Welcome back.')
    page.reload();expect_text(page,'heading','Welcome back.')
    assert page.evaluate('localStorage.length === 0 && sessionStorage.length === 0')
    print('REAL BROWSER INTEGRATION PASSED: customer registration/login; database role UI; actual 403; administrator create/update/add seats/delete; all discovery filters; booking; stored-total history; cancellation; booked-event restrictions; logout/reload; mobile overflow check.')
    print('Observed API request/status coverage:',json.dumps(sorted(set(ledger))))
    print('Screenshots saved from actual browser using disposable PostgreSQL fixtures.')
except Exception as error:
    message=str(error).replace(password,'[redacted]')
    print('INTEGRATION FAILED at',stage,type(error).__name__,message[:1800])
    if stage.endswith('startup'):
        for name in ('backend','frontend'):
            path=Path(os.environ['TEMP'])/('incubyte-browser-'+name+'.log')
            if path.exists():print(name,path.read_text(encoding='utf-8',errors='replace')[-1500:])
    if browser:
        try:page.screenshot(path=str(Path(os.environ['TEMP'])/'incubyte-frontend-failure.png'),full_page=True)
        except Exception:pass
    raise RuntimeError('Frontend integration failed at '+stage) from None
finally:
    if browser:browser.close()
    if pw:pw.stop()
    for process in (frontend,backend):
        if process:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    # All data is disposable; identity, initial emptiness and original revision were verified above.
    try:
        from app.models import Booking,Event,User
        with engine.begin() as c:
            for model in (Booking,Event,User):
                if inspect(c).has_table(model.__tablename__):c.execute(model.__table__.delete())
        command.downgrade(config,start)
        with engine.connect() as c:
            after={t:c.execute(text('SELECT count(*) FROM "'+t+'"')).scalar_one() for t in inspect(c).get_table_names()}
            assert after==before and (MigrationContext.configure(c).get_current_revision() or 'base')==start
        print('Isolated PostgreSQL restored to starting revision and empty row counts; development database untouched.')
    finally:engine.dispose()
