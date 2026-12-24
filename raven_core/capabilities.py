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
