# -*- coding: utf-8 -*-
"""Fabrique le paquet Synology (.spk) a partir de ce dossier. Usage : python3 fabrique.py [dossier de sortie]"""
import hashlib
import io
import os
import re
import sys
import tarfile
import time

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = sys.argv[1] if len(sys.argv) > 1 else ICI


def ajoute(t, nom, donnees=None, mode=0o644):
    i = tarfile.TarInfo(nom)
    i.mtime, i.uname, i.gname = int(time.time()), 'root', 'root'
    if donnees is None:
        i.type, i.mode = tarfile.DIRTYPE, 0o755
        t.addfile(i)
    else:
        i.size, i.mode = len(donnees), mode
        t.addfile(i, io.BytesIO(donnees))


def dossier(t, base, prefixe=''):
    """Ajoute un dossier dans un ordre fixe ; les scripts seuls sont executables."""
    for nom in sorted(os.listdir(base)):
        if nom == '__pycache__' or nom.endswith('.pyc'):
            continue
        chemin, dans = os.path.join(base, nom), prefixe + nom
        if os.path.isdir(chemin):
            ajoute(t, dans)
            dossier(t, chemin, dans + '/')
        else:
            with open(chemin, 'rb') as f:
                b = f.read()
            if not nom.lower().endswith(('.png', '.woff2')):
                b = b.replace(b'\r\n', b'\n')
            ajoute(t, dans, b, 0o755 if prefixe == 'scripts/' else 0o644)


z = io.BytesIO()
with tarfile.open(fileobj=z, mode='w:gz', format=tarfile.GNU_FORMAT) as t:
    dossier(t, os.path.join(ICI, 'cible'))
contenu = z.getvalue()
with open(os.path.join(ICI, 'INFO'), encoding='utf-8') as f:
    info = f.read().replace('\r\n', '\n').rstrip('\n') + '\nchecksum="%s"\n' % hashlib.md5(contenu).hexdigest()
version = re.search(r'^version="(.+)"$', info, re.M).group(1)
nom = os.path.join(SORTIE, 'DJukebox-%s.spk' % version)
with tarfile.open(nom, 'w', format=tarfile.GNU_FORMAT) as t:
    ajoute(t, 'INFO', info.encode('utf-8'))
    ajoute(t, 'package.tgz', contenu)
    for d in ('scripts', 'conf', 'WIZARD_UIFILES'):
        ajoute(t, d)
        dossier(t, os.path.join(ICI, d), d + '/')
    for f in ('LICENSE', 'PACKAGE_ICON.PNG', 'PACKAGE_ICON_256.PNG'):
        with open(os.path.join(ICI, f), 'rb') as g:
            ajoute(t, f, g.read())
print(nom)
