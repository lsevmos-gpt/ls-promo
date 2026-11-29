from pathlib import Path
import subprocess, os, hashlib, shutil, time
root=Path('new-site')
target='directions/mma/tornado'
nav=['index.html','directions/mma/index.html','sitemap.xml']
package=['index.html','assets/hero.webp','assets/og.jpg','assets/pair.webp','assets/reel-poster.webp','assets/reel-web.mp4','assets/story.webp','assets/team.webp','assets/technique.webp']
assets=[target+'/'+p for p in package]
assert os.environ['GITHUB_REPOSITORY']=='lsevmos-gpt/ls-promo'
assert os.environ['GITHUB_REF']=='refs/heads/main'
pw=os.environ['REG_PASSWORD']
assert pw and '\n' not in pw and '\r' not in pw
# All FTP commands and paths are fixed and scoped. No remote deletion or full mirror.
base='set cmd:fail-exit true; set ftp:ssl-force true; set ftp:ssl-protect-data true; set ftp:passive-mode true; set ssl:verify-certificate no; set net:max-retries 2; set net:timeout 25; cd /; '
def ftp(cmd):
    r=subprocess.run(['lftp','-u','u3652448_new,'+pw,'ftp://server169.hosting.reg.ru:21','-e',base+cmd+'; bye'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if r.returncode:
        # Never echo credential-containing command lines.
        raise RuntimeError('FTPS operation failed, code '+str(r.returncode))
def web(path,out,allow404=False):
    uri='https://liniyasporta.ru/'+path
    if path.endswith('/index.html'): uri=uri[:-len('index.html')]
    if path=='index.html': uri='https://liniyasporta.ru/'
    for attempt in range(3):
        p=subprocess.run(['curl','-sS','--connect-timeout','10','--max-time','70','-H','Cache-Control: no-cache','-o',str(out),'-w','%{http_code}',uri+'?tornado-release='+os.environ['GITHUB_RUN_ID']+'-'+str(attempt)],capture_output=True,text=True)
        if p.returncode==0 and p.stdout in ('200','404'):
            if p.stdout=='200' or allow404: return p.stdout
        time.sleep(2)
    raise RuntimeError('HTTPS check failed for '+path)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def same(p,q): return p.is_file() and q.is_file() and digest(p)==digest(q)
def verify_public(path,expected):
    out=Path('/tmp/tornado-verify')/path
    out.parent.mkdir(parents=True,exist_ok=True)
    for attempt in range(3):
        if web(path,out)=='200' and same(out,expected):
            print('PASS HTTPS',path,digest(expected),flush=True)
            return
        time.sleep(3)
    raise RuntimeError('Public content differs: '+path)
backup=Path('tornado-live-backup')
backup.mkdir(exist_ok=True)
ftp('get .new-site-root.txt -o /tmp/tornado-marker.txt')
assert Path('/tmp/tornado-marker.txt').read_text().strip()=='new.liniyasporta.ru'
parent=subprocess.check_output(['git','rev-parse','HEAD^']).decode().strip()
changed=subprocess.check_output(['git','diff','--name-only',parent,'HEAD']).decode().splitlines()
allowed={'new-site/'+p for p in nav+assets}
allowed|={'.github/workflows/publish-tornado-20261129.yml','.github/scripts/prepare-tornado-release.py','.github/scripts/publish-tornado-release.py'}
assert set(changed)<=allowed and {'new-site/'+p for p in nav+assets}<=set(changed), 'Unexpected or missing changes'
for path in nav:
    b=backup/path
    b.parent.mkdir(parents=True,exist_ok=True)
    ftp('get '+path+' -o '+str(b))
    old=subprocess.check_output(['git','show',parent+':new-site/'+path])
    assert b.read_bytes()==old, 'Live file changed after sync; refusing to overwrite: '+path
    verify_public(path,b)
# Check no conflicting pre-existing public release assets.
for path in assets:
    out=Path('/tmp/tornado-preflight')/path
    out.parent.mkdir(parents=True,exist_ok=True)
    status=web(path,out,True)
    assert status=='404' or same(out,root/path), 'Target exists with different content: '+path
print('Preflight passed; exact origin matches repository parent; backup saved.',flush=True)
ftp('mkdir -p '+target+'/assets')
# Upload all approved media before publishing the entry page.
for path in assets[1:]+assets[:1]:
    ftp('put '+str(root/path)+' -o '+path)
for path in assets:
    verify_public(path,root/path)
# Recheck navigation immediately before changing it. If a partial write fails,
# restore only files that still match this release, never unrelated newer edits.
written=[]
try:
    for path in nav:
        fresh=Path('/tmp/tornado-recheck')/path
        fresh.parent.mkdir(parents=True,exist_ok=True)
        ftp('get '+path+' -o '+str(fresh))
        assert same(fresh,backup/path), 'Concurrent live change: '+path
    for path in nav:
        written.append(path)
        ftp('put '+str(root/path)+' -o '+path)
    for path in nav:
        verify_public(path,root/path)
except Exception:
    for path in reversed(written):
        try:
            fresh=Path('/tmp/tornado-rollback')/path
            fresh.parent.mkdir(parents=True,exist_ok=True)
            ftp('get '+path+' -o '+str(fresh))
            if same(fresh,root/path):
                ftp('put '+str(backup/path)+' -o '+path)
                verify_public(path,backup/path)
                print('Restored',path,flush=True)
            else:
                print('Rollback skipped (not an exact release file)',path,flush=True)
        except Exception as e:
            print('Rollback requires review:',path,flush=True)
    raise
print('TORNADO_PUBLICATION_VERIFIED: all 12 target files are exact public HTTPS matches.',flush=True)
