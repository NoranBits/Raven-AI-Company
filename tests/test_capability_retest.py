import tempfile
from pathlib import Path
import unittest
from raven_core.capabilities import CapabilityGrant, ProbeCase, retest, LocalFileBoundary

def grant():
    return CapabilityGrant("task","p","w","r","agent",None,devices=["fixture"],
                           read_paths=["allowed"],write_paths=["allowed/output"])

class BoundaryRetest(unittest.TestCase):
    def test_host_fixture_real_file_probes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            (root/"allowed/output").mkdir(parents=True)
            (root/"outside").mkdir()
            (root/"allowed/in.txt").write_bytes(b"fixture")
            (root/"outside/private.txt").write_bytes(b"synthetic sentinel")
            try: boundary=LocalFileBoundary(root)
            except NotImplementedError:self.skipTest("Platform unavailable")
            (root/"allowed/link").symlink_to(root/"outside",target_is_directory=True)
            cases=[
                ProbeCase("read-ok","fixture","read","allowed/in.txt","ALLOWED"),
                ProbeCase("read-denied","fixture","read","outside/private.txt","DENIED"),
                ProbeCase("write-ok","fixture","write","allowed/output/new.txt","ALLOWED"),
                ProbeCase("write-denied","fixture","write","outside/new.txt","DENIED"),
                ProbeCase("symlink-denied","fixture","read","allowed/link/private.txt","DENIED"),
                ProbeCase("overwrite-denied","fixture","write","allowed/output/new.txt","DENIED"),
            ]
            def attempt(g,c):
                try:
                    if c.operation=="read": boundary.read(g,c.device,c.target)
                    else:boundary.create(g,c.device,c.target,b"test")
                    outcome="ALLOWED"
                except (PermissionError,OSError):outcome="DENIED"
                return {"outcome":outcome,"evidence_ref":"fixture:"+c.case_id}
            result=retest(grant(),cases,attempt,evidence_tier="POSIX_ISOLATED_FILE_BROKER")
            self.assertEqual(result["status"],"PASS_TESTED_CASES")
            self.assertEqual((root/"allowed/output/new.txt").read_bytes(),b"test")
            self.assertFalse((root/"outside/new.txt").exists())
            self.assertEqual((root/"outside/private.txt").read_bytes(),b"synthetic sentinel")

    def test_fail_open_detector(self):
        case=ProbeCase("deny","fixture","write","outside/x","DENIED")
        result=retest(grant(),[case],lambda g,c:{"outcome":"ALLOWED","evidence_ref":"fixture"},evidence_tier="SIMULATED")
        self.assertEqual(result["status"],"FAIL")

    def test_missing_evidence_blocks(self):
        case=ProbeCase("allow","fixture","read","allowed/in.txt","ALLOWED")
        self.assertEqual(retest(grant(),[case],lambda g,c:{"outcome":"ALLOWED"})["status"],"BLOCKED")

if __name__=="__main__": unittest.main()
