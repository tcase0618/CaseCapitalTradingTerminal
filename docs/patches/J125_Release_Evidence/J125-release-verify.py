#!/usr/bin/env python3
"""Read-only verification of exact J125 review artifacts and reconstructed tree.

Does not fetch, apply, merge, start, deploy, inspect credentials, or mutate Git.
Run only on the specified private patch folder or isolated review checkout.
"""
import argparse
import csv
import hashlib
import os
from pathlib import Path, PurePosixPath
import sys

BASE = "e1912bf355d35ea90cb60c1aa492509fa64229f4"
PIN = {
    "J125-release-evidence-inventory.csv":"be1f6239dec087d22a4bb19048f4a643f4d4bb3e8cba661393fc85d5b9f377cf",
    "J125-release-source-sha256.txt":"ffa01d51e22599ddf26db5f57401dfc81d74dd9950974dd154967abe23dc3ce9",
    "J125-release-changed-blobs.txt":"20ecf952f7824f5b66d42e279b677c26100bb0f28df7a0424eab7d1648fdb652",
}
EXCLUDED = {"node_modules","build",".git","__pycache__",".pytest_cache"}


def sha(data): return hashlib.sha256(data).hexdigest()
def blob(data): return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()


def fail(message): raise SystemExit("STOP: "+message)


def owned_path(root, name):
    p=PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        fail("unsafe relative path in evidence")
    x=(root/Path(*p.parts)).resolve(strict=True)
    if not x.is_relative_to(root):
        fail("path escapes specified verification root")
    if not x.is_file():
        fail("not a regular file: "+name)
    return x


def load_bundle(bundle):
    for name,h in PIN.items():
        path=owned_path(bundle,name)
        if sha(path.read_bytes())!=h:
            fail("bundle digest mismatch: "+name)
    with (bundle/"J125-release-evidence-inventory.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=185:
        fail("inventory count != 185")
    for index,r in enumerate(rows,1):
        expected_stage=f"J-base-{index}" if index<=60 else f"J+{index-60}"
        if int(r["apply_index"])!=index or r["canonical_stage"]!=expected_stage or r["base_commit"]!=BASE:
            fail("inventory ordering/base mismatch")
    for field in ("repository_path","patch_sha256","git_blob_sha1"):
        if len({r[field] for r in rows})!=len(rows):
            fail("duplicate inventory "+field)
    def ledger(name,count):
        entries=[line.split(" ",1) for line in (bundle/name).read_text().splitlines()]
        if len(entries)!=count or len({x[1] for x in entries})!=count:
            fail("bad ledger count/duplicates: "+name)
        return {path:h for h,path in entries}
    return rows,ledger("J125-release-source-sha256.txt",1006),ledger("J125-release-changed-blobs.txt",566)


def verify_patches(root,rows):
    for row in rows:
        # Download exact immutable URL to a flat dedicated patch folder or
        # copy the corresponding exact repository artifact to that folder.
        p=owned_path(root,PurePosixPath(row["repository_path"]).name)
        data=p.read_bytes()
        if sha(data)!=row["patch_sha256"] or blob(data)!=row["git_blob_sha1"]:
            fail("patch identity mismatch: "+row["canonical_stage"])
    print("Verified 185 exact patch identities; no replay performed.")


def verify_checkout(root,sources,blobs):
    for marker in ("README.md","backend/server.py","frontend/package.json"):
        owned_path(root,marker)
    if not set(blobs)<=set(sources):
        fail("changed path ledger not a source subset")
    actual=set()
    for d,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[x for x in dirs if x not in EXCLUDED]
        for f in files:
            if f not in EXCLUDED:
                actual.add((Path(d)/f).relative_to(root).as_posix())
    if actual!=set(sources):
        fail(f"filtered path set mismatch: missing {len(set(sources)-actual)}, extra {len(actual-set(sources))}")
    for filename,expected in sources.items():
        data=owned_path(root,filename).read_bytes()
        if sha(data)!=expected:
            fail("source SHA256 mismatch: "+filename)
        if filename in blobs and blob(data)!=blobs[filename]:
            fail("changed-path Git blob mismatch: "+filename)
    print("Verified 1006 filtered source SHA256s, 566 changed-path Git blobs; zero extra/missing paths.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle",type=Path,default=Path(__file__).resolve().parent)
    p.add_argument("--patch-dir",type=Path,help="flat directory of exact immutable downloaded patch files")
    p.add_argument("--checkout",type=Path,help="isolated reconstructed J125 source checkout")
    args=p.parse_args()
    if not args.patch_dir and not args.checkout:
        p.error("supply --patch-dir or --checkout (or both)")
    rows,sources,blobs=load_bundle(args.bundle.resolve(strict=True))
    if args.patch_dir:verify_patches(args.patch_dir.resolve(strict=True),rows)
    if args.checkout:verify_checkout(args.checkout.resolve(strict=True),sources,blobs)
    print("Identity verification only; no production approval, live verification, or deployment.")


if __name__=="__main__": main()
