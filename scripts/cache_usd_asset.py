"""Cache an HTTP USD dependency tree locally and record content hashes.

Remote paths must stay under --asset-root. No assets are redistributed in Git.
"""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, quote
from urllib.request import urlopen
from pxr import UsdUtils


def cache_asset(url, asset_root, output):
    if not asset_root.endswith('/'):raise ValueError('asset-root must end with /')
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    queue=[url];seen=set();files=[];builtins=set()
    while queue:
        current=queue.pop(0)
        if current in seen:continue
        if not current.startswith(asset_root):raise ValueError('Dependency escapes declared asset root: '+current)
        relative=unquote(current[len(asset_root):])
        path=(output/relative).resolve()
        if not path.is_relative_to(output):raise ValueError('Invalid dependency path')
        if len(seen)>=300:raise ValueError('Dependency count exceeds qualification bound')
        seen.add(current);path.parent.mkdir(parents=True,exist_ok=True)
        parsed=urlsplit(current)
        request_url=parsed._replace(path=quote(unquote(parsed.path),safe='/')).geturl()
        with urlopen(request_url,timeout=60) as response:
            data=response.read(128*1024*1024+1)
        if len(data)>128*1024*1024:raise ValueError('Dependency exceeds 128 MiB')
        with path.open('xb') as stream:stream.write(data)
        files.append({'url':current,'path':relative,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)})
        if path.suffix.lower() in ('.usd','.usda','.usdc'):
            for group in UsdUtils.ExtractExternalReferences(str(path)):
                for dep in group:
                    if dep in ('OmniPBR.mdl','OmniGlass.mdl'):
                        builtins.add(dep);continue
                    queue.append(urljoin(current,dep))
    report={'root_url':url,'asset_root':asset_root,'files':files,'renderer_builtin_modules':sorted(builtins),
            'root_local_path':str(output/unquote(url[len(asset_root):])),
            'note':'Content pinning only; collision, physical behavior and asset terms are separate checks'}
    (output/'asset_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url',required=True);p.add_argument('--asset-root',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=cache_asset(a.url,a.asset_root,a.output)
    print(json.dumps({'root_local_path':r['root_local_path'],'files':len(r['files']),'bytes':sum(f['bytes'] for f in r['files'])},indent=2))
