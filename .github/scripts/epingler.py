#!/usr/bin/env python3
"""Lit et écrit l'image épinglée du Codespace, pour le moteur d'épinglage
(steamicc/epinglages, .github/epinglages.json). Lancé à la racine du dépôt,
testé dans tests/test_epingler.py.

epingler.py verifier
    Écrit {"ancienne": …, "nouvelle": …} : l'image de
    .devcontainer/devcontainer.json et la plus récente publiée sur ghcr.io,
    parmi les tags devcontainer-AAAA.MM.N du dépôt de l'image. « nouvelle » est
    vide si un tag plus récent existe mais que son image n'est pas publiée.

epingler.py appliquer
    Met l'image EPINGLAGE_VERSION dans .devcontainer/devcontainer.json, et
    remplace platformio.ini par celui de cette image, au même tag.

Une erreur donne la sortie 1, avec un message, sans rien écrire.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

DEPOT = "steamicc/arduino-steami-devcontainer"
IMAGE = "ghcr.io/" + DEPOT
DEVCONTAINER = pathlib.Path(".devcontainer/devcontainer.json")
PLATFORMIO = pathlib.Path("platformio.ini")
VERSION = r"\d{4}\.\d{2}\.\d+"
RE_TAG = re.compile(r"refs/tags/devcontainer-(" + VERSION + r")$", re.M)
RE_IMAGE = re.compile(re.escape(IMAGE) + ":(" + VERSION + ")")


class Erreur(Exception):
    pass


def cle(version):
    """AAAA.MM.N en tuple d'entiers : 2026.11.10 est plus récent que 2026.11.9."""
    return tuple(int(partie) for partie in version.split("."))


def lancer(*commande):
    r = subprocess.run(commande, capture_output=True, text=True)
    if r.returncode:
        raise Erreur(f"{' '.join(commande)} : {r.stderr.strip()}")
    return r.stdout


def version_image(texte_devcontainer):
    image = json.loads(texte_devcontainer)["image"]
    trouve = RE_IMAGE.fullmatch(image)
    if not trouve:
        raise Erreur("image inattendue : " + image)
    return trouve.group(1)


def plus_recentes(actuelle, sortie_ls_remote):
    """Versions des tags plus récentes que `actuelle`, la plus récente d'abord."""
    versions = set(RE_TAG.findall(sortie_ls_remote))
    return sorted((v for v in versions if cle(v) > cle(actuelle)), key=cle, reverse=True)


def publiee(version):
    try:
        lancer("docker", "manifest", "inspect", f"{IMAGE}:{version}")
    except Erreur as erreur:
        # Toute autre réponse (panne, accès refusé) n'est pas une absence.
        if re.search("manifest unknown|name unknown", str(erreur), re.I):
            return False
        raise
    return True


def verifier():
    actuelle = version_image(DEVCONTAINER.read_text(encoding="utf-8"))
    recentes = plus_recentes(actuelle, lancer(
        "git", "ls-remote", "--tags", f"https://github.com/{DEPOT}.git", "refs/tags/devcontainer-*"))
    nouvelle = next((v for v in recentes if publiee(v)), "" if recentes else actuelle)
    print(json.dumps({"ancienne": actuelle, "nouvelle": nouvelle}))


def appliquer():
    version = os.environ["EPINGLAGE_VERSION"]
    if not re.fullmatch(VERSION, version):
        raise Erreur(f"version « {version} » invalide : le format attendu est AAAA.MM.N")
    texte, nombre = RE_IMAGE.subn(f"{IMAGE}:{version}", DEVCONTAINER.read_text(encoding="utf-8"))
    if nombre != 1 or version_image(texte) != version:
        raise Erreur(f"image absente ou répétée dans {DEVCONTAINER}")
    platformio = lancer(
        "gh", "api", "-H", "Accept: application/vnd.github.raw",
        f"repos/{DEPOT}/contents/.devcontainer/source/amorcage/platformio.ini?ref=devcontainer-{version}")
    if not platformio.strip():
        raise Erreur(f"platformio.ini vide dans l'image devcontainer-{version}")
    DEVCONTAINER.write_text(texte, encoding="utf-8")
    PLATFORMIO.write_text(platformio, encoding="utf-8")


def main(argv):
    commandes = {"verifier": verifier, "appliquer": appliquer}
    if len(argv) != 2 or argv[1] not in commandes:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        commandes[argv[1]]()
    except (Erreur, OSError, ValueError, KeyError) as erreur:
        print(f"✗ {erreur}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
