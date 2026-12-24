import unittest
from raven_core.capabilities import CapabilityGrant

def root():
    return CapabilityGrant("root","project","w","rev","owner-agent",None,
        devices=["desktop","laptop"],read_paths=["src","docs"],write_paths=["src"],
        tools=["git.status","parser","test-runner"],argv=[["python","-m","unittest"]],
        network=["https://official.example"])

class GrantTests(unittest.TestCase):
    def test_child_narrows_each_capability(self):
        g=root();c=g.narrow(task_id="child",agent_id="worker",devices=["laptop"],
                           read_paths=["src/module"],tools=["parser"])
        self.assertTrue(c.allows(device="laptop",operation="read",target="src/module/file.py"))
        self.assertFalse(c.allows(device="laptop",operation="read",target="src/other.py"))
        self.assertFalse(c.allows(device="desktop",operation="read",target="src/module/file.py"))
        self.assertFalse(c.allows(device="laptop",operation="write",target="src/module/file.py"))
        self.assertEqual(c.parent_grant_id,g.grant_id)
        self.assertFalse(c.allows(device="laptop",operation="exec",target=["python","-m","unittest"]))
        self.assertFalse(c.allows(device="laptop",operation="network",target="https://official.example"))

    def test_no_broadening(self):
        for fields in [{"write_paths":["docs"]},{"read_paths":["."]},{"tools":["root.shell"]},
                       {"devices":["phone"]},{"argv":[["python","-c","print(1)"]]},
                       {"network":["https://other.example"]}]:
            with self.assertRaises(PermissionError):
                root().narrow(task_id="x",agent_id="x",**fields)

    def test_exact_argv_no_shell_string(self):
        g=root()
        self.assertTrue(g.allows(device="desktop",operation="exec",target=["python","-m","unittest"]))
        self.assertFalse(g.allows(device="desktop",operation="exec",target="python -m unittest"))
        self.assertFalse(g.allows(device="desktop",operation="exec",target=["python","-m","unittest","extra"]))
        self.assertFalse(g.allows(device="desktop",operation="read",target="src/../secret"))

    def test_retry_identity_and_transitive_scope(self):
        a=root().narrow(task_id="a",agent_id="x",devices=["laptop"],read_paths=["src/a"])
        b=a.narrow(task_id="b",agent_id="y",devices=["laptop"],read_paths=["src/a/leaf"])
        self.assertEqual(b.packet()["default"],"DENY")
        self.assertTrue(b.packet()["host_enforcement_required"])
        with self.assertRaises(PermissionError):
            b.narrow(task_id="c",agent_id="z",read_paths=["src/a"])

if __name__=="__main__":unittest.main()
