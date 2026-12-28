"""Validate local distributions or export the single-file demo. Never uploads."""
import argparse
import base64
import csv
from email.parser import BytesParser
import hashlib
import io
from pathlib import Path, PurePosixPath
import tarfile
import zipfile

from tools.build_site import build

VERSION = "0.7.0"
STEM = "turnsentry-" + VERSION
MODULES = {name+".py" for name in
           "agentflow_eval turnsentry afe_batch afe_dashboard afe_demo afe_report afe_usage afe_pilot".split()}
ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe(name):
    path = PurePosixPath(name)
    require(bool(name) and not path.is_absolute() and ".." not in path.parts
            and "\\" not in name and ":" not in name and str(path) == name,
            "Invalid archive path")


def metadata(payload):
    msg = BytesParser().parsebytes(payload)
    require(msg["Name"] == "turnsentry" and msg["Version"] == VERSION,
            "Unexpected project or version")
    require(msg["License-Expression"] == "MIT", "Missing MIT license")
    require(msg["Requires-Python"] == ">=3.10" and not msg.get_all("Requires-Dist"),
            "Unexpected Python or runtime dependency metadata")


def wheel(path):
    prefix = STEM + ".dist-info/"
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        for name in names:
            safe(name)
        require(len(set(names)) == len(names), "Duplicate member")
        allowed = MODULES | {prefix+n for n in
                             ["licenses/LICENSE","METADATA","WHEEL","entry_points.txt","top_level.txt","RECORD"]}
        require(set(names) <= allowed and MODULES <= set(names), "Unexpected wheel content")
        require(z.read(prefix+"licenses/LICENSE").replace(b"\r\n",b"\n") == (ROOT/"LICENSE").read_bytes().replace(b"\r\n",b"\n"), "Wrong license")
        metadata(z.read(prefix+"METADATA"))
        scripts = z.read(prefix+"entry_points.txt").decode()
        require("turnsentry = agentflow_eval:main" in scripts, "Missing command")
        seen = set()
        for name, digest, size in csv.reader(io.StringIO(z.read(prefix+"RECORD").decode())):
            require(name not in seen and name in names, "Bad record")
            seen.add(name)
            if name == prefix+"RECORD":
                continue
            data = z.read(name)
            actual = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            require(digest == "sha256="+actual and str(len(data)) == size, "Bad digest")
        require(seen == set(names), "Missing record")


def source(path):
    allowed = MODULES | {"pyproject.toml","MANIFEST.in","PKG-INFO","setup.cfg"}
    allowed.update("turnsentry.egg-info/"+f for f in
                   ["PKG-INFO","SOURCES.txt","dependency_links.txt","entry_points.txt","top_level.txt"])
    for line in (ROOT/"MANIFEST.in").read_text().splitlines():
        require(line.startswith("include "), "Require explicit includes")
        allowed.update(line.split()[1:])
    seen = set()
    with tarfile.open(path) as tar:
        for member in tar:
            safe(member.name)
            require(member.name.split("/")[0] == STEM, "Wrong source root")
            if member.isdir():
                continue
            name = member.name.partition("/")[2]
            require(member.isfile() and name in allowed and name not in seen, "Unexpected source member: "+name)
            seen.add(name)
            if name == "PKG-INFO":
                metadata(tar.extractfile(member).read())
            if name == "docs/feedback-template.csv":
                require(len(tar.extractfile(member).read().splitlines()) == 1, "Feedback data in template")
        require(MODULES | {"LICENSE","PKG-INFO","README.md","site/index.html","pyproject.toml"} <= seen,
                "Incomplete source archive")


def export(folder):
    html = build()
    require(html == (ROOT/"site/index.html").read_text(encoding="utf-8"), "Rebuild the demo")
    folder.mkdir()
    (folder/"index.html").write_bytes(html.encode("utf-8"))


def verify(folder):
    paths = [folder/(STEM+"-py3-none-any.whl"), folder/(STEM+".tar.gz")]
    wheel(paths[0])
    source(paths[1])
    for path in paths:
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name, sep="  ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["verify","export"])
    parser.add_argument("folder",type=Path)
    args=parser.parse_args()
    (verify if args.action == "verify" else export)(args.folder)
