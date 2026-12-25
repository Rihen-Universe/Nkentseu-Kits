# AUTEUR : TEUGUIA TADJUIDJE Rodolf Séderis — Rihen
# =============================================================================
# publier_linux.py : range, contrôle et décrit les kits Linux x86_64 déjà fabriqués et éprouvés par
# build-kits-linux.yml (dépôt Rihen-Universe/Nkentseu) : une publication par kit (R3D, NKXR), une archive chacune.
#
#   python3 publier_linux.py <dossier des artefacts> <version> <sortie>
#
# Pour chaque kit, <sortie>/<id>-v<version>/ reçoit : le .zip, manifeste.json, SHA256SUMS.txt et notes.md.
# CONTRÔLES (le premier manqué arrête tout, code 1) :
#   - les ESSAIS : ubuntu-24.04 sans aucun rouge ; ubuntu-22.04 rouge SEULEMENT pour les rendus 3D OpenGL sous
#     llvmpipe (liste fermée ci-dessous ; la sonde doit nommer llvmpipe et le délai), et le rendu logiciel, que le
#     LISEZMOI conseille dans ce cas, VERT avec sa contre-épreuve ;
#   - une archive exactement par kit ; taille et sha256 recalculés, égaux à ceux du manifeste ET de la liste
#     SHA256SUMS de l'artefact ; archive lisible en entier ; LISEZMOI.md et README.md présents, qui citent la
#     version et la section Linux ; des bibliothèques Linux en Debug et en Release ;
#   - R3D et NKXR viennent du même commit du moteur.
# =============================================================================
import hashlib
import json
import pathlib
import re
import shutil
import sys
import zipfile

ROUGES_CONNUS_2204 = {
    "3D sonde : durée", "3D-depuis-zero : Debug", "3D-depuis-zero : Release", "3D-depuis-zero : contre-épreuve",
    "3D-depuis-zero : place retenue", "3D-depuis-zero-gcc : Release", "Exemple MonProjetR3D"}
VERTS_EXIGES_2204 = {"3D-depuis-zero-logiciel", "3D-depuis-zero-logiciel : contre-épreuve"}

LINUX_FR = ("Le kit existe maintenant pour Linux x86_64 : une archive, compilée par clang avec la libstdc++ du système "
            "(glibc 2.35 ou plus : Ubuntu 22.04 ou plus récent).")
LINUX_EN = ("The kit now exists for Linux x86_64: one archive, built by clang with the system libstdc++ "
            "(glibc 2.35 or newer: Ubuntu 22.04 or newer).")
RENDU_FR = "Sous Linux, le rendu passe par OpenGL, puis le rendu logiciel ; Vulkan n'est pas dans ce kit ; NK_GFX_BACKEND choisit l'API."
RENDU_EN = "On Linux, rendering goes through OpenGL, then the software renderer; Vulkan is not in this kit; NK_GFX_BACKEND picks the API."
GCC_FR = "gcc peut aussi construire ton projet avec ce kit : `jenga build --toolchain host-gcc`."
GCC_EN = "gcc can also build your project with this kit: `jenga build --toolchain host-gcc`."
XR_FR = "Sous Linux, la VR tourne sur le simulateur de NKXR, sans casque ; un vrai casque (OpenXR) y est refusé avec un message clair."
XR_EN = "On Linux, VR runs on the NKXR simulator, without a headset; a real headset (OpenXR) is refused there with a clear message."
KITS = {
    "R3D": {
        "description": {
            "fr": "Le kit 3D des cours : NKRenderer, NKRHI, NKAudio et NKXR (réalité virtuelle) dans un même kit, avec les exemples MonProjetR3D et MonProjetVR.",
            "en": "The 3D course kit: NKRenderer, NKRHI, NKAudio and NKXR (virtual reality) in a single kit, with the MonProjetR3D and MonProjetVR examples."},
        "nouveautes": {"fr": [LINUX_FR, RENDU_FR, GCC_FR, XR_FR], "en": [LINUX_EN, RENDU_EN, GCC_EN, XR_EN]}},
    "NKXR": {
        "description": {
            "fr": "Le kit de réalité virtuelle NKXR seul. Pour un projet 3D avec la VR, prends plutôt le kit R3D, qui le contient déjà.",
            "en": "The NKXR virtual reality kit alone. For a 3D project with VR, take the R3D kit instead: it already contains NKXR."},
        "nouveautes": {"fr": [LINUX_FR, XR_FR, GCC_FR], "en": [LINUX_EN, XR_EN, GCC_EN]}},
}

LIMITE_FR = {
    "R3D": ("Limite : ce kit a été essayé sur les machines Ubuntu 22.04 et 24.04 de GitHub, sans carte graphique, "
            "pas encore sur le poste d'un apprenant. Sous Ubuntu 24.04, tout a marché. **Sous Ubuntu 22.04 sans carte graphique** "
            "(l'OpenGL logiciel de Mesa 23.2, « llvmpipe »), le projet 3D se bloque à sa troisième image : pose "
            "`export NK_GFX_BACKEND=software` avant de lancer ; le rendu logiciel de Nkentseu le dessine alors, en faces unies, "
            "sans lissage ni ombres. La VR du simulateur marche sur les deux. Avec une vraie carte graphique et son pilote, ce cas "
            "ne te concerne pas. Si quelque chose ne marche pas chez toi, écris-nous avec le message affiché."),
    "NKXR": ("Limite : ce kit a été essayé sur les machines Ubuntu 22.04 et 24.04 de GitHub, sans carte graphique, "
             "pas encore sur le poste d'un apprenant. La VR du simulateur a marché sur les deux. Un projet 3D complet (kit R3D) "
             "demande `export NK_GFX_BACKEND=software` sous Ubuntu 22.04 sans carte graphique : voir les notes de R3D. "
             "Si quelque chose ne marche pas chez toi, écris-nous avec le message affiché."),
}
LIMITE_EN = {
    "R3D": ("Limit: this kit was tested on GitHub's Ubuntu 22.04 and 24.04 machines, without a graphics card, not yet "
            "on a learner's computer. On Ubuntu 24.04, everything worked. **On Ubuntu 22.04 without a graphics card** (Mesa 23.2 "
            "software OpenGL, \"llvmpipe\"), the 3D project hangs at its third frame: set `export NK_GFX_BACKEND=software` before "
            "running; Nkentseu's software renderer then draws it, with flat faces, no smoothing and no shadows. The VR simulator "
            "works on both. With a real graphics card and its driver, this does not apply to you. If something does not work for "
            "you, write to us with the message shown."),
    "NKXR": ("Limit: this kit was tested on GitHub's Ubuntu 22.04 and 24.04 machines, without a graphics card, not yet "
             "on a learner's computer. The VR simulator worked on both. A full 3D project (R3D kit) needs "
             "`export NK_GFX_BACKEND=software` on Ubuntu 22.04 without a graphics card: see the R3D notes. If something does not "
             "work for you, write to us with the message shown."),
}


def exiger(vrai, message):
    if not vrai:
        print("::error::" + message)
        sys.exit(1)


def lignes_resume(chemin):
    t = {}
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in ligne.split("|")]
        if len(c) >= 5 and c[2] in ("VERT", "ROUGE"):
            t.setdefault(c[1], []).append((c[2], c[3]))
    return t


def juger_essais(source):
    resumes = {}
    for machine in ("ubuntu-22.04", "ubuntu-24.04"):
        trouves = [p for p in source.rglob("resume-essais.md") if ("journaux-apprenant-linux-x86_64-" + machine) in p.as_posix()]
        exiger(len(trouves) == 1, "%s : resume-essais.md introuvable (%d)" % (machine, len(trouves)))
        resumes[machine] = lignes_resume(trouves[0])
    r24 = resumes["ubuntu-24.04"]
    rouges24 = [n for n, v in r24.items() if any(x[0] == "ROUGE" for x in v)]
    verts24 = sum(1 for v in r24.values() for x in v if x[0] == "VERT")
    exiger(not rouges24 and verts24 >= 30, "ubuntu-24.04 : %d vert(s), rouges %s" % (verts24, rouges24))
    r22 = resumes["ubuntu-22.04"]
    rouges22 = {n for n, v in r22.items() if any(x[0] == "ROUGE" for x in v)}
    exiger(rouges22 <= ROUGES_CONNUS_2204, "ubuntu-22.04 : rouges hors de la limite écrite : %s" % sorted(rouges22 - ROUGES_CONNUS_2204))
    if "3D sonde : durée" in rouges22:
        d = " ".join(x[1] for x in r22["3D sonde : durée"])
        exiger("llvmpipe" in d and "code 124" in d, "ubuntu-22.04 : la sonde est rouge sans nommer llvmpipe et le délai : %s" % d[:200])
    for n in VERTS_EXIGES_2204:
        exiger(r22.get(n) and all(x[0] == "VERT" for x in r22[n]), "ubuntu-22.04 : %s n'est pas vert (le conseil du LISEZMOI)" % n)
    verts22 = sum(1 for v in r22.values() for x in v if x[0] == "VERT")
    exiger(verts22 >= 24, "ubuntu-22.04 : %d vert(s) seulement" % verts22)
    print("essais : ubuntu-24.04 %d vert(s), 0 rouge ; ubuntu-22.04 %d vert(s), rouges (limite écrite) : %s"
          % (verts24, verts22, ", ".join(sorted(rouges22)) or "aucun"))


def controler(archive, kit, version, entree, sommes):
    octets = archive.read_bytes()
    empreinte = hashlib.sha256(octets).hexdigest()
    exiger(entree["nom"] == archive.name, "%s : le manifeste nomme %s" % (archive.name, entree["nom"]))
    exiger(entree["systeme"] == "linux" and entree["architecture"] == "x86_64", "%s : pas une entrée linux x86_64" % archive.name)
    exiger(entree["taille"] == len(octets), "%s : taille differente du manifeste" % archive.name)
    exiger(entree["sha256"] == empreinte, "%s : sha256 different du manifeste" % archive.name)
    exiger(sommes.get(archive.name) == empreinte, "%s : sha256 different de SHA256SUMS" % archive.name)
    with zipfile.ZipFile(archive) as z:
        exiger(z.testzip() is None, "%s : archive abimee" % archive.name)
        noms = set(z.namelist())
        for f in ("LISEZMOI.md", "README.md", kit + ".jenga"):
            exiger("%s/%s" % (kit, f) in noms, "%s : %s/%s absent" % (archive.name, kit, f))
        for f, mot in (("LISEZMOI.md", "Sous Linux"), ("README.md", "On Linux")):
            texte = z.read("%s/%s" % (kit, f)).decode("utf-8")
            exiger(version in texte, "%s : %s ne cite pas %s" % (archive.name, f, version))
            exiger(mot in texte, "%s : %s n'a pas sa section « %s »" % (archive.name, f, mot))
        for c in ("Debug", "Release"):
            exiger(any(re.match(r"%s/lib/%s-Linux[^/]*/.*\.a$" % (kit, c), n) for n in noms), "%s : pas de lib %s" % (archive.name, c))
    return empreinte


def notes(m, kit):
    nom, version = m["nom"], m["version"]
    f = m["fichiers"][0]
    t = ["**%s %s, pour Linux x86_64** (sur Windows, la version reste la 1.1.0 ; sur macOS, la 1.2.0)" % (nom, version), "",
         m["description"]["fr"], "", "Ce qui change :"]
    t += ["- " + x for x in m["nouveautes"]["fr"]]
    t += ["", "Pour commencer : installe les paquets (`sudo apt install clang python3 git unzip libx11-dev libxrandr-dev "
          "libxext-dev libgl1-mesa-dev libasound2-dev`), décompresse l'archive, puis suis LISEZMOI.md, à la racine du kit, "
          "section « Sous Linux ». Il faut Jenga 2.12.1 ou plus.", "", LIMITE_FR[kit],
          "", "---", "", "**%s %s, for Linux x86_64** (on Windows, the version is still 1.1.0; on macOS, 1.2.0)" % (nom, version), "",
          m["description"]["en"], "", "What changes:"]
    t += ["- " + x for x in m["nouveautes"]["en"]]
    t += ["", "To start: install the packages (`sudo apt install clang python3 git unzip libx11-dev libxrandr-dev libxext-dev "
          "libgl1-mesa-dev libasound2-dev`), unzip the archive, then follow README.md at the root of the kit, section "
          "\"On Linux\". You need Jenga 2.12.1 or later.", "", LIMITE_EN[kit], "", "SHA-256 :"]
    t += ["- `%s` : `%s`" % (x["nom"], x["sha256"]) for x in m["fichiers"]]
    exiger(f["variante"]["id"].startswith("clang"), "%s : variante inattendue %s" % (f["nom"], f["variante"]["id"]))
    return "\n".join(t) + "\n"


def main():
    exiger(len(sys.argv) == 4, "usage : publier_linux.py <artefacts> <version> <sortie>")
    source, version, sortie = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
    juger_essais(source)
    sommes = {}
    for f in source.rglob("SHA256SUMS*.txt"):
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.strip():
                h, n = ligne.split(None, 1)
                sommes[n.strip().lstrip("*")] = h
    moteurs = set()
    for kit, textes in KITS.items():
        archives = sorted(source.rglob("%s-%s-linux-x86_64-*.zip" % (kit, version)))
        exiger(len(archives) == 1, "%s : %d archive(s) au lieu de 1" % (kit, len(archives)))
        trouves = list(source.rglob("%s-%s-linux-x86_64.manifeste.json" % (kit, version)))
        exiger(len(trouves) == 1, "%s : manifeste introuvable" % kit)
        m = json.loads(trouves[0].read_text(encoding="utf-8"))
        exiger(m["version"] == version and m["nom"] == kit and len(m["fichiers"]) == 1, "%s : manifeste incohérent" % kit)
        controler(archives[0], kit, version, m["fichiers"][0], sommes)
        moteurs.add(m["moteur"])
        final = {"id": m["id"], "genre": m["genre"], "nom": kit, "version": version, "date": m["date"], "moteur": m["moteur"],
                 "description": textes["description"], "modules": m["modules"], "nouveautes": textes["nouveautes"], "fichiers": m["fichiers"]}
        d = sortie / ("%s-v%s" % (m["id"], version))
        d.mkdir(parents=True)
        shutil.copyfile(archives[0], d / archives[0].name)
        with open(d / "manifeste.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump(final, f, ensure_ascii=False, indent=1)
            f.write("\n")
        with open(d / "SHA256SUMS.txt", "w", encoding="utf-8", newline="\n") as f:
            f.writelines("%s *%s\n" % (x["sha256"], x["nom"]) for x in m["fichiers"])
        with open(d / "notes.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(notes(final, kit))
        for x in m["fichiers"]:
            print("%s  %s  %d octets" % (x["sha256"], x["nom"], x["taille"]))
    exiger(len(moteurs) == 1, "R3D et NKXR : deux commits du moteur %s" % sorted(moteurs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
