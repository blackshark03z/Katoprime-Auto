import re

with open(r'C:\Users\ADMIN\Downloads\view-source_https___fx.katoprimes.com_register_.html', 'r', encoding='utf-8') as f:
    text = f.read()

# find all inputs
matches = re.findall(r'&lt;input.*?&gt;', text)
for m in matches:
    clean = re.sub('<[^<]+>', '', m).replace('&lt;', '<').replace('&gt;', '>')
    if 'password' in clean.lower() or 'captcha' in clean.lower() or 'phone' in clean.lower():
        print(clean)
