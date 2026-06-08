import sys
sys.stdout.reconfigure(encoding='utf-8')
import json, os

html_dir = r'D:\Katoprime Auto\html'

files = {
    'accounts': 'fx.katoprimes.com_accounts_schema.json',
    'documents': 'fx.katoprimes.com_profile_documents_schema.json',
    'profile': 'fx.katoprimes.com_profile_schema.json',
    'pin_page': 'submit_thành_công=__nhập_mã_mail_ai-bot-schema.json',
}

def find_nodes(obj, keywords, results, depth=0):
    if depth > 20: return
    if isinstance(obj, dict):
        combined = ' '.join([str(obj.get(k,'')) for k in ['id','name','class','placeholder','type','tagName','selector']]).lower()
        if any(kw in combined for kw in keywords):
            r = {k: obj.get(k) for k in ['tag','tagName','id','name','type','class','value','placeholder','selector','outerHTML']}
            if r.get('outerHTML'): r['outerHTML'] = str(r['outerHTML'])[:300]
            results.append(r)
        for v in obj.values():
            find_nodes(v, keywords, results, depth+1)
    elif isinstance(obj, list):
        for item in obj: find_nodes(item, keywords, results, depth+1)

# 1. PIN/OTP nhập mã mail
print("="*60)
print("1. TRANG NHẬP MÃ XÁC NHẬN EMAIL")
print("="*60)
fpath = os.path.join(html_dir, files['pin_page'])
with open(fpath,'r',encoding='utf-8') as f: data = json.load(f)
results = []
find_nodes(data, ['input','pin','code','otp','confirm','verif'], results)
seen = set()
for r in results:
    k = str(r.get('id'))+str(r.get('name'))+str(r.get('type'))
    if k not in seen:
        seen.add(k)
        print(json.dumps(r, ensure_ascii=False))

# 2. Profile page - tìm form login nếu có, và URL
print("\n"+"="*60)
print("2. PROFILE PAGE - Các input fields")
print("="*60)
fpath = os.path.join(html_dir, files['profile'])
with open(fpath,'r',encoding='utf-8') as f: data = json.load(f)
results = []
find_nodes(data, ['login','email','password','username','submit'], results)
seen = set()
for r in results[:15]:
    k = str(r.get('id'))+str(r.get('name'))
    if k not in seen:
        seen.add(k)
        print(json.dumps(r, ensure_ascii=False))

# 3. Documents page
print("\n"+"="*60)
print("3. DOCUMENTS PAGE - File upload fields")
print("="*60)
fpath = os.path.join(html_dir, files['documents'])
with open(fpath,'r',encoding='utf-8') as f: data = json.load(f)
results = []
find_nodes(data, ['file','upload','document','kyc','front','back','passport','id_card','cccd'], results)
seen = set()
for r in results[:20]:
    k = str(r.get('id'))+str(r.get('name'))
    if k not in seen:
        seen.add(k)
        print(json.dumps(r, ensure_ascii=False))
