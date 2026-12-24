import pytest
from django.contrib.auth.models import User
from web.models import Lead, Partner, Joke, Ticket

@pytest.mark.django_db
def test_security_headers_and_xss_sanitization(client):
    res = client.get('/')
    assert res.status_code == 200
    assert 'Content-Security-Policy' in res.headers
    assert res.headers['X-Content-Type-Options'] == 'nosniff'
    assert res.headers['X-Frame-Options'] == 'DENY'

    client.post('/', {
        'name': '<script>alert("xss")</script>Иван',
        'phone': 'javascript:alert(1)+79990001122',
        'agree_pdn': 'on',
    })
    lead = Lead.objects.latest('id')
    assert '<script>' not in lead.name
    assert 'Иван' in lead.name
    assert 'javascript:' not in lead.phone

@pytest.mark.django_db
def test_client_registration_requires_pdn_consent(client):
    res_fail = client.post('/register/', {
        'username': 'client_no_pdn',
        'phone': '+79001112233',
        'password': 'StrongPassword123!',
    })
    assert res_fail.status_code == 200
    assert not User.objects.filter(username='client_no_pdn').exists()

    res_ok = client.post('/register/', {
        'username': 'client_ok',
        'phone': '+79001112233',
        'password': 'StrongPassword123!',
        'agree_pdn': 'on',
    })
    assert res_ok.status_code == 302
    assert User.objects.filter(username='client_ok').exists()

@pytest.mark.django_db
def test_partner_registration_requires_offer_and_records_timestamp(client):
    res_fail = client.post('/register/partner/', {
        'username': 'partner_no_offer',
        'phone': '+79004445566',
        'password': 'StrongPassword123!',
    })
    assert res_fail.status_code == 200
    assert not Partner.objects.filter(user__username='partner_no_offer').exists()

    res_ok = client.post('/register/partner/', {
        'username': 'partner_ok',
        'phone': '+79004445566',
        'password': 'StrongPassword123!',
        'agree_offer': 'on',
    })
    assert res_ok.status_code == 302
    partner = Partner.objects.get(user__username='partner_ok')
    assert partner.offer_accepted_at is not None

@pytest.mark.django_db
def test_leads_do_not_appear_on_manage_tickets(client):
    admin = User.objects.create_superuser('admin_test', 'a@test.ru', 'AdminPass123!')
    Lead.objects.create(name='Первичный Лид С Сайта', phone='+79998887766')

    assert client.get('/manage/').status_code == 404
    client.force_login(admin)
    res = client.get('/manage/')
    assert res.status_code == 200
    assert 'Первичный Лид С Сайта' not in res.content.decode('utf-8')

@pytest.mark.django_db
def test_teleport_jokes_and_hex_jokes(client):
    client.post('/teleport/', {
        'form_type': 'hex',
        'name': 'Космонавт',
        'text': 'd0 9f d1 80 d0 b8 d0 b2 d0 b5 d1 82',
    })
    joke = Joke.objects.latest('id')
    assert joke.text.startswith('[HEX]')
    assert joke.is_published is False

    joke.is_published = True
    joke.save()
    res = client.get('/teleport/')
    assert res.status_code == 200
    assert 'd0 9f d1 80 d0 b8 d0 b2 d0 b5 d1 82' in res.content.decode('utf-8')


@pytest.mark.django_db
def test_audit_fixes_profile_tariff_and_partner_time(client, monkeypatch):
    import web.unf_odata as unf_odata
    import web.views as views
    monkeypatch.setattr(unf_odata, 'create_unf_invoice', lambda *a, **kw: {'number': ''})
    monkeypatch.setattr(views, 'send_max_lead', lambda *a, **kw: None)
    from django.contrib.auth.models import User
    from web.models import Partner, Ticket, ClientProfile
    u = User.objects.create_user(username='audit_client', password='Password123!')
    client.force_login(u)
    res_prof = client.post('/cabinet/', {'action': 'profile', 'company_name': 'ООО Тест', 'inn': '77-01-123456', 'kpp': '7701-01-001'})
    assert res_prof.status_code == 302
    assert ClientProfile.objects.get(user=u).inn == '7701123456'
    u_empty = User.objects.create_user(username='empty_req_user', password='Password123!')
    client.force_login(u_empty)
    res_empty_req = client.post('/cabinet/', {'action': 'invoice', 'tariff': 'base', 'months': '6', 'srv_start': '1'})
    assert res_empty_req.status_code == 302 and 'need_requisites=1' in res_empty_req.url
    client.force_login(u)
    res_bad_tariff = client.post('/cabinet/', {'action': 'invoice', 'tariff': 'prof', 'months': 'invalid_999', 'sessions': 'abc', 'srv_start': '1'})
    assert res_bad_tariff.status_code == 302
    pu = User.objects.create_user(username='audit_partner', password='Password123!')
    partner = Partner.objects.create(user=pu, phone='+79990001122', is_active=True)
    t = Ticket.objects.create(user=u, client_name='Клиент', phone='+79990001122', subject='Тест', description='Описание', partner=partner, status='in_progress')
    client.force_login(pu)
    client.post(f'/partner/complete/{t.id}/', {'result': 'Готово', 'time_spent': '999999'})
    t.refresh_from_db()
    assert t.time_spent == 600


@pytest.mark.django_db
def test_official_fresh_pricing_and_support_contacts(client):
    from web.views import FRESH_PRICES

    assert FRESH_PRICES['base'] == {6: 9500, 12: 18100}
    assert FRESH_PRICES['base_rep'] == {6: 14733, 12: 28465}
    assert FRESH_PRICES['prof'] == {3: 16755, 6: 30259, 12: 57000, 24: 102600}
    assert FRESH_PRICES['sess'] == {3: 3200, 6: 6000, 12: 11600, 24: 23200}

    home_html = client.get('/').content.decode('utf-8')
    assert 'предзаказ' not in home_html.lower()
    assert 'value="trial"' not in home_html
    assert 'base_rep:{6:14733,12:28465}' in home_html
    assert '+7 (499) 649-87-90' in home_html
    assert '8-800-333-72-27' in home_html

    offer_html = client.get('/offer/').content.decode('utf-8')
    assert '+ 30 дней бесплатно' in offer_html
    assert '3, 6, 12 или 24 месяца' in offer_html


@pytest.mark.django_db
def test_cabinet_invoice_creates_local_invoice_and_calls_unf(client, monkeypatch):
    from django.contrib.auth.models import User
    from web.models import ClientProfile, Invoice, Ticket
    import web.unf_odata as unf_odata
    import web.views as views

    captured = {}

    def fake_create_unf_invoice(client_name, items, client_inn="", comment="", posted=False):
        captured['client_name'] = client_name
        captured['items'] = items
        captured['client_inn'] = client_inn
        captured['posted'] = posted
        return {'ref_key': '00000000-0000-0000-0000-000000000001', 'number': 'НФ00-000777', 'total': 19233}

    monkeypatch.setattr(unf_odata, 'create_unf_invoice', fake_create_unf_invoice)
    monkeypatch.setattr(views, 'send_max_lead', lambda *args, **kwargs: None)

    u = User.objects.create_user(username='unf_test_client', password='Password123!')
    ClientProfile.objects.update_or_create(
        user=u,
        defaults={'company_name': 'ООО Ромашка', 'inn': '7701234567'},
    )
    client.force_login(u)

    res = client.post('/cabinet/', {
        'action': 'invoice',
        'tariff': 'base_rep',
        'months': '6',
        'sessions': '0',
        'srv_start': '1',
    })
    assert res.status_code == 302
    assert captured['posted'] is False
    assert captured['client_inn'] == '7701234567'
    assert len(captured['items']) == 2
    assert captured['items'][0][1] == 14733
    assert captured['items'][1][1] == 4500

    inv = Invoice.objects.get(number='НФ00-000777')
    assert inv.user == u
    assert inv.total_amount == 19233
    assert inv.status == 'unpaid'
    assert len(inv.items_text.splitlines()) == 2

    ticket = Ticket.objects.filter(user=u).latest('id')
    assert 'Счёт УНФ: НФ00-000777' in ticket.description
    cab_html = client.get('/cabinet/').content.decode('utf-8')
    assert 'НФ00-000777' in cab_html and f'/cabinet/invoice/{inv.id}/' in cab_html
