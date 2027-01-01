"""Optional local typesetting. No network access unless --prepare-offline is requested."""
import base64
import hashlib
import io
import os
from pathlib import Path
import tarfile
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

CDN = "https://cdn.jsdelivr.net/npm/"
PACKAGES = {
    # npm dist.integrity (SHA-512) for the versions used in web/index.html.
    "marked": ("17.0.5", "6hLvc0/JEbRjRgzI6wnT2P1XuM1/RrrDEX0kPt0N7jGm1133g6X7DlxFasUIx+72aKAr904GTxhSLDrd5DIlZg=="),
    "katex": ("0.16.11", "RQrI8rlHY92OLf3rho/Ts8i/XvjgguEjOkO1BEXcU3N8BqPpSzBNwV/G0Ukr+P/l3ivvJUE/Fa/CwbS6HesGNQ=="),
}
SCRIPTS = {"marked": {"lib/marked.umd.js"},
           "katex": {"dist/katex.min.css", "dist/katex.min.js", "dist/contrib/auto-render.min.js"}}
MIME = {".js": "text/javascript", ".css": "text/css", ".woff": "font/woff",
        ".ttf": "font/ttf", ".woff2": "font/woff2"}
MAX_SIZE = 4 * 1024 * 1024


def verified(data, digest):
    return len(data) <= MAX_SIZE and hashlib.sha512(data).digest() == base64.b64decode(digest)


def load(cache, install=False):
    """Verify whole packages before reading. Never unpack an archive into the worktree."""
    if not install and not cache.exists():
        return {}
    assets = {}
    pending = {}
    for name, (version, digest) in PACKAGES.items():
        target = cache / f"{name}-{version}.tgz"
        data = b""
        if target.is_file():
            with target.open("rb") as stream:
                data = stream.read(MAX_SIZE + 1)
        if not verified(data, digest):
            if not install:
                raise ValueError(f"{target.name} 缺失或校验不符")
            with urlopen(f"https://registry.npmjs.org/{name}/-/{target.name}", timeout=25) as response:
                data = response.read(MAX_SIZE + 1)
            if not verified(data, digest):
                raise ValueError(f"{target.name} 下载校验失败")
            pending[target] = data

        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            for member in archive:
                path = member.name.removeprefix("package/")
                is_font = name == "katex" and path.startswith("dist/fonts/") and Path(path).suffix in (".woff", ".woff2", ".ttf")
                if member.isfile() and (path in SCRIPTS[name] or is_font):
                    key = f"/vendor/{name}@{version}/{path}"
                    assets[key] = (archive.extractfile(member).read(), MIME[Path(path).suffix])
    if pending:
        cache.mkdir(parents=True, exist_ok=True)
        for target, data in pending.items():
            with NamedTemporaryFile(dir=cache, delete=False) as tmp:
                tmp.write(data)
            try:
                os.replace(tmp.name, target)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
    return assets
