"""Receive a signed build from the private source CI; publication is a separate request."""
import hashlib,json,re,subprocess
from pathlib import Path
r=json.loads(Path('request.json').read_text());v=r['version'];mode=r['mode']
if not re.fullmatch(r'0\.3\.[1-9][0-9]{0,4}',v) or mode not in ('draft','publish'):raise SystemExit('Invalid request')
repo='exisz/autosail-client-releases';tag='v'+v
existing=subprocess.run(['gh','release','view',tag,'-R',repo,'--json','isDraft,assets'],capture_output=True,text=True)
if mode=='publish':
 if existing.returncode:raise SystemExit('Build the draft first')
 release=json.loads(existing.stdout)
 required={'AutoSail-windows-x64.msi','windows-x64.json','windows-x64.sig','AutoSail-macos-arm64.dmg','AutoSail-linux-x64.deb','AutoSail-linux-x64.AppImage','build-info.json','SHA256SUMS'}
 if not required.issubset({a['name'] for a in release['assets']}):raise SystemExit('Incomplete draft')
 if not release['isDraft']:print('Already published');raise SystemExit(0)
 subprocess.run(['gh','release','edit',tag,'-R',repo,'--draft=false','--prerelease=false','--latest'],check=True)
else:
 if not existing.returncode:raise SystemExit('Release already exists; never replace a signed build')
 assets=Path('assets');assets.mkdir();paths=[]
 for item in r['files']:
  name=item['name']
  if not re.fullmatch(r'[A-Za-z0-9._-]+',name):raise SystemExit('Invalid asset name')
  data=b''
  for part in item['parts']:
   if not re.fullmatch(re.escape(name)+r'\.part[0-9]{3}',part):raise SystemExit('Invalid part')
   data+=(Path('parts')/part).read_bytes()
  if hashlib.sha256(data).hexdigest()!=item['sha256']:raise SystemExit('Transfer hash mismatch')
  p=assets/name;p.write_bytes(data);paths.append(str(p))
 info=json.loads((assets/'build-info.json').read_text())
 if info['version']!=v or info['channel']!='release':raise SystemExit('Invalid build provenance')
 source=info['commit']
 if not re.fullmatch(r'[a-f0-9]{40}',source):raise SystemExit('Invalid source commit')
 notes=Path('notes.md');notes.write_text(f'Built from exisz/autosail-client commit `{source}` by GitHub Actions.\n\nWindows x64: signed update manifest and MSI. macOS Apple Silicon: ad-hoc signed, not notarized. Linux x64: deb and AppImage. Windows publisher Authenticode is not configured.\n\nUse **Settings → Check for updates** in Windows, or download the installer for your platform.\n\nBuild provenance and SHA256SUMS are attached. This is a build result, not a claim of physical payment testing.\n')
 subprocess.run(['gh','release','create',tag,'-R',repo,'--target','main','--draft','--title','AutoSail Client '+v,'--notes-file',str(notes),*paths],check=True)
