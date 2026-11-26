import urllib.request, urllib.parse, http.cookiejar, re

base = 'http://127.0.0.1:8000'
cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def csrf_of(path):
    html = op.open(base + path).read().decode()
    m = re.search(r'csrfmiddlewaretoken" value="([^"]+)', html)
    return m.group(1) if m else None

csrf = csrf_of('/login/')
data = urllib.parse.urlencode({'csrfmiddlewaretoken': csrf, 'username': 'superadmin', 'password': 'Super@123'}).encode()
r = op.open(urllib.request.Request(base + '/login/', data=data))
print('login url:', r.geturl())

csrf = csrf_of('/teachers/add/')
data = urllib.parse.urlencode({
    'csrfmiddlewaretoken': csrf,
    'username': 'msjones2',
    'full_name': 'Mary Jones',
    'email': 'mary@school.edu',
    'phone': '555-1234',
    'subjects': ['1', '2'],
    'password': 'Teach@123',
    'password_confirm': 'Teach@123',
    'is_active': 'on',
}).encode()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None
op2 = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), NoRedirect)
resp = op2.open(urllib.request.Request(base + '/teachers/add/', data=data))
print('status:', resp.status)
body = resp.read().decode()
print('resp url:', resp.geturl())
print('title:', re.search(r'<title>([^<]+)', body).group(1) if '<title>' in body else 'none')
print('has teacher form:', 'Add Teacher' in body or 'teacher_form' in body or 'password_confirm' in body)
print(body[body.find('<main'):body.find('<main')+400])
print('error occurrences:', body.count('error'))
for m in re.finditer(r'.{60}error.{120}', body):
    print(repr(m.group(0)))
    break
print('username value:', re.search(r'name="username"[^>]*', body).group(0))
print('body has errorlist:', 'errorlist' in body)
