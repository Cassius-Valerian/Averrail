#!/usr/bin/env python3
"""Create and validate portable AVERRAIL contributor passports.

IDs are self-issued UUIDv4 names. Account links are claims, not ownership proofs.
SHA-256 hashes detect bundle changes; they are not digital signatures.
"""
from __future__ import annotations
import argparse, hashlib, json, re, shutil, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from scripts.validate_contribution import SCHEMA_VERSION, SCHEMA_VERSION_V2, validate_record

PASSPORT_VERSION = "averrail.contributor-passport.v0.1"
CID = re.compile(r"^urn:averrail:contributor:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
AID = re.compile(r"^avc-[0-9a-f]{16}$")
PROVIDERS = {"github", "gitlab", "codeberg", "sourcehut", "bitbucket", "other"}

def read_json(path: Path) -> Any:
    try: return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc: raise ValueError(f"invalid JSON at {path}: {exc}") from exc

def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def https_url(value: Any) -> bool:
    if not isinstance(value, str): return False
    u=urlparse(value)
    return u.scheme == "https" and bool(u.netloc) and not u.username and not u.password

def valid_time(value: Any) -> bool:
    if not isinstance(value, str): return False
    try:
        dt=datetime.fromisoformat(value.replace("Z","+00:00"))
        return dt.tzinfo is not None and dt.utcoffset() is not None
    except ValueError: return False

def validate_passport(p: Any) -> list[str]:
    e=[]
    if not isinstance(p,dict): return ["passport must be a JSON object"]
    allowed={"schema_version","contributor_id","created_at","display_name","accounts","attestations"}
    required={"schema_version","contributor_id","created_at","accounts","attestations"}
    if set(p)-allowed: e.append("unsupported passport fields")
    if required-set(p): e.append("missing passport fields")
    if p.get("schema_version") != PASSPORT_VERSION: e.append("unsupported passport schema_version")
    if not isinstance(p.get("contributor_id"),str) or not CID.fullmatch(p["contributor_id"]): e.append("invalid contributor_id")
    if not valid_time(p.get("created_at")): e.append("created_at must be timezone-aware ISO-8601")
    dn=p.get("display_name")
    if dn is not None and (not isinstance(dn,str) or not dn.strip() or len(dn)>80): e.append("invalid display_name")
    accounts=p.get("accounts")
    if not isinstance(accounts,list): e.append("accounts must be an array"); accounts=[]
    seen=set()
    for i,a in enumerate(accounts):
        if not isinstance(a,dict): e.append(f"accounts[{i}] must be an object"); continue
        if set(a)-{"provider","subject","profile_url","claim_status"}: e.append(f"accounts[{i}] has unsupported fields")
        provider,subject=a.get("provider"),a.get("subject")
        if not isinstance(provider,str) or provider not in PROVIDERS: e.append(f"accounts[{i}] provider is unsupported")
        if not isinstance(subject,str) or not subject.strip() or len(subject)>160: e.append(f"accounts[{i}] subject is invalid")
        if a.get("claim_status")!="claimed": e.append(f"accounts[{i}] must remain a claimed, unverified account link")
        if a.get("profile_url") is not None and not https_url(a.get("profile_url")): e.append(f"accounts[{i}] profile_url must be HTTPS")
        key=(str(provider),str(subject).casefold())
        if key in seen: e.append(f"accounts[{i}] duplicates an account link")
        seen.add(key)
    attestations=p.get("attestations")
    if not isinstance(attestations,list): e.append("attestations must be an array"); attestations=[]
    ids=set()
    for i,a in enumerate(attestations):
        if not isinstance(a,dict): e.append(f"attestations[{i}] must be an object"); continue
        if set(a)!={"id","schema_version","path","sha256"}: e.append(f"attestations[{i}] requires id, schema_version, path, sha256")
        aid=a.get("id")
        if not isinstance(aid,str) or not AID.fullmatch(aid): e.append(f"attestations[{i}] has invalid id")
        elif aid in ids: e.append(f"attestations[{i}] duplicates an id")
        ids.add(aid)
        if a.get("schema_version") not in {SCHEMA_VERSION,SCHEMA_VERSION_V2}: e.append(f"attestations[{i}] has unsupported schema")
        if a.get("path") != f"attestations/{aid}.json": e.append(f"attestations[{i}] has an invalid path")
        digest=a.get("sha256")
        if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest): e.append(f"attestations[{i}] has an invalid SHA-256")
    return e

def belongs(record: dict, passport: dict) -> bool:
    c=record.get("contributor",{})
    if not isinstance(c,dict): return False
    if record.get("schema_version")==SCHEMA_VERSION_V2: return c.get("contributor_id")==passport.get("contributor_id")
    if record.get("schema_version")==SCHEMA_VERSION:
        handles={a["subject"].casefold() for a in passport["accounts"] if a["provider"]=="github"}
        return isinstance(c.get("github_handle"),str) and c["github_handle"].casefold() in handles
    return False

def export(identity: Path, registry: Path, output: Path) -> int:
    p=read_json(identity); errors=validate_passport(p)
    if errors: raise ValueError("invalid identity: "+"; ".join(errors))
    if p["attestations"]: raise ValueError("identity input must have an empty attestations array")
    if not registry.is_dir(): raise ValueError(f"registry does not exist: {registry}")
    if output.exists() and (not output.is_dir() or any(output.iterdir())): raise ValueError("output must be a new or empty directory")
    selected=[]; seen=set()
    for path in sorted(registry.rglob("*.json")):
        record=read_json(path)
        if not isinstance(record,dict) or not belongs(record,p): continue
        errs=validate_record(record)
        if errs: raise ValueError(f"invalid matching record {path}: "+"; ".join(errs))
        if record["id"] in seen: raise ValueError(f"duplicate attestation ID: {record['id']}")
        seen.add(record["id"]); selected.append((record,path.read_bytes()))
    output.mkdir(parents=True,exist_ok=True)
    try:
        for record,raw in selected:
            (output/"attestations"/f'{record["id"]}.json').parent.mkdir(parents=True,exist_ok=True)
            (output/"attestations"/f'{record["id"]}.json').write_bytes(raw)
        manifest=dict(p)
        manifest["attestations"]=[{"id":r["id"],"schema_version":r["schema_version"],"path":f'attestations/{r["id"]}.json',"sha256":hashlib.sha256(raw).hexdigest()} for r,raw in selected]
        write_json(output/"passport.json",manifest)
    except Exception:
        shutil.rmtree(output,ignore_errors=True); raise
    print(f"Exported {len(selected)} attestation(s) to {output}")
    return 0

def validate_bundle(bundle: Path) -> list[str]:
    try: p=read_json(bundle/"passport.json")
    except ValueError as exc: return [str(exc)]
    errors=validate_passport(p)
    if errors: return errors
    root=bundle.resolve()
    for i,item in enumerate(p["attestations"]):
        rel=Path(item["path"])
        if rel.is_absolute() or ".." in rel.parts: errors.append(f"attestations[{i}] has unsafe path"); continue
        target=(bundle/rel).resolve()
        try: target.relative_to(root)
        except ValueError: errors.append(f"attestations[{i}] escapes bundle"); continue
        if not target.is_file(): errors.append(f"missing file: {item['path']}"); continue
        raw=target.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=item["sha256"]: errors.append(f"SHA-256 mismatch: {item['path']}"); continue
        try: record=json.loads(raw.decode("utf-8"))
        except (UnicodeError,json.JSONDecodeError) as exc: errors.append(f"invalid JSON {item['path']}: {exc}"); continue
        record_errors=validate_record(record)
        if record_errors: errors.extend(f"{item['path']}: {x}" for x in record_errors); continue
        if record.get("id")!=item["id"] or record.get("schema_version")!=item["schema_version"] or not belongs(record,p):
            errors.append(f"manifest/attestation identity mismatch: {item['path']}")
    return errors

def parse_account(value: str) -> dict:
    if ":" not in value: raise argparse.ArgumentTypeError("use provider:subject")
    provider,subject=value.split(":",1); provider=provider.strip().lower(); subject=subject.strip()
    if provider not in PROVIDERS or not subject: raise argparse.ArgumentTypeError("unsupported provider or empty subject")
    return {"provider":provider,"subject":subject,"claim_status":"claimed"}

def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description="Create and validate portable AVERRAIL contributor passports")
    sub=parser.add_subparsers(dest="command",required=True)
    c=sub.add_parser("create"); c.add_argument("--output",type=Path,default=Path("averrail-identity.json")); c.add_argument("--display-name"); c.add_argument("--account",action="append",default=[])
    x=sub.add_parser("export"); x.add_argument("--identity",type=Path,required=True); x.add_argument("--registry",type=Path,default=Path("community/registry/records")); x.add_argument("--output",type=Path,required=True)
    q=sub.add_parser("validate"); q.add_argument("--bundle",type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        if args.command=="create":
            if args.output.exists(): raise ValueError(f"refusing to overwrite {args.output}")
            p={"schema_version":PASSPORT_VERSION,"contributor_id":f"urn:averrail:contributor:{uuid.uuid4()}","created_at":datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00","Z"),"accounts":[parse_account(a) for a in args.account],"attestations":[]}
            if args.display_name: p["display_name"]=args.display_name
            errs=validate_passport(p)
            if errs: raise ValueError("; ".join(errs))
            write_json(args.output,p); print(p["contributor_id"]); print(f"Wrote {args.output}"); return 0
        if args.command=="export": return export(args.identity,args.registry,args.output)
        errs=validate_bundle(args.bundle)
        if errs:
            for err in errs: print(f"ERROR: {err}",file=sys.stderr)
            return 1
        print(f"Valid portable passport: {args.bundle}"); return 0
    except (OSError,ValueError,argparse.ArgumentTypeError) as exc:
        print(f"ERROR: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
