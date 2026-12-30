# -*- coding: utf-8 -*-
"""Telecommande : fait passer les ordres des telephones au jukebox, et ce que joue le jukebox aux telephones.

Tout reste en memoire, aucun fichier n'est lu ni ecrit. Adresses, sous /Jukebox/tele/ :

GET  ici                                       un jukebox est-il ouvert ?
GET  ecoute?role=jukebox|telecommande&id=...   flux d'evenements : etat, ordre, presence, remplace
POST prends?id=...                             cet appareil devient le jukebox
POST etat?id=...                               le jukebox dit ce qu'il joue
POST ordre                                     un telephone envoie un ordre au jukebox
"""
import json
import queue
import re
import select
import socket
import threading
import time
import urllib.parse

MAX = 1024 * 1024  # taille d'un ordre
APPAREILS = 60
JSON = 'application/json; charset=utf-8'
verrou = threading.Lock()


class Salon:
    ecoutes = {}  # file de messages d'un appareil -> (role, id)
    dernier, publie = {}, 0.0  # dernier etat donne par le jukebox, et quand
    titulaire = ''  # appareil choisi comme jukebox


def bloc(genre, objet):
    return ('event: %s\ndata: %s\n\n' % (genre, json.dumps(objet))).encode()


# Les fonctions suivantes sont a appeler avec le verrou
def envoie(role, message):
    """Rend le nombre d'appareils servis. Un appareil qui ne lit plus rien est oublie."""
    n = 0
    for f, (r, _) in list(Salon.ecoutes.items()):
        if r == role:
            try:
                f.put_nowait(message)
                n += 1
            except queue.Full:
                Salon.ecoutes.pop(f)
    return n


def ferme(f, message):
    """Dernier message, puis fin du flux."""
    Salon.ecoutes.pop(f, None)
    for m in (message, None):
        try:
            f.put_nowait(m)
        except queue.Full:
            pass


def libere(ident):
    """Un seul jukebox a la fois : les autres apprennent qui prend la place."""
    for f, (r, _) in list(Salon.ecoutes.items()):
        if r == 'jukebox':
            ferme(f, bloc('remplace', {'id': ident}))


def present():
    return any(r == 'jukebox' for r, _ in Salon.ecoutes.values())


def inscrit(f, role, ident):
    if len(Salon.ecoutes) >= APPAREILS:
        return False
    if role == 'telecommande':
        Salon.ecoutes[f] = (role, ident)
        f.put(bloc('presence', {'la': present()}))
        f.put(bloc('etat', dict(Salon.dernier, age=round(time.time() - Salon.publie, 1))))
        return True
    Salon.titulaire = Salon.titulaire or ident
    if ident != Salon.titulaire:  # un autre appareil a ete choisi pendant que celui-ci etait en veille
        ferme(f, bloc('remplace', {'id': Salon.titulaire}))
        return True
    libere(ident)
    Salon.ecoutes[f] = (role, ident)
    envoie('telecommande', bloc('presence', {'la': True}))
    return True


def traite(nom, ident, objet):
    if nom == 'ordre':
        return 200 if envoie('jukebox', bloc('ordre', objet)) else 409
    if nom == 'etat':
        if ('jukebox', ident) not in Salon.ecoutes.values():
            return 409
        Salon.dernier, Salon.publie = objet, time.time()
        envoie('telecommande', bloc('etat', objet))
        return 200
    if nom == 'prends' and ident:
        Salon.titulaire = ident
        libere(ident)
        return 200
    return 404


def demande(h):
    """Role et identifiant donnes dans l'adresse."""
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(h.path).query)
    ident = q.get('id', [''])[0]
    return q.get('role', [''])[0], ident if re.match(r'[a-z0-9]{6,40}\Z', ident) else ''


def get(h, nom):
    if nom == 'ici':
        with verrou:
            la = present()
        return h.simple(200, json.dumps({'jukebox': la}).encode(), JSON, Cache_Control='no-store')
    role, ident = demande(h)
    origine = h.headers.get('Origin')  # absent quand la demande vient de la page elle-meme
    if h.command != 'GET' or nom != 'ecoute' or role not in ('jukebox', 'telecommande') or not ident \
            or origine and urllib.parse.urlsplit(origine).netloc != h.headers.get('Host'):
        return h.simple(404, b'404')
    f = queue.Queue(200)
    with verrou:
        place = inscrit(f, role, ident)
    if not place:
        return h.simple(503, b'503')
    try:
        flux(h, f)
    except OSError:  # l'appareil est parti
        pass
    finally:
        with verrou:
            if Salon.ecoutes.pop(f, None) and role == 'jukebox':
                envoie('telecommande', bloc('presence', {'la': False}))


def flux(h, f):
    h.close_connection = True
    h.connection.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    if hasattr(socket, 'TCP_USER_TIMEOUT'):  # un appareil parti sans prevenir est oublie en 20 s
        h.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT, 20000)
    h.send_response(200)
    for k, v in (('Content-Type', 'text/event-stream'), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                 ('X-Accel-Buffering', 'no'), ('Connection', 'close')):
        h.send_header(k, v)
    h.end_headers()
    h.wfile.write(b'retry: 2000\n\n')
    signe = time.monotonic()
    while True:
        try:
            m = f.get(timeout=1)
        except queue.Empty:
            with verrou:
                if f not in Salon.ecoutes:
                    return
            if select.select([h.connection], [], [], 0)[0] and not h.connection.recv(1024):
                return  # page fermee
            if time.monotonic() - signe < 10:
                continue
            m = b': la\n\n'
        if m is None:
            return
        h.wfile.write(m)
        signe = time.monotonic()


def post(h, nom):
    """L'en-tete X-Jukebox est deja verifie par le serveur : un autre site web ne peut pas donner d'ordre."""
    try:
        n = int(h.headers.get('Content-Length', ''))
    except ValueError:
        return h.simple(411, b'411')
    if not 0 < n <= MAX:
        return h.simple(413, b'413')
    try:
        objet = json.loads(h.rfile.read(n).decode('utf-8'))
    except ValueError:
        objet = None
    if not isinstance(objet, dict):
        return h.simple(400, b'400')
    with verrou:
        code = traite(nom, demande(h)[1], objet)
    h.simple(code, b'{}', JSON)
