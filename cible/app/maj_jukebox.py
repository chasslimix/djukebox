# -*- coding: utf-8 -*-
"""Fabrique la liste des albums du jukebox (donnees.js) a partir des dossiers de musique du NAS.

Version du paquet Synology : reglages, liste et journal sont dans le dossier de donnees du paquet.
Ne modifie et n'efface aucun morceau, et ne range pas les nouveaux albums : le paquet ne fait que lire la musique.
Annee d'un album : celle du nom de dossier, sinon celle inscrite dans les fichiers (gardee dans annees.json).
Date d'ajout : jour ou le script voit l'album pour la premiere fois (vide pour ceux du premier passage).
"""
import collections
import json
import os
import re
import sys
import time
import unicodedata
import zlib

ICI = os.environ.get('JUKEBOX_DONNEES') or os.path.dirname(os.path.abspath(__file__))
PREFIXE = 'window.BIBLIO='
AUDIO = {'.mp3', '.m4a', '.mp4', '.ogg', '.opus', '.flac', '.wav', '.aac'}
ILLISIBLE = {'.wma', '.m4p', '.aif', '.aiff', '.mpc'}
IMAGE = {'.jpg', '.jpeg', '.png'}
ISOLES = 'Titres isolés'
SEUIL = 0.5  # en dessous de cette part des titres connus, on ne remplace pas la liste
RUBRIQUES = {'01': 'albums', '02': 'compilations', '03': 'mixtapes', '04': 'titres_par_style', '05': 'instrumentaux', '06': 'mes_mixes'}
DEFAUT = {'musique': '', 'albums': '', 'compilations': 'Compilations', 'mixtapes': '', 'titres_par_style': '', 'instrumentaux': '',
          'mes_mixes': '', 'a_ranger': 'A ranger', 'ignorer': [], 'deplacer_les_albums': False, 'pochettes_en_ligne': False}
# Noms de dossiers reconnus sans reglage, sans tenir compte des chiffres du debut, des accents ni des majuscules
CONNUS = {'albums': r'albums?|artistes?|artists?', 'compilations': r'compilations?|compil(?:e?s)?|various artists?',
          'mixtapes': r'mixtapes?(?: et djs?)?', 'titres_par_style': r'titres (?:djs?|par style)', 'instrumentaux': r'instrumenta(?:ux|ls?)',
          'mes_mixes': r'mes mix(?:es)?|my mix(?:es)?'}
# Sous-dossiers qui font partie de l'album : disques d'un coffret, images
ANNEXE = r'(?i)\W*(?:(?:cd|dis[ck]|disque)\s*[-.]?\s*\d{1,2}\b|(?:covers?|scans?|artwork|images?|pochettes?)$)'
_reglages = {}


def simple(nom):
    t = ''.join(c for c in unicodedata.normalize('NFD', nom.lower()) if not unicodedata.combining(c))
    return re.sub(r'[\W_]+', ' ', re.sub(r'^[\W\d_]+', '', t)).strip()


def reglages():
    """Lit reglages.json une seule fois et refuse les reglages incomprehensibles."""
    if _reglages:
        return _reglages
    try:
        with open(os.path.join(ICI, 'reglages.json'), encoding='utf-8-sig') as f:
            lus = json.load(f)
    except FileNotFoundError:
        raise RuntimeError('reglages.json est introuvable a cote du script')
    except ValueError as e:
        raise RuntimeError('reglages.json est mal ecrit (virgule ou guillemet oublie ?) : %s' % e)
    if not isinstance(lus, dict):
        raise RuntimeError('reglages.json est mal ecrit : il doit commencer par { et finir par }')
    inconnus = sorted(set(lus) - set(DEFAUT))
    if inconnus:
        raise RuntimeError('reglage inconnu dans reglages.json : ' + ', '.join(inconnus))
    r = dict(DEFAUT, **lus)
    if type(r['deplacer_les_albums']) is not bool:
        raise RuntimeError('"deplacer_les_albums" doit valoir true ou false, sans guillemets')
    if type(r['pochettes_en_ligne']) is not bool:
        raise RuntimeError('"pochettes_en_ligne" doit valoir true ou false, sans guillemets')
    if not isinstance(r['ignorer'], list) or not all(isinstance(x, str) for x in r['ignorer']):
        raise RuntimeError('"ignorer" doit etre une liste de noms de dossiers, par exemple ["Podcasts"]')
    noms_dossiers = [r[k] for k in list(RUBRIQUES.values()) + ['a_ranger']]
    if not all(isinstance(x, str) and '/' not in x and '\\' not in x and x not in ('.', '..') for x in noms_dossiers):
        raise RuntimeError('chaque rubrique est le nom d\'un seul dossier, sans / ni \\')
    remplis = [x for x in noms_dossiers if x]
    if len(set(remplis)) < len(remplis) or 'Jukebox' in remplis:
        raise RuntimeError('le meme dossier est utilise pour deux rubriques')
    if not isinstance(r['musique'], str) or not os.path.isabs(r['musique']) or not os.path.isdir(r['musique']):
        raise RuntimeError('le dossier de musique est introuvable : %s' % (r['musique'] or '"musique" est vide'))
    r['musique'] = r['musique'].rstrip('/')
    r['auto'] = not r['albums']  # sans dossier d'albums impose, les autres dossiers restent affiches comme des artistes
    presents = sorted(d for d in os.listdir(r['musique']) if os.path.isdir(os.path.join(r['musique'], d)))
    for k, motif in CONNUS.items():
        if r[k] not in presents and (k != 'albums' or r['auto']):
            r[k] = next((d for d in presents if d not in remplis and d not in r['ignorer'] and re.fullmatch(motif, simple(d))), r[k])
    _reglages.update(r)
    return _reglages


def categorie(haut):
    """Categorie d'un dossier place directement dans la musique, et nombre de niveaux a sauter. None s'il est ignore."""
    r = reglages()
    if haut[:1] in '.@#' or haut == 'Jukebox' or haut == r['a_ranger'] or haut in r['ignorer']:
        return None
    for c, nom in RUBRIQUES.items():
        if r[nom] and haut == r[nom]:
            return c, 1
    return ('01', 0) if r['auto'] else None


def journal(texte):
    ligne = time.strftime('%Y-%m-%d %H:%M:%S') + '  ' + texte
    print(ligne)
    chemin = os.path.join(ICI, 'journal.txt')
    lignes = []
    if os.path.exists(chemin):
        with open(chemin, encoding='utf-8') as f:
            lignes = f.read().splitlines()[-300:]
    with open(chemin, 'w', encoding='utf-8', errors='replace') as f:
        f.write('\n'.join(lignes + [ligne]) + '\n')


def sans_ext(nom):
    return nom.rsplit('.', 1)[0] if '.' in nom else nom


def ext(nom):
    return '.' + nom.rsplit('.', 1)[1].lower() if '.' in nom else ''


def classe(p):
    """Categorie, artiste, album et profondeur du dossier d'album, selon l'emplacement du fichier."""
    c, saut = categorie(p[0])
    q = p[saut:]
    nb = len(q) - 1
    if c == '01':
        if not nb:
            return None
        m = re.match(r'(?!(?:19|20)\d\d\s+-\s)(.+?)\s+-\s+(.+)$', q[0])
        if m and (nb == 1 or re.match(ANNEXE, q[1])):  # dossier "Artiste - Album"
            return c, m.group(1), m.group(2), saut + 1
        return (c, q[0], q[1], saut + 2) if nb >= 2 else (c, q[0], ISOLES, saut + 1)
    if c == '03':
        if nb >= 2:
            return c, q[0], q[1], saut + 2
        return (c, q[0], 'Mixtapes', saut + 1) if nb == 1 else (c, '', 'Mixtapes diverses', saut)
    seul = {'02': 'Compilations diverses', '04': 'Divers', '05': 'Instrumentaux', '06': 'Mes mixes'}[c]
    return (c, '', q[0], saut + 1) if nb >= 1 else (c, '', seul, saut)


def titre(nom, artiste):
    base = sans_ext(nom)
    n = re.sub(r'^\s*(\d-\d\d|\d{1,3})\s*[-.)]*\s*(?=\S*[^\W\d_])', '', base.replace('_', ' '))
    if artiste:
        n = re.sub(r'^' + re.escape(artiste) + r'\s*-\s*(\d{1,2}\s*[-.]\s*)?', '', n, flags=re.I)
    return n.strip() or base


def titres_codes(sous, compil):
    """Titres lisibles d'un album dont tous les fichiers sont du type 01-artiste-mon_titre-a1b2c3.mp3, sinon None."""
    m = [re.match(r'\d{1,3}-([^-\s]+)-(\S+)-([a-z0-9]{6})\.\w+$', s.rsplit('/', 1)[-1]) for s in sous]
    if len(m) < 4 or not all(m) or len({x.group(3) for x in m}) < 0.9 * len(m):
        return None  # le code final doit etre different pour chaque titre

    def propre(t):
        return re.sub(r'[^\W\d_]+', lambda w: w.group() if w.group() in ('feat', 'and') else w.group().capitalize(), t.replace('_', ' ')).strip()
    base = collections.Counter(x.group(1) for x in m).most_common(1)[0][0].split('_x_')
    sortie = []
    for x in m:
        artiste, t = x.group(1), propre(x.group(2))
        invites = [propre(a) for a in artiste.split('_x_') if a not in base]
        if compil:
            t = propre(artiste) + ' - ' + t
        elif invites:
            t += ' (avec ' + ', '.join(invites) + ')'
        sortie.append(t)
    return sortie


def note_image(sous, taille):
    nom, s = sous.rsplit('/', 1)[-1], 0
    if re.search(r'^folder|front|cover|pochette', nom, re.I):
        s += 4
    if re.search(r'albumart.*large', nom, re.I):
        s += 3
    if re.search(r'back|inlay|\bcd\b|inside|small|dos|tray|booklet|disc', nom, re.I):
        s -= 5
    if taille > 1500000:
        s -= 3
    elif taille > 12000:
        s += 1
    return s - 1 if '/' in sous else s


def ordre(sous):
    return re.sub(r'\d+', lambda m: m.group().zfill(6), sous.lower())


def plausible(texte):
    m = re.match(r'\D*((?:19|20)\d\d)', texte)
    return m.group(1) if m and 1920 <= int(m.group(1)) <= time.localtime().tm_year else ''


def annee_mp3(f):
    def nombre(b, bits=8):
        n = 0
        for o in b:
            n = (n << bits) | (o & ((1 << bits) - 1))
        return n
    trouve, h = {}, f.read(10)
    if h[:3] == b'ID3' and len(h) == 10:
        v, fin, pos = h[3], 10 + nombre(h[6:10], 7), 10
        if v >= 3 and h[5] & 0x40:
            e = f.read(4)
            pos += nombre(e, 7) if v == 4 else nombre(e) + 4
        nid, tete = (3, 6) if v == 2 else (4, 10)
        for _ in range(400):
            if pos + tete > fin:
                break
            f.seek(pos)
            t = f.read(tete)
            if len(t) < tete or not re.match(rb'[A-Z0-9 ]+$', t[:nid]):
                break
            taille = nombre(t[3:6]) if v == 2 else nombre(t[4:8], 7 if v == 4 else 8)
            if t[:nid] in (b'TDOR', b'TORY', b'TOR', b'TDRC', b'TYER', b'TYE', b'TDRL'):
                trouve[t[:nid]] = plausible(f.read(min(taille, 64)).replace(b'\0', b'').decode('latin-1'))
            pos += tete + taille
    for k in (b'TDOR', b'TORY', b'TOR', b'TDRC', b'TYER', b'TYE', b'TDRL'):
        if trouve.get(k):
            return trouve[k]
    f.seek(0, 2)
    if f.tell() > 128:
        f.seek(-128, 2)
        t = f.read(128)
        if t[:3] == b'TAG':
            return plausible(t[93:97].decode('latin-1'))
    return ''


def annee_fichier(chemin):
    """Annee inscrite dans un fichier audio, en lecture seule ; vide si elle est absente ou illisible."""
    try:
        with open(chemin, 'rb') as f:
            e = ext(chemin)
            if e == '.mp3':
                return annee_mp3(f)
            blocs = f.read(400000)
            if e in ('.m4a', '.mp4'):
                f.seek(0, 2)
                if f.tell() > 400000:
                    f.seek(-min(400000, f.tell() - 400000), 2)
                    blocs += f.read()
                m = re.search(rb'\xa9day.{4}data.{8}(\d{4})', blocs, re.S)
            elif e in ('.flac', '.ogg', '.opus'):
                m = re.search(rb'(?i)originaldate=(\d{4})', blocs) or re.search(rb'(?i)\b(?:date|year)=(\d{4})', blocs)
            else:
                m = None
            return plausible(m.group(1).decode('ascii')) if m else ''
    except (OSError, ValueError):
        return ''


def lit_annees(racine, albums):
    """Annee la plus frequente parmi quelques titres de chaque album. Seuls les albums nouveaux ou modifies sont lus."""
    chemin = os.path.join(ICI, 'annees.json')
    cache, neuf = {}, {}
    if os.path.exists(chemin):
        with open(chemin, encoding='utf-8') as f:
            cache = json.load(f)
    for cle, a in albums.items():
        if a['c'] == '04' or a['t'] == ISOLES:
            continue
        sous = sorted(s for s, _ in a['x'])
        empreinte = zlib.crc32('\n'.join(sous).encode('utf-8'))
        if cle in cache and cache[cle][0] == empreinte:
            neuf[cle] = cache[cle]
            continue
        pas = max(1, len(sous) // 6)
        lues = [y for y in (annee_fichier('/'.join((racine, cle, s))) for s in sous[::pas][:6]) if y]
        y, n = collections.Counter(lues).most_common(1)[0] if lues else ('', 0)
        neuf[cle] = [empreinte, y if n * 2 > len(lues) else '']
    with open(chemin + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(neuf, f, ensure_ascii=False)
    os.replace(chemin + '.tmp', chemin)
    return {k: v[1] for k, v in neuf.items()}



def erreur_lecture(e):
    raise e


def releve(racine):
    """Lit les dossiers de musique. Toute erreur de lecture arrete le script : rien n'est alors remplace."""
    albums, images, illisibles, ignores = {}, {}, 0, 0
    tous = sorted(d for d in os.listdir(racine) if os.path.isdir(os.path.join(racine, d)))
    voulu = reglages()['albums']
    if voulu and voulu not in tous:
        raise RuntimeError('le dossier d\'albums "%s" est introuvable dans %s' % (voulu, racine))
    for rubrique in (d for d in tous if categorie(d)):
        for dossier, sous_dossiers, fichiers in os.walk(os.path.join(racine, rubrique), onerror=erreur_lecture):
            sous_dossiers[:] = sorted(d for d in sous_dossiers if d not in ('@eaDir', '#recycle'))
            base = os.path.relpath(dossier, racine).split(os.sep)
            for nom in sorted(fichiers):
                e = ext(nom)
                if e in ILLISIBLE:
                    illisibles += 1
                    continue
                if (e not in AUDIO and e not in IMAGE) or nom.startswith('._'):
                    continue
                p = base + [nom]
                try:
                    '/'.join(p).encode('utf-8')
                except UnicodeEncodeError:
                    ignores += 1
                    continue
                c = classe(p)
                if not c:
                    if e in AUDIO:
                        ignores += 1
                    continue
                cat, artiste, album, prof = c
                cle, sous = '/'.join(p[:prof]), '/'.join(p[prof:])
                if e in IMAGE:
                    taille = os.path.getsize(os.path.join(dossier, nom))
                    if taille >= 4000:
                        images.setdefault(cle, {})[sous] = note_image(sous, taille)
                    continue
                a = albums.setdefault(cle, {'c': cat, 'a': artiste, 't': album, 'x': []})
                a['x'].append((sous, titre(nom, artiste)))
    return albums, images, illisibles, ignores


def pochette(racine, a, images, ancienne):
    """Image du dossier d'abord, sinon la pochette deja trouvee en ligne."""
    if a['c'] != '04' and a['t'] != ISOLES and images:
        mieux = max(sorted(images), key=lambda s: images[s])
        if ancienne in images and images[ancienne] >= images[mieux]:
            return ancienne
        return mieux
    if ancienne.startswith('/Jukebox/pochettes/') and os.path.isfile(os.path.join(ICI, ancienne[len('/Jukebox/'):])):
        return ancienne
    return ''


def noms(sous):
    return frozenset(s.rsplit('/', 1)[-1] for s in sous)


def lit_genres(racine, albums, avant):
    """Genres pour le DJ. En cas de probleme, garde ceux de la liste precedente."""
    try:
        import genres_albums
        return genres_albums.lit_genres(racine, albums)
    except Exception as e:
        journal('ERREUR de lecture des genres : %s' % e)
        return {x[5]: x[9] for x in avant if len(x) > 9}


def construit(racine, albums, images, avant, annees, genres):
    connus = {e[5]: e for e in avant}
    # Un album deplace ou renomme garde sa date d'ajout et sa pochette trouvee en ligne
    partis = {noms(e[6]): e for e in avant if e[5] not in albums and len(e[6]) >= 3}
    jour = time.strftime('%Y-%m-%d')
    cles = [e[5] for e in avant if e[5] in albums] + sorted((k for k in albums if k not in connus), key=ordre)
    sortie = []
    for cle in cles:
        a, vieux = albums[cle], connus.get(cle)
        source = vieux or partis.get(noms(s for s, _ in a['x']))
        image = pochette(racine, a, images.get(cle, {}), (source[7] or '') if source else '')
        annee, nom, ajout = '', a['t'], ''
        m = re.match(r'((?:19|20)\d\d) - (.+)$', nom)
        if m:
            annee, nom = m.group(1), m.group(2)
        if a['c'] != '04' and a['t'] != ISOLES:
            if not annee:
                m = re.search(r'[(\[]((?:19|20)\d\d)[)\]]', nom)
                annee = (plausible(m.group(1)) if m else '') or annees.get(cle, '')
            if source:
                ajout = source[8]
            elif avant:
                ajout = jour
        if vieux and set(vieux[6]) == {s for s, _ in a['x']}:
            sortie.append([a['c'], a['a'], nom, annee, titres_codes(vieux[6], not a['a']) or vieux[4], vieux[5], vieux[6], image, ajout, genres.get(cle, '')])
            continue
        x = sorted(a['x'], key=lambda v: ordre(v[0]))
        fichiers = [s for s, _ in x]
        sortie.append([a['c'], a['a'], nom, annee, titres_codes(fichiers, not a['a']) or [t for _, t in x], cle, fichiers, image, ajout,
                       genres.get(cle, '')])
    return sortie


def ecrit(chemin, liste):
    temp = chemin + '.tmp'
    with open(temp, 'w', encoding='utf-8') as f:
        f.write(PREFIXE + json.dumps(liste, ensure_ascii=False, separators=(',', ':')) + ';')
        f.flush()
        os.fsync(f.fileno())
    with open(temp, encoding='utf-8') as f:
        if len(json.loads(f.read()[len(PREFIXE):-1])) != len(liste):
            raise RuntimeError('fichier mal ecrit')
    os.replace(temp, chemin)


def main():
    debut = time.time()
    racine = reglages()['musique']
    cible, brut, avant = os.path.join(ICI, 'donnees.js'), '', []
    if os.path.exists(cible):  # absent au tout premier passage
        with open(cible, encoding='utf-8') as f:
            brut = f.read()
        avant = json.loads(brut.strip()[len(PREFIXE):].rstrip(';'))

    albums, images, illisibles, ignores = releve(racine)
    if not albums:
        raise RuntimeError('aucun morceau trouve dans %s : verifie le nom du dossier partage et des dossiers donnes a l\'installation' % racine)
    liste = construit(racine, albums, images, avant, lit_annees(racine, albums), lit_genres(racine, albums, avant))
    n0, n1 = sum(len(e[6]) for e in avant), sum(len(e[6]) for e in liste)
    k0, k1 = {e[5] for e in avant}, {e[5] for e in liste}
    bilan = '%d albums, %d titres (%+d titres), %d s' % (len(liste), n1, n1 - n0, time.time() - debut)
    if ignores:
        bilan += ', %d morceaux ignores (nom illisible ou pas dans un dossier d\'artiste)' % ignores
    if illisibles:
        bilan += ', %d fichiers wma/aiff/mpc non pris en charge' % illisibles
    if n1 < n0 * SEUIL:
        raise RuntimeError('trop de titres manquants (%d au lieu de %d). Si c\'est voulu, desinstalle puis reinstalle le paquet' % (n1, n0))
    if liste == avant:
        journal('Rien de nouveau : ' + bilan)
        return
    if brut:
        with open(os.path.join(ICI, 'donnees_precedent.js'), 'w', encoding='utf-8') as f:
            f.write(brut)
    ecrit(cible, liste)
    journal(('Liste mise a jour : ' if avant else 'Liste creee : ') + bilan)
    for k in sorted(k1 - k0)[:50] if avant else []:
        journal('  + ' + k)
    for k in sorted(k0 - k1)[:50]:
        journal('  - ' + k)


if __name__ == '__main__':
    os.umask(0o022)
    try:
        main()
    except Exception as e:
        journal('ERREUR, liste non modifiee : %s' % e)
        sys.exit(1)
