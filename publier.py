# -*- coding: utf-8 -*-
"""
Prepare index.html avant publication.

Colle a chaque image une empreinte de son contenu, sous la forme
    <img src="nore1.jpg?v=a3f9c1">
Une image modifiee change d'empreinte, donc d'adresse, donc tous les
navigateurs la rechargent. Une image inchangee garde la sienne et
reste en cache.

Usage, depuis le dossier du depot :
    python3 publier.py
"""
import datetime
import hashlib, io, os, re, sys

DOSSIER = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(DOSSIER, "index.html")


def empreinte(chemin):
    with open(chemin, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


MOIS = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet",
        "aout", "septembre", "octobre", "novembre", "decembre")
ACCENTS = {"fevrier": "f\u00e9vrier", "aout": "ao\u00fbt", "decembre": "d\u00e9cembre"}


def date_du_jour(texte):
    """Met la ligne de mise a jour a la date du jour, pour ne plus l'oublier."""
    d = datetime.date.today()
    mois = ACCENTS.get(MOIS[d.month - 1], MOIS[d.month - 1])
    jour = "1er" if d.day == 1 else str(d.day)
    neuf = "Mise \u00e0 jour le <b>%s %s %d</b>" % (jour, mois, d.year)
    return re.sub(r"Mise \u00e0 jour le <b>[^<]*</b>", neuf, texte), neuf



def trois_dernieres(texte):
    """Ne garde que les trois dernieres arrivees, badges compris."""
    bloc = re.search(r'(<p class="maj"><span class="arr">[^<]*</span>)(.*?)(</p>)', texte, re.S)
    liens = re.findall(r'<a href="#([^"]+)">.*?</a>', bloc.group(2))
    gardes = liens[:3]
    neufs = "".join(re.findall(r'<a href="#[^"]+">.*?</a>', bloc.group(2))[:3])
    texte = texte.replace(bloc.group(0), bloc.group(1) + neufs + bloc.group(3))
    # le badge Nouveau suit exactement cette liste
    def badge(m):
        sid, corps = m.group(1), m.group(2)
        corps = corps.replace('<span class="neuf">Nouveau</span>', "")
        if sid in gardes:
            corps = corps.replace("</span></div>", '</span><span class="neuf">Nouveau</span></div>', 1)
        return '<section class="oeuvre" id="%s">%s</section>' % (sid, corps)

    texte = re.sub(r'<section class="oeuvre" id="([^"]+)">(.*?)</section>', badge, texte, flags=re.S)
    return texte, gardes



def main():
    h = io.open(PAGE, encoding="utf-8").read()
    h, ligne = date_du_jour(h)
    h, gardes = trois_dernieres(h)
    print("dernieres arrivees : " + ", ".join(gardes))
    print(ligne.replace("<b>", "").replace("</b>", ""))
    vus, manquants = [], []

    def remplace(m):
        nom = m.group("nom")
        chemin = os.path.join(DOSSIER, nom)
        if not os.path.exists(chemin):
            manquants.append(nom)
            return m.group(0)
        v = empreinte(chemin)
        vus.append((nom, v))
        return '%s"%s?v=%s"' % (m.group("avant"), nom, v)

    # src="xxx.jpg" ou src="xxx.jpg?v=..." dans une balise img
    h = re.sub(
        r'(?P<avant><img[^>]*?\ssrc=)"(?P<nom>[^"?]+\.(?:jpg|jpeg|png|webp|svg))(?:\?[^"]*)?"',
        remplace, h)

    # og:image et twitter:image, pour les apercus de lien
    def remplace_meta(m):
        nom = m.group("nom")
        chemin = os.path.join(DOSSIER, nom)
        if not os.path.exists(chemin):
            return m.group(0)
        return '%s%s?v=%s"' % (m.group("avant"), nom, empreinte(chemin))

    h = re.sub(
        r'(?P<avant>content="https://34brujo\.github\.io/echodubois/)(?P<nom>[^"?]+\.(?:jpg|jpeg|png))(?:\?[^"]*)?"',
        remplace_meta, h)

    io.open(PAGE, "w", encoding="utf-8").write(h)

    print("%d images versionnees" % len(vus))
    for nom, v in vus:
        print("   %-18s %s" % (nom, v))
    if manquants:
        print("ATTENTION, fichiers absents du depot :")
        for nom in manquants:
            print("   " + nom)
        sys.exit(1)


if __name__ == "__main__":
    main()
