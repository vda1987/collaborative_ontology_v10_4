"""Server-only GitHub project store. Every publication creates an immutable version."""
import base64, json, re, uuid
from datetime import datetime, timezone
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError, URLError
from rdflib import URIRef, Literal, RDF, OWL
from ontology_engine import VIS

PROJECT=URIRef('urn:ontology-explorer:project:workspace')
MAX_BYTES=16*1024*1024
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class Store:
    def __init__(self, config):
        self.repo=str(config.get('repository','')).strip()
        self.branch=str(config.get('branch','main')).strip()
        self.folder=str(config.get('folder','shared_projects')).strip('/')
        self.token=str(config.get('token','')).strip()
        self.write=bool(config.get('allow_publish',False)) and bool(self.token)
        if not re.fullmatch(r'[\w.-]+/[\w.-]+',self.repo) or not self.branch or not self.folder or any(not re.fullmatch(r'[\w.-]+',p) or p in ('.','..') for p in self.folder.split('/')):
            raise ValueError('Configure repository (owner/name), branch and a valid project folder.')
    def call(self,path,method='GET',body=None,raw=False):
        url='https://api.github.com/repos/'+self.repo+'/contents/'+quote(path,safe='/')
        if method=='GET': url+='?'+urlencode({'ref':self.branch})
        headers={'Accept':'application/vnd.github.raw+json' if raw else 'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'Ontology-Explorer/10.4'}
        if self.token: headers['Authorization']='Bearer '+self.token
        if body is not None: headers['Content-Type']='application/json'
        try:
            with build_opener(NoRedirect()).open(Request(url,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method),timeout=30) as r:
                data=r.read(MAX_BYTES+1 if raw else 32*1024*1024)
        except HTTPError as exc:
            raise RuntimeError(f'GitHub HTTP {exc.code}: check repository, branch, folder, permissions or rate limit.') from None
        except (URLError,TimeoutError): raise RuntimeError('GitHub connection failed. Retry or download a local backup.') from None
        if raw:
            if len(data)>MAX_BYTES: raise ValueError('Shared project exceeds 16 MiB.')
            return data
        return json.loads(data)
    def list(self):
        items=self.call(self.folder)
        if not isinstance(items,list): raise ValueError('Configured folder is not a directory.')
        return sorted([i['name'] for i in items if i.get('type')=='file' and self.valid(i.get('name',''))],reverse=True)
    @staticmethod
    def valid(name): return bool(re.fullmatch(r'[^/\\\x00-\x1f]+\.(ttl|owl|rdf)',name,re.I)) and name not in ('.','..')
    def open(self,name):
        if not self.valid(name): raise ValueError('Invalid project filename.')
        return self.call(self.folder+'/'+name,raw=True)
    def publish(self,title,payload):
        if not self.write: raise ValueError('Publishing is disabled by the administrator.')
        if not payload or len(payload)>MAX_BYTES: raise ValueError('Project must be between 1 byte and 16 MiB.')
        slug=re.sub(r'[^a-z0-9]+','-',title.lower()).strip('-')[:60] or 'project'
        name=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+slug+'_'+uuid.uuid4().hex[:12]+'.ttl'
        result=self.call(self.folder+'/'+name,'PUT',{'message':'Publish ontology project: '+slug,'content':base64.b64encode(payload).decode(),'branch':self.branch})
        return name,result['commit']['sha']

def metadata(g,title,author,description,parent):
    for key,value in {'projectTitle':title,'projectAuthor':author,'projectDescription':description,'parentVersion':parent,'savedAt':datetime.now(timezone.utc).isoformat()}.items():
        p=VIS[key];g.set((PROJECT,p,Literal(value)));g.add((p,RDF.type,OWL.AnnotationProperty))

def clean_graph(g):
    from canvas_workspace import copy_graph
    out=copy_graph(g)
    for s,p,o in list(out):
        if str(p).startswith(str(VIS)) or (str(s).startswith(str(VIS)) and p==RDF.type and o==OWL.AnnotationProperty) or s==PROJECT:
            out.remove((s,p,o))
    return out

def layout(g):
    try:
        obj=json.loads(str(g.value(PROJECT,VIS.layout) or '{}'))
        return obj if isinstance(obj,dict) else {}
    except (ValueError,TypeError): return {}
