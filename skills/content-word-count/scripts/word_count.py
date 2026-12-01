from html.parser import HTMLParser
from pathlib import Path
import argparse, re
WORD=re.compile(r'[\w\u00c0-\uffff]+',re.UNICODE)
class Counter(HTMLParser):
    def __init__(self): super().__init__(); self.stack=[]; self.parts=[]; self.has_content=False
    def handle_starttag(self,tag,attrs):
        d=dict(attrs); bad=tag in {'header','footer','nav','script','style','template'} or 'hidden' in d or d.get('aria-hidden')=='true'
        self.stack.append((tag,bad or (self.stack[-1][1] if self.stack else False)))
        if tag in {'main','article'}: self.has_content=True
    def handle_endtag(self,tag):
        if self.stack:self.stack.pop()
    def handle_data(self,data):
        if self.stack and not self.stack[-1][1] and any(x[0] in {'main','article'} for x in self.stack): self.parts.append(data)
    def count(self): return len(WORD.findall(' '.join(self.parts)))
def count_html(text):
    p=Counter(); p.feed(text)
    if not p.has_content:
        body=re.search(r'<body[^>]*>(.*?)</body>',text,re.I|re.S); q=Counter(); q.feed(body.group(1) if body else text); p=q
    n=p.count(); return {'count':n,'pass':n>=300,'shortfall':max(0,300-n),'used_main_or_article':p.has_content}
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('html',type=Path); a=ap.parse_args(); print(count_html(a.html.read_text(encoding='utf-8')))
