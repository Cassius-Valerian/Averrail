from __future__ import annotations
import hashlib, json, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from scripts.portable_identity import PASSPORT_VERSION, export, validate_bundle, validate_passport
from scripts.validate_contribution import validate_record

CID="urn:averrail:contributor:123e4567-e89b-42d3-a456-426614174000"
def passport():
    return {"schema_version":PASSPORT_VERSION,"contributor_id":CID,"created_at":"2026-11-12T00:00:00Z","accounts":[{"provider":"github","subject":"builder-one","claim_status":"claimed"}],"attestations":[]}
def record_v2():
    return {"schema_version":"averrail.contribution-attestation.v0.2","id":"avc-0123456789abcdef","contributor":{"contributor_id":CID},"contribution":{"category":"test_pack","title":"Add portable identity test","summary":"Adds a deterministic test and documents the exact local command and expected result.","contribution_types":["created","tested"],"repository":"https://codeberg.org/example/project","artifact_path":"tests/identity/test_portable.py","commit_sha":"a"*40},"evidence":[{"kind":"pull_request","url":"https://github.com/example/project/pull/2","description":"Pull request with portable identity test and review context."}],"verification":{"status":"submitted"}}
def record_v1():
    r=record_v2(); r["id"]="avc-fedcba9876543210"; r["schema_version"]="averrail.contribution-attestation.v0.1"; r["contributor"]={"github_handle":"builder-one"}; r["contribution"]["repository"]="example/project"; return r

class PortableIdentityTests(unittest.TestCase):
    def test_accepts_portable_identity(self): self.assertEqual(validate_passport(passport()),[])
    def test_rejects_platform_dependent_identifier(self):
        p=passport(); p["contributor_id"]="github:builder-one"
        self.assertTrue(any("contributor_id" in e for e in validate_passport(p)))
    def test_external_accounts_must_remain_claims(self):
        p=passport(); p["accounts"][0]["claim_status"]="verified"
        self.assertTrue(any("claimed" in e for e in validate_passport(p)))
    def test_validator_accepts_v02_and_legacy_v01(self):
        self.assertEqual(validate_record(record_v2()),[])
        self.assertEqual(validate_record(record_v1()),[])

    def test_v02_verified_record_uses_portable_reviewer_id(self):
        record = record_v2()
        record["verification"] = {
            "status": "verified",
            "reviewed_by_contributor_id": "urn:averrail:contributor:123e4567-e89b-42d3-a456-426614174001",
            "reviewed_at": "2026-11-12T00:00:00Z",
            "review_url": "https://codeberg.org/example/project/commit/abc",
            "checks": ["Reproduced the test", "Reviewed the evidence"],
        }
        self.assertEqual(validate_record(record), [])

    def test_v02_rejects_platform_specific_reviewer_handle(self):
        record = record_v2()
        record["verification"] = {
            "status": "verified",
            "reviewed_by": "github-maintainer",
            "reviewed_at": "2026-11-12T00:00:00Z",
            "review_url": "https://github.com/example/project/pull/2",
            "checks": ["Reproduced the test"],
        }
        self.assertTrue(any("reviewed_by_contributor_id" in error for error in validate_record(record)))

    def test_export_does_not_auto_link_legacy_github_handle_records(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); reg=root/"registry"; reg.mkdir()
            (reg/"v2.json").write_text(json.dumps(record_v2()),encoding="utf-8")
            (reg/"v1.json").write_text(json.dumps(record_v1()),encoding="utf-8")
            identity=root/"identity.json"; identity.write_text(json.dumps(passport()),encoding="utf-8")
            out=root/"passport"; self.assertEqual(export(identity,reg,out),0)
            manifest=json.loads((out/"passport.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["attestations"]),1)
            self.assertEqual(manifest["attestations"][0]["id"],"avc-0123456789abcdef")
            self.assertEqual(validate_bundle(out),[])
    def test_export_does_not_attach_unrelated_contributor_record(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); reg=root/"registry"; reg.mkdir()
            r=record_v2(); r["contributor"]["contributor_id"]="urn:averrail:contributor:123e4567-e89b-42d3-a456-426614174001"
            (reg/"record.json").write_text(json.dumps(r),encoding="utf-8")
            identity=root/"identity.json"; identity.write_text(json.dumps(passport()),encoding="utf-8")
            out=root/"passport"; export(identity,reg,out)
            self.assertEqual(json.loads((out/"passport.json").read_text())["attestations"],[])
    def test_bundle_detects_modified_attestation_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); reg=root/"registry"; reg.mkdir()
            raw=json.dumps(record_v2()).encode(); (reg/"record.json").write_bytes(raw)
            identity=root/"identity.json"; identity.write_text(json.dumps(passport()),encoding="utf-8")
            out=root/"passport"; export(identity,reg,out)
            p=out/"attestations/avc-0123456789abcdef.json"; p.write_text(p.read_text()+" ",encoding="utf-8")
            self.assertTrue(any("SHA-256 mismatch" in e for e in validate_bundle(out)))
    def test_manifest_hash_is_hash_of_exact_source_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); reg=root/"registry"; reg.mkdir()
            raw=json.dumps(record_v2(),separators=(",",":")).encode(); (reg/"r.json").write_bytes(raw)
            identity=root/"identity.json"; identity.write_text(json.dumps(passport()),encoding="utf-8")
            out=root/"passport"; export(identity,reg,out)
            p=json.loads((out/"passport.json").read_text())
            self.assertEqual(p["attestations"][0]["sha256"],hashlib.sha256(raw).hexdigest())

if __name__=="__main__": unittest.main()
