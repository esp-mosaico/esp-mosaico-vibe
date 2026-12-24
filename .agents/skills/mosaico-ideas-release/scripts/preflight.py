"""Read-only tool probes. Use --prepare to let uv populate its dependency cache."""
import argparse
import ctypes
import ctypes.util
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[1]
import ideas_release_tool as release


def _parse_version_tuple(raw: str) -> tuple[int, ...]:
    nums = [int(part) for part in re.findall(r"\d+", raw.split("+", 1)[0].split("-", 1)[0])]
    if not nums:
        raise ValueError(f"Unparseable version: {raw!r}")
    return tuple(nums)


def _compare_versions(actual: tuple[int, ...], bound: tuple[int, ...]) -> int:
    width = max(len(actual), len(bound))
    a = actual + (0,) * (width - len(actual))
    b = bound + (0,) * (width - len(bound))
    return (a > b) - (a < b)


def requirement_satisfied(definition: str, packages: dict[str, str]) -> tuple[str, str, bool]:
    """Check a PEP 440 requirement using packaging when available, or stdlib fallback."""
    norm = {re.sub(r"[-_.]+", "-", k).lower(): v for k, v in packages.items()}
    try:
        from packaging.requirements import Requirement
        dep = Requirement(definition)
        key = re.sub(r"[-_.]+", "-", dep.name).lower()
        found = norm.get(key)
        return dep.name, found or "<missing>", bool(found and found in dep.specifier)
    except ImportError:
        pass
    m = re.match(r"^\s*([A-Za-z0-9_.-]+)\s*(.*)$", definition)
    if not m:
        raise ValueError(f"Invalid requirement: {definition!r}")
    name, spec = m.group(1), m.group(2).strip()
    key = re.sub(r"[-_.]+", "-", name).lower()
    found = norm.get(key)
    if not found:
        return name, "<missing>", False
    if not spec:
        return name, found, True
    actual = _parse_version_tuple(found)
    for clause in (c.strip() for c in spec.split(",") if c.strip()):
        cm = re.match(r"^(==|!=|>=|<=|>|<)\s*([0-9A-Za-z._+-]+)$", clause)
        if not cm:
            raise ValueError(f"Unsupported version specifier {clause!r} in {definition!r}")
        op, rhs = cm.group(1), _parse_version_tuple(cm.group(2))
        cmp = _compare_versions(actual, rhs)
        ok = (
            (op == "==" and cmp == 0)
            or (op == "!=" and cmp != 0)
            or (op == ">=" and cmp >= 0)
            or (op == "<=" and cmp <= 0)
            or (op == ">" and cmp > 0)
            or (op == "<" and cmp < 0)
        )
        if not ok:
            return name, found, False
    return name, found, True


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd, **kw):
    result = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace",
                            capture_output=True, timeout=150, **kw)
    if result.returncode:
        raise ValueError((result.stderr or result.stdout or "command failed")[-600:])
    return result.stdout.strip()


def probe(mode):
    import PIL, jsonschema, markdown_it, fontTools, cryptography
    info = {name: md.version(name) for name in
            ("Pillow", "freetype-py", "fonttools", "cryptography", "jsonschema", "markdown-it-py")}
    info["python"] = sys.version.split()[0]
    if mode == "generate":
        import freetype
        lib = ctypes.util.find_library("raqm")
        if not lib:
            raise RuntimeError("libraqm not found by the packaging interpreter")
        raqm = ctypes.CDLL(lib)
        raqm.raqm_version_string.restype = ctypes.c_char_p
        info["raqm"] = raqm.raqm_version_string().decode()
        if not hasattr(raqm, "raqm_get_par_resolved_direction"):
            raise RuntimeError(f"libraqm {info['raqm']} lacks raqm_get_par_resolved_direction; "
                               "install libraqm >= 0.9 for generated presentations")
        raqm.raqm_create.restype = ctypes.c_void_p
        handle = raqm.raqm_create()
        if not handle:
            raise RuntimeError("raqm_create failed")
        raqm.raqm_destroy(ctypes.c_void_p(handle))
        info["freetype"] = freetype.version()
    print(json.dumps(info))


def check(args):
    errors, data = [], {}
    for tool in ("git", "cmake", "ninja"):
        try:
            data[tool] = run([tool, "--version"]).splitlines()[0]
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            errors.append(f"{tool}: {exc}")
    lock = json.loads(args.lock.read_bytes())
    if not args.idf or not (Path(args.idf) / "tools/idf.py").is_file():
        errors.append("Set IDF_PATH or --idf to the pinned ESP-IDF checkout")
    else:
        data["idf"] = run(["git", "-C", args.idf, "rev-parse", "HEAD"])
        if data["idf"] != lock["idf"]:
            errors.append("IDF revision differs from startup lock")
    modules = {"yaml": "PyYAML"} if args.engine == "raylib" else {}
    if args.engine == "raylib" or args.font:
        modules["PIL.Image"] = "Pillow"
    if args.font:
        modules["fontTools.ttLib"] = "fonttools"
    data["engine"] = args.engine
    data["python"] = sys.version.split()[0]
    data["startup_sha256"] = sha(args.lock)
    for module, dist in modules.items():
        try:
            __import__(module)
            data[dist] = md.version(dist)
        except (ImportError, md.PackageNotFoundError) as exc:
            errors.append(f"{dist}: {exc}")
    if args.engine_root:
        marker = json.loads((args.engine_root / ".mosaico-toolchain.json").read_bytes())
        for key in ("component", "version", "revision", "archive_sha256"):
            if marker[key] != lock["raylib"][key]:
                errors.append("Raylib mismatch: " + key)
        data["packer"] = sha(args.engine_root / "tools/pack_game_assets.py")
    elif args.engine == "raylib":
        errors.append("Prepare the pinned toolchain and supply --engine-root")
    data["fonts"] = sorted((p.name, sha(p)) for p in args.font)
    data["generators"] = sorted((p.name, sha(p)) for p in args.generator)
    files = [SKILL / "SKILL.md", Path(release.__file__)]
    for folder in ("references", "scripts", "assets"):
        files.extend(p for p in (SKILL / folder).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")
    data["skill_sha256"] = hashlib.sha256(json.dumps(sorted(
        (p.relative_to(SKILL.parent).as_posix(), sha(p)) for p in files)).encode()).hexdigest()
    try:
        cmd = release.release_env_command()
        env = release.uv_env()
        if not args.prepare:
            env["UV_OFFLINE"] = "1"
        if release.release_python():
            data["runner"] = "local-python"
        else:
            data["uv"] = run([cmd[0], "--version"])
            cmd.append("python")
        cmd += ["-B", str(Path(__file__).resolve()), "--probe", args.display]
        packages = json.loads(run(cmd, env=env))
        for definition in release.UV_DEPS:
            _, found, satisfied = requirement_satisfied(definition, packages)
            if not satisfied:
                errors.append(f"Release environment requires {definition}, found {found}")
        data["packaging"] = packages
    except (ImportError, SystemExit, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        errors.append(f"uv/packaging ({args.display}): {exc}")
    data["display"] = args.display
    data = json.loads(json.dumps(data))
    if args.record.exists():
        before = json.loads(args.record.read_bytes())
        diff = sorted(k for k in data.keys() | before.keys() if before.get(k) != data.get(k))
        if diff:
            errors.append("Environment changed: " + ", ".join(diff))
    elif not errors:
        args.record.parent.mkdir(exist_ok=True, parents=True)
        with args.record.open("x", encoding="utf-8") as out:
            json.dump(data, out, indent=2, ensure_ascii=False)
    return {"ok": not errors, "errors": errors, "environment": data}


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--probe":
        probe(sys.argv[2])
        return
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--lock", type=Path, required=True)
    p.add_argument("--record", type=Path, required=True)
    p.add_argument("--engine", choices=["raylib", "gsp", "other"], required=True)
    p.add_argument("--display", choices=["generate", "prebuilt"], required=True)
    p.add_argument("--idf", default=os.getenv("IDF_PATH"))
    p.add_argument("--prepare", action="store_true")
    p.add_argument("--engine-root", type=Path)
    p.add_argument("--font", action="append", type=Path, default=[])
    p.add_argument("--generator", action="append", type=Path, default=[])
    try:
        result = check(p.parse_args())
    except (OSError, KeyError, ValueError, subprocess.TimeoutExpired) as exc:
        result = {"ok": False, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["ok"] else 2)


if __name__ == "__main__":
    main()
