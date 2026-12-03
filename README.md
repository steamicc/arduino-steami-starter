# Starter STeaMi pour Arduino

Modèle de dépôt pour programmer la carte [STeaMi](https://github.com/steamicc) en Arduino depuis un Codespace, sans rien installer : tout est dans l'image du Codespace, et compiler ne demande pas d'accès réseau.

## 1. Créer votre dépôt

1. Sur cette page, cliquez sur **« Use this template »**.
2. Choisissez **« Create a new repository »**, donnez-lui un nom, puis validez.

N'utilisez **pas** « Open in a codespace » : votre travail ne serait pas sauvegardé dans un dépôt à vous.

## 2. Ouvrir un Codespace

Dans **votre** nouveau dépôt : **Code** → onglet **Codespaces** → **Create codespace on main**. Le premier démarrage prend un moment.

## 3. Les commandes

À taper dans le terminal du Codespace :

| Commande | Rôle |
| --- | --- |
| `steami-exemples [filtre]` | liste les exemples, sous la forme `COMPOSANT/Exemple` (par exemple `steami-exemples LIS2MDL`) |
| `steami-compiler [COMPOSANT/Exemple]` | compile votre programme (`src/`), ou un exemple tel quel (`steami-compiler LIS2MDL/BasicReader`) |
| `steami-copier [--remplacer] COMPOSANT/Exemple` | copie un exemple dans `src/` pour le modifier |
| `steami-televerser` | prépare l'envoi du programme vers la carte |
| `steami-sauver ["message"]` | sauvegarde votre travail sur GitHub |

Les drivers et les exemples sont **les mêmes que dans l'Arduino IDE** (Fichier → Exemples → STeaMi) : c'est la bibliothèque `STeaMi`, qu'on inclut par `#include <STeaMi.h>` ou par composant (`#include <SteamiLIS2MDL.h>` pour la classe `SteamiLIS2MDL`). Les sources des exemples sont dans `/opt/steami/libs/STeaMi/examples/<COMPOSANT>/<Exemple>/<Exemple>.ino`. Les noms ne tiennent pas compte de la casse : `steami-compiler lis2mdl/basicreader` fonctionne aussi. La touche **Tab** complète les options, les composants et les exemples dans le terminal.

Ces actions existent aussi sous forme de **boutons dans la barre d'état** en bas (**Compiler**, **Compiler et téléverser**, **Téléverser**, **Sauver**), dans la **vue Tâches** de la barre latérale et dans le menu **Terminal** → **Run Task…** (`Ctrl+Shift+B` pour compiler). Les erreurs de compilation apparaissent aussi dans l'onglet **Problèmes**.

Pour commencer : lancez `steami-compiler`. Le programme de départ (`src/main.cpp`) fait clignoter la LED verte et écrit `Bonjour STeaMi !` puis un compteur sur la liaison série.

## 4. Envoyer le programme sur la carte

Après `steami-compiler`, lancez `steami-televerser`, puis choisissez l'une des deux méthodes :

- **La page « Téléverser »** (Chrome ou Edge) : ouvrez l'adresse affichée, branchez la carte en USB et suivez la page. Elle affiche aussi la console série.
- **Le glisser-déposer** : dans l'explorateur de fichiers, clic droit sur `.steami/firmware.bin` → **Download**, puis glissez le fichier sur le lecteur **STEAMI**.

## 5. Sauvegarder et arrêter

- `steami-sauver "mon message"` enregistre votre travail sur GitHub.
- En fin de séance, arrêtez le Codespace (indicateur « Codespaces » en bas à gauche, puis « Stop Current Codespace ») : un Codespace allumé consomme votre quota.

## Un tuteur IA pour vous aider

Dans le panneau de discussion de VS Code (**Copilot Chat**), un tuteur IA vous aide à comprendre. Il **explique**, pose des questions, vous aide à lire une erreur de compilation ou ce qu'affiche la console série, et propose des quiz. Il ne **fait pas le travail à votre place** : il n'écrit pas votre programme, ne modifie aucun fichier et ne sauvegarde pas pour vous. C'est à vous d'écrire et de lancer les commandes.

- La **complétion automatique** de Copilot est désactivée exprès : seul le chat est disponible, pour que vous écriviez vous-même votre code.
- Les instructions du tuteur sont dans `AGENTS.md` et `.github/copilot-instructions.md`. Les enseignants y ajoutent le contexte de leur TP (section « Contexte du TP »).
- Une garde (`.agents/garde-tuteur.py`) refuse les actions interdites au tuteur.

### Pour les mainteneurs

Les tests de la garde et de la synchronisation des instructions : `python3 -m unittest discover -s tests -p 'test_*.py'`.

## Aller plus loin

Documentation complète : <https://wiki.steami.cc/docs/software/arduino/outils/codespace/>

## Financement

Le développement de ce projet a été financé dans le cadre du projet I-NOVMICRO #2.

> Opération soutenue par l'État dans le cadre de l'AMI Compétences et Métiers d'Avenir du Programme France 2030, opéré par la Caisse des Dépôts, avec le soutien de la Région Sud.

<p>
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/france-2030.png" alt="France 2030" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/banque-des-territoires-caisse-des-depots.png" alt="Banque des Territoires – Caisse des Dépôts" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/region-sud.png" alt="Région Sud" height="80">
  <img src="https://raw.githubusercontent.com/steamicc/assets/main/financeurs/campus-excellence-industrie-du-futur.png" alt="Campus d'excellence Industrie du Futur Sud" height="80">
</p>
