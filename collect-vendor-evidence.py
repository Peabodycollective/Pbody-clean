"""Fetch historical candidate npm tarballs and license evidence on a dev machine.
Does not install dependencies, execute package scripts, extract package trees,
or attest that these tarballs produced the current HTML. Run offline tests
separately. Requires npm and network access to the official npm registry.
"""
from pathlib import Path
import base64,hashlib,json,os,subprocess,tarfile,time,urllib.parse
registry="https://registry.npmjs.org"
base=Path(__file__).resolve().parent
inventory=json.loads((base/"DEPENDENCY-INVENTORY.json").read_text())
out=Path.cwd()/("pbody-vendor-evidence-"+time.strftime("%Y%m%d-%H%M%S"))
out.mkdir(mode=0o700)
env={**os.environ,"npm_config_ignore_scripts":"true","npm_config_registry":registry,"npm_config_audit":"false","npm_config_fund":"false"}
records=[]
def npm(*args):
    return subprocess.run(["npm",*args,"--registry="+registry,"--ignore-scripts"],cwd=out,env=env,check=True,capture_output=True,text=True,timeout=120).stdout
for item in inventory["packages"]:
    for version in item["recorded_versions"]:
        name=item["name"];spec=f"{name}@{version}";print("Fetching metadata and tarball:",spec,flush=True)
        dist=json.loads(npm("view",spec,"dist","--json"))
        url=urllib.parse.urlparse(dist["tarball"])
        if url.scheme!="https" or url.hostname!="registry.npmjs.org":raise SystemExit("Unexpected registry tarball origin.")
        response=json.loads(npm("pack",spec,"--json"))
        filename=response[0]["filename"]
        if Path(filename).name!=filename:raise SystemExit("Unsafe pack filename.")
        tar=out/filename
        raw=tar.read_bytes()
        expected="sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()
        if expected not in dist["integrity"].split():raise SystemExit("Registry integrity mismatch.")
        with tarfile.open(tar,"r:gz") as archive:
            p=archive.getmember("package/package.json")
            if not p.isfile() or p.size>1000000:raise SystemExit("Invalid package metadata.")
            package=json.load(archive.extractfile(p))
            if package["name"]!=name or package["version"]!=version:raise SystemExit("Pack metadata mismatch.")
            notices=[]
            for member in archive.getmembers():
                leaf=Path(member.name).name
                if not member.isfile() or not leaf.lower().startswith(("license","licence","copying","notice")) or member.size>200000:continue
                content=archive.extractfile(member).read()
                f=out/(filename+".notice-"+str(len(notices))+".txt")
                f.write_bytes(content);notices.append({"archive_path":member.name,"file":f.name})
        records.append({"package":name,"version":version,"filename":filename,"sha256":hashlib.sha256(raw).hexdigest(),"registry_integrity":expected,"declared_license":package.get("license"),"dependencies":package.get("dependencies",{}),"notices":notices})
        (out/"metadata.json").write_text(json.dumps(records,indent=2)+"\n")
print("Collected registry-verified candidate tarballs; original bundle identity still requires comparison.")
print(out)
