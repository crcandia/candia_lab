"""Check rendered Hugo production output (python3 tests/seo_rendered_test.py PUBLIC)."""
from html.parser import HTMLParser
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

base=Path(sys.argv[1])
DOMAIN="https://criss-lab.com"
PERSON="https://crcandia.com/#cristian-candia"
ORG=DOMAIN+"/#organization"
class HTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title=''; self.capture_title=False; self.capture_ld=False; self.ld=[]; self.canon=[]; self.alt={}; self.desc=[]; self.links=[]; self.h1=[]
        self.capture_h1=False
    def handle_starttag(self,tag,attr):
        a=dict(attr)
        if tag=='title': self.capture_title=True
        elif tag=='script' and a.get('type')=='application/ld+json': self.capture_ld=True
        elif tag=='link' and a.get('rel')=='canonical': self.canon.append(a.get('href'))
        elif tag=='link' and a.get('hreflang'): self.alt[a['hreflang']]=a.get('href')
        elif tag=='meta' and a.get('name')=='description': self.desc.append(a.get('content'))
        elif tag=='a' and a.get('href'): self.links.append(a['href'])
        elif tag=='h1': self.h1.append('');self.capture_h1=True
    def handle_endtag(self,tag):
        if tag=='title': self.capture_title=False
        elif tag=='script': self.capture_ld=False
        elif tag=='h1': self.capture_h1=False
    def handle_data(self,chunk):
        if self.capture_title: self.title+=chunk
        if self.capture_ld: self.ld.append(json.loads(chunk))
        if self.capture_h1: self.h1[-1]+=chunk

def parse(path):
    p=HTML();p.feed(path.read_text());return p
def schema(p,typ):
    return [obj for j in p.ld for obj in j.get('@graph',[j]) if obj.get('@type')==typ]
def file_for(url): return base/urlsplit(url).path.lstrip('/')/'index.html'
paths=['','author/cristian-candia/','publication/','projects/','projects/human-ai-representation/','projects/dynamap/','projects/collective-memory-decay-science/','publication/moral-language-saturation-2026/','publication/candia-2019-universal/','publication/cultural-proximity-collective-memory-2026/','publication/layered-advice-seeking-2026/','publication/latent-structure-diversification-2026/']
for path in paths:
    for lang in ['en','es']:
        prefix='' if lang=='en' else 'es/'
        url=DOMAIN+'/'+prefix+path
        other=DOMAIN+'/'+('es/' if lang=='en' else '')+path
        p=parse(file_for(url))
        assert p.canon==[url], (url,p.canon)
        assert p.alt==dict(en=DOMAIN+'/'+path,es=DOMAIN+'/es/'+path,**{'x-default':DOMAIN+'/'+path}), (url,p.alt)
        assert p.desc and p.desc[0] and p.title, url
        if not path:
            assert schema(p,'ResearchOrganization')[0]['@id']==ORG
            assert schema(p,'Person')[0]['@id']==PERSON
            assert 'complex systems' in p.title.lower() if lang=='en' else 'sistemas complejos' in p.title.lower()
        if path=='author/cristian-candia/':
            assert schema(p,'ProfilePage')[0]['mainEntity']['@id']==PERSON
            assert p.desc[0].startswith('Cristian Candia')
            assert any(l.startswith('https://crcandia.com/') for l in p.links)
        if path.startswith('publication/') and path!='publication/':
            a=schema(p,'ScholarlyArticle')[0]
            assert a['@id'].startswith('https://doi.org/10.')
            assert a['author'] and all(x['name']!='admin' for x in a['author'])
            assert any(x.get('@id')==PERSON for x in a['author'])
        print('PASS', lang, path or '/')
for lang in ['en','es']:
    t=ET.parse(base/lang/'sitemap.xml'); ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
    urls=[x.text for x in t.findall('.//s:loc',ns)]
    assert len(urls)==len(set(urls))
    assert DOMAIN+'/'+('es/' if lang=='es' else '') in urls
    assert all(u.startswith(DOMAIN+'/') for u in urls)
    print(lang,'sitemap',len(urls),'URLs')
# Verify all ScholarlyArticle entities have DOI records and human-readable author names.
n=0
for folder in [base/'publication',base/'es/publication']:
    for f in folder.glob('*/index.html'):
        p=parse(f)
        for a in schema(p,'ScholarlyArticle'):
            assert a['@id'].startswith('https://doi.org/10.'), (f,a)
            assert a['author'] and all(' ' in x['name'] for x in a['author']), (f,a['author'])
            n+=1
print('ScholarlyArticle schema validated:',n)
