# Atelier Planche — mini application

Éditeur 3D de la figure « planche, mains au sol » : posture (bassin, dos, scapulas, coudes,
jambes, pieds, tête), morphologie (muscles, longueurs), short, taille, niveau de lissage,
export STL.

## Utilisation la plus simple
Ouvre `atelier_planche_autonome.html` dans un navigateur d'ordinateur (double-clic).
Tout est dans ce fichier : le code, le squelette et le maillage. Seule la bibliothèque
three.js est chargée depuis internet (cdn.jsdelivr.net, three@0.147.0).
Le bouton « Télécharger le STL » enregistre directement le .stl.

- `atelier_planche_autonome.html` : corps avec la tête v8.
- `atelier_planche_autonome_tete_origine.html` : corps avec la tête d'origine du modèle v5.

## Contenu de `sources/`
| Fichier | Rôle |
|---|---|
| `index.html` | Interface (curseurs, vue 3D three.js, rendu, export). Charge `rig.js` et `rig.json`. |
| `rig.js` | Moteur : squelette (FK depuis le thorax), skinning linéaire, morphs musculaires, short, lissage (subdivision Loop + Taubin), export STL et zip. |
| `rig.json` | Données : sommets, faces, os, poids par sommet, morphs. Généré par `build_rig.py`. |
| `rig_tete_origine.json` | Même chose, construit à partir du modèle v5 d'origine. |
| `build_rig.py` | Construit `rig.json` à partir d'un STL : `python3 build_rig.py modele.stl rig.json` (numpy, scipy, trimesh). |
| `wrist_fix.py` | Lissage local de la jonction poignet / avant-bras, appelé par `build_rig.py`. |
| `stl2_3mf.py` | Conversion STL vers 3MF : `python3 stl2_3mf.py in.stl out.3mf "Nom"`. |

`modeles/` contient les STL de base (v5 d'origine et v8).

Pour lancer la version en plusieurs fichiers, sers le dossier `sources/` avec un petit
serveur (`python3 -m http.server` dans le dossier) puis ouvre http://localhost:8000 :
`fetch('rig.json')` ne fonctionne pas en ouvrant `index.html` directement.

## Régénérer l'application dans une autre discussion avec Claude
1. Joins le fichier `atelier_planche_autonome.html` (ou le zip complet) au message.
2. Écris par exemple :
   « Voici le code de mon éditeur Atelier Planche. Publie-le tel quel comme artifact,
   puis applique ces modifications : … ».
3. Sur claude.ai, l'export passe par la capacité `downloads` (fichier .zip contenant le .stl) ;
   hors de claude.ai, le .stl est téléchargé directement.

Repère : X des pieds (0) vers la tête (150 mm), Y largeur, Z vers le haut (sol = 0).
Le personnage regarde le sol : le dos est vers +Z.
