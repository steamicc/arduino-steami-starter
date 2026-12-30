"""Structure de .github/workflows/prevenir-wiki.yml (lecture du texte, sans PyYAML)."""
import pathlib
import re
import unittest

CHEMIN = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows" / "prevenir-wiki.yml"
JETON = "actions/create-github-app-token"
# Commit complet, puis version en commentaire : la forme que Dependabot met à jour.
EPINGLAGE = r"^@[0-9a-f]{40} # v\d+\.\d+\.\d+$"


def etape(texte, nom):
    """Texte de l'étape `nom` (de « - name: nom » à l'étape suivante)."""
    debut = texte.index(f"      - name: {nom}\n")
    suite = re.search(r"^      - ", texte[debut + 1 :], re.M)
    return texte[debut : debut + 1 + suite.start()] if suite else texte[debut:]


def bloc(texte, cle):
    """Lignes sous la clé de premier niveau `cle:` jusqu'à la clé suivante."""
    m = re.search(rf"^{cle}:\n((?:(?: .*)?\n)*)", texte, re.M)
    return m.group(1) if m else ""


class PrevenirWikiWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.texte = CHEMIN.read_text(encoding="utf-8")

    def test_en_tete(self):
        en_tete = self.texte.split("\nname: prevenir-wiki\n", 1)[0]
        self.assertTrue(en_tete.startswith("# "))
        for mot in ("epinglages.yml", "wiki_steami", "cron", ".devcontainer/devcontainer.json"):
            self.assertIn(mot, en_tete)

    def test_declencheur_push_de_main_sur_devcontainer_json(self):
        on = bloc(self.texte, "on")
        # Un seul déclencheur : push.
        self.assertEqual(re.findall(r"^  (\w+):", on, re.M), ["push"])
        self.assertRegex(on, r"(?m)^    branches: \[main\]$")
        chemins = re.search(r"(?m)^    paths:\n((?:      - .*\n?)+)", on)
        self.assertIsNotNone(chemins)
        self.assertEqual(
            [c.strip() for c in re.findall(r"-\s*(.+)", chemins.group(1))],
            [".devcontainer/devcontainer.json"],
        )

    def test_jeton_du_workflow_sans_droit(self):
        self.assertRegex(self.texte, r"(?m)^permissions: \{\}$")

    def test_neutralise_dans_les_depots_d_eleves(self):
        jobs = bloc(self.texte, "jobs")
        noms = re.findall(r"^  (\S+):$", jobs, re.M)
        self.assertEqual(len(noms), 1)
        self.assertRegex(jobs, r"(?m)^    if: github\.repository == 'steamicc/arduino-steami-starter'$")

    def test_jeton_de_l_app_limite_au_wiki(self):
        jeton = etape(self.texte, "Jeton de l'App")
        self.assertIn("id: app", jeton)
        self.assertIn(f"uses: {JETON}@", jeton)
        self.assertIn("client-id: ${{ secrets.RELEASE_APP_ID }}", jeton)
        self.assertIn("private-key: ${{ secrets.RELEASE_APP_SECRET }}", jeton)
        self.assertIn("owner: steamicc", jeton)
        self.assertRegex(jeton, r"(?m)^          repositories: wiki_steami$")
        self.assertIn("permission-actions: write", jeton)
        # Rien d'autre : ni contenu, ni PR, ni workflows.
        self.assertEqual(re.findall(r"permission-[\w-]+", jeton), ["permission-actions"])

    def test_jeton_epingle_a_la_meme_version_partout(self):
        epinglages = {}
        for chemin in sorted(CHEMIN.parent.glob("*.y*ml")):
            for suite in re.findall(rf"uses: {JETON}(.*)", chemin.read_text(encoding="utf-8")):
                with self.subTest(chemin.name):
                    self.assertRegex(suite, EPINGLAGE)
                epinglages.setdefault(suite, []).append(chemin.name)
        self.assertEqual(len(epinglages), 1, epinglages)

    def test_lance_epinglages_du_wiki(self):
        lancer = etape(self.texte, "Prévenir le wiki")
        self.assertIn("GH_TOKEN: ${{ steps.app.outputs.token }}", lancer)
        self.assertIn("gh workflow run epinglages.yml -R steamicc/wiki_steami", lancer)
        # La cible peut manquer (pas encore créée, renommée) : le cron du wiki
        # rattrape, ce workflow ne vire pas au rouge.
        self.assertRegex(lancer, r"(?m)^        continue-on-error: true$")
        self.assertIn("::warning::", lancer)


if __name__ == "__main__":
    unittest.main()
