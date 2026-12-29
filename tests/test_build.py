import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.build import SETTINGS, build, configure, sources


class Packs(unittest.TestCase):
    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp), "2.4.6")
            files = list(Path(tmp).glob("*.zip"))
            self.assertEqual(
                {f.name for f in files}, {"FOGBSL-2.4.6.zip", "FOGBSL-2.4.6-LOW.zip"}
            )
            for name, limit, steps, size, ao in [
                ("Default", 32, 7, 2048, "  "),
                ("Low", 8, 3, 1024, "//"),
            ]:
                suffix = "-LOW" if name == "Low" else ""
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
                        ("HALF_RES_SHAFTS", name == "Low"),
                        ("MCBL_HALF_HEIGHT", name == "Low"),
                        ("MCBL_FOG", name == "Default"),
                    ]:
                        prefix = "  " if enabled else "//"
                        self.assertIn(f"\n{prefix}#define {option}\n", settings)
                        self.assertIn(
                            ("" if enabled else "!") + option,
                            profiles[0].split("=", 1)[1].split(),
                        )
                    self.assertIn(
                        "SHADOW_TAPS=" + ("9" if name == "Default" else "5"),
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
                        if name == "Low"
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
