import ast
import hashlib
import os
from collections import defaultdict
from pathlib import Path

from .import_graph import cycles, reverse

FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)
SKIP = {'venv', '__pycache__', 'build', 'dist', 'node_modules', 'site-packages'}


def local_nodes(fn):
    stack = list(fn.body)
    while stack:
        node = stack.pop()
        if isinstance(node, FUNCTION + (ast.ClassDef, ast.Lambda)):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def decisions(node):
    if isinstance(node, ast.BoolOp):
        return len(node.values) - 1
    if isinstance(node, ast.comprehension):
        return 1 + len(node.ifs)
    return int(isinstance(node, (ast.If, ast.IfExp, ast.For, ast.AsyncFor,
                                 ast.While, ast.ExceptHandler, ast.match_case)))


class Index(ast.NodeVisitor):
    def __init__(self, name, package, report, clones, limit):
        self.name, self.package = name, package
        self.report, self.clones, self.limit = report, clones, limit
        self.symbols = report['modules'][name]['symbols']
        self.scope = []
        self.pending = {}
        self.unmatched = 0
        self.bindings = defaultdict(set)
        self.requests, self.calls = [], []

    def issue(self, code, line, message):
        self.report['findings'].append(dict(module=self.name, line=line,
                                            code=code, message=message))

    def generic_visit(self, node):
        for _, seq in ast.iter_fields(node):
            if isinstance(seq, list):
                for first, second in zip(seq, seq[1:]):
                    if isinstance(first, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                        self.issue('DEAD', second.lineno, 'Unreachable after ' + type(first).__name__)
                        break
        super().generic_visit(node)

    def definition(self, node):
        self.scope.append(node.name)
        symbol = dict(name='.'.join(self.scope), line=node.lineno, end=node.end_lineno,
                      kind='class' if isinstance(node, ast.ClassDef) else 'function')
        self.symbols.append(symbol)
        if symbol['kind'] == 'function':
            nodes = list(local_nodes(node))
            score = 1 + sum(map(decisions, nodes))
            symbol['complexity'] = score
            if score > self.limit:
                self.issue('BRANCH', node.lineno, f'{node.name} complexity {score} exceeds {self.limit}')
            if sum(isinstance(n, ast.stmt) for n in nodes) >= 3:
                body = ast.dump(ast.Module(body=node.body, type_ignores=[]))
                digest = hashlib.sha256(body.encode()).digest()
                if digest in self.clones or digest in self.pending:
                    self.issue('COPY', node.lineno, 'Same body as ' + (self.clones.get(digest) or self.pending[digest]))
                else:
                    self.pending[digest] = f"{self.name}.{symbol['name']}:{node.lineno}"
            if not any(isinstance(n, (ast.Global, ast.Nonlocal, ast.ClassDef, *FUNCTION))
                       or isinstance(n, ast.Name) and n.id in ('locals','vars','eval','exec')
                       for n in ast.walk(node) if n is not node):
                used = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)
                        and not isinstance(n.ctx, ast.Store)}
                for stmt in node.body:
                    if isinstance(stmt, ast.Assign):
                        for target in stmt.targets:
                            if isinstance(target, ast.Name) and target.id not in used and not target.id.startswith('_'):
                                self.issue('UNUSED?', stmt.lineno, f'No explicit read of {target.id}')
        self.generic_visit(node)
        self.scope.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = definition

    def visit_Import(self, node):
        for item in node.names:
            head = item.name.split('.')[0]
            self.bindings[item.asname or head].add(item.name if item.asname else head)
            self.requests.append((node.lineno, item.name, None))

    def visit_ImportFrom(self, node):
        parts = self.package.split('.') if self.package else []
        if node.level > len(parts):
            self.issue('IMPORT', node.lineno, 'Relative import outside source root')
            return
        base = parts[:len(parts)-node.level+1] if node.level else []
        if node.module:
            base.append(node.module)
        prefix = '.'.join(base)
        for item in node.names:
            full = '.'.join(base + [item.name])
            self.bindings[item.asname or item.name].add(full)
            self.requests.append((node.lineno, full, prefix))

    def visit_Call(self, node):
        parts, current = [], node.func
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        if isinstance(current, ast.Name):
            self.calls.append((node.lineno, '.'.join(self.scope), current.id, parts[::-1]))
        else:
            self.unmatched += 1
        self.generic_visit(node)

    def resolve(self, graph, definitions, forbidden):
        for line, full, prefix in self.requests:
            target = full if full in graph else prefix
            if target not in graph:
                self.report['outside_imports'] += 1
                continue
            if target == self.name and prefix == self.name and full != target:
                continue
            graph[self.name].add(target)
            self.report['imports'].append(dict(source=self.name, target=target, line=line))
            for left, right in forbidden:
                if (self.name + '.').startswith(left + '.') and (target + '.').startswith(right + '.'):
                    self.issue('BOUNDARY', line, 'Forbidden direct import of ' + target)
        for line, scope, head, tail in self.calls:
            roots = self.bindings.get(head, set()) | {self.name + '.' + head}
            matches = {'.'.join([root] + tail) for root in roots} & definitions
            if len(matches) == 1:
                self.report['calls'].append(dict(source=self.name, caller=scope,
                    line=line, target=matches.pop(), confidence='heuristic'))
            else:
                self.unmatched += 1


def analyze(root, limit=10, forbidden=()):
    root = Path(root)
    if not root.is_dir():
        raise ValueError('Expected a source directory')
    modules, indexes, clones = {}, {}, {}
    report = dict(schema=1, modules=modules, findings=[], imports=[], calls=[],
                  skipped=[], unresolved_calls=0, outside_imports=0, limit=limit,
                  forbidden=list(map(list, forbidden)))
    def on_error(error):
        report['skipped'].append(type(error).__name__)
    for folder, dirs, files in os.walk(root, onerror=on_error):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and d not in SKIP
                         and not (Path(folder)/d).is_symlink())
        for file in sorted(files):
            if not file.endswith('.py'):
                continue
            path = Path(folder)/file
            rel = path.relative_to(root)
            parts = rel.with_suffix('').parts
            package = '.'.join(parts[:-1])
            name = package if file == '__init__.py' and package else '.'.join(parts)
            try:
                if path.is_symlink() or not path.is_file() or name in modules:
                    raise ValueError('Link, non-file or duplicate module')
                with path.open('rb') as stream:
                    size = os.fstat(stream.fileno()).st_size
                    raw = stream.read(min(size + 1, 2_000_001))
                if len(raw) > 2_000_000:
                    raise ValueError('File exceeds 2 MB')
                tree = ast.parse(raw.decode("utf-8-sig"))
                modules[name] = dict(path=rel.as_posix(), lines=len(raw.splitlines()),
                                     digest=hashlib.sha256(raw).hexdigest(), symbols=[])
                index = Index(name, package, report, clones, limit)
                index.visit(tree)
                clones.update(index.pending)
                index.pending.clear()
                indexes[name] = index
            except (ValueError, SyntaxError, OSError, RecursionError, LookupError) as error:
                report['skipped'].append(f'{rel.as_posix()} • {type(error).__name__} at {getattr(error,"lineno","?")}')
                if name not in indexes:
                    modules.pop(name, None)
                    report['findings'] = [f for f in report['findings'] if f['module'] != name]
    graph = {name: set() for name in modules}
    definitions = {name+'.'+s['name'] for name,m in modules.items() for s in m['symbols']}
    for index in indexes.values():
        index.resolve(graph, definitions, forbidden)
        report['unresolved_calls'] += index.unmatched
    back = reverse(graph)
    for key, data in modules.items():
        data.update(incoming=len(back[key]), outgoing=len(graph[key]))
    report['cycles'] = cycles(graph)
    return report
