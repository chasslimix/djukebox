# DJukebox, paquet Synology

Un jukebox pour écouter la musique de ton NAS sur une tablette ou un téléphone.

Il faut un NAS Synology avec DSM 7 et de la musique dans un dossier partagé. Formats lus : MP3, M4A, FLAC, OGG, WAV. Les fichiers WMA, AIFF et MPC ne sont pas affichés.

## Installer

1. Dans DSM, ouvre **Centre de paquets**, puis **Installation manuelle**, et choisis le fichier `.spk`.
2. DSM prévient que l'éditeur n'est pas vérifié par Synology. C'est normal pour un paquet distribué hors de son catalogue. Ne continue que si tu fais confiance à la personne qui te l'a donné.
3. Indique le nom de ton dossier de musique, puis valide.
4. Ouvre **DJukebox** dans le menu de DSM. La première lecture peut prendre plusieurs minutes.

Sur la tablette, ouvre `http://ADRESSE-DU-NAS:8091`, puis ajoute la page à l'écran d'accueil.

Le jukebox reconnaît tout seul le rangement Artiste / Album / Titres et les dossiers nommés Albums, Compilations, « 01 - Albums », etc.

## À savoir

- **Il n'y a pas de mot de passe.** Tous les appareils de la maison peuvent écouter la musique et commander le jukebox. N'ouvre pas le port 8091 sur ta box. Pour l'extérieur, utilise un VPN comme Tailscale.
- Le jukebox ne demande qu'un droit de lecture sur le dossier : il ne modifie et n'efface aucun morceau.
- La musique est relue chaque nuit à 4 h. Pour ne pas attendre, touche **Actualiser la musique**, en bas de l'accueil.
- **Télécommande :** sur la tablette, touche le bouton en forme d'écran, en bas à droite, puis **Faire de cet appareil le jukebox**. Sur un téléphone, touche le même bouton, puis **Sur le jukebox du salon**. Le jukebox doit rester ouvert sur la tablette. Un téléphone ne peut pas prendre la place de la tablette.
- **Invités :** une fois la tablette devenue le jukebox, la carte **QR code** apparaît sur son accueil. Un invité connecté au Wi-Fi la touche, scanne le code, et peut ajouter des titres un par un ou retirer les siens. Il ne peut pas mettre en pause, passer un titre ni vider la file. C'est une protection contre les fausses manœuvres, pas un verrou : l'adresse sans `?tele` donne toutes les commandes.
- **Volume :** le haut-parleur, en bas à droite de la tablette ou dans la télécommande, règle le son du jukebox. Le volume de la tablette elle-même reste le maximum.
- **DJ virtuel :** touche une ambiance pour lancer la musique, ou **Modifier** pour changer celles qui sont proposées. Pendant le mix, glisse le curseur vers la droite pour passer au titre suivant en fondu.
- **Disque :** pendant la lecture, touche la pochette en bas à gauche pour voir tourner un vinyle ou un CD. Chaque appareil retient son choix, et tu peux revenir à la simple pochette.
- **Pochettes :** par défaut, le jukebox n'affiche que les images rangées avec tes albums. À l'installation, tu peux lui demander de chercher celles qui manquent sur Deezer. Il envoie alors le nom de l'artiste et de l'album. Les images sont gardées dans le dossier du paquet, pas dans ta musique.
- **Après une mise à jour :** recharge la page sur la tablette, puis sur les téléphones.
- Pour changer de dossier de musique, désinstalle le paquet puis réinstalle-le. Ta musique n'est pas touchée.
- Si le pare-feu de DSM est actif, autorise « DJukebox » pour ton réseau local.

## Fabriquer le paquet

`python3 fabrique.py` crée le fichier `.spk` à partir de ce dossier. Licence MIT. La police Outfit est sous licence SIL OFL 1.1 (`cible/page/OFL-Outfit.txt`).
