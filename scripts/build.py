"""Build Iris packs without changing the checkout."""

import argparse
import io
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.3.0"
DIRS = ("lang", "lib", "program", "tex", "world-1", "world0", "world1")
FILES = (
    "block.properties",
    "dimension.properties",
    "entity.properties",
    "item.properties",
    "shaders.properties",
    "LICENSE",
)
SETTINGS = "lib/settings.glsl"


def sources():
    paths = [ROOT / f for f in FILES]
    for folder in DIRS:
        paths.extend(
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file()
            and not any(part.startswith(".") for part in p.relative_to(ROOT).parts)
        )
    return {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in paths}


def configure(settings, props, changes, tier):
    (profile,) = re.findall(r"^profile\.DEFAULT=(.*)$", props, re.MULTILINE)
    keys = [t.lstrip("!").split("=")[0] for t in profile.split()]
    unknown = changes.keys() - set(keys)
    if unknown:
        raise ValueError(f"Unknown profile options: {unknown}")
    tokens = []
    for key in keys:
        pattern = (
            rf"^(?P<off>//)?[ \t]*(?P<prefix>#define {key}\b|const (?:int|float) {key} =)"
            r"(?: (?P<num>-?[\d.]+))?(?P<end>;?(?: //\[(?P<choices>[^]]+)\])?)$"
        )
        (match,) = re.finditer(pattern, settings, re.MULTILINE)
        old = match["num"]
        if old is None:
            value = changes.get(key, not match["off"])
            if type(value) is not bool:
                raise ValueError(key)
            line = ("  " if value else "//") + match["prefix"]
            tokens.append(("" if value else "!") + key)
        else:
            value = str(changes.get(key, old))
            if value not in match["choices"].split():
                raise ValueError(f"Invalid {key}={value}")
            line = f"  {match['prefix']} {value}{match['end']}"
            tokens.append(f"{key}={value}")
        settings = settings[: match.start()] + line + settings[match.end() :]
    return settings, props.replace(
        "profile.DEFAULT=" + profile, "profile." + tier.upper() + "=" + " ".join(tokens)
    )


def variant(base, changes, tier, version, test_shaft_cull=False):
    data = base.copy()

    def read(key):
        return base[key].decode().replace("\r\n", "\n")

    settings, props = configure(
        read(SETTINGS), read("shaders.properties"), changes, tier
    )
    if test_shaft_cull:
        settings = "#define TEST_SHAFT_CULL\n" + settings
    data[SETTINGS] = settings.encode()
    data["shaders.properties"] = props.encode()
    for code, label, comment in [
        ("zh_CN", "低配", "降低阴影距离和分辨率，使用天空盒云和简化反射。"),
        ("en_US", "Low", "Shorter shadows, skybox clouds and simplified reflections."),
    ]:
        key = f"lang/{code}.lang"
        lang = re.sub(
            r"(?m)^(option\.ABOUT\.comment=FOGBSL |value\.ABOUT\.0=)[^\n]+$",
            lambda match: match[1] + version,
            read(key),
        )
        if tier == "Low":
            lang = re.sub(
                r"^profile.DEFAULT=.*", "profile.LOW=" + label, lang, flags=re.MULTILINE
            )
            lang = re.sub(
                r"^profile.comment=.*",
                "profile.comment=" + comment,
                lang,
                flags=re.MULTILINE,
            )
        data[key] = lang.encode()
    return data


def pack(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for key in sorted(data):
            archive.writestr(key if key == "LICENSE" else "shaders/" + key, data[key])
    with ZipFile(path) as archive:
        required = ["LICENSE", "shaders/shaders.properties", "shaders/" + SETTINGS]
        required.extend(f"shaders/world{i}/composite.fsh" for i in (-1, 0, 1))
        if archive.testzip() or not set(required).issubset(archive.namelist()):
            raise ValueError(f"Invalid shader archive {path}")
    print(path)


def build(out, version=VERSION, benchmark=False):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Expected X.Y.Z")
    base = sources()
    low = json.loads((ROOT / "config/low.json").read_text(encoding="utf8"))
    standard_data = variant(base, {}, "Default", version)
    low_data = variant(base, low, "Low", version)
    if not benchmark:
        for suffix, data in [("", standard_data), ("-LOW", low_data)]:
            pack(out / f"FOGBSL-{version}{suffix}.zip", data)
        return
    out = out / "benchmark"
    raw = subprocess.check_output(
        ["git", "archive", "--format=zip", "7dcce28", *DIRS, *FILES], cwd=ROOT
    )
    with ZipFile(io.BytesIO(raw)) as original:
        pack(
            out / "Original.zip",
            {
                f.filename: original.read(f)
                for f in original.infolist()
                if not f.is_dir()
            },
        )
    pack(out / "Standard.zip", standard_data)
    pack(out / "Low-Round3.zip", low_data)
    round_two = low | {
        "FXAA": True,
        "SHARPEN": -1,
        "SKY_CLOUD_STEPS": 0,
        "BLOOM_KERNEL": 6,
        "BLOOM_RADIUS": 3,
    }
    pack(out / "Low-Round2.zip", variant(base, round_two, "Low", version))
    pack(
        out / "Low-Half4.zip",
        variant(base, round_two | {"SHAFT_SAMPLES": 4}, "Low", version),
    )
    pack(
        out / "Low-Full3.zip",
        variant(base, round_two | {"HALF_RES_SHAFTS": False}, "Low", version),
    )
    round_one = round_two | {
        "HALF_RES_SHAFTS": False,
        "MCBL_FOG": True,
        "MCBL_HALF_HEIGHT": False,
        "SHADOW_TAPS": 9,
        "SHAFT_SAMPLES": 4,
    }
    for name, options in [
        ("Baseline", {"SHAFT_SAMPLES": 7}),
        ("A", {"LIGHT_SHAFT": False}),
        ("B", {"SHAFT_SAMPLES": 4}),
        ("C", {"SHAFT_SAMPLES": 4}),
    ]:
        pack(
            out / f"Low-{name}.zip",
            variant(
                base, round_one | options, "Low", version, test_shaft_cull=name == "C"
            ),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--version", default=VERSION)
    args = parser.parse_args()
    build(ROOT / "dist", args.version, args.benchmark)
