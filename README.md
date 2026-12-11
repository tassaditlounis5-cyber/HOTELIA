# HOTELIA — Plateforme de réservation hôtelière

> Projet pédagogique de portfolio · Python · SQLite · HTML/CSS

Hotelia simule le parcours complet de réservation d'un séjour : recherche par destination, choix d'une chambre, gestion du compte voyageur et pilotage des réservations par un administrateur. Trois établissements fictifs en Algérie et six catégories de chambres sont disponibles au démarrage.

![Accueil Hotelia](docs/captures/01-accueil.png)

## Démonstration

[Voir la vidéo de présentation (MP4)](docs/demonstration.mp4) · [Résultats des tests](docs/resultats-tests.txt)

## Fonctionnalités

| Voyageur | Administrateur |
| --- | --- |
| Recherche par ville, dates et capacité | Indicateurs : hôtels, clients, réservations et montants |
| Inscription, connexion et déconnexion | Ajout d'hôtels et de chambres |
| Consultation des tarifs et équipements | Activation et désactivation des offres |
| Réservation avec contrôle du stock et calcul serveur du prix | Consultation de l'ensemble des réservations |
| Historique et annulation de ses réservations | Contrôle d'accès par rôle |

## Installation locale

Prérequis : Python 3.10+ et un navigateur. Aucun paquet Python supplémentaire ni serveur MySQL nécessaire.

1. Cloner le dépôt ou télécharger son ZIP et le décompresser.
2. Ouvrir un terminal à la racine du dossier (là où se trouve `app.py`).
3. Exécuter :

```bash
python app.py
```

Sur Windows, `py -3 app.py` ou un double-clic sur `LANCER_WINDOWS.bat` sont également possibles.

4. Ouvrir <http://localhost:8000>. La base `hotelia.db` est créée automatiquement.
5. Arrêter avec Ctrl+C. Pour réinitialiser les données fictives, arrêter le serveur puis supprimer `hotelia.db` (cela efface les comptes et réservations).

### Comptes de démonstration

Créer un compte client depuis l'interface. Le compte administrateur local est `admin@hotelia.test` / `HoteliaDemo2026!`. Ne pas réutiliser ces identifiants en production. Pour exécuter plusieurs environnements, les variables facultatives `PORT` et `HOTELIA_DB` permettent de changer le port et le chemin SQLite.

## Architecture

![Architecture](docs/architecture.svg)

Le navigateur envoie des requêtes HTTP GET/POST à un serveur Python. Le serveur contrôle les sessions, les droits et les données reçues, exécute les règles métier et interroge SQLite via des requêtes paramétrées. Le HTML est rendu côté serveur, le CSS et les illustrations SVG sont servis localement. Il s'agit d'une application monolithique client/serveur, pas de microservices.

## Modèle de données

![Modèle de données](docs/base-donnees.svg)

- `users` : comptes clients et administrateurs.
- `hotels` : établissements et état de publication.
- `rooms` : catégories, capacité, prix et quantité disponible.
- `bookings` : séjours, dates, nombre de voyageurs, montant et statut.
- `sessions` : jetons de session, protection CSRF et expiration.

Une réservation occupe une unité de stock pour chaque nuit, de l'arrivée incluse au départ exclu. Une transaction SQLite `BEGIN IMMEDIATE` protège le contrôle et l'insertion. Le montant est recalculé côté serveur : nombre de nuits × prix par nuit.

## Aperçu des interfaces

| Recherche | Fiche chambre |
| --- | --- |
| ![Recherche](docs/captures/03-recherche.png) | ![Chambre](docs/captures/04-chambre.png) |
| **Réservation confirmée** | **Administration** |
| ![Réservation](docs/captures/05-reservation.png) | ![Administration](docs/captures/08-administration.png) |

[Inscription](docs/captures/02-inscription.png) · [Connexion](docs/captures/07-connexion.png) · [Annulation](docs/captures/06-annulation.png) · [Gestion des réservations](docs/captures/09-gestion-reservations.png) · [Version mobile](docs/captures/10-mobile.png)

Les captures proviennent des réponses HTML réelles du serveur de démonstration rendues dans Chromium avec les ressources locales intégrées (navigation directe bloquée dans l'environnement de génération). La vidéo est un montage de ces captures, sans voix off, et non un enregistrement continu. Les données affichées sont fictives.

## Tests

```bash
python -m unittest discover -s tests -v
```

16 tests HTTP exécutés avec succès sur une base temporaire : accueil, recherche, inscription, doublon, échec de connexion, droits administrateur, calcul du total, dates invalides, capacité, stock, annulation, CSRF, création d'hôtel et de chambre, isolation des réservations, déconnexion. Le test mobile vérifie l'absence de débordement horizontal à 390 px. Un workflow GitHub Actions est fourni ; il s'exécutera après publication du dépôt (non exécuté sur GitHub à ce stade).

## Arborescence

```text
HOTELIA-Portfolio/
├── app.py                 # serveur, routes et logique métier
├── database.sql           # schéma et données initiales
├── LANCER_WINDOWS.bat
├── static/                # styles et illustrations locales
├── tests/test_functional.py
├── .github/workflows/tests.yml
├── docs/                  # captures, diagrammes, vidéo et tests
├── .gitignore
└── README.md
```

## Sécurité et limites

Mots de passe hachés PBKDF2, sessions aléatoires, contrôle CSRF, requêtes SQL paramétrées et séparation client/admin. Application locale pédagogique : pas de paiement bancaire, d'e-mails transactionnels, d'hôtels réels ni d'hébergement public. Le compte administrateur de démonstration doit être remplacé et le serveur HTTP standard n'est pas adapté à la production. Pas d'audit de sécurité complet. GitHub Pages ne peut pas exécuter le backend Python.

## Présentation et contribution

Ce projet de démonstration a été généré et amélioré avec l'assistance de ChatGPT. Pour un portfolio personnel, documenter ici les modifications, les tests et les choix techniques que l'on a effectivement réalisés soi-même. Voir [le guide de présentation](docs/presentation.md).
