import itertools
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

CHEMIN = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows" / "compiler.yml"


def bloc_job(texte, nom):
    """Lignes du job `nom` (indentation de deux espaces sous `jobs:`)."""
    lignes = texte.splitlines()
    debut = lignes.index(f"  {nom}:")
    fin = next(
        (i for i in range(debut + 1, len(lignes)) if re.match(r"^  \S", lignes[i])),
        len(lignes),
    )
    return lignes[debut + 1 : fin]


def condition_job(texte, nom):
    for ligne in bloc_job(texte, nom):
        m = re.match(r"^    if: (.+)$", ligne)
        if m:
            return m.group(1)
    return None


class CompilerWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.texte = CHEMIN.read_text(encoding="utf-8")

    def test_compiler_ne_saute_jamais_si_image_est_annule(self):
        # Un check obligatoire sauté compte comme réussi : si « image » est
        # annulé, « compiler » doit tourner quand même et échouer (première
        # étape), d'où always() et non !cancelled().
        condition = condition_job(self.texte, "compiler")
        self.assertIsNotNone(condition)
        self.assertIn("always()", condition)
        self.assertNotIn("cancelled()", condition)
        self.assertIn("github.repository == 'steamicc/arduino-steami-starter'", condition)

    def test_premiere_etape_exige_que_image_ait_reussi(self):
        bloc = "\n".join(bloc_job(self.texte, "compiler"))
        etapes = bloc.split("\n    steps:\n", 1)[1]
        premiere = etapes.split("\n      - ", 1)[0]
        self.assertIn("if: needs.image.result != 'success'", premiere)
        self.assertIn("exit 1", premiere)

    def test_platformio_ini_identique_a_celui_de_l_image(self):
        # Dans le job « image » : un écart fait échouer « image », donc
        # « compiler » (sa première étape), le check exigé.
        bloc = "\n".join(bloc_job(self.texte, "image"))
        m = re.search(r"\n      - name: Comparer platformio\.ini à celui de l'image\n(.*?)(?=\n      - |\Z)", bloc, re.S)
        self.assertIsNotNone(m, "étape de comparaison absente du job « image »")
        etape = m.group(1)
        # Le tag vient de la lecture de devcontainer.json (étape « lire »).
        self.assertIn("ETIQUETTE: ${{ steps.lire.outputs.etiquette }}", etape)
        self.assertLess(bloc.index("id: lire"), bloc.index("Comparer platformio.ini"))
        self.assertIn(
            "repos/steamicc/arduino-steami-devcontainer/contents/.devcontainer/source/amorcage/platformio.ini?ref=devcontainer-$ETIQUETTE",
            etape,
        )
        self.assertIn("GH_TOKEN: ${{ github.token }}", etape)
        self.assertIn("set -euo pipefail", etape)
        # diff renvoie 1 si les fichiers diffèrent : l'étape échoue.
        self.assertRegex(etape, r'diff -u "\$image" platformio\.ini \|\| \{[^}]*exit 1')

    def _lancer_comparaison(self, local, image, statut_gh=0):
        """Exécute le script de l'étape avec un faux `gh` qui renvoie `image`."""
        bloc = "\n".join(bloc_job(self.texte, "image"))
        etape = bloc.split("      - name: Comparer platformio.ini à celui de l'image\n", 1)[1]
        lignes = etape.split("        run: |\n", 1)[1].splitlines()
        script = "\n".join(
            ligne[10:] for ligne in itertools.takewhile(lambda l: l.startswith("          ") or not l.strip(), lignes)
        )
        with tempfile.TemporaryDirectory() as dossier:
            racine = pathlib.Path(dossier)
            (racine / "bin").mkdir()
            (racine / "image.ini").write_text(image, encoding="utf-8")
            faux = racine / "bin" / "gh"
            faux.write_text(
                "#!/bin/sh\n"
                f'echo "$@" > "{racine}/appel"\n'
                f'cat "{racine}/image.ini"\n'
                f"exit {statut_gh}\n",
                encoding="utf-8",
            )
            faux.chmod(0o755)
            (racine / "platformio.ini").write_text(local, encoding="utf-8")
            env = dict(os.environ, PATH=f"{racine}/bin:{os.environ['PATH']}",
                       ETIQUETTE="2026.11.28", RUNNER_TEMP=str(racine), GH_TOKEN="x")
            fini = subprocess.run(["bash", "-c", script], cwd=racine, env=env,
                                  capture_output=True, text=True)
            appel = (racine / "appel").read_text(encoding="utf-8") if (racine / "appel").exists() else ""
            return fini, appel

    def test_comparaison_reussit_si_identiques(self):
        fini, appel = self._lancer_comparaison("[env:steami]\nboard = steami\n", "[env:steami]\nboard = steami\n")
        self.assertEqual(fini.returncode, 0, fini.stdout + fini.stderr)
        self.assertIn("ref=devcontainer-2026.11.28", appel)

    def test_comparaison_echoue_si_differents(self):
        fini, _ = self._lancer_comparaison("[env:steami]\nboard = steami\n", "[env:steami]\nboard = autre\n")
        self.assertNotEqual(fini.returncode, 0)
        self.assertIn("::error::", fini.stdout)
        self.assertIn("board = autre", fini.stdout)

    def test_comparaison_echoue_si_lecture_impossible(self):
        fini, _ = self._lancer_comparaison("[env:steami]\n", "", statut_gh=1)
        self.assertNotEqual(fini.returncode, 0)


if __name__ == "__main__":
    unittest.main()
