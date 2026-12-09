"""Static notebook checks without importing marimo or authenticating Drive.

Run: python tools/check_notebook.py
Optional: --baseline <git ref> checks embedded engine and collector preservation.
This checks explicit cell signatures/returns, not marimo's full reactive graph.
"""
import argparse
import ast
from pathlib import Path
import subprocess


def inspect_source(source, filename):
    compile(source, filename, "exec")
    tree = ast.parse(source, filename)
    cells = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and any(isinstance(d, ast.Attribute) and d.attr == "cell"
                     for d in n.decorator_list)]
    owners, deps, embedded, collectors = {}, [], {}, {}
    for index, cell in enumerate(cells):
        deps.append([a.arg for a in cell.args.args])
        returns = [n for n in cell.body if isinstance(n, ast.Return)]
        assert len(returns) == 1, (cell.lineno, "expected one top-level return")
        value = returns[0].value
        if value is not None:
            for n in value.elts if isinstance(value, ast.Tuple) else [value]:
                assert isinstance(n, ast.Name), (cell.lineno, "non-name return")
                assert n.id not in owners, ("duplicate return", n.id)
                owners[n.id] = index
        for n in cell.body:
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Name) and t.id in ("AUDIO_SOURCE", "WORKER_SOURCE"):
                        script = ast.literal_eval(n.value)
                        compile(script, t.id, "exec")
                        embedded[t.id] = script
            if isinstance(n, ast.FunctionDef) and n.name in ("collect_settings", "collect_edit"):
                collectors[n.name] = ast.dump(n, include_attributes=False)
    assert set(embedded) == {"AUDIO_SOURCE", "WORKER_SOURCE"}
    assert set(collectors) == {"collect_settings", "collect_edit"}
    seen, stack = set(), set()

    def visit(i):
        assert i not in stack, ("cycle", i)
        if i in seen:
            return
        stack.add(i)
        for dep in deps[i]:
            assert dep in owners, ("unknown input", dep)
            visit(owners[dep])
        stack.remove(i)
        seen.add(i)

    for i in range(len(cells)):
        visit(i)
    print(f"{filename}: {len(cells)} cells, {len(owners)} exports, {sum(map(len, deps))} references; syntax and explicit graph OK")
    return embedded, collectors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    current = inspect_source((root / "notebook.py").read_text(encoding="utf-8"), "notebook.py")
    if args.baseline:
        baseline = subprocess.check_output(
            ["git", "show", args.baseline + ":notebook.py"], cwd=root
        ).decode("utf-8")
        assert current == inspect_source(baseline, "baseline"), "engine or collectors changed"
        print("Embedded engine and collectors match baseline")
