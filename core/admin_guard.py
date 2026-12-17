from django.contrib.auth import authenticate, logout
from django.shortcuts import redirect

class AdminIsolationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # 1. Block staff/superuser login via public client /login/
        if path == '/login/' and request.method == 'POST':
            u = authenticate(
                request,
                username=request.POST.get('username', ''),
                password=request.POST.get('password', '')
            )
            if u and (u.is_staff or u.is_superuser):
                return redirect('/login/?admin_blocked=1')

        # 2. Mark session ONLY when authenticated via /admin/login/
        if path.startswith('/admin/login/') and request.method == 'POST':
            resp = self.get_response(request)
            if getattr(request, 'user', None) and request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
                request.session['admin_gate_ok'] = True
            return resp

        # 3. Protect /admin/ and /manage/ against non-admin-gate sessions
        if (path.startswith('/admin/') and not path.startswith('/admin/login/')) or path.startswith('/manage/'):
            u = getattr(request, 'user', None)
            if u and u.is_authenticated and not request.session.get('admin_gate_ok'):
                logout(request)
                return redirect('/admin/login/?next=' + path)

        return self.get_response(request)
