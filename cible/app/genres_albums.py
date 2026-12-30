# -*- coding: utf-8 -*-
"""Genre musical inscrit dans les fichiers, pour le DJ du jukebox. Lecture seule ; resultats gardes dans genres.json."""
import collections
import json
import os
import re
import zlib

import maj_jukebox as maj

# Numeros de genre de l'ancien format MP3 (0 = Blues sert souvent de valeur par defaut : il est ignore plus bas)
LISTE = ('Blues|Classic Rock|Country|Dance|Disco|Funk|Grunge|Hip-Hop|Jazz|Metal|New Age|Oldies|Other|Pop|R&B|Rap|Reggae|Rock|Techno|'
         'Industrial|Alternative|Ska|Death Metal|Pranks|Soundtrack|Euro-Techno|Ambient|Trip-Hop|Vocal|Jazz+Funk|Fusion|Trance|Classical|'
         'Instrumental|Acid|House|Game|Sound Clip|Gospel|Noise|Alternative Rock|Bass|Soul|Punk|Space|Meditative|Instrumental Pop|'
         'Instrumental Rock|Ethnic|Gothic|Darkwave|Techno-Industrial|Electronic|Pop-Folk|Eurodance|Dream|Southern Rock|Comedy|Cult|Gangsta|'
         'Top 40|Christian Rap|Pop/Funk|Jungle|Native US|Cabaret|New Wave|Psychedelic|Rave|Showtunes|Trailer|Lo-Fi|Tribal|Acid Punk|'
         'Acid Jazz|Polka|Retro|Musical|Rock & Roll|Hard Rock|Folk|Folk-Rock|National Folk|Swing|Fast Fusion|Bebop|Latin|Revival|Celtic|'
         'Bluegrass|Avantgarde|Gothic Rock|Progressive Rock|Psychedelic Rock|Symphonic Rock|Slow Rock|Big Band|Chorus|Easy Listening|'
         'Acoustic|Humour|Speech|Chanson|Opera|Chamber Music|Sonata|Symphony|Booty Bass|Primus|Porn Groove|Satire|Slow Jam|Club|Tango|'
         'Samba|Folklore|Ballad|Power Ballad|Rhythmic Soul|Freestyle|Duet|Punk Rock|Drum Solo|A Cappella|Euro-House|Dance Hall|Goa|'
         'Drum & Bass|Club-House|Hardcore|Terror|Indie|BritPop|Negerpunk|Polsk Punk|Beat|Christian Gangsta Rap|Heavy Metal|Black Metal|'
         'Crossover|Contemporary Christian|Christian Rock|Merengue|Salsa|Thrash Metal|Anime|JPop|Synthpop').split('|')
VIDES = {'', 'other', 'unknown', 'genre', 'misc', 'autre', 'autres', 'inconnu', 'none', 'default', 'divers', 'various', 'soundtrack', 'music'}


def nombre(b, bits=8):
    n = 0
    for o in b:
        n = (n << bits) | (o & ((1 << bits) - 1))
    return n


def texte_id3(b):
    if not b:
        return ''
    codage = {0: 'cp1252', 1: 'utf-16', 2: 'utf-16-be', 3: 'utf-8'}.get(b[0])
    if codage is None:
        return ''
    t = b[1:]
    if codage.startswith('utf-16'):
        t = t[:len(t) // 2 * 2]
        if codage == 'utf-16' and t[:2] not in (b'\xff\xfe', b'\xfe\xff'):
            codage = 'utf-16-le'
    t = t.decode(codage, 'replace').lstrip('\ufeff')
    return t.split('\0')[0].strip()


def nom(t):
    """Nom du genre a partir de "Rap", "(15)", "15" ou "(15)Rap"."""
    t = t.strip()
    m = re.match(r'\(?(\d{1,3})\)?\s*(.*)$', t)
    if m:
        if m.group(2):
            t = m.group(2)
        else:
            n = int(m.group(1))
            t = LISTE[n] if 0 < n < len(LISTE) else ''
    t = re.sub(r'\s+', ' ', t)[:60]
    return '' if t.lower() in VIDES else t


def mp3(f):
    f.seek(0)
    h = f.read(10)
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
            if t[:nid] in (b'TCON', b'TCO'):
                b = f.read(min(taille, 400))
                if h[5] & 0x80 or (v == 4 and t[9] & 2):
                    b = b.replace(b'\xff\0', b'\xff')
                return nom(texte_id3(b))
            pos += tete + taille
    f.seek(0, 2)
    if f.tell() > 128:
        f.seek(-128, 2)
        t = f.read(128)
        if t[:3] == b'TAG':
            return nom(str(t[127]))
    return ''


def genre_fichier(chemin):
    try:
        with open(chemin, 'rb') as f:
            e = maj.ext(chemin)
            if e == '.mp3':
                return mp3(f)
            b = f.read(400000)
            if e in ('.flac', '.ogg', '.opus'):
                m = re.search(rb'(?i)\bgenre=([^\0-\x1f]{1,60})', b)
                return nom(m.group(1).decode('utf-8', 'ignore')) if m else ''
            if e in ('.m4a', '.mp4'):
                f.seek(0, 2)
                if f.tell() > 400000:
                    f.seek(-min(400000, f.tell() - 400000), 2)
                    b += f.read()
                m = re.search(rb'\xa9gen(.{4})data.{8}', b, re.S)
                if m:
                    return nom(b[m.end():m.end() + max(0, min(nombre(m.group(1)) - 16, 200))].decode('utf-8', 'ignore'))
                m = re.search(rb'gnre.{4}data.{8}(..)', b, re.S)
                return nom(str(nombre(m.group(1)) - 1)) if m else ''
    except (OSError, ValueError, IndexError):
        pass
    return ''


def lit_genres(racine, albums):
    """Genre le plus frequent de chaque album ; seuls les albums nouveaux ou modifies sont lus."""
    chemin = os.path.join(maj.ICI, 'genres.json')
    cache, neuf = {}, {}
    if os.path.exists(chemin):
        with open(chemin, encoding='utf-8') as f:
            cache = json.load(f)
    for cle, a in albums.items():
        if a['c'] == '04':
            continue
        sous = sorted(s for s, _ in a['x'])
        empreinte = zlib.crc32('\n'.join(sous).encode('utf-8'))
        if cle in cache and cache[cle][0] == empreinte:
            neuf[cle] = cache[cle]
            continue
        pas = max(1, len(sous) // 5)
        lus = [g for g in (genre_fichier('/'.join((racine, cle, s))) for s in sous[::pas][:5]) if g]
        neuf[cle] = [empreinte, collections.Counter(lus).most_common(1)[0][0] if lus else '']
    with open(chemin + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(neuf, f, ensure_ascii=False)
    os.replace(chemin + '.tmp', chemin)
    return {k: v[1] for k, v in neuf.items()}
