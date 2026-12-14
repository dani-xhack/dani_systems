import os
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from web.models import ClientProfile, Joke, Lead, Partner, Post, Ticket

def _base_ctx():
    return {
        'repo_url': os.environ.get('OPEN_PORTAL_REPO', 'https://github.com'),
        'donate_usdt': os.environ.get('DONATE_USDT', ''),
        'donate_ton': os.environ.get('DONATE_TON', ''),
        'donate_btc': os.environ.get('DONATE_BTC', ''),
    }

def index(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()[:100]
        contact = request.POST.get('contact', '').strip()[:100]
        msg = request.POST.get('message', '').strip()[:1000]
        if name and contact:
            Lead.objects.create(name=name, contact=contact, message=msg or 'OpenBiz Demo Lead')
            return JsonResponse({'status': 'ok'})
        return JsonResponse({'status': 'error'}, status=400)
    ctx = _base_ctx()
    ctx['posts'] = Post.objects.filter(is_published=True).order_by('-created_at')[:3]
    return render(request, 'en_portal/index.html', ctx)

def register_view(request):
    ctx = _base_ctx()
    if request.method == 'POST':
        uname = request.POST.get('username', '').strip()[:60]
        pwd = request.POST.get('password', '').strip()
        role = request.POST.get('role', 'client')
        contact = request.POST.get('contact', '').strip()[:100]
        if not uname or not pwd:
            ctx['error'] = 'Username and password are required.'
        elif User.objects.filter(username=uname).exists():
            ctx['error'] = 'Username already taken.'
        else:
            user = User.objects.create_user(username=uname, password=pwd)
            if role == 'partner':
                Partner.objects.create(user=user, phone=contact, offer_accepted_at=timezone.now())
                login(request, user)
                return redirect('/partner/')
            ClientProfile.objects.create(user=user, company_name=contact or uname, balance_minutes=300)
            login(request, user)
            return redirect('/cabinet/')
    return render(request, 'en_portal/register.html', ctx)

def login_view(request):
    ctx = _base_ctx()
    if request.method == 'POST':
        user = authenticate(request, username=request.POST.get('username', ''), password=request.POST.get('password', ''))
        if user:
            login(request, user)
            if hasattr(user, 'partner'):
                return redirect('/partner/')
            return redirect('/cabinet/')
        ctx['error'] = 'Invalid credentials.'
    return render(request, 'en_portal/login.html', ctx)

def logout_view(request):
    logout(request)
    return redirect('/')

@login_required(login_url='/login/')
def cabinet_view(request):
    profile, _ = ClientProfile.objects.get_or_create(user=request.user, defaults={'balance_minutes': 300})
    if request.method == 'POST':
        subj = request.POST.get('subject', '').strip()[:150]
        desc = request.POST.get('description', '').strip()[:1500]
        if subj:
            Ticket.objects.create(user=request.user, client_name=request.user.username, subject=subj, description=desc)
            return redirect('/cabinet/')
    ctx = _base_ctx()
    ctx['profile'] = profile
    ctx['tickets'] = Ticket.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'en_portal/cabinet.html', ctx)

@login_required(login_url='/login/')
def partner_view(request):
    partner, _ = Partner.objects.get_or_create(user=request.user, defaults={'offer_accepted_at': timezone.now()})
    if request.method == 'POST':
        tid = request.POST.get('ticket_id')
        act = request.POST.get('action')
        t = get_object_or_404(Ticket, id=tid)
        if act == 'take' and t.status == 'new':
            t.partner = partner
            t.status = 'in_progress'
            t.save()
        elif act == 'complete' and t.partner == partner:
            mins = max(1, min(600, int(request.POST.get('minutes', 30) or 30)))
            t.result = request.POST.get('result', '').strip()[:1500]
            t.time_spent = mins
            t.status = 'review'
            t.save()
        return redirect('/partner/')
    ctx = _base_ctx()
    ctx['open_tickets'] = Ticket.objects.filter(status='new').order_by('-created_at')
    ctx['my_tickets'] = Ticket.objects.filter(partner=partner).order_by('-created_at')
    return render(request, 'en_portal/partner.html', ctx)

def manage_view(request):
    if request.method == 'POST':
        tid = request.POST.get('ticket_id')
        act = request.POST.get('action')
        t = get_object_or_404(Ticket, id=tid)
        if act == 'approve':
            t.status = 'done'
            t.save()
            if t.user and hasattr(t.user, 'clientprofile'):
                cp = t.user.clientprofile
                cp.balance_minutes = max(0, cp.balance_minutes - t.time_spent)
                cp.save()
        elif act == 'return':
            t.status = 'in_progress'
            t.revision_comment = request.POST.get('comment', '').strip()[:500]
            t.save()
        return redirect('/manage/')
    ctx = _base_ctx()
    ctx['tickets'] = Ticket.objects.all().order_by('-created_at')[:30]
    ctx['leads'] = Lead.objects.all().order_by('-created_at')[:15]
    return render(request, 'en_portal/manage.html', ctx)

def _get_en_hex_jokes(limit=20):
    qs = Joke.objects.filter(is_published=True, text__startswith='[HEX]').order_by('-created_at')[:limit]
    return [{'id': j.id, 'author': j.name, 'hex': j.text[5:]} for j in qs]

def teleport_view(request):
    if request.method == 'POST':
        author = request.POST.get('author', '').strip()[:50] or 'Anonymous'
        raw = request.POST.get('text', '').strip()[:600]
        if raw:
            Joke.objects.create(name=author, text='[HEX]' + raw.encode('utf-8').hex(), is_published=True)
            return redirect('/teleport/')
    ctx = _base_ctx()
    ctx['jokes'] = _get_en_hex_jokes(20)
    return render(request, 'en_portal/teleport.html', ctx)

def teleport_hex_api(request):
    return JsonResponse({'jokes': _get_en_hex_jokes(15)})

def robots_txt(request):
    return HttpResponse("User-agent: *\nAllow: /\nSitemap: https://danisystems.top", content_type="text/plain")

def sitemap_xml(request):
    pages = ['', 'teleport/', 'cabinet/', 'partner/', 'manage/', 'register/', 'login/']
    urls = "\n".join(f"  <url><loc>https://danisystems.top{p}</loc></url>" for p in pages)
    return HttpResponse(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://sitemaps.org">\n{urls}\n</urlset>', content_type="application/xml")
