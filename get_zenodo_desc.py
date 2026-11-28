import urllib.request
import re

url = 'https://doi.org/10.5281/zenodo.24442711'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'})

try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        final_url = resp.geturl()
        print('Final URL:', final_url)
        html = resp.read().decode('utf-8', errors='ignore')
        
        # Meta description
        m = re.search(r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']', html, re.DOTALL | re.IGNORECASE)
        if m:
            print('META DESCRIPTION:\n', m.group(1))
            
        # Title
        t = re.search(r'<title>(.*?)</title>', html, re.IGNORECASE)
        if t:
            print('\nPAGE TITLE:', t.group(1))
            
        # Files listed
        files = re.findall(r'href=["\'](/records/\d+/files/.*?)["\']', html)
        print('\nFILES FOUND:', len(files))
        for f in set(files):
            print('File:', f)
            
except Exception as e:
    print('Error:', e)
