# -*- coding: utf-8 -*-
"""Cherche sur Deezer les pochettes des albums qui n'ont pas d'image.

Envoie seulement le nom de l'artiste et de l'album. Ne touche a aucun fichier de musique : les images vont dans
un dossier a part, puis la liste des albums (donnees.js) est completee.
Une image n'est gardee que si l'artiste et l'album sont les memes chez Deezer : mieux vaut rien qu'une mauvaise pochette.
Un album non trouve est cherche de nouveau apres DELAI jours. "Mes mixes" et les titres isoles ne sont jamais cherches.
"""
import json
import os
import re
import signal
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

from maj_jukebox import ISOLES, PREFIXE, ecrit, journal

DELAI = 60  # jours avant de chercher de nouveau un album non trouve
DUREE = 15 * 60  # secondes au plus par passage ; la suite est faite au passage suivant
PAUSE = 0.35  # secondes entre deux demandes, pour rester sous la limite de Deezer
RECHERCHE = 'https://api.deezer.com/search/album?limit=15&q='
VAGUE = r'(?i)(divers|mixtapes?|mes mixes|instrumentaux|compilations? diverses|unknown.*|.*inconnu.*|various.*|album|misc.*|vrac)$'
PLUSIEURS = {'variousartists', 'variousartist', 'multiinterpretes', 'artistesdivers', 'divers'}


def plat(s):
    """Nom sans accents, majuscules, espaces ni ponctuation, pour comparer."""
    s = ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c))
    return re.sub(r'[\W_]+', '', re.sub(r'^the\s+', '', s.replace('&', ' and ')))


def net(s):
    """Nom sans les mentions ajoutees par les logiciels : [2005], (Retail), CD1, 320 kbps..."""
    s = re.sub(r'\[[^\]]*\]?', ' ', s.replace('_', ' '))
    s = re.sub(r'(?i)\((?![^)]*(?:vol|part|disc))[^)]*\)?', ' ', s)
    s = re.sub(r'(?i)[\s\-(]*\b(?:cd|disc|disk|disque)\s*\d+\b\)?', ' ', s)
    s = re.sub(r'(?i)\b(?:320|256|192|128)\s*k?(?:bps|bit|kbps)?\b|\b(?:advance|retail|promo|bootleg|proper|vbr|lame|web|digipak|2cds?|cdrip|covers?|mp3)\b', ' ', s)
    s = re.sub(r'\b(?:19|20)\d\d\b\s*$', '', s)
    return re.sub(r'\s+', ' ', s).strip(' -.,+')


def telecharge(url, limite):
    demande = urllib.request.Request(url, headers={'User-Agent': 'JukeboxCoverFinder/1.0'})
    with urllib.request.urlopen(demande, timeout=15) as r:
        b = r.read(limite + 1)
    if len(b) > limite:
        raise ValueError('reponse trop grosse')
    return b


def convient(g, artiste, album):
    """Vrai si l'album propose par Deezer porte le meme artiste et le meme nom."""
    a, t = plat(g['artist']['name']), g['title']
    if (a != plat(artiste)) if artiste else (a not in PLUSIEURS):
        return False
    p = plat(album)
    if p != plat(t) and (len(p) < 4 or p != plat(net(t))):
        return False
    u = urllib.parse.urlsplit(g.get('cover_big') or '')
    return u.scheme == 'https' and (u.hostname or '').endswith('.dzcdn.net') and bool(re.search(r'/cover/[0-9a-f]{20,}/', u.path))


def cherche(artiste, album):
    """Renvoie (numero, image) ou None. Leve une erreur si Deezer ne repond pas."""
    art, alb = artiste.replace('"', ' '), album.replace('"', ' ')
    for q in (['artist:"%s" album:"%s"' % (art, alb), art + ' ' + alb] if artiste else ['album:"%s"' % alb]):
        time.sleep(PAUSE)
        r = json.loads(telecharge(RECHERCHE + urllib.parse.quote(q, safe=''), 2000000).decode('utf-8'))
        if 'error' in r:
            raise RuntimeError('Deezer : %s' % r['error'].get('message', 'refus'))
        for g in r.get('data', []):
            if convient(g, artiste, album):
                b = telecharge(g['cover_big'], 3000000)
                if len(b) > 3000 and b[:2] == b'\xff\xd8':
                    return int(g['id']), b
    return None


def lit(chemin):
    with open(chemin, encoding='utf-8') as f:
        return json.loads(f.read().strip()[len(PREFIXE):].rstrip(';'))


def complete(cible, dossier, memoire, arret=lambda: False):
    """Ajoute les pochettes manquantes a la liste "cible". Images dans "dossier", recherches deja faites dans "memoire"."""
    debut, jour = time.time(), int(time.time() // 86400)
    faits = {}
    if os.path.exists(memoire):
        try:
            with open(memoire, encoding='utf-8') as f:
                faits = json.load(f)
        except ValueError:
            pass  # fichier abime : on repart de zero
    trouves, vus, suite, reste = {}, 0, 0, 0
    for e in lit(cible):
        if e[7] or e[0] in ('04', '06') or e[2] == ISOLES:
            continue
        artiste, album = net(e[1]), net(e[2])
        p, cle = plat(album), plat(artiste) + '|' + plat(album)
        if len(p) < 2 or re.match(VAGUE, album) or (artiste and not plat(artiste)) or (not artiste and len(p) < 10):
            continue
        if jour - faits.get(cle, -DELAI) < DELAI:
            continue
        if suite >= 5 or arret() or time.time() - debut > DUREE:
            reste += 1
            continue
        try:
            r = cherche(artiste, album)
            suite = 0
        except Exception as x:  # Deezer ou Internet indisponible : l'album sera cherche au prochain passage
            suite += 1
            reste += 1
            if suite in (1, 5):
                journal('Pochettes : %s' % (x or type(x).__name__))
            time.sleep(3 * suite)
            continue
        vus += 1
        if r:
            nom = 'd%d.jpg' % r[0]
            os.makedirs(dossier, exist_ok=True)
            with open(os.path.join(dossier, nom + '.tmp'), 'wb') as f:
                f.write(r[1])
            os.replace(os.path.join(dossier, nom + '.tmp'), os.path.join(dossier, nom))
            trouves[e[5]] = '/Jukebox/pochettes/' + nom
        else:
            faits[cle] = jour
    if vus:
        with open(memoire + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(faits, f, ensure_ascii=False)
        os.replace(memoire + '.tmp', memoire)
    if trouves:
        liste = lit(cible)  # relue : elle a pu changer pendant la recherche
        for e in liste:
            if not e[7] and e[5] in trouves:
                e[7] = trouves[e[5]]
        ecrit(cible, liste)
    if vus or reste:
        journal('Pochettes : %d albums cherches, %d trouvees, %d a chercher plus tard' % (vus, len(trouves), reste))
    return trouves


if __name__ == '__main__':  # lance par le serveur du paquet
    os.umask(0o022)
    fini, parent = [], os.getppid()
    signal.signal(signal.SIGTERM, lambda *a: fini.append(1))
    ici = os.environ['JUKEBOX_DONNEES']
    try:
        complete(os.path.join(ici, 'donnees.js'), os.path.join(ici, 'pochettes'), os.path.join(ici, 'pochettes_cherchees.json'),
                 lambda: fini or os.getppid() != parent)
    except Exception as e:
        journal('ERREUR de recherche des pochettes : %s' % e)
        sys.exit(1)
