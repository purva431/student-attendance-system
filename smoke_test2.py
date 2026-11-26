import urllib.request, urllib.parse, http.cookiejar, re, datetime

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
base = 'http://127.0.0.1:8000'

def get_csrf(path):
    html = op.open(base + path).read().decode()
    m = re.search(r'csrfmiddlewaretoken" value="([^"]+)', html)
    return m.group(1) if m else None

# login
csrf = get_csrf('/login/')
data = urllib.parse.urlencode({'csrfmiddlewaretoken': csrf, 'username': 'admin', 'password': 'admin123'}).encode()
try:
    op.open(urllib.request.Request(base + '/login/', data=data))
except urllib.error.HTTPError as e:
    pass

# GET mark page to grab csrf + subject id
html = op.open(base + '/attendance/mark/').read().decode()
csrf = re.search(r'csrfmiddlewaretoken" value="([^"]+)', html).group(1)
subject_id = re.search(r'name="subject" value="(\d+)"', html)
student_ids = re.findall(r'name="student_id" value="(\d+)"', html)
print('subject:', subject_id.group(1) if subject_id else None, '| students:', len(student_ids))

# POST attendance: alternate P/A
today = datetime.date.today().isoformat()
fields = [('csrfmiddlewaretoken', csrf), ('date', today),
          ('subject', subject_id.group(1)), ('class_name', '')]
for i, sid in enumerate(student_ids):
    fields.append(('student_id', sid))
    fields.append(('status', 'A' if i % 2 else 'P'))
req = urllib.request.Request(base + '/attendance/mark/', data=urllib.parse.urlencode(fields).encode())
try:
    r = op.open(req)
    print('mark POST:', r.status, r.geturl())
except urllib.error.HTTPError as e:
    print('mark POST err:', e.code, e.read()[:300])

# check report
r = op.open(base + '/reports/')
body = r.read().decode()
print('reports has pct:', '%' in body)
