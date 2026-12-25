"""Export pinned Git trees, or verify an extracted workspace against its release inventory."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "release-manifest.json"


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def export(output):
    revision = git(ROOT, "rev-parse", "HEAD").decode().strip()
    files, modules = {}, {}
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        def add_tree(root, commit, prefix=""):
            entries = git(root, "ls-tree", "-rz", commit).split(b"\0")
            with subprocess.Popen(["git", "-C", root, "cat-file", "--batch"],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE) as reader:
                for entry in entries:
                    if not entry:
                        continue
                    meta, relative = entry.decode().split("\t", 1)
                    mode, kind, oid = meta.split()
                    name = prefix + relative
                    if kind == "commit":
                        child = root / relative
                        if not (child / ".git").exists() or git(child, "rev-parse", "HEAD").decode().strip() != oid:
                            raise ValueError(f"Initialize pinned submodule {name} at {oid}")
                        modules[name] = oid
                        add_tree(child, oid, name + "/")
                        continue
                    if mode not in ("100644", "100755"):
                        raise ValueError(f"Unsupported Git mode for {name}")
                    reader.stdin.write((oid + "\n").encode())
                    reader.stdin.flush()
                    obj, obj_type, size = reader.stdout.readline().split()
                    data = reader.stdout.read(int(size))
                    if obj.decode() != oid or obj_type != b"blob" or reader.stdout.read(1) != b"\n":
                        raise ValueError(f"Cannot read {name}")
                    info = zipfile.ZipInfo(name)
                    info.create_system = 3
                    info.external_attr = int(mode, 8) << 16
                    archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
                    files[name] = sha(data)
                reader.stdin.close()
                if reader.wait():
                    raise ValueError("Git export failed")

        add_tree(ROOT, revision)
        archive.writestr(MANIFEST, json.dumps(dict(schema=1, revision=revision,
                         submodules=modules, files=files), indent=2, sort_keys=True))
    digest = hashlib.sha256()
    with output.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    checksum = digest.hexdigest()
    output.with_suffix(".zip.sha256").write_text(f"{checksum}  {output.name}\n", encoding="ascii")


def verify(root):
    manifest = json.loads((root / MANIFEST).read_bytes())
    if manifest["schema"] != 1 or not manifest["files"]:
        raise ValueError("Invalid workspace manifest")
    for name, digest in manifest["files"].items():
        path = root / name
        if (not path.resolve().is_relative_to(root.resolve()) or not path.is_file()
                or sha(path.read_bytes()) != digest):
            raise ValueError(f"Missing or changed release file: {name}")
    print("Verified release files for", manifest["revision"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--output", type=Path)
    action.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.output:
        export(args.output)
    else:
        verify(args.verify)
