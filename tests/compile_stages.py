"""Compile affected pack stages with an OpenGL compatibility context."""

import posixpath
import re
import sys
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile

import moderngl

ctx = moderngl.create_standalone_context(require=210)
out = Path(__file__).resolve().parents[1] / "dist"

parser = ArgumentParser()
sys.path.insert(0, str(out.parent))
from scripts.build import VERSION

parser.add_argument("--version", default=VERSION)
version = parser.parse_args().version
print(ctx.info["GL_VERSION"], version, flush=True)
for tier in ("Default", "Low"):
    suffix = "-LOW" if tier == "Low" else ""
    with ZipFile(out / f"FOGBSL-{version}{suffix}.zip") as archive:

        def expand(path):
            text = (
                archive.read("shaders/" + path)
                .decode()
                .replace("//#include", "// include")
            )

            def include(match):
                key = posixpath.join(posixpath.dirname(path), match[1])
                return expand(posixpath.normpath(key).lstrip("/"))

            return re.sub(r'^\s*#include "([^"]+)"', include, text, flags=re.MULTILINE)

        for world in ("world0", "world-1", "world1"):
            stages = sorted(
                posixpath.splitext(posixpath.basename(path))[0]
                for path in archive.namelist()
                if path.startswith(f"shaders/{world}/")
                and path.endswith((".fsh", ".csh"))
            )
            required = {
                "composite",
                "composite1",
                "composite4",
                "composite5",
                "composite6",
                "composite7",
                "deferred1",
                "final",
                "gbuffers_terrain",
                "gbuffers_water",
                "shadow",
                "shadowcomp",
            }
            if world == "world0":
                required.add("gbuffers_skybasic")
            if required.difference(stages):
                raise ValueError(
                    f"{world}: missing {sorted(required.difference(stages))}"
                )
            for stage in stages:

                def shader(ext, world=world, stage=stage):
                    source = expand(f"{world}/{stage}.{ext}")
                    if stage.startswith("dh_") and ext == "vsh":
                        # The optional terrain renderer injects material IDs at runtime.

                        source = source.replace(
                            "#define VSH", "#define VSH\nin int dhMaterialId;", 1
                        )
                    return re.sub(
                        r"#version \d+.*",
                        """#version 430 compatibility
// Stage values only need to be distinct for this compile-only check.
#define DH_BLOCK_LEAVES 1
#define DH_BLOCK_ILLUMINATED 2
#define DH_BLOCK_LAVA 3
#define DH_BLOCK_WATER 4
#define MC_RENDER_STAGE_STARS 5
#define MC_RENDER_STAGE_TERRAIN_SOLID 1
#define MC_RENDER_STAGE_TERRAIN_TRANSLUCENT 2
#define MC_RENDER_STAGE_TERRAIN_CUTOUT 3
#define MC_RENDER_STAGE_TERRAIN_CUTOUT_MIPPED 4
#define IS_IRIS
#define MC_VERSION 260200
#define MC_GL_VERSION 460
""",
                        source,
                    )

                try:
                    if stage == "shadowcomp":
                        ctx.compute_shader(shader("csh")).release()
                    else:
                        ctx.program(
                            vertex_shader=shader("vsh"), fragment_shader=shader("fsh")
                        ).release()
                    if tier == "Low" and stage in ("composite", "composite1"):
                        # Optional refraction must disable packed rays in both passes.
                        frag = shader("fsh")
                        for mode in (1, 2):
                            refracted, matches = re.subn(
                                r"(?m)^([ \t]*#define REFRACTION )0\b",
                                lambda match, mode=mode: match[1] + str(mode),
                                frag,
                            )
                            if not matches:
                                raise ValueError("Missing REFRACTION option")
                            refracted += "\n#ifdef PACKED_SHAFTS\n#error Packed refraction\n#endif\n"
                            ctx.program(
                                vertex_shader=shader("vsh"), fragment_shader=refracted
                            ).release()
                except Exception as exc:
                    print(tier, world, stage, str(exc)[:500])
                    raise
            print(tier, world, len(stages), "OK")
