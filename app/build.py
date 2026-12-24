"""Build the single-file Tasmota application with compact browser assets."""
import base64
import json
import subprocess
import zlib
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

APP = Path(__file__).resolve().parent
ROOT = APP.parent
FILES = [APP / "autoexec.be", ROOT / "gate.be", APP / "hekweb.be",
         APP / "hek.html", APP / "hek-taal.js", *(APP / f"{lang}.json" for lang in ("nl", "en", "de"))]


def minify(script):
    terser = APP / "node_modules" / "terser" / "bin" / "terser"
    if not terser.exists():
        raise SystemExit("Install build dependencies with npm ci --prefix app --ignore-scripts")
    return subprocess.run(
        ["node", str(terser), "--compress", "--mangle"], input=script,
        text=True, stdout=subprocess.PIPE, check=True
    ).stdout.strip()


def payload(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".be":
        # Keep newlines and inline # characters, including those in strings.
        text = "".join(line.strip() + "\n" for line in text.splitlines()
                       if line.strip() and not line.lstrip().startswith("#"))
    elif path.suffix == ".json":
        # The UI falls back to the source key for unchanged strings.
        changed = {k: v for k, v in json.loads(text).items() if k != v}
        raw = json.dumps(changed, ensure_ascii=False, separators=(",", ":")).encode()
        packed = json.dumps(base64.b64encode(zlib.compress(raw, 9)).decode()).encode()
        return min(raw, packed, key=len)
    elif path.suffix == ".js":
        text = minify(text)
    elif path.suffix == ".html":
        before, script = text.split("<script>")
        script, after = script.split("</script>", 1)
        script = minify(script)
        if "</script" in script.lower():
            raise ValueError("Unexpected closing script tag")
        text = before + "<script>" + script + "</script>" + after
    return text.encode("utf-8")


def build():
    catalogs = [json.loads(p.read_text(encoding="utf-8")) for p in FILES if p.suffix == ".json"]
    if not all(c.keys() == catalogs[0].keys() and all(isinstance(v, str) and v for v in c.values())
               for c in catalogs):
        raise ValueError("Language files must have matching keys and nonempty text values")
    output = ROOT / "dist" / "CB19-Gate.tapp"
    output.parent.mkdir(exist_ok=True)
    temporary = output.with_suffix(".tmp")
    assets = {path.name: payload(path) for path in FILES}
    with ZipFile(temporary, "w", compression=ZIP_STORED, allowZip64=False) as archive:
        for path in FILES:
            entry = ZipInfo(path.name, (2020, 1, 1, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, assets[path.name])
    with ZipFile(temporary) as archive:
        if archive.testzip() or any(archive.read(key) != data for key, data in assets.items()):
            raise ValueError("Archive verification failed")
    temporary.replace(output)
    print(f"{output.name}: {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    build()
