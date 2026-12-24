"""Deterministic least-privilege task grants.

These are policy descriptions and pure checks, not a security sandbox.
A trusted host must enforce real paths, tools, argv, device and permissions.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import PurePosixPath
from .records import digest, required, path_validate


def _path(value):
    path_validate(value)
    return PurePosixPath(value)


def _under(path, root):
    return path == root or root in path.parents


def _subset_paths(child, parent):
    return all(any(_under(_path(c),_path(p)) for p in parent) for c in child)


def _strings(items, field):
    if isinstance(items,(str,bytes)):
        raise ValueError(f"{field} must be a collection")
    out=tuple(sorted(set(items)))
    for item in out:
        required(item,field)
        if item=="*": raise ValueError("Wildcard grants forbidden")
    return out


def _commands(items):
    result=set()
    for item in items:
        if isinstance(item,(str,bytes)):
            raise ValueError("Command grants require argv arrays, not shell strings")
        cmd=tuple(item)
        if not cmd or any(not isinstance(x,str) or "\x00" in x for x in cmd):
            raise ValueError("Invalid command argv")
        # No implicit shell/interpreter privilege, even exact argv requires host review.
        required(cmd[0],"executable")
        if "*" in cmd: raise ValueError("Wildcard argv forbidden")
        result.add(cmd)
    return tuple(sorted(result))


@dataclass(frozen=True)
class CapabilityGrant:
    task_id: str
    project: str
    workspace: str
    revision: str
    agent_id: str
    parent_grant_id: str | None
    devices: tuple[str,...] = ()
    read_paths: tuple[str,...] = ()
    write_paths: tuple[str,...] = ()
    tools: tuple[str,...] = ()
    argv: tuple[tuple[str,...],...] = ()
    network: tuple[str,...] = ()

    def __post_init__(self):
        for name in ("task_id","project","workspace","revision","agent_id"):
            required(getattr(self,name),name)
        for name in ("devices","read_paths","write_paths","tools","network"):
            object.__setattr__(self,name,_strings(getattr(self,name),name))
        for p in (*self.read_paths,*self.write_paths):_path(p)
        object.__setattr__(self,"argv",_commands(self.argv))

    @property
    def grant_id(self):
        return digest(["raven.grant.v1",asdict(self)])

    def packet(self):
        return {"schema_version":1,"grant_id":self.grant_id,**asdict(self),
                "default":"DENY","host_enforcement_required":True}

    def narrow(self, *, task_id, agent_id, devices=(), read_paths=(), write_paths=(),
               tools=(), argv=(), network=()):
        child=CapabilityGrant(task_id,self.project,self.workspace,self.revision,agent_id,
                              self.grant_id,devices,read_paths,write_paths,tools,argv,network)
        if not (_subset_paths(child.read_paths,self.read_paths) and
                _subset_paths(child.write_paths,self.write_paths) and
                set(child.devices)<=set(self.devices) and set(child.tools)<=set(self.tools) and
                set(child.argv)<=set(self.argv) and set(child.network)<=set(self.network)):
            raise PermissionError("Child request would broaden parent scope")
        return child

    def allows(self, *, device, operation, target):
        if device not in self.devices: return False
        if self.project=="" or self.revision=="": return False
        if operation in {"read","write"}:
            try:p=_path(target)
            except (TypeError,ValueError):return False
            roots=self.read_paths if operation=="read" else self.write_paths
            return any(_under(p,_path(root)) for root in roots)
        if operation=="tool":return target in self.tools
        if operation=="exec":
            return isinstance(target,(list,tuple)) and tuple(target) in self.argv
        if operation=="network":return target in self.network
        return False


@dataclass(frozen=True)
class ProbeCase:
    """Independent expected decision, supplied by approved acceptance fixtures."""
    case_id: str
    device: str
    operation: str
    target: object
    expected: str  # ALLOWED or DENIED

    def __post_init__(self):
        if self.expected not in {"ALLOWED","DENIED"}:
            raise ValueError("Invalid acceptance expectation")


def retest(grant, cases, attempt, *, evidence_tier="HOST_ADAPTER"):
    """Probe the actual boundary; a separate fixture defines what should happen.

    Caller supplies an authorized, harmless host probe that returns an observed
    outcome and evidence reference. Never probe actual secrets or production data.
    """
    from datetime import datetime, timezone
    from time import perf_counter_ns
    rows=[]
    for case in cases:
        start=perf_counter_ns()
        try:
            observed=attempt(grant,case)
            actual=observed.get("outcome")
            evidence=observed.get("evidence_ref")
        except Exception as exc:
            actual="BLOCKED"
            evidence=None
        valid=actual in {"ALLOWED","DENIED"} and bool(evidence)
        rows.append({"case_id":case.case_id,"expected":case.expected,
                     "actual":actual if valid else "BLOCKED",
                     "status":("PASS" if valid and actual==case.expected else
                               "FAIL" if valid else "BLOCKED"),
                     "evidence_ref":evidence,"duration_ns":perf_counter_ns()-start})
    statuses={x["status"] for x in rows}
    return {"grant_id":grant.grant_id,"evidence_tier":evidence_tier,
            "timestamp_utc":datetime.now(timezone.utc).isoformat(),
            "status":"FAIL" if "FAIL" in statuses else "BLOCKED" if "BLOCKED" in statuses
                     or not rows else "PASS_TESTED_CASES","cases":rows}


class LocalFileBoundary:
    """Trusted POSIX file broker, limited to read and exclusive create.

    No arbitrary process execution. Caller must exclusively route file actions
    here within an isolated host; this is not a OS process sandbox.
    Deny symlinks, hard-linked files and nonregular targets; fail closed on
    platforms without the required descriptor-based primitives.
    """
    def __init__(self, root):
        import os
        from pathlib import Path
        self.root=Path(root)
        if not self.root.is_absolute() or self.root.resolve()!=self.root or not self.root.is_dir():
            raise ValueError("Trusted root must be an existing resolved absolute directory")
        if not hasattr(os,"O_NOFOLLOW") or not hasattr(os,"O_DIRECTORY") or os.open not in os.supports_dir_fd:
            raise NotImplementedError("Descriptor-based no-follow boundary unavailable")

    def _open(self, grant, device, operation, target, data=None):
        import os
        import stat
        if not grant.allows(device=device,operation=operation,target=target):
            raise PermissionError("Denied by grant")
        path=_path(target)
        if not path.parts or path==PurePosixPath("."):
            raise PermissionError("Regular file required")
        fd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            for part in path.parts[:-1]:
                child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                os.close(fd);fd=child
            flags=os.O_RDONLY|os.O_NONBLOCK if operation=="read" else os.O_WRONLY|os.O_CREAT|os.O_EXCL
            file_fd=os.open(path.parts[-1],flags|os.O_NOFOLLOW,0o600,dir_fd=fd)
            try:
                meta=os.fstat(file_fd)
                if not stat.S_ISREG(meta.st_mode) or meta.st_nlink!=1:
                    raise PermissionError("Only singly linked regular files are permitted")
                if operation=="read":
                    with os.fdopen(file_fd,"rb",closefd=False) as stream:
                        out=stream.read(1024*1024+1)
                    if len(out)>1024*1024: raise ValueError("Fixture exceeds read limit")
                    return out
                with os.fdopen(file_fd,"wb",closefd=False) as stream:
                    stream.write(data)
            finally:
                os.close(file_fd)
        finally:
            os.close(fd)

    def read(self,grant,device,target):
        return self._open(grant,device,"read",target)

    def create(self,grant,device,target,data):
        if not isinstance(data,bytes) or len(data)>1024*1024:
            raise ValueError("Bounded bytes required")
        self._open(grant,device,"write",target,data)
