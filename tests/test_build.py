import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.build import SETTINGS, VERSION, build, configure, sources


class Packs(unittest.TestCase):
    def test_stage_conditions_match_loader(self):
        data = sources()
        lines = data[SETTINGS].decode().splitlines()
        loader = data["shaders.properties"].decode().splitlines()
        for flag in ("ENTITY_LIGHT_CAPTURE", "DIRECT_TONEMAP"):
            index = next(i for i, line in enumerate(lines) if line.strip() == "#define " + flag)
            self.assertTrue(lines[index - 1].startswith("#if "))
            self.assertIn(lines[index - 1], loader)

    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp), "2.4.6")
            files = list(Path(tmp).glob("*.zip"))
            self.assertEqual(
                {f.name for f in files}, {f"FOGBSL-2.4.6-{tier}.zip" for tier in ("HIGH", "MEDIUM", "LOW")}
            )
            for name, limit, steps, size, ao in [
                ("High", 32, 7, 2048, "  "),
                ("Medium", 8, 3, 1024, "//"),
            ]:
                suffix = "-" + name.upper()
                with ZipFile(Path(tmp) / f"FOGBSL-2.4.6{suffix}.zip") as z:
                    self.assertTrue(
                        all(
                            f == "LICENSE" or f.startswith("shaders/")
                            for f in z.namelist()
                        )
                    )
                    settings = z.read("shaders/" + SETTINGS).decode()
                    props = z.read("shaders/shaders.properties").decode()
                    profiles = [
                        s for s in props.splitlines() if s.startswith("profile.")
                    ]
                    self.assertEqual(len(profiles), 1)
                    self.assertTrue(
                        profiles[0].startswith("profile." + name.upper() + "=")
                    )
                    self.assertIn(f"REMOTE_LIGHT_LIMIT={limit}", profiles[0])
                    self.assertIn(f"#define REMOTE_LIGHT_LIMIT {limit} ", settings)
                    self.assertIn(f"#define SHAFT_SAMPLES {steps} ", settings)
                    self.assertIn(f"shadowMapResolution = {size};", settings)
                    self.assertIn(f"\n{ao}#define AO\n", settings)
                    for key in (
                        "SHADOW",
                        "SHADOW_ENTITY",
                        "MULTICOLORED_BLOCKLIGHT",
                        "LIGHT_SHAFT",
                        "GLOWING_ORES",
                        "TAA",
                    ):
                        self.assertIn(f"\n  #define {key}\n", settings)
                    self.assertIn(
                        "shaders/lib/atmospherics/shaftResolve.glsl", z.namelist()
                    )
                    for option, enabled in [
                        ("HALF_RES_SHAFTS", name != "High"),
                        ("MCBL_HALF_HEIGHT", name != "High"),
                        ("MCBL_FOG", name == "High"),
                    ]:
                        prefix = "  " if enabled else "//"
                        self.assertIn(f"\n{prefix}#define {option}\n", settings)
                        self.assertIn(
                            ("" if enabled else "!") + option,
                            profiles[0].split("=", 1)[1].split(),
                        )
                    self.assertIn(
                        "SHADOW_TAPS=" + ("9" if name == "High" else "5"),
                        profiles[0],
                    )
                    for token in (
                        [
                            "!FXAA",
                            "SHARPEN=1",
                            "BLOOM_KERNEL=4",
                            "BLOOM_RADIUS=1",
                            "SKY_CLOUD_STEPS=6",
                        ]
                        if name != "High"
                        else [
                            "FXAA",
                            "SHARPEN=-1",
                            "BLOOM_KERNEL=6",
                            "BLOOM_RADIUS=3",
                            "SKY_CLOUD_STEPS=0",
                        ]
                    ):
                        self.assertIn(token, profiles[0].split("=", 1)[1].split())
                    for code in ("en_US", "zh_CN"):
                        lang = z.read(f"shaders/lang/{code}.lang").decode()
                        self.assertIn(f"profile.{name.upper()}=", lang)
                        self.assertIn("value.ABOUT.0=2.4.6", lang)

    def test_skybox_steps_do_not_affect_volumetric_clouds(self):
        cloud = sources()["lib/atmospherics/clouds.glsl"].decode()
        sky, volume = cloud.split("vec4 DrawCloudVolumetric(")
        self.assertIn("SKY_CLOUD_STEPS", sky)
        self.assertNotIn("SKY_CLOUD_STEPS", volume)

    def test_low(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp))
            version = VERSION
            name = f"FOGBSL-{version}-LOW.zip"
            with ZipFile(Path(tmp) / name) as z:
                props = z.read("shaders/shaders.properties").decode()
                line, = [s for s in props.splitlines() if s.startswith("profile.LOW=")]
                tokens = line.split("=", 1)[1].split()
                for token in ("!LENS_FLARE", "!LIGHT_SHAFT", "!TAA", "SHARPEN=0",
                              "!SHADOW", "!SHADOW_ENTITY", "!MULTICOLORED_BLOCKLIGHT",
                              "DYNAMIC_HANDLIGHT=2", "CLOUDS=0", "REFLECTION=2", "LOW_BLOOM", "BLOOM_KERNEL=4", "BLOOM_RADIUS=1"):
                    self.assertIn(token, tokens)
                self.assertIn("shadow.enabled=false", props)
                self.assertNotIn("shadow.enabled=true", props)
                self.assertEqual(props.count("image.remoteLightImg="),1)
                self.assertIn("image.lowHistory=remoteLightTex",props)
                self.assertNotIn("XE_SCALE",props)
                self.assertIn("screen=ABOUT LOW_BLOOM BLOOM_STRENGTH BLOOM_RADIUS",props)
                self.assertEqual(props.count("/composite4.enabled=LOW_BLOOM"),3)
                self.assertEqual(props.count("/composite1.enabled=LOW_BLOOM"),3)
                self.assertIn(b"#define BLOOM_STRENGTH 0.75",z.read("shaders/lib/settings.glsl"))
                for path in ("program/composite4.glsl","lib/atmospherics/fog.glsl","lib/bloomLayers.glsl"):
                    self.assertEqual(z.read("shaders/"+path),sources()[path])
                self.assertNotIn("shaders/lib/xe/light.glsl",z.namelist())
                for world in ("world0","world-1","world1"):
                    self.assertIn(f"shaders/{world}/composite.csh",z.namelist())
                    self.assertNotIn(f"shaders/{world}/composite.fsh",z.namelist())
                    self.assertIn(b"DRAWBUFFERS:05",z.read("shaders/program/deferred1.glsl"))
                    for stage in ("gbuffers_entities","gbuffers_entities_glowing","gbuffers_terrain"):
                        for suffix in ("vsh","fsh"):
                            self.assertIn(b"#version 430 compatibility",z.read(f"shaders/{world}/{stage}.{suffix}"))
                for code in ("en_US", "zh_CN"):
                    lang = z.read(f"shaders/lang/{code}.lang").decode()
                    self.assertNotIn("测试", lang)
                    self.assertIn(f"value.ABOUT.0={version}", lang)
                    self.assertIn(f"option.ABOUT.comment=FOGBSL {version}", lang)


    def test_invalid_changes(self):
        data = sources()
        for change in ({"TYPO": False}, {"AO": 0}, {"shadowDistance": 42.0}):
            with self.assertRaises(ValueError):
                configure(
                    data[SETTINGS].decode().replace("\r\n", "\n"),
                    data["shaders.properties"].decode(),
                    change,
                    "Low",
                )

    def test_invalid_version(self):
        with self.assertRaises(ValueError):
            build(Path("."), "../bad")
