# TODO

**Aucune tâche de développement ouverte.** Les lots 1 à 12 (corrections rapides, formulaires, wizard roster, réseau de contacts, messagerie, tickets, signalement depuis une mission, pages légales, conservation des données, vocabulaire, file d'e-mails) sont livrés et commités ; leur détail est dans l'historique git (`git log`).

Ce qui reste est de l'exploitation, suivi dans [docs/audit/suivi-ecarts-restants.md](docs/audit/suivi-ecarts-restants.md) : récépissé APDP, tâches planifiées sur LWS, contrôle de déploiement.

## Règles pour les prochains lots

- **Fin de lot** : suite de tests complète verte, cases cochées, décisions notées sous le lot, puis un commit par lot (sans attribution Claude).
- **Nommage** : dans le code, le rôle s'appelle `pourvoyeur` (jamais `client`, réservé au client de test Django). Les demandes utilisent `demandeur` / `destinataire`. Vocabulaire de l'interface : [docs/vocabulaire.md](docs/vocabulaire.md).
- **E-mails** : tout envoi passe par `amee/courrier.py::envoyer` (canal immédiat ou différé, voir [docs/deploy/cron.md](docs/deploy/cron.md)) ; un test de garde l'impose.
- **Design des formulaires** : pas de chantier séparé ; on s'aligne sur la charte UI ([docs/charte-ui](docs/charte-ui)) écran par écran, au fil des modifications.
