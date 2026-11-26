import urllib.request, urllib.parse, http.cookiejar, re

base = 'http://127.0.0.1:8000'

def session():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def csrf_of(op, path):
    html = op.open(base + path).read().decode()
    m = re.search(r'csrfmiddlewaretoken" value="([^"]+)', html)
    return m.group(1) if m else None

def login(op, user, pw):
    csrf = csrf_of(op, '/login/')
    data = urllib.parse.urlencode({'csrfmiddlewaretoken': csrf, 'username': user, 'password': pw}).encode()
    try:
        op.open(urllib.request.Request(base + '/login/', data=data))
    except urllib.error.HTTPError:
        pass

# superadmin creates a teacher
admin = session()
login(admin, 'superadmin', 'Super@123')
csrf = csrf_of(admin, '/teachers/add/')
# get subject ids from add page
data = urllib.parse.urlencode({
    'csrfmiddlewaretoken': csrf,
    'username': 'msjones',
    'full_name': 'Mary Jones',
    'email': 'mary@school.edu',
    'phone': '555-1234',
    'subjects': ['1', '2'],
    'password': 'Teach@123',
    'password_confirm': 'Teach@123',
    'is_active': 'on',
}).encode()
try:
    r = admin.open(urllib.request.Request(base + '/teachers/add/', data=data))
    print('create teacher:', r.status, r.geturl())
except urllib.error.HTTPError as e:
    print('create teacher err:', e.code)

r = admin.open(base + '/teachers/')
print('teachers list has Mary:', 'Mary Jones' in r.read().decode())

# teacher can log in and use the site
teacher = session()
login(teacher, 'msjones', 'Teach@123')
for path in ['/', '/students/', '/attendance/mark/', '/reports/']:
    print('teacher', path, teacher.open(base + path).status)

# teacher cannot access teacher management (should redirect, not 200 page)
r = teacher.open(base + '/teachers/')
print('teacher /teachers/ final url:', r.geturl())
