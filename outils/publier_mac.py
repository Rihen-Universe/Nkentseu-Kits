# AUTEUR : TEUGUIA TADJUIDJE Rodolf Séderis — Rihen
# =============================================================================
# publier_mac.py — range, contrôle et décrit les kits macOS déjà fabriqués et éprouvés par build-kits-mac.yml
# (dépôt Rihen-Universe/Nkentseu) : une publication par kit, avec ses deux archives (arm64 et x86_64).
#
#   python3 publier_mac.py <dossier des artefacts> <version> <sortie>
#
# Pour chaque kit, <sortie>/<id>-v<version>/ reçoit : les deux .zip, manifeste.json (les deux entrées fichiers[]),
# SHA256SUMS.txt et notes.md. CONTRÔLES (le premier manqué arrête tout, code 1) : deux archives exactement ;
# taille et sha256 recalculés, égaux à ceux du manifeste ET de la liste SHA256SUMS de l'artefact ; archive lisible en entier ;
# LISEZMOI.md et README.md présents, qui citent la version ; des bibliothèques en Debug et en Release.
# =============================================================================
import hashlib
import json
import pathlib
import re
import shutil
import sys
import zipfile

DEUX_FR = "Le kit existe maintenant pour macOS : une archive pour les Mac à puce Apple (arm64), une autre pour les Mac à processeur Intel (x86_64)."
DEUX_EN = "The kit now exists for macOS: one archive for Apple silicon Macs (arm64), another for Intel Macs (x86_64)."
RENDU_FR = "Sur Mac, le rendu passe par Metal, puis OpenGL, puis le rendu logiciel ; NK_GFX_BACKEND choisit l'API."
RENDU_EN = "On Mac, rendering goes through Metal, then OpenGL, then the software renderer; NK_GFX_BACKEND picks the API."
PLACE_FR = "Sur Mac, la fenêtre garde sa taille d'un lancement à l'autre."
PLACE_EN = "On Mac, the window keeps its size from one launch to the next."
KITS = {
    "R3D": {
        "description": {
            "fr": "Le kit 3D des cours : NKRenderer, NKRHI, NKAudio et NKXR (réalité virtuelle) dans un même kit, avec les exemples MonProjetR3D et MonProjetVR.",
            "en": "The 3D course kit: NKRenderer, NKRHI, NKAudio and NKXR (virtual reality) in a single kit, with the MonProjetR3D and MonProjetVR examples."},
        "nouveautes": {
            "fr": [DEUX_FR, RENDU_FR, "La VR tourne sur le simulateur de NKXR : tu bouges une tête virtuelle, sans casque.", PLACE_FR],
            "en": [DEUX_EN, RENDU_EN, "VR runs on the NKXR simulator: you move a virtual head, without a headset.", PLACE_EN]}},
    "NKXR": {
        "description": {
            "fr": "Le kit de réalité virtuelle NKXR seul. Pour un projet 3D avec la VR, prends plutôt le kit R3D, qui le contient déjà.",
            "en": "The NKXR virtual reality kit alone. For a 3D project with VR, take the R3D kit instead: it already contains NKXR."},
        "nouveautes": {
            "fr": [DEUX_FR, "Sur Mac, NKXR tourne en simulateur, sans casque ; un vrai casque (OpenXR) y est refusé avec un message clair."],
            "en": [DEUX_EN, "On Mac, NKXR runs as a simulator, without a headset; a real headset (OpenXR) is refused there with a clear message."]}},
    "NKCanvasReseau": {
        "description": {
            "fr": "Le kit Canvas avec le réseau : NKCanvas (dessin 2D, application), NKGui (interface), NKAudio (son) et NKNetwork (réseau), avec l'exemple MonProjetCanvas.",
            "en": "The Canvas kit with networking: NKCanvas (2D drawing, application), NKGui (interface), NKAudio (sound) and NKNetwork (networking), with the MonProjetCanvas example."},
        "nouveautes": {"fr": [DEUX_FR, RENDU_FR, PLACE_FR], "en": [DEUX_EN, RENDU_EN, PLACE_EN]}},
}


def exiger(vrai, message):
    if not vrai:
        print("::error::" + message)
        sys.exit(1)


def controler(archive, kit, version, entree, sommes):
    octets = archive.read_bytes()
    empreinte = hashlib.sha256(octets).hexdigest()
    exiger(entree["nom"] == archive.name, "%s : le manifeste nomme %s" % (archive.name, entree["nom"]))
    exiger(entree["taille"] == len(octets), "%s : taille differente du manifeste" % archive.name)
    exiger(entree["sha256"] == empreinte, "%s : sha256 different du manifeste" % archive.name)
    exiger(sommes.get(archive.name) == empreinte, "%s : sha256 different de SHA256SUMS" % archive.name)
    with zipfile.ZipFile(archive) as z:
        exiger(z.testzip() is None, "%s : archive abimee" % archive.name)
        noms = set(z.namelist())
        for f in ("LISEZMOI.md", "README.md", kit + ".jenga"):
            exiger("%s/%s" % (kit, f) in noms, "%s : %s/%s absent" % (archive.name, kit, f))
        for f in ("LISEZMOI.md", "README.md"):
            exiger(version in z.read("%s/%s" % (kit, f)).decode("utf-8"), "%s : %s ne cite pas %s" % (archive.name, f, version))
        for c in ("Debug", "Release"):
            exiger(any(re.match(r"%s/lib/%s-macOS[^/]*/.*\.a$" % (kit, c), n) for n in noms), "%s : pas de lib %s" % (archive.name, c))
    return empreinte


def notes(m):
    nom, version = m["nom"], m["version"]
    t = ["**%s %s, pour macOS** (sur Windows, la version reste la 1.1.0)" % (nom, version), "", m["description"]["fr"], "", "Ce qui change :"]
    t += ["- " + l for l in m["nouveautes"]["fr"]]
    t += ["", "Pour commencer : regarde ton Mac (menu Pomme, « À propos de ce Mac »). Puce Apple (M1 ou plus récente) : prends l'archive "
          "`macos-arm64`. Processeur Intel : prends l'archive `macos-x86_64`. Installe les outils de Xcode (`xcode-select --install`), "
          "décompresse l'archive, puis suis LISEZMOI.md, à la racine du kit. Il faut macOS 12 ou plus et Jenga 2.12.1 ou plus.",
          "", "Limite : ce kit a été essayé sur les machines macOS de GitHub (puce Apple et Intel), pas encore sur un vrai Mac. "
          "Si quelque chose ne marche pas chez toi, écris-nous avec le message affiché.",
          "", "---", "", "**%s %s, for macOS** (on Windows, the version is still 1.1.0)" % (nom, version), "", m["description"]["en"], "", "What changes:"]
    t += ["- " + l for l in m["nouveautes"]["en"]]
    t += ["", "To start: look at your Mac (Apple menu, \"About This Mac\"). Apple chip (M1 or later): take the `macos-arm64` archive. "
          "Intel processor: take the `macos-x86_64` archive. Install the Xcode tools (`xcode-select --install`), unzip the archive, "
          "then follow README.md at the root of the kit. You need macOS 12 or later and Jenga 2.12.1 or later.",
          "", "Limit: this kit was tested on GitHub's macOS machines (Apple silicon and Intel), not yet on a real Mac. "
          "If something does not work for you, write to us with the message shown.", "", "SHA-256 :"]
    t += ["- `%s` : `%s`" % (f["nom"], f["sha256"]) for f in m["fichiers"]]
    return "\n".join(t) + "\n"


def main():
    exiger(len(sys.argv) == 4, "usage : publier_mac.py <artefacts> <version> <sortie>")
    source, version, sortie = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
    sommes = {}
    for f in source.rglob("SHA256SUMS*.txt"):
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.strip():
                h, n = ligne.split(None, 1)
                sommes[n.strip().lstrip("*")] = h
    for kit, textes in KITS.items():
        archives = sorted(source.rglob("%s-%s-macos-*.zip" % (kit, version)))
        exiger(len(archives) == 2, "%s : %d archive(s) au lieu de 2" % (kit, len(archives)))
        base, fichiers, modules = None, [], set()
        for a in archives:
            trouves = list(source.rglob("%s-%s-macos-%s.manifeste.json" % (kit, version, "arm64" if "-arm64-" in a.name else "x86_64")))
            exiger(len(trouves) == 1, "%s : manifeste introuvable" % a.name)
            m = json.loads(trouves[0].read_text(encoding="utf-8"))
            controler(a, kit, version, m["fichiers"][0], sommes)
            exiger(base is None or base["moteur"] == m["moteur"], "%s : deux commits du moteur" % kit)
            exiger(not modules or modules == set(m["modules"]), "%s : modules differents d'une archive a l'autre" % kit)
            base, modules = base or m, set(m["modules"])
            fichiers += m["fichiers"]
        final = {"id": base["id"], "genre": base["genre"], "nom": kit, "version": version, "date": base["date"], "moteur": base["moteur"],
                 "description": textes["description"], "modules": base["modules"], "nouveautes": textes["nouveautes"], "fichiers": fichiers}
        d = sortie / ("%s-v%s" % (base["id"], version))
        d.mkdir(parents=True)
        for a in archives:
            shutil.copyfile(a, d / a.name)
        with open(d / "manifeste.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump(final, f, ensure_ascii=False, indent=1)
            f.write("\n")
        with open(d / "SHA256SUMS.txt", "w", encoding="utf-8", newline="\n") as f:
            f.writelines("%s *%s\n" % (x["sha256"], x["nom"]) for x in fichiers)
        with open(d / "notes.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(notes(final))
        for x in fichiers:
            print("%s  %s  %d octets" % (x["sha256"], x["nom"], x["taille"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
