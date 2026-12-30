"""Check an explicit UI inventory against GSP evidence or Raylib source manifests."""
import argparse
import json
from pathlib import Path
import sys
import hashlib


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def safe(root, name):
    require(isinstance(name, str) and name and ":" not in name and chr(92) not in name, "Invalid path")
    path = root
    for part in name.split("/"):
        require(part not in ("", ".", "..") and part.lower() != ".git", "Invalid path")
        path = path / part
        require(not path.is_symlink() and path.resolve().is_relative_to(root), "Linked or external path")
    return path


def at(obj, keys):
    for key in keys:
        obj = obj[key]
    return obj


def check(spec, repo, build):
    engine = spec["engine"]
    result = {"engine": engine, "images": [], "checks": 0}
    for pair in spec.get("images", []):
        from PIL import Image
        original = safe(repo, pair["original"])
        require(sha(original) == pair["sha256"], f"Changed original: {original}")
        other = safe(repo, pair["translation"])
        with Image.open(original) as a, Image.open(other) as b:
            require(a.size == b.size, "Canvas mismatch: " + str(other))
            a.load()
            b.load()
            result["images"].append([pair["original"], pair["translation"], a.size])
    if engine == "gsp":
        for item in spec.get("bindings", []):
            doc = load(safe(repo, item["file"]))
            node = at(doc, item["path"])
            target = item["target"]
            require(target in ("text", "visible") and node.get("bind_target") == target
                    and node.get("bind") not in (None, ""), f"Invalid binding: {item}")
            if target == "text":
                has_charset = bool(
                    node.get("font_charset_file")
                    or doc.get("font_charset_file")
                    or (item.get("charset_path") and at(doc, item["charset_path"]))
                )
                require(
                    has_charset,
                    f"Missing font_charset_file on node or scene root (supply charset_path if nested): {item}",
                )
            result["checks"] += 1
        for item in spec.get("fonts", []):
            require(build and item["execution"].endswith(".execution.json"), "Use built execution JSON")
            node = at(load(safe(build, item["execution"])), item["path"])
            require(at(node, item["size_path"]) == item["size"], "Wrong font size")
            chars = at(node, item["chars_path"])
            if isinstance(chars, list) and all(type(c) is int for c in chars):
                chars = "".join(map(chr, chars))
            require(isinstance(chars, str) and item["text"], "Provide real character evidence")
            missing = sorted(set(item["text"]) - set(chars))
            require(not missing, f"Missing glyphs at {item['size']}px: {missing}")
            result["checks"] += 1
        result["execution_checked"] = bool(spec.get("fonts"))
    elif engine == "raylib":
        source = safe(repo, spec.get("source", "assets_src"))
        manifest = load(safe(source, "game_assets.json"))
        atlases = {}
        for item in manifest.get("atlases", []):
            config = load(safe(source, item["config"]))
            require(safe(source, item.get("source") or config["image"]).is_file(), "Missing atlas image")
            frames = [f["name"] for f in config["frames"] + config.get("variants", [])]
            require(len(frames) == len(set(frames)) and item["output"] not in atlases,
                    "Duplicate frame or atlas: " + item["output"])
            atlases[item["output"]] = set(frames)
        for output, names in spec.get("frames", {}).items():
            require(output in atlases and isinstance(names, list) and names, "Missing atlas or frames")
            missing = sorted(set(names) - atlases[output])
            require(not missing, f"{output} missing {missing}")
            result["checks"] += len(names)
        for resource, counts in spec.get("capacity", {}).items():
            used, limit = counts
            require(0 <= used <= limit, f"{resource} exceeds budget ({used}/{limit})")
            result["checks"] += 1
    else:
        require(engine == "other", "Unsupported engine")
    require(result["checks"] or result["images"], "Supply at least one applicable check")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--build", type=Path)
    p.add_argument("--spec", type=Path, required=True)
    a = p.parse_args()
    try:
        print(json.dumps(check(load(a.spec), a.repo.resolve(), a.build.resolve() if a.build else None),
                         ensure_ascii=False, indent=2))
    except (KeyError, IndexError, TypeError, ValueError, OSError) as exc:
        sys.exit(f"UI inventory: {exc}")
