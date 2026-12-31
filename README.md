# DJukebox

**Le jukebox du salon pour NAS Synology.** Le projet s'appelait « Jukebox du salon » jusqu'à la version 1.4.0.

Un jukebox pour écouter la musique de ton NAS Synology sur une tablette ou un téléphone. La tablette reste dans le salon et les invités choisissent les titres suivants.

[![Présentation animée de la version 1.5](captures/presentation.webp)](../../releases/latest)

![L'accueil du jukebox sur une tablette](captures/accueil.jpg)

- **File d'attente :** chacun ajoute, déplace ou retire des titres.
- **Télécommande :** les téléphones commandent la tablette, avec la même file d'attente pour tout le monde et le réglage du volume.
- **Invités :** ils scannent un QR code sur la tablette et ajoutent leurs titres, sans pouvoir couper la musique.
- **DJ virtuel :** tu choisis une ambiance et il enchaîne les morceaux en fondu. Tu vois le titre suivant et tu peux en demander un autre. Les titres demandés par les invités passent en premier.
- **Pochette vivante :** le fond et les couleurs suivent la pochette du morceau. En lecture, un vinyle sort de sa pochette ; tu peux préférer un CD ou la pochette seule.
- **Classement :** par artiste, par année ou par date d'ajout, avec recherche et favoris.
- **Rien à préparer :** le paquet lit tes dossiers et fait la liste tout seul.

### Les invités choisissent la musique

Ils scannent le QR code affiché sur la tablette, puis ajoutent leurs titres depuis leur téléphone.

<p>
  <img src="captures/invites.jpg" alt="Le QR code des invités sur la tablette" width="72%">
  <img src="captures/telephone.jpg" alt="Un album ouvert sur le téléphone d'un invité" width="22.5%">
</p>

### Le DJ virtuel

Touche une ambiance pour lancer la musique. Tu peux modifier celles qui sont proposées ou créer les tiennes, avec les styles et les années que tu veux.

![Les ambiances du DJ virtuel](captures/ambiances.jpg)

Le DJ a ensuite deux platines : le morceau en cours à gauche, le suivant à droite. Glisse le curseur du bas vers la droite, ou touche **Enchaîner**, pour passer au suivant en fondu. Les mêmes commandes sont sur le téléphone.

<p>
  <img src="captures/dj-virtuel.jpg" alt="Les deux platines du DJ virtuel sur la tablette" width="72%">
  <img src="captures/telephone-cabine.jpg" alt="Les deux platines du DJ virtuel sur un téléphone" width="22.5%">
</p>

### Le vinyle pendant la lecture

![Le vinyle pendant la lecture](captures/vinyle.jpg)

*Les artistes, les albums et les pochettes de ces images sont inventés.*

## Ce qu'il faut

- Un NAS Synology avec DSM 7. Le paquet ne s'installe pas sur un PC.
- De la musique en MP3, M4A, FLAC, OGG ou WAV dans un dossier partagé. Les fichiers WMA, AIFF et MPC ne sont pas affichés.

Le jukebox reconnaît le rangement Artiste / Album / Titres et les dossiers nommés Albums, Compilations, « 01 - Albums », etc. Les tuiles « Envie de quoi ? » de l'accueil apparaissent si tu as un dossier **Titres par style**, avec un sous-dossier par style.

## Installer

1. Télécharge le fichier `.spk` de la [dernière version](../../releases/latest).
2. Dans DSM, ouvre **Centre de paquets**, puis **Installation manuelle**, et choisis ce fichier.
3. DSM prévient que l'éditeur n'est pas vérifié par Synology. C'est normal pour un paquet distribué hors de son catalogue. Le code est ici si tu veux le lire avant de continuer.
4. Indique le nom de ton dossier de musique, puis valide.
5. Ouvre **DJukebox** dans le menu de DSM. La première lecture prend quelques minutes : environ 4 minutes pour 22 000 titres sur un DS218.

Sur la tablette, ouvre `http://ADRESSE-DU-NAS:8091`, puis ajoute la page à l'écran d'accueil.

## À savoir

- **Télécommande :** sur la tablette, touche le bouton en forme d'écran, en bas à droite, puis **Faire de cet appareil le jukebox**. Sur un téléphone, touche le même bouton, puis **Sur le jukebox du salon**. Le jukebox doit rester ouvert sur la tablette. Un téléphone ne peut pas prendre la place de la tablette.
- **Invités :** une fois la tablette devenue le jukebox, la carte **QR code** apparaît sur son accueil. Un invité connecté au Wi-Fi la touche, scanne le code, et peut ajouter des titres un par un ou retirer les siens. Il ne peut pas mettre en pause, passer un titre ni vider la file. C'est une protection contre les fausses manœuvres, pas un verrou : l'adresse sans `?tele` donne toutes les commandes.
- **Volume :** le haut-parleur, en bas à droite de la tablette ou dans la télécommande, règle le son du jukebox. Le volume de la tablette elle-même reste le maximum.
- **Il n'y a pas de mot de passe.** Tous les appareils de la maison peuvent écouter la musique et commander le jukebox. N'ouvre pas le port 8091 sur ta box. Pour l'extérieur, utilise un VPN comme Tailscale.
- Le jukebox ne demande qu'un droit de lecture : il ne modifie, ne déplace et n'efface aucun morceau.
- La musique est relue chaque nuit à 4 h. Pour ne pas attendre, touche **Actualiser la musique**, en bas de l'accueil.
- **Pochettes :** par défaut, le jukebox n'affiche que les images rangées avec les albums. À l'installation, tu peux lui demander de chercher celles qui manquent sur Deezer, chaque nuit. Il envoie alors le nom de l'artiste et de l'album. Les images sont gardées dans le dossier du paquet, pas dans ta musique. Les albums rares ou mal nommés resteront sans pochette.
- **Après une mise à jour :** recharge la page sur la tablette, puis sur les téléphones.
- Pour changer de dossier de musique, désinstalle le paquet puis réinstalle-le. Ta musique n'est pas touchée.
- Si le pare-feu de DSM est actif, autorise « DJukebox » pour ton réseau local.

Le jukebox a été essayé seulement sur un DS218 avec DSM 7.4.1. L'installation par le Centre de paquets a été essayée pour la dernière fois avec la version 1.1.0. Si quelque chose ne marche pas chez toi, ouvre une [issue](../../issues) avec ton modèle de NAS, ta version de DSM et le message affiché.

## Pour les curieux

Python 3 et une page HTML, sans aucune dépendance à installer.

| Fichier | Rôle |
|---|---|
| `cible/app/serveur.py` | Envoie la page et les morceaux, et refuse les adresses venant d'Internet |
| `cible/app/maj_jukebox.py` | Lit les dossiers et fabrique la liste des albums |
| `cible/app/genres_albums.py` | Lit les genres pour le DJ virtuel |
| `cible/app/pochettes_web.py` | Cherche les pochettes manquantes sur Deezer, si l'option est cochée |
| `cible/app/telecommande.py` | Fait passer les ordres des téléphones à la tablette |
| `cible/page/` | La page du jukebox |
| `conf/`, `scripts/`, `WIZARD_UIFILES/` | Droits, démarrage et questions d'installation pour DSM |

`python3 fabrique.py` fabrique le fichier `.spk`.

Licence [MIT](LICENSE). La police Outfit est sous licence [SIL OFL 1.1](cible/page/OFL-Outfit.txt).
