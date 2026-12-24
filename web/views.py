import re
from django.utils import timezone
from .max_notify import send_max_lead
from .models import Lead, Ticket, Partner, Review, Post, ClientProfile, Invoice
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import login
from .models import Lead, Ticket, Partner, Review
from .forms import TicketForm

def index(request):
    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'review':
            name = request.POST.get('name', '').strip()
            text = request.POST.get('text', '').strip()
            try:
                rating = min(5, max(1, int(request.POST.get('rating', 5))))
            except ValueError:
                rating = 5
            if name and text:
                Review.objects.create(name=name, text=text, rating=rating, is_published=False)
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return JsonResponse({"ok": True})
                return redirect('/?review_sent=1#reviews')
        else:
            name = request.POST.get('name', '').strip()
            phone = request.POST.get('phone', '').strip()
            if name and phone:
                Lead.objects.create(name=name, phone=phone); send_max_lead(name, phone)
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return JsonResponse({"ok": True})
                return redirect('/?success=1')

    reviews = Review.objects.filter(is_published=True).order_by('-created_at')
    latest_posts = Post.objects.filter(is_published=True).order_by('-created_at')[:3]
    return render(request, 'web/index.html', {'reviews': reviews, 'latest_posts': latest_posts})

def register_user(request, role='client'):
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')

        if not username or not phone or not password:
            error = 'Заполните все поля.'
        elif role != 'partner' and request.POST.get('agree_pdn') != 'on':
            error = 'Необходимо дать согласие на обработку персональных данных (152-ФЗ).'
        elif role == 'partner' and request.POST.get('agree_offer') != 'on':
            error = 'Необходимо принять условия партнёрской оферты.'
        elif User.objects.filter(username=username).exists():
            error = 'Этот логин уже занят.'
        else:
            user = User.objects.create_user(username=username, password=password)
            if role == 'partner':
                Partner.objects.create(user=user, phone=phone, is_active=True, offer_accepted_at=timezone.now())
                login(request, user)
                return redirect('partner_cabinet')
            else:
                user.first_name = phone
                user.save()
                login(request, user)
                return redirect('cabinet')

    return render(request, 'web/register.html', {'role': role, 'error': error})

FRESH_PRICES = {'base': {6: 9500, 12: 18100}, 'base_rep': {6: 14733, 12: 28465}, 'prof': {3: 16755, 6: 30259, 12: 57000, 24: 102600}, 'sess': {3: 3200, 6: 6000, 12: 11600, 24: 23200}}

@login_required
def cabinet(request):
    if hasattr(request.user, 'partner'):
        return redirect('partner_cabinet')
    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    form = TicketForm()
    if request.method == 'POST':
        act = request.POST.get('action', 'ticket')
        if act == 'profile':
            full_name = request.POST.get('full_name', '').strip()[:150]
            phone = request.POST.get('phone', '').strip()[:30]
            if full_name:
                request.user.last_name = full_name
            if phone:
                request.user.first_name = phone
            request.user.save(update_fields=['first_name', 'last_name'])
            profile.company_name = request.POST.get('company_name', '').strip()
            profile.inn = re.sub(r'\D', '', request.POST.get('inn', ''))[:12]
            profile.kpp = re.sub(r'\D', '', request.POST.get('kpp', ''))[:9]
            profile.save()
            return redirect('/cabinet/?saved=1')
        elif act == 'invoice':
            tr = request.POST.get('tariff', 'base')
            if tr not in ('none', 'base', 'base_rep', 'prof'):
                tr = 'base'
            if tr == 'base' and request.POST.get('opt_reporting'):
                tr = 'base_rep'
            try:
                mo = int(request.POST.get('months', 12) or 12)
            except (ValueError, TypeError):
                mo = 12
            try:
                se = max(0, min(10, int(request.POST.get('sessions', 0) or 0)))
            except (ValueError, TypeError):
                se = 0
            if tr in ('base', 'base_rep') and mo not in (6, 12):
                mo = 12
            elif tr == 'prof' and mo not in (3, 6, 12, 24):
                mo = 12
            lines, unf_items, total = [], [], 0
            if tr in ('base', 'base_rep', 'prof'):
                lic = FRESH_PRICES[tr][mo]
                total += lic
                tname = {"base": "Базовый", "base_rep": "Базовый + 1С-Отчётность"}.get(tr, "ПРОФ")
                label = f"Подписка 1С:Фреш «{tname}» ({mo} мес. + 30 дней бесплатно)"
                lines.append(f"{label} — {lic} ₽")
                unf_items.append((label, lic))
            if se > 0 and tr in ('base', 'base_rep', 'prof'):
                sc = se * FRESH_PRICES['sess'][mo]
                total += sc
                label = f"Доп. сеансы 1С:Фреш ({se} шт., {mo} мес.)"
                lines.append(f"{label} — {sc} ₽")
                unf_items.append((label, sc))
            if request.POST.get('srv_start'):
                label = "Пакет «Старт» (подключение и настройка учёта в 1С:Фреш, разово)"
                total += 4500; lines.append(f"{label} — 4 500 ₽"); unf_items.append((label, 4500))
            if request.POST.get('srv_comfort'):
                label = "Пакет «Комфорт» (5 часов / 300 мин на 1 мес.)"
                total += 7500; lines.append(f"{label} — 7 500 ₽"); unf_items.append((label, 7500))
            if request.POST.get('srv_bank'):
                label = "Настройка обмена с банком (разово)"
                total += 2500; lines.append(f"{label} — 2 500 ₽"); unf_items.append((label, 2500))
            if lines:
                req_name = (profile.company_name or request.user.last_name or '').strip()
                req_inn = ''.join(ch for ch in (getattr(profile, 'inn', '') or request.POST.get('inn', '')) if ch.isdigit())
                if not req_name or len(req_inn) not in (10, 12):
                    return redirect('/cabinet/?need_requisites=1')
                summary = "; ".join(lines) + f" | Итого: {total} ₽"
                cname = request.user.last_name or profile.company_name or request.user.username
                cphone = request.user.first_name or ''
                cinn = getattr(profile, 'inn', '') or request.POST.get('inn', '')
                unf_note = ""
                unf_number = ""
                try:
                    from .unf_odata import create_unf_invoice
                    unf_doc = create_unf_invoice(
                        client_name=cname,
                        items=unf_items,
                        client_inn=cinn,
                        comment=f"Заявка с сайта Dani Systems ({cphone})",
                        posted=False,
                    )
                    unf_number = (unf_doc.get("number") or "").strip()
                    if unf_number:
                        unf_note = f" | Счёт УНФ: {unf_number}"
                except Exception as exc:
                    unf_note = f" | Ошибка УНФ: {exc}"
                inv_num = (unf_number or f"DS-{int(__import__('time').time())}")[:30]
                if Invoice.objects.filter(number=inv_num).exists():
                    inv_num = f"{inv_num[:22]}-{Invoice.objects.count() + 1}"[:30]
                Invoice.objects.create(
                    user=request.user,
                    number=inv_num,
                    items_text="\n".join(lines),
                    total_amount=int(total),
                    status='unpaid',
                )
                full_summary = summary + unf_note
                Lead.objects.create(name=f"[Заявка 1С:Фреш] {cname} ({full_summary[:120]})", phone=cphone or request.user.username)
                Ticket.objects.create(
                    user=request.user,
                    client_name=cname[:100],
                    phone=cphone[:30],
                    subject=f"[Заявка 1С:Фреш] Расчёт на {total} ₽",
                    description=full_summary,
                    status='in_progress',
                )
                try: send_max_lead(f"Заявка 1С:Фреш ({total} ₽)", f"{cname} | {cphone}\n{full_summary}")
                except Exception: pass
                return redirect('/cabinet/?preorder=1')
        elif act == 'tbank':
            prods = request.POST.get('products', '').strip()
            fio = request.POST.get('fio', '').strip()
            comp = request.POST.get('company_name', '').strip()
            inn = re.sub(r'\D', '', request.POST.get('inn', ''))[:12]
            phone = request.POST.get('phone', '').strip() or request.user.first_name
            if prods and fio and phone:
                summary = f"{fio}{(' | ' + comp) if comp else ''}{(' | ИНН ' + inn) if inn else ''} [ЛК • Т-Бизнес: {prods}]"
                Lead.objects.create(name=summary[:500], phone=phone[:30])
                Ticket.objects.create(
                    user=request.user,
                    client_name=fio[:100],
                    phone=phone[:30],
                    subject=f"[Т-Бизнес] {prods[:170]}",
                    description=f"Заявка из ЛК: {summary}",
                    status='in_progress',
                    result="Заявка принята и передана на оформление в Т-Бизнес."
                )
                try: send_max_lead("Заявка Т-Бизнес (ЛК)", f"{summary}\nТел: {phone}")
                except Exception: pass
            return JsonResponse({'ok': True})
        else:
            form = TicketForm(request.POST)
            if form.is_valid():
                t = form.save(commit=False)
                t.user = request.user
                t.client_name = request.user.last_name or request.user.username
                t.phone = request.user.first_name
                t.save()
                try:
                    send_max_lead(
                        f"Обращение в поддержку #{t.id}: {t.subject}",
                        f"Клиент: {t.client_name} ({request.user.username}) | {t.phone or 'без тел.'}\n{t.description[:400]}"
                    )
                except Exception:
                    pass
                return redirect('cabinet')
    all_user_tickets = Ticket.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'web/cabinet.html', {
        'tickets': all_user_tickets,
        'active_tickets': all_user_tickets.exclude(status='closed'),
        'closed_tickets': all_user_tickets.filter(status='closed'),
        'form': form,
        'profile': profile,
        'invoices': Invoice.objects.filter(user=request.user).order_by('-created_at'),
    })

def _num_to_rub_words(n):
    u1 = ['', 'один', 'два', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять']
    u2 = ['', 'одна', 'две', 'три', 'четыре', 'пять', 'шесть', 'семь', 'восемь', 'девять']
    teens = ['десять', 'одиннадцать', 'двенадцать', 'тринадцать', 'четырнадцать', 'пятнадцать', 'шестнадцать', 'семнадцать', 'восемнадцать', 'девятнадцать']
    tens = ['', '', 'двадцать', 'тридцать', 'сорок', 'пятьдесят', 'шестьдесят', 'семьдесят', 'восемьдесят', 'девяносто']
    hund = ['', 'сто', 'двести', 'триста', 'четыреста', 'пятьсот', 'шестьсот', 'семьсот', 'восемьсот', 'девятьсот']
    def morph(val, forms):
        if 11 <= val % 100 <= 19: return forms[2]
        r = val % 10
        return forms[0] if r == 1 else (forms[1] if 2 <= r <= 4 else forms[2])
    def triad(val, fem=False):
        res = []
        if val >= 100: res.append(hund[val // 100]); val %= 100
        if 10 <= val <= 19: res.append(teens[val - 10])
        else:
            if val >= 20: res.append(tens[val // 10]); val %= 10
            if val > 0: res.append((u2 if fem else u1)[val])
        return res
    if n == 0:
        return "Ноль рублей 00 копеек"
    parts = []
    th, rem = divmod(n, 1000)
    if th > 0:
        parts.extend(triad(th, fem=True))
        parts.append(morph(th, ('тысяча', 'тысячи', 'тысяч')))
    if rem > 0:
        parts.extend(triad(rem, fem=False))
    parts.append(morph(n, ('рубль', 'рубля', 'рублей')))
    s = " ".join(parts) + " 00 копеек"
    return s[0].upper() + s[1:]

@login_required
def invoice_print(request, invoice_id):
    inv = get_object_or_404(Invoice, id=invoice_id, user=request.user)
    profile, _ = ClientProfile.objects.get_or_create(user=request.user)
    rows = []
    for line in inv.items_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if " — " in line:
            name, price_str = line.rsplit(" — ", 1)
            price_clean = price_str.replace("₽", "").strip() + " руб."
        else:
            name, price_clean = line, "—"
        rows.append({'name': name, 'price': price_clean})
    return render(request, 'web/invoice_print.html', {
        'inv': inv,
        'profile': profile,
        'rows': rows,
        'amount_words': _num_to_rub_words(inv.total_amount),
    })

@login_required
def partner_cabinet(request):
    try:
        partner = request.user.partner
    except Partner.DoesNotExist:
        return redirect('cabinet')

    tickets = Ticket.objects.filter(partner=partner).order_by('-created_at')
    return render(request, 'web/partner_cabinet.html', {'tickets': tickets})

@login_required
def take_ticket(request, ticket_id):
    if request.method == 'POST':
        try:
            partner = request.user.partner
        except Partner.DoesNotExist:
            return redirect('cabinet')

        ticket = get_object_or_404(Ticket, id=ticket_id, partner=partner, status='new')
        ticket.status = 'in_progress'
        ticket.save()

    return redirect('partner_cabinet')

@login_required
def drop_ticket(request, ticket_id):
    if request.method == 'POST':
        try:
            partner = request.user.partner
        except Partner.DoesNotExist:
            return redirect('cabinet')

        ticket = get_object_or_404(Ticket, id=ticket_id, partner=partner)
        if ticket.status in ['new', 'in_progress']:
            ticket.partner = None
            ticket.status = 'new'
            ticket.save()

    return redirect('partner_cabinet')

@login_required
def complete_ticket(request, ticket_id):
    if request.method == 'POST':
        try:
            partner = request.user.partner
        except Partner.DoesNotExist:
            return redirect('cabinet')

        ticket = get_object_or_404(Ticket, id=ticket_id, partner=partner, status='in_progress')
        result_text = request.POST.get('result', '').strip()
        time_spent = request.POST.get('time_spent', 0)

        if result_text:
            ticket.result = result_text
            try:
                added_mins = max(1, min(600, int(time_spent)))
                ticket.time_spent = min(60000, ticket.time_spent + added_mins)
            except (ValueError, TypeError):
                pass
            ticket.revision_comment = ''
            ticket.status = 'on_review'
            ticket.save()

    return redirect('partner_cabinet')

def manage_tickets(request):
    if not request.user.is_authenticated or not request.user.is_staff:
        return redirect('/admin/login/?next=/manage/')

    review_tickets = Ticket.objects.exclude(subject__startswith='[Т-Бизнес]').exclude(subject__startswith='[Предзаказ 1С:Фреш]').exclude(subject__startswith='[Заявка 1С:Фреш]').filter(status='on_review').order_by('-created_at')
    all_tickets = Ticket.objects.exclude(subject__startswith='[Т-Бизнес]').exclude(subject__startswith='[Предзаказ 1С:Фреш]').exclude(subject__startswith='[Заявка 1С:Фреш]').order_by('-created_at')
    partners = Partner.objects.filter(is_active=True)
    return render(request, 'web/manage_tickets.html', {
        'review_tickets': review_tickets,
        'tickets': all_tickets,
        'partners': partners,
    })

def update_ticket_admin(request, ticket_id):
    if not request.user.is_authenticated or not request.user.is_staff:
        return redirect('/admin/login/?next=/manage/')

    if request.method == 'POST':
        ticket = get_object_or_404(Ticket, id=ticket_id)
        partner_id = request.POST.get('partner_id')
        status = request.POST.get('status')

        old_partner_id = ticket.partner_id
        ticket.partner = get_object_or_404(Partner, id=partner_id) if partner_id else None

        if ticket.partner and ticket.partner_id != old_partner_id and status == 'new':
            ticket.status = 'in_progress'
        elif status in dict(Ticket.STATUS_CHOICES):
            if status == 'closed' and ticket.status != 'closed':
                partner_note = (ticket.result or '').split('---CLIENT---')[0].strip()
                ticket.result = f"{partner_note}\n---CLIENT---\nЗадача выполнена и проверена специалистами Dani Systems." 
            ticket.status = status

        ticket.save()

    return redirect('manage_tickets')

def review_ticket_admin(request, ticket_id):
    if not request.user.is_authenticated or not request.user.is_staff:
        return redirect('/admin/login/?next=/manage/')

    if request.method == 'POST':
        ticket = get_object_or_404(Ticket, id=ticket_id, status='on_review')
        action = request.POST.get('action')

        if action == 'close':
            custom_reply = (request.POST.get('comment') or '').strip() or 'Задача выполнена и проверена специалистами Dani Systems.'
            partner_note = (ticket.result or '').split('---CLIENT---')[0].strip()
            ticket.result = f"{partner_note}\n---CLIENT---\n{custom_reply}" 
            ticket.status = 'closed'
            ticket.revision_comment = ''
            ticket.save()
        elif action == 'rework':
            comment = (request.POST.get('comment') or request.POST.get('revision_comment') or '').strip()
            ticket.revision_comment = comment or 'Требуется доработка.'
            ticket.status = 'in_progress'
            ticket.save()

    return redirect('manage_tickets')
def blog_list(request):
    posts = Post.objects.filter(is_published=True).order_by('-created_at')
    return render(request, 'web/blog.html', {'posts': posts})

def blog_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id, is_published=True)
    prev_post = Post.objects.filter(id__lt=post.id, is_published=True).order_by('-id').first()
    next_post = Post.objects.filter(id__gt=post.id, is_published=True).order_by('id').first()
    return render(request, 'web/blog_detail.html', {'post': post, 'prev_post': prev_post, 'next_post': next_post})



def privacy_policy(request):
    return render(request, 'web/privacy.html')


def public_offer(request):
    return render(request, 'web/offer.html')


def robots_txt(request):
    domain = "https://danisystems.top"
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /cabinet/",
        "Disallow: /partner/",
        "Disallow: /manage/",
        "Disallow: /login/",
        "Disallow: /logout/",
        f"Sitemap: {domain}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


def sitemap_xml(request):
    base = "https://danisystems.top"
    static_urls = [
        (f"{base}/", "1.0", "daily"),
        (f"{base}/blog/", "0.9", "daily"),
        (f"{base}/teleport/", "0.8", "daily"),
        (f"{base}/offer/", "0.5", "monthly"),
        (f"{base}/privacy/", "0.5", "monthly"),
    ]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, prio, freq in static_urls:
        xml.append(f"  <url><loc>{loc}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>")
    for post in Post.objects.filter(is_published=True).order_by("-created_at"):
        lastmod = post.created_at.strftime("%Y-%m-%d")
        xml.append(f"  <url><loc>{base}/blog/{post.id}/</loc><lastmod>{lastmod}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>")
    xml.append("</urlset>")
    return HttpResponse("\n".join(xml) + "\n", content_type="application/xml; charset=utf-8")
