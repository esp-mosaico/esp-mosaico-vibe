"""Resolve Idea deliveries identically for checkout scripts and installed copies."""
from pathlib import Path, PureWindowsPath
import stat


SKILL = Path(__file__).resolve().parents[1]


def linked(path):
    if path.is_symlink():
        return True
    return path.exists() and bool(getattr(path.lstat(), "st_file_attributes", 0)
                                  & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def is_checkout(path):
    return ((path / "skills" / SKILL.name / "SKILL.md").is_file()
            and ((path / "install_skills.sh").is_file() or (path / ".git").exists()))


def checkout_root():
    marker = SKILL / ".mosaico-source-root"
    if marker.is_file():
        saved = Path(marker.read_text(encoding="utf-8").rstrip("\r\n"))
        if saved.is_absolute() and is_checkout(saved):
            return saved.resolve()
    # A directly invoked checkout follows directory moves and renames.
    local = SKILL.parent.parent
    if SKILL.parent.name == "skills" and is_checkout(local):
        return local
    # Older/manual copies can still be used from the repository itself.
    here = Path.cwd().resolve()
    for parent in (here, *here.parents):
        if is_checkout(parent):
            return parent
    raise ValueError("Cannot locate the skills repository. Run from its checkout, "
                     "reinstall from it or supply --root.")


def delivery_path(slug, root=None):
    """Resolve only. Verification must never create a missing delivery."""
    if (not slug or slug in {".", ".."} or slug.lower() == ".git"
            or slug.rstrip(" .") != slug or not slug.isprintable()
            or any(c in slug for c in '/\\:*?"<>|') or PureWindowsPath(slug).is_reserved()):
        raise ValueError("slug must be one valid project directory name")
    if root is None:
        root = checkout_root() / "deliverables"
        if linked(root):
            raise ValueError("Refusing a linked default deliverables directory")
    root = root.expanduser().resolve()
    target = root / slug
    if linked(target) or target.resolve().parent != root:
        raise ValueError("Delivery must be directly below its root and not a link")
    return target
