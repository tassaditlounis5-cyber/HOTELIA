# Présenter HOTELIA — Guide de préparation

**Objectif :** expliquer la réservation d'un hôtel à partir d'un catalogue fictif, jusqu'à la confirmation et au suivi administratif.

## Démonstration en 2 minutes

1. Ouvrir l'accueil et montrer la recherche par ville, dates et voyageurs.
2. Créer un compte fictif et rechercher Alger, pour deux voyageurs et trois nuits futures.
3. Ouvrir la Chambre Deluxe : 12 500 DA par nuit. Réserver et vérifier le montant de 37 500 DA.
4. Montrer l'historique et l'annulation, puis se reconnecter comme administrateur pour consulter les statistiques et les réservations.
5. Expliquer les cinq tables SQLite et les 16 tests automatiques.

## Questions techniques à préparer

- Pourquoi SQLite ? Une base relationnelle embarquée, simple pour une démonstration locale.
- Comment le stock est-il calculé ? On compte le maximum de réservations confirmées simultanées sur les nuits demandées, puis on soustrait ce maximum du stock.
- Pourquoi recalculer le prix côté serveur ? Pour éviter de faire confiance au prix transmis par le navigateur.
- Comment les droits sont-ils contrôlés ? La session identifie l'utilisateur, et les routes d'administration vérifient son rôle.
- Quelle évolution envisager ? Ajouter une API REST, PostgreSQL, un serveur de production, des tests de concurrence et une authentification renforcée.

## Contribution personnelle

Le projet a été généré avec assistance IA. Avant de le présenter, exécuter les tests sur son propre ordinateur, modifier réellement au moins une fonctionnalité, comprendre le code et noter ses propres contributions. Ne pas revendiquer un développement intégral de zéro si ce n'est pas le cas.
