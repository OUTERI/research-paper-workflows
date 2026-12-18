"""Conservative rename and compression for authorized local literature PDFs."""
import argparse
import json
import re
import tempfile
import unicodedata
from pathlib import Path


def rename(args):
    root = args.downloads.resolve(strict=True)
    rows = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty manifest array")
    occupied = {p.name.casefold() for p in root.iterdir()}
    seen, targets, plan = set(), set(), []
    for row in rows:
        file, venue, title = (row[k].strip() for k in ("file", "venue", "title"))
        if not file or re.search(r'[/\\:]', file) or not venue or not title:
            raise ValueError("Use a bare filename and nonempty venue/title")
        old = root / file
        if old.suffix.lower() != ".pdf" or not old.is_file() or old.is_symlink():
            raise ValueError(f"Not a regular PDF: {old}")
        stem = unicodedata.normalize("NFC", f"{venue} - {title}")
        stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", stem)
        stem = re.sub(r"\s+", " ", stem).strip(" .")
        new = root / (stem[:176].rstrip(" .") + ".pdf")
        src, dst = old.name.casefold(), new.name.casefold()
        if src in seen or dst in targets or (dst in occupied and dst != src):
            raise ValueError(f"Duplicate source or destination collision: {new.name}")
        seen.add(src)
        targets.add(dst)
        plan.append((old, new))
    for old, new in plan:
        print(f"{old.name} -> {new.name}")
        if args.apply and old.name.casefold() != new.name.casefold():
            # Exclusive hard link then unlink: does not overwrite even on POSIX.
            new.hardlink_to(old)
            old.unlink()


def compress(args):
    import pymupdf as fitz

    source = args.source.resolve(strict=True)
    if source.suffix.lower() != ".pdf" or args.max_bytes <= 0:
        raise ValueError("Provide a PDF and a positive byte limit")
    if source.stat().st_size <= args.max_bytes:
        print(source)
        return
    args.staging.mkdir(parents=True, exist_ok=True)
    out = args.staging.resolve() / source.name
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    with fitz.open(source) as original, tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        if not original.is_pdf or original.needs_pass:
            raise ValueError("Requires an unencrypted readable PDF")
        candidate = Path(tmp) / "candidate.pdf"
        for threshold, dpi, quality in [(400, 300, 90), (300, 250, 88),
                                        (250, 210, 86), (210, 180, 84), (170, 150, 82)]:
            with fitz.open(source) as doc:
                doc.rewrite_images(dpi_threshold=threshold, dpi_target=dpi,
                                   quality=quality, bitonal=False)
                doc.save(candidate, garbage=4, deflate=True, use_objstms=1)
            if candidate.stat().st_size > args.max_bytes:
                continue
            with fitz.open(candidate) as result:
                if len(result) != len(original) or any(
                    a.rect != b.rect or a.get_text() != b.get_text()
                    for a, b in zip(original, result)
                ):
                    raise ValueError("Page or extracted-text verification failed")
            out.hardlink_to(candidate)
            print(out)
            return
    raise ValueError("No suitable copy under the limit; original retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    a = sub.add_parser("rename")
    a.add_argument("downloads", type=Path)
    a.add_argument("manifest", type=Path)
    a.add_argument("--apply", action="store_true")
    a.set_defaults(run=rename)
    b = sub.add_parser("compress")
    b.add_argument("source", type=Path)
    b.add_argument("staging", type=Path)
    b.add_argument("--max-bytes", type=int, required=True)
    b.set_defaults(run=compress)
    args = parser.parse_args()
    args.run(args)
