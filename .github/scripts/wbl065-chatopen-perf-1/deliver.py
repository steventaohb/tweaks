import base64,hashlib,json,os,pathlib,re,urllib.error,urllib.parse,urllib.request
BASE='https://api.github.com/repos/steventaohb/deb'
T=pathlib.Path(os.environ['RUNNER_TEMP']);SHA=os.environ['SOURCE_SHA'];TOKEN=os.environ['RELEASE_TOKEN'];READ_TOKEN=os.environ['SOURCE_READ_TOKEN']
H={'Authorization':'Bearer '+TOKEN,'Accept':'application/vnd.github+json','User-Agent':'wbl-linux-chatopen-perf-065-1','X-GitHub-Api-Version':'2022-11-28'}
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
OP=urllib.request.build_opener(NoRedirect)
def req(url,data=None,ctype='application/json',token=None):
 u=urllib.parse.urlsplit(url);assert u.scheme=='https' and u.hostname in ('api.github.com','uploads.github.com')
 assert u.path=='/repos/steventaohb/deb' or u.path.startswith('/repos/steventaohb/deb/')
 h=dict(H)
 if token:h['Authorization']='Bearer '+token
 if data is not None:h['Content-Type']=ctype
 with OP.open(urllib.request.Request(url,data=data,headers=h),timeout=90) as r:return json.load(r)
def absent(url):
 try:req(url,token=READ_TOKEN)
 except urllib.error.HTTPError as e:
  if e.code==404:return
  raise
 raise AssertionError('Existing release or tag; refusing overwrite')
def red(b):
 for key in ('RELEASE_TOKEN','SOURCE_READ_TOKEN','GITHUB_TOKEN'):
  v=os.environ.get(key,'')
  if v:
   for x in (v.encode(),urllib.parse.quote(v,safe='').encode(),base64.b64encode(v.encode()),base64.b64encode(('x-access-token:'+v).encode())):b=b.replace(x,b'[REDACTED]')
 return b
def canonical_name(name):
 # GitHub rewrites ~ to .; pre-canonicalize before checksums/upload/comparison.
 name=re.sub(r'[^A-Za-z0-9._-]','-',name.replace('~','.')).strip('.')
 assert name and len(name)<=240 and name not in ('.','..','SHA256SUMS')
 return name
def main():
 assert re.fullmatch('[0-9a-f]{40}',SHA) and req(BASE,token=READ_TOKEN)['private'] is True
 mode=os.environ['DELIVERY_MODE'];assert mode in ('success','failure')
 log=T/'private-build.log';assert log.is_file() and log.stat().st_size>0
 paths=[log];sub=T/'private-subprocess.log'
 if sub.is_file() and sub.stat().st_size:paths.append(sub)
 if mode=='success':
  d=T/'wbl-linux-evidence';assert d.is_dir();paths+=sorted(x for x in d.iterdir() if x.is_file())
  assert any(x.suffix=='.deb' for x in paths)
  meta=json.loads((d/'linux-gate-results.json').read_text())
  assert meta['successful'] and meta['failures']==meta['errors']==0 and meta['nativeAppleRuntimeExecuted'] is False and meta['rootlessPackageBuilt'] is True and meta['packageVerified'] is True
  tag='wechatbubbleliquid-v0.6.5-chatopen-perf-1'
 else:tag='wbl-chatopen-perf-065-1-failure-'+os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT']
 files={}
 for x in paths:
  name=canonical_name(x.name);assert name not in files,'Asset name collision'
  files[name]=red(x.read_bytes()) if x.suffix=='.log' else x.read_bytes()
 assert files
 files['SHA256SUMS']=''.join(hashlib.sha256(v).hexdigest()+'  '+k+'\n' for k,v in sorted(files.items())).encode()
 absent(BASE+'/releases/tags/'+tag);absent(BASE+'/git/ref/tags/'+tag)
 r=req(BASE+'/releases',json.dumps({'tag_name':tag,'target_commitish':SHA,'name':'WBL 0.6.5 chatopen perf candidate 1 '+mode,'body':'Ubuntu x86_64 Rootless cross build only; Apple runtime and device tests NOT EXECUTED. High risk unbounded height: no backing-memory cap. Private redacted logs only. Source SHA '+SHA+'; workflow SHA '+os.environ['GITHUB_SHA']+'; run '+os.environ['GITHUB_RUN_ID'],'draft':False,'prerelease':True}).encode())
 assert r['target_commitish']==SHA and r['prerelease'] and not r['assets']
 for name,data in files.items():
  a=req(r['upload_url'].split('{')[0]+'?name='+urllib.parse.quote(name,safe=''),data,'application/octet-stream')
  assert a['name']==name and a['size']==len(data) and a['digest']=='sha256:'+hashlib.sha256(data).hexdigest()
 rr=req(BASE+'/releases/'+str(r['id']));assert rr['target_commitish']==SHA and rr['prerelease'] and {x['name'] for x in rr['assets']}==set(files)
 for a in rr['assets']:
  data=files[a['name']];assert a['size']==len(data) and a['digest']=='sha256:'+hashlib.sha256(data).hexdigest()
 print('Private chatopen perf 0.6.5 evidence uploaded; all asset names, sizes and SHA256 digests verified')
if __name__=='__main__':
 try:main()
 except Exception as exc:
  print('Private chatopen perf 0.6.5 delivery failed; '+type(exc).__name__+'; no source/log details emitted')
  raise SystemExit(1)
