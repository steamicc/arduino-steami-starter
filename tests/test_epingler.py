"""L'épinglage de l'image : .github/scripts/epingler.py et .github/epinglages.json.

Sans réseau : `git`, `docker` et `gh` sont de faux outils.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

RACINE = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = RACINE / ".github" / "scripts" / "epingler.py"
IMAGE = "ghcr.io/steamicc/arduino-steami-devcontainer"


def tags(*versions):
    return "".join(f"{'a' * 40}\trefs/tags/devcontainer-{v}\n" for v in versions)


class EpinglerTest(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.depot = pathlib.Path(dossier.name)
        (self.depot / ".devcontainer").mkdir()
        (self.depot / "bin").mkdir()
        self.epingler_image(f"{IMAGE}:2026.11.9")
        self.ini = self.depot / "platformio.ini"
        self.ini.write_text("ancien\n", encoding="utf-8")

    def epingler_image(self, image):
        self.json = self.depot / ".devcontainer" / "devcontainer.json"
        self.json.write_text(f'{{\n  "name": "STeaMi Arduino",\n  "image": "{image}"\n}}\n', encoding="utf-8")

    def outil(self, nom, sortie="", code=0, erreur=""):
        (self.depot / f"{nom}.sortie").write_text(sortie, encoding="utf-8")
        faux = self.depot / "bin" / nom
        faux.write_text(
            f'#!/bin/sh\necho "$*" >> "{self.depot}/{nom}.appels"\n'
            f'cat "{self.depot}/{nom}.sortie"\necho "{erreur}" >&2\nexit {code}\n', encoding="utf-8")
        faux.chmod(0o755)

    def lancer(self, *args, **env):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args], cwd=self.depot,
            env={**os.environ, "PATH": f"{self.depot}/bin:{os.environ['PATH']}", **env},
            capture_output=True, text=True, timeout=20)

    def nouvelle(self):
        r = self.lancer("verifier")
        self.assertEqual(r.returncode, 0, r.stderr)
        lu = json.loads(r.stdout)
        self.assertEqual(lu["ancienne"], "2026.11.9")
        return lu["nouvelle"]

    def test_plus_recente_en_nombre(self):
        self.outil("docker")
        for versions, attendue in (
            (("2026.11.9", "2026.11.10", "2026.11.2"), "2026.11.10"),
            (("2026.11.10", "2026.12.1"), "2026.12.1"),
            (("2026.12.3", "2027.01.1"), "2027.01.1"),
            (("2026.11.8", "2026.11.9"), "2026.11.9"),
            ((), "2026.11.9"),
            (("latest", "2026.11.10^{}"), "2026.11.9"),
        ):
            with self.subTest(versions=versions):
                self.outil("git", tags(*versions))
                self.assertEqual(self.nouvelle(), attendue)

    def test_image_pas_encore_publiee(self):
        self.outil("git", tags("2026.11.10"))
        self.outil("docker", code=1, erreur="manifest unknown")
        self.assertEqual(self.nouvelle(), "")

    def test_derniere_image_publiee(self):
        self.outil("git", tags("2026.11.10", "2026.11.11"))
        faux = self.depot / "bin" / "docker"
        faux.write_text('#!/bin/sh\ncase "$*" in *:2026.11.11) echo "manifest unknown" >&2; exit 1;; esac\n')
        faux.chmod(0o755)
        self.assertEqual(self.nouvelle(), "2026.11.10")

    def test_panne_n_est_pas_une_absence(self):
        self.outil("git", tags("2026.11.10"))
        self.outil("docker", code=1, erreur="i/o timeout")
        self.assertEqual(self.lancer("verifier").returncode, 1)
        self.outil("git", code=128, erreur="fatal")
        self.assertEqual(self.lancer("verifier").returncode, 1)

    def test_image_inattendue(self):
        self.outil("git", tags("2026.11.10"))
        for image in ("autre/image:2026.11.5", f"{IMAGE}:latest", f"x{IMAGE}:2026.11.5"):
            with self.subTest(image=image):
                self.epingler_image(image)
                self.assertEqual(self.lancer("verifier").returncode, 1)

    def test_appliquer(self):
        # platformio.ini est celui de l'image, au même tag.
        self.outil("gh", "nouveau é\n")
        avant = self.json.read_text(encoding="utf-8")
        r = self.lancer("appliquer", EPINGLAGE_VERSION="2026.11.10")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.json.read_text(encoding="utf-8"), avant.replace("2026.11.9", "2026.11.10"))
        self.assertEqual(self.ini.read_text(encoding="utf-8"), "nouveau é\n")
        self.assertIn(
            "repos/steamicc/arduino-steami-devcontainer/contents/.devcontainer/source/amorcage/platformio.ini"
            "?ref=devcontainer-2026.11.10", (self.depot / "gh.appels").read_text(encoding="utf-8"))

    def test_appliquer_echoue_sans_rien_ecrire(self):
        avant = self.json.read_text(encoding="utf-8")
        for nom, version, gh in (
            ("platformio.ini illisible", "2026.11.10", {"code": 1}),
            ("platformio.ini vide", "2026.11.10", {"sortie": "\n"}),
            ("version invalide", "latest", {"sortie": "nouveau\n"}),
        ):
            with self.subTest(nom):
                self.outil("gh", **gh)
                self.assertEqual(self.lancer("appliquer", EPINGLAGE_VERSION=version).returncode, 1)
                self.assertEqual(self.json.read_text(encoding="utf-8"), avant)
                self.assertEqual(self.ini.read_text(encoding="utf-8"), "ancien\n")

    def test_usage(self):
        self.assertEqual(self.lancer().returncode, 2)
        self.assertEqual(self.lancer("bidule").returncode, 2)


class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.conf = json.loads((RACINE / ".github" / "epinglages.json").read_text(encoding="utf-8"))

    def test_commandes_connues_du_script(self):
        source = self.conf["sources"]["image"]
        self.assertEqual(source["verifier"], "python3 .github/scripts/epingler.py verifier")
        self.assertEqual(source["appliquer"], "python3 .github/scripts/epingler.py appliquer")

    def test_neutralise_dans_les_depots_d_eleves(self):
        texte = (RACINE / ".github" / "workflows" / "epinglages.yml").read_text(encoding="utf-8")
        jobs = texte.split("\njobs:\n", 1)[1]
        # « publier » dépend de « preparer ».
        self.assertEqual(jobs.count("github.repository == 'steamicc/arduino-steami-starter' &&"), 2)


if __name__ == "__main__":
    unittest.main()
