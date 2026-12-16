"""Check both distributions and the links in the checkout."""

import re
import tarfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf8"))["project"]
name = project["name"].replace("-", "_")
version = project["version"]
dist = ROOT / "dist"
(wheel,) = dist.glob("*.whl")
(source,) = dist.glob("*.tar.gz")
assert wheel.name == f"{name}-{version}-py3-none-any.whl"
assert source.name == f"{name}-{version}.tar.gz"
with zipfile.ZipFile(wheel) as archive:
    assert archive.testzip() is None
    files = set(archive.namelist())
    metadata = f"{name}-{version}.dist-info"
    entries = archive.read(f"{metadata}/entry_points.txt").decode()
    assert "[inventree_plugins]" in entries
    entry = project["entry-points"]["inventree_plugins"]["LibraryImporter"]
    assert entry == f"{name}.plugin:LibraryImporter" and entry in entries
    assert f"{name}/plugin.py" in files
    assert f"{name}/LibraryImporter.py" not in files
    assert "License-Expression: MIT" in archive.read(f"{metadata}/METADATA").decode()
    for notice in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
        installed = archive.read(f"{metadata}/licenses/{notice}").decode()
        assert (
            installed.splitlines()
            == (ROOT / notice).read_text(encoding="utf8").splitlines()
        )
    for path in (ROOT / "src" / name).rglob("*"):
        if path.suffix in (".py", ".html", ".js"):
            assert path.relative_to(ROOT / "src").as_posix() in files
    assert all(f.startswith((name + "/", metadata + "/")) for f in files)

with tarfile.open(source) as archive:
    members = {
        str(Path(f).relative_to(f"{name}-{version}").as_posix())
        for f in archive.getnames()
    }
    for folder in ("docs", "examples", "tests"):
        for path in (ROOT / folder).rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                assert path.relative_to(ROOT).as_posix() in members, path
    assert {
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        "pyproject.toml",
        "README.md",
        "PYPI.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "CHANGELOG.md",
        f"src/{name}/plugin.py",
    } <= members
    assert not any(
        re.search(r"__pycache__|\.env|\.sqlite|\.pem|\.log$", f) for f in members
    )
for doc in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("examples/*.md")]:
    for url in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf8")):
        if not url.startswith("https://"):
            assert doc.name != "PYPI.md", "PyPI links must be absolute"
            path, _, anchor = url.partition("#")
            target = (doc.parent / path).resolve() if path else doc.resolve()
            if anchor:
                headings = re.findall(
                    r"^#+ (.+)$", target.read_text(encoding="utf8"), re.M
                )
                assert anchor in {
                    re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                    for title in headings
                }, (doc, url)
            assert target.is_relative_to(ROOT) and target.is_file(), (doc, url)
            if target.suffix == ".png":
                assert target.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
print(f"Verified {wheel.name}, {source.name} and local documentation links")
