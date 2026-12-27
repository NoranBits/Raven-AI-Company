"""MAP-02 isolated parser cache for the pinned MAP-01 mapper."""
import ast
import builtins
from types import FunctionType, SimpleNamespace

from . import mapper
import tree_sitter


def _local(fn, **bindings):
    """Inject parser dependencies without modifying the original module."""
    local = FunctionType(fn.__code__, {**fn.__globals__, **bindings},
                         fn.__name__, fn.__defaults__, fn.__closure__)
    local.__kwdefaults__ = fn.__kwdefaults__
    return local


class Session:
    """Single-snapshot cache. Only successful parses survive a refresh."""

    def __init__(self):
        self._scope = None
        self._trees = {}
        self._paths = set()
        self.stats = dict(parsed=[], reused=[], removed=[])

    def refresh(self, *, project, workspace, revision, files, allowlist):
        scope = (project, workspace)
        previous = self._trees if scope == self._scope else {}
        trees = {}
        parsed, reused = [], []

        def tree_for(path, parse):
            raw = files[path]
            prior = previous.get(path)
            if prior is not None and prior[0] == raw:
                tree = prior[1]
                reused.append(path)
            else:
                parsed.append(path)
                tree = parse()
            trees[path] = (raw, tree)
            return tree

        def parse_python(source, filename, **kwargs):
            return tree_for(filename, lambda: ast.parse(source, filename=filename, **kwargs))

        python = _local(mapper.convert_python,
                        ast=SimpleNamespace(**{**vars(ast), 'parse': parse_python}))

        def cpp(source, path, *args, **kwargs):
            # Atlas imports Parser inside convert_tree_sitter. Scope the
            # substitution to this function instance and this path only.
            class Parser:
                def __init__(self, language):
                    self.language = language

                def parse(self, data):
                    return tree_for(path, lambda: tree_sitter.Parser(self.language).parse(data))

            def local_import(name, *args, **kwargs):
                if name == 'tree_sitter':
                    return SimpleNamespace(Language=tree_sitter.Language, Parser=Parser)
                return builtins.__import__(name, *args, **kwargs)

            converter = _local(mapper.convert_tree_sitter,
                               __builtins__={**vars(builtins), '__import__': local_import})
            return converter(source, path, *args, **kwargs)

        # Rebuild all revision-bound records and projections from syntax trees.
        build = _local(mapper.map_snapshot, convert_python=python, convert_tree_sitter=cpp)
        result = build(project=project, workspace=workspace, revision=revision,
                       files=files, allowlist=allowlist)
        paths = set(allowlist)
        removed = self._paths - paths if scope == self._scope else set()
        self.stats = dict(parsed=sorted(parsed), reused=sorted(reused), removed=sorted(removed))
        self._scope, self._paths, self._trees = scope, paths, trees
        return result
