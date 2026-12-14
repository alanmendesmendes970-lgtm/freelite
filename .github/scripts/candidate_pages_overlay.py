#!/usr/bin/env python3
"""Prepare/apply a non-destructive overlay for Freelite Pages.

prepare: package a candidate Vite dist as numbered base64 parts, without touching
         the candidate tree or the published/base dist.
apply:   CI decodes parts and merges candidate files onto site/dist; it never deletes.
"""
from __future__ import annotations
import argparse, base64, hashlib, io, json, os, re, shutil, sys, zipfile
import urllib.error, urllib.parse, urllib.request
from pathlib import Path, PurePosixPath

CHUNK = 48_000
PART_RE = re.compile(r"candidate-dist\.zip\.b64\.part-(\d{4})$")

def safe_rel(raw: str) -> str:
    p = PurePosixPath(raw)
    if p.is_absolute() or not p.parts or any(x in ("", ".", "..") for x in p.parts) or "\\" in raw or ":" in raw:
        raise ValueError(f"unsafe archive path: {raw!r}")
    return p.as_posix()

def hash_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def local_refs(html: str) -> list[str]:
    refs = re.findall(r'''(?:src|href)=["']([^"']+)["']''', html, flags=re.I)
    out = []
    for ref in refs:
        if ref.startswith(("http:", "https:", "data:", "#", "//")):
            continue
        path = ref.split("?", 1)[0].split("#", 1)[0]
        if path:
            out.append(safe_rel(path.lstrip("/")))
    return out

def fetch_live(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            return response.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise SystemExit(f"live comparison failed for {url}: HTTP {e.code}")
    except Exception as e:
        raise SystemExit(f"live comparison failed for {url}: {e}")

def prepare(candidate: Path, out: Path, base: Path | None, compare_url: str | None, preserved: list[str]) -> None:
    candidate = candidate.resolve(strict=True)
    if not candidate.is_dir() or not (candidate / "index.html").is_file():
        raise SystemExit(f"candidate must be a built dist with index.html: {candidate}")
    if base is not None:
        base = base.resolve(strict=True)
        if not (base / "index.html").is_file():
            raise SystemExit(f"base must be a served dist with index.html: {base}")
    preserved = [safe_rel(x) for x in preserved]
    if base is not None:
        absent = [x for x in preserved if not (base / x).is_file()]
        if absent:
            raise SystemExit("protected files absent from base: " + ", ".join(absent))
    if compare_url:
        for rel in preserved:
            if fetch_live(compare_url.rstrip("/") + "/" + urllib.parse.quote(rel, safe="/")) is None:
                raise SystemExit(f"protected asset is not present live: {rel}")
    all_files: list[tuple[str, Path]] = []
    files: list[tuple[str, Path]] = []
    unchanged = 0
    for p in sorted(candidate.rglob("*")):
        if p.is_symlink():
            raise SystemExit(f"refusing symlink in candidate: {p}")
        if p.is_file():
            rel = safe_rel(p.relative_to(candidate).as_posix())
            all_files.append((rel, p))
            if rel in preserved:
                unchanged += 1
                continue
            candidate_hash = hash_file(p)
            old = base / rel if base is not None else None
            same = old is not None and old.is_file() and hash_file(old) == candidate_hash
            if not same and compare_url:
                live = fetch_live(compare_url.rstrip("/") + "/" + urllib.parse.quote(rel, safe="/"))
                same = live is not None and hashlib.sha256(live).hexdigest() == candidate_hash
            if same:
                unchanged += 1
            else:
                files.append((rel, p))
    refs = local_refs((candidate / "index.html").read_text(encoding="utf-8"))
    missing = [r for r in refs if not (candidate / r).is_file()]
    if missing:
        raise SystemExit("candidate index references missing files: " + ", ".join(missing))
    out.mkdir(parents=True, exist_ok=True)
    archive_io = io.BytesIO()
    records = []
    with zipfile.ZipFile(archive_io, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel, src in files:
            data = src.read_bytes()
            records.append({"path": rel, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)})
            z.writestr("payload/" + rel, data)
        refs_info = {"schema": 1, "files": records, "preserved": preserved,
                     "index_sha256": hash_file(candidate / "index.html"), "index_refs": refs}
        z.writestr("__manifest__.json", json.dumps(refs_info, separators=(",", ":")))
    encoded = base64.b64encode(archive_io.getvalue()).decode("ascii")
    for old in out.glob("candidate-dist.zip.b64.part-*"):
        old.unlink()
    parts = [encoded[i:i + CHUNK] for i in range(0, len(encoded), CHUNK)]
    for i, part in enumerate(parts):
        (out / f"candidate-dist.zip.b64.part-{i:04d}").write_text(part, encoding="ascii")
    (out / "candidate-dist.manifest.json").write_text(json.dumps({
        "schema": 1, "candidate_dist": str(candidate),
        "candidate_file_count": len(all_files), "overlay_file_count": len(records),
        "unchanged_or_protected_file_count": unchanged,
        "overlay_total_bytes": sum(x["size"] for x in records),
        "archive_sha256": hashlib.sha256(archive_io.getvalue()).hexdigest(),
        "parts": len(parts), "base_dist": str(base) if base else None,
        "compare_url": compare_url, "base_file_count": sum(1 for p in base.rglob("*") if p.is_file()) if base else None,
        "protected_paths": preserved, "files": records,
        "policy": "copy only changed candidate files; retain every other base file; delete nothing",
    }, indent=2), encoding="utf-8")
    print(f"Prepared {len(records)} changed files ({unchanged} same/protected) in {len(parts)} parts at {out}; candidate unchanged.")

def apply(parts_dir: Path, dest: Path) -> None:
    parts_dir = parts_dir.resolve(strict=True)
    dest.mkdir(parents=True, exist_ok=True)
    indexed = []
    for p in parts_dir.iterdir():
        m = PART_RE.fullmatch(p.name)
        if m:
            indexed.append((int(m.group(1)), p))
    indexed.sort()
    if not indexed or [i for i, _ in indexed] != list(range(len(indexed))):
        raise SystemExit("missing or non-contiguous candidate overlay parts")
    try:
        archive = base64.b64decode("".join(p.read_text(encoding="ascii") for _, p in indexed), validate=True)
        z = zipfile.ZipFile(io.BytesIO(archive))
    except Exception as e:
        raise SystemExit(f"invalid candidate overlay archive: {e}")
    names = z.namelist()
    if names.count("__manifest__.json") != 1:
        raise SystemExit("candidate overlay must contain exactly one manifest")
    manifest = json.loads(z.read("__manifest__.json"))
    if manifest.get("schema") != 1 or not isinstance(manifest.get("files"), list) or not isinstance(manifest.get("preserved"), list):
        raise SystemExit("unsupported candidate overlay manifest")
    records = {}
    for item in manifest["files"]:
        rel = safe_rel(item["path"])
        if rel in records:
            raise SystemExit(f"duplicate manifest path: {rel}")
        records[rel] = item
    members = {}
    for n in names:
        if n == "__manifest__.json":
            continue
        if not n.startswith("payload/"):
            raise SystemExit(f"unexpected archive member: {n}")
        rel = safe_rel(n[len("payload/"):])
        if rel in members:
            raise SystemExit(f"duplicate archive path: {rel}")
        members[rel] = n
    if set(records) != set(members):
        raise SystemExit("archive files do not match manifest")
    payload = {}
    for rel, item in records.items():
        data = z.read(members[rel])
        if len(data) != item["size"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise SystemExit(f"integrity check failed: {rel}")
        payload[rel] = data
    preserved = [safe_rel(x) for x in manifest["preserved"]]
    if any(x in payload for x in preserved):
        raise SystemExit("protected file included in overlay payload")
    missing_protected = [x for x in preserved if not (dest / x).is_file()]
    if missing_protected:
        raise SystemExit("protected base files missing: " + ", ".join(missing_protected))
    refs = [safe_rel(x) for x in manifest.get("index_refs", [])]
    unresolved = [r for r in refs if r not in payload and not (dest / r).is_file()]
    if unresolved:
        raise SystemExit("unresolved index references after merge: " + ", ".join(unresolved))
    expected_index = manifest.get("index_sha256")
    if not expected_index:
        raise SystemExit("candidate index checksum missing")
    if "index.html" not in payload and (not (dest / "index.html").is_file() or hash_file(dest / "index.html") != expected_index):
        raise SystemExit("candidate index differs from base but was omitted from overlay")
    collisions = 0
    for rel, data in payload.items():
        target = dest / rel
        if target.exists():
            if not target.is_file() or target.is_symlink():
                raise SystemExit(f"refusing to replace non-regular file: {target}")
            collisions += 1
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if not (dest / "index.html").is_file() or hash_file(dest / "index.html") != expected_index:
        raise SystemExit("merged index checksum does not match candidate")
    print(f"Applied {len(payload)} candidate files ({collisions} replacements); preserved protected and unlisted base files; deleted none.")

def main() -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="mode", required=True)
    p = sp.add_parser("prepare", help="package a local candidate dist into uploadable parts")
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--base-dist", type=Path, help="optional current served dist for exact file comparison")
    p.add_argument("--compare-url", help="optional live base URL, e.g. https://alanmendesmendes970-lgtm.github.io/freelite/")
    p.add_argument("--preserve", action="append", default=["skull-kill.png"], help="keep a currently deployed path unchanged; repeatable (default skull-kill.png)")
    a = sp.add_parser("apply", help="CI: merge numbered parts into site/dist, without deletions")
    a.add_argument("--parts", type=Path, required=True)
    a.add_argument("--dest", type=Path, required=True)
    args = ap.parse_args()
    if args.mode == "prepare":
        if args.compare_url and not args.compare_url.startswith("https://"):
            raise SystemExit("--compare-url must use HTTPS")
        prepare(args.candidate, args.output, args.base_dist, args.compare_url, args.preserve)
    else:
        apply(args.parts, args.dest)

if __name__ == "__main__":
    main()
