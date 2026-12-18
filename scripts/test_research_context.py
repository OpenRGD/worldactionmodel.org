"""Isolated Research presentation checks for the RQ-001 workspace.

Use only retained Git objects for the old static shell. The workspace,
source records and projection under test come from the current proposal.
Default mode is static. The explicit --workspace-browser option also runs
the original workspace loopback and browser suites in the disposable tree.
No scientific lab is included.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DRAFT = "95fd368f3a5e20d19d82f4b0d0d51d4cb1b212b9"
SHELL = ("build.mjs", "site.mjs", "scripts/validate.py", "site-policy.json",
         "vercel.json", "package.json")
CURRENT = ("research.mjs", "scripts/preview_research_workspace.mjs",
           "scripts/research_workspace_projection.mjs", "scripts/research_workspace.css",
           "scripts/research_workspace_client.mjs")
DOCS = "docs/research/RQ-001"


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def inventory(root):
    need(root.is_dir() and not root.is_symlink(), "Missing or unsafe output")
    out = {}
    for p in root.rglob("*"):
        need(not p.is_symlink(), "Unexpected symlink")
        if p.is_file():
            out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def main():
    need(sys.argv[1:] in ([], ["--workspace-browser"]), "Unexpected arguments")
    browser = len(sys.argv) > 1
    before = inventory(ROOT / "dist")
    need("index.html" in before and not any(p.startswith(("workspace/", "research/"))
                                             for p in before), "Invalid public input")
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "HOME", "TEMP", "TMP", "TMPDIR",
                                     "LANG", "LC_ALL", "GIT_DIR") if k in os.environ}
    env.update(GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
               GIT_TERMINAL_PROMPT="0", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def read_git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, env=env, stdout=subprocess.PIPE,
                              check=True, timeout=15).stdout

    with tempfile.TemporaryDirectory(prefix="wam-rq001-") as directory:
        work = Path(directory)
        for name in SHELL:
            obj = read_git("rev-parse", "--verify", DRAFT + ":" + name).strip().decode("ascii")
            data = read_git("cat-file", "blob", obj)
            actual = hashlib.sha1(b"blob " + str(len(data)).encode() + bytes([0]) + data).hexdigest()
            need(actual == obj, "Archived shell drift")
            target = work / name
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(data)
        suites = ("scripts/serve_research_workspace.mjs", "scripts/test_research_workspace.mjs",
                  "scripts/test_research_workspace_browser.mjs")
        paths = list(CURRENT) + list(suites)
        docs = ROOT / DOCS
        need(docs.resolve(strict=True) == docs, "Unexpected record path")
        paths += [p.relative_to(ROOT).as_posix() for p in docs.glob("*.md")]
        for name in paths:
            src = ROOT / name
            need(src.resolve(strict=True) == src and src.is_file(), "Unexpected input type")
            target = work / name
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(src.read_bytes())

        def run(*cmd, timeout=60):
            subprocess.run(cmd, cwd=work, env=env, timeout=timeout, check=True)

        for suite in suites:
            run("node", "--check", suite)

        run("node", "build.mjs")
        run(sys.executable, "-I", "-B", "-X", "utf8", "scripts/validate.py")
        old = inventory(work / "dist")
        need(len(old) == 41 and sum(k.endswith(".html") for k in old) == 22,
             "Unexpected technical build")
        preview = work / ".research-workspace-preview" / "dist"
        run("node", "scripts/preview_research_workspace.mjs")
        files = inventory(preview)
        need(len(files) == 46 and sum(k.endswith(".html") for k in files) == 25
             and sum(k.endswith(".md") for k in files) == 17, "Workspace inventory")
        for name in files:
            if name.endswith(".html"):
                html = (preview / name).read_text(encoding="utf-8")
                need('name="robots" content="noindex,nofollow"' in html
                     and 'rel="canonical"' not in html, "Workspace disclosure")
            if name.endswith(".md"):
                need((preview / name).read_bytes() == (docs / Path(name).name).read_bytes(),
                     "Workspace record drift")
        run("node", "scripts/preview_research_workspace.mjs")
        need(inventory(preview) == files and inventory(work / "dist") == old, "Output drift")
        if browser:
            run("node", suites[1], timeout=120)
            run("node", suites[2], timeout=180)
            need(inventory(preview) == files and inventory(work / "dist") == old,
                 "Technical build or workspace changed in browser checks")
    need(inventory(ROOT / "dist") == before, "Public build changed")
    print("PASS isolated 22-route technical build, 25-page workspace, 17 records, public bytes unchanged")


if __name__ == "__main__":
    main()
