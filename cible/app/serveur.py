# -*- coding: utf-8 -*-
"""Petit serveur du jukebox pour le paquet Synology.

- N'envoie que la page du jukebox et les fichiers presents dans la liste des albums.
- Repond seulement aux appareils du reseau local ou d'un VPN : une adresse venant d'Internet est refusee.
- Ne modifie jamais la musique : le paquet n'a qu'un droit de lecture sur le dossier partage.
- Relit la musique au demarrage, chaque nuit a 4 h, et quand on touche "Actualiser".
- Fait passer les ordres des telephones a la tablette (telecommande.py).
- Si c'est choisi a l'installation, cherche ensuite sur Deezer les pochettes manquantes.
"""
import glob
import gzip
import http.server
import ipaddress
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse

import telecommande

APP = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(os.path.dirname(APP), 'page')
DONNEES = os.environ['JUKEBOX_DONNEES']
PORT = int(os.environ.get('JUKEBOX_PORT', '8091'))
LISTE = os.path.join(DONNEES, 'donnees.js')
REGLAGES = os.path.join(DONNEES, 'reglages.json')
HEURE = 4
FIXES = {'': 'index.html', 'index.html': 'index.html', 'styles.js': 'styles.js', 'manifest.json': 'manifest.json',
         'icone-192.png': 'icone-192.png', 'icone-512.png': 'icone-512.png',
         'pochette-vivante.css': 'pochette-vivante.css', 'pochette-vivante.js': 'pochette-vivante.js', 'outfit.woff2': 'outfit.woff2',
         'dj-ambiances.css': 'dj-ambiances.css', 'dj-ambiances.js': 'dj-ambiances.js'}
TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.woff2': 'font/woff2', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
         '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.mp4': 'audio/mp4',
         '.aac': 'audio/aac', '.flac': 'audio/flac', '.ogg': 'audio/ogg', '.opus': 'audio/ogg', '.wav': 'audio/wav'}
TAILSCALE = ipaddress.ip_network('100.64.0.0/10')


class Etat:
    racine = ''
    permis = frozenset()
    liste = liste_gz = b''
    version = ''
    albums = 0
    encours = False
    erreur = ''
    fin = ''


reveil = threading.Event()


def locale(texte):
    """Vrai pour une adresse du reseau local, du NAS lui-meme ou de Tailscale."""
    try:
        a = ipaddress.ip_address(texte.strip().strip('[]').split('%')[0])
    except ValueError:
        return False
    a = getattr(a, 'ipv4_mapped', None) or a
    return a.is_private or a.is_loopback or a.is_link_local or (a.version == 4 and a in TAILSCALE)


def charge():
    """Met en memoire la liste des albums et les seuls fichiers que le serveur a le droit d'envoyer."""
    try:
        with open(LISTE, 'rb') as f:
            brut = f.read()
        albums = json.loads(brut.decode('utf-8').strip()[len('window.BIBLIO='):].rstrip(';'))
    except FileNotFoundError:
        return
    Etat.permis = frozenset(e[5] + '/' + f for e in albums for f in e[6] + ([e[7]] if e[7] else []))
    Etat.liste, Etat.liste_gz = brut, gzip.compress(brut, 5)
    Etat.albums, Etat.version = len(albums), '%x-%x' % (int(os.path.getmtime(LISTE) * 1000), len(brut))


def trouve_musique():
    """Ecrit dans les reglages l'emplacement reel du dossier partage choisi a l'installation."""
    with open(REGLAGES, encoding='utf-8') as f:
        r = json.load(f)
    with open(os.path.join(DONNEES, 'partage.txt'), encoding='utf-8') as f:
        partage = f.read().strip()
    lien = os.path.join('/var/packages', os.environ.get('SYNOPKG_PKGNAME', 'jukeboxsalon'), 'shares', partage)
    pistes = [lien] + sorted(glob.glob('/volume*/' + glob.escape(partage)))
    r['musique'] = next((os.path.realpath(p) for p in pistes if os.path.isdir(p)), '')
    if not r['musique']:
        raise RuntimeError('le dossier partage "%s" est introuvable' % partage)
    with open(REGLAGES + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    os.replace(REGLAGES + '.tmp', REGLAGES)
    Etat.racine = r['musique']


def actualise():
    """Relit la musique dans un programme separe, en priorite basse."""
    Etat.encours = True
    try:
        trouve_musique()
        p = subprocess.run([sys.executable, os.path.join(APP, 'maj_jukebox.py')], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           preexec_fn=lambda: os.nice(10))
        texte = p.stdout.decode('utf-8', 'replace').strip()
        print(texte, flush=True)
        Etat.erreur = '' if not p.returncode else re.sub(r'^.*?ERREUR, liste non modifiee : ', '', (texte.splitlines() or ['arret inattendu'])[-1])
        charge()
    except Exception as e:
        Etat.erreur = str(e)
        print('ERREUR :', e, flush=True)
    Etat.fin = time.strftime('%d/%m/%Y à %H:%M')
    Etat.encours = False


def cherche_pochettes():
    """Complete les pochettes dans un programme separe, arrete des qu'une nouvelle lecture est demandee."""
    try:
        with open(REGLAGES, encoding='utf-8') as f:
            if json.load(f).get('pochettes_en_ligne') is not True:
                return
        p = subprocess.Popen([sys.executable, os.path.join(APP, 'pochettes_web.py')], preexec_fn=lambda: os.nice(10))
        while p.poll() is None:
            if reveil.wait(1):
                p.terminate()
                p.wait()
        charge()
    except Exception as e:
        print('ERREUR de recherche des pochettes :', e, flush=True)


def rythme():
    while True:
        reveil.clear()
        actualise()
        if not Etat.erreur:
            cherche_pochettes()
        t = time.localtime()
        suite = time.mktime((t.tm_year, t.tm_mon, t.tm_mday + (t.tm_hour >= HEURE), HEURE, 0, 0, 0, 0, -1))
        reveil.wait(max(60, suite - time.time()))


class Reponse(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version, sys_version = 'Jukebox', ''
    timeout = 120  # une tablette qui ne lit plus libere la connexion ; elle en rouvre une en reprenant

    def log_message(self, *a):
        pass

    def simple(self, code, corps=b'', genre='text/plain; charset=utf-8', **entetes):
        self.send_response(code)
        self.send_header('Content-Type', genre)
        self.send_header('Content-Length', str(len(corps)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        for k, v in entetes.items():
            self.send_header(k.replace('_', '-'), v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(corps)

    def autorise(self):
        relais = [x for k in ('X-Forwarded-For', 'X-Real-IP') for v in self.headers.get_all(k, []) for x in v.split(',')]
        if locale(self.client_address[0]) and all(locale(x) for x in relais):
            return True
        self.close_connection = True
        self.simple(403, "Le jukebox ne répond qu'aux appareils de la maison ou d'un VPN.".encode('utf-8'))
        return False

    def do_POST(self):
        if not self.autorise():
            return
        self.close_connection = True
        # L'en-tete maison empeche un autre site web de declencher la lecture ou de donner un ordre
        if self.headers.get('X-Jukebox') != '1':
            return self.simple(404, b'404')
        chemin = self.path.split('?', 1)[0]
        if chemin.startswith('/Jukebox/tele/'):
            return telecommande.post(self, chemin[len('/Jukebox/tele/'):])
        if chemin != '/Jukebox/actualiser':
            return self.simple(404, b'404')
        if not Etat.encours:
            Etat.encours = True
            reveil.set()
        self.simple(200, b'{}', TYPES['.json'])

    def do_GET(self):
        if not self.autorise():
            return
        try:
            chemin = urllib.parse.unquote(self.path.split('?', 1)[0], errors='strict')
        except UnicodeDecodeError:
            return self.simple(404, b'404')
        if chemin in ('/', '/Jukebox', '/jukebox', '/jukebox/'):
            return self.simple(302, Location='/Jukebox/')
        if chemin.startswith('/Jukebox/'):
            return self.page(chemin[len('/Jukebox/'):])
        if chemin[1:] not in Etat.permis:
            return self.simple(404, b'404')
        vrai = os.path.realpath(os.path.join(Etat.racine, chemin[1:]))
        if not vrai.startswith(Etat.racine + os.sep):
            return self.simple(404, b'404')
        self.fichier(vrai)

    do_HEAD = do_GET

    def page(self, nom):
        if nom.startswith('tele/'):
            return telecommande.get(self, nom[len('tele/'):])
        if nom == 'etat.json':
            e = {'encours': Etat.encours, 'erreur': Etat.erreur, 'fin': Etat.fin, 'albums': Etat.albums, 'version': Etat.version}
            return self.simple(200, json.dumps(e).encode('utf-8'), TYPES['.json'], Cache_Control='no-store')
        if nom == 'donnees.js':
            if not Etat.liste:
                return self.simple(404, b'404', Cache_Control='no-store')
            marque = '"%s"' % Etat.version
            if self.headers.get('If-None-Match') == marque:
                self.send_response(304)
                self.send_header('ETag', marque)
                return self.end_headers()
            plus = {'ETag': marque, 'Cache_Control': 'no-cache', 'Vary': 'Accept-Encoding'}
            if 'gzip' in self.headers.get('Accept-Encoding', ''):
                return self.simple(200, Etat.liste_gz, TYPES['.js'], Content_Encoding='gzip', **plus)
            return self.simple(200, Etat.liste, TYPES['.js'], **plus)
        if re.match(r'pochettes/d\d+\.jpg\Z', nom):
            return self.fichier(os.path.join(DONNEES, nom))
        if nom not in FIXES:
            return self.simple(404, b'404')
        with open(os.path.join(PAGE, FIXES[nom]), 'rb') as f:
            self.simple(200, f.read(), TYPES[os.path.splitext(FIXES[nom])[1]], Cache_Control='no-cache')

    def fichier(self, chemin):
        """Envoie un morceau ou une pochette, en entier ou a partir d'un endroit precis (avance rapide)."""
        genre = TYPES.get(os.path.splitext(chemin)[1].lower(), 'application/octet-stream')
        try:
            f = open(chemin, 'rb')
        except OSError:
            return self.simple(404, b'404')
        with f:
            n = os.fstat(f.fileno()).st_size
            debut, fin, code = 0, n - 1, 200
            m = re.match(r'bytes=(\d*)-(\d*)$', self.headers.get('Range', ''))
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    debut, fin = int(m.group(1)), min(int(m.group(2) or n - 1), n - 1)
                else:
                    debut = max(0, n - int(m.group(2)))
                if debut > fin:
                    return self.simple(416, Content_Range='bytes */%d' % n)
                code = 206
            reste = fin - debut + 1
            self.send_response(code)
            self.send_header('Content-Type', genre)
            self.send_header('Content-Length', str(reste))
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Cache-Control', 'max-age=86400' if genre.startswith('image') else 'no-cache')
            if code == 206:
                self.send_header('Content-Range', 'bytes %d-%d/%d' % (debut, fin, n))
            self.end_headers()
            if self.command == 'HEAD':
                return
            f.seek(debut)
            while reste > 0:
                b = f.read(min(262144, reste))
                if not b:  # fichier raccourci pendant l'envoi
                    self.close_connection = True
                    return
                self.wfile.write(b)
                reste -= len(b)


class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, demande, adresse):
        e = sys.exc_info()[1]
        if not isinstance(e, OSError):  # une connexion coupee par la tablette est normale
            print('ERREUR de reponse : %r' % e, flush=True)


if __name__ == '__main__':
    os.umask(0o022)
    try:
        charge()
        trouve_musique()
    except Exception as e:
        Etat.erreur = str(e)
    s = Serveur(('0.0.0.0', PORT), Reponse)
    print(time.strftime('%Y-%m-%d %H:%M:%S'), ' Jukebox ouvert sur le port', PORT, flush=True)
    threading.Thread(target=rythme, daemon=True).start()
    s.serve_forever()
