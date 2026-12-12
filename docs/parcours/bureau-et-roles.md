# Persona : Bureau et rôles associés

**État : parcours validé.**

Cette fiche regroupe les rôles internes qui interviennent dans les parcours adhésion, roster, client, contenu et trésorerie. Les droits actuels dépendent du rôle et des domaines d'accès dans le backoffice.

## Accès de gestion : un groupe à part

L'accès à la gestion (backoffice) ne dépend ni de l'identité de la personne (consultant, membre) ni de son siège au Bureau : il est porté par le **groupe de gestion**, avec un des trois rôles ci-dessous. Une personne du groupe garde son espace consultant ou membre ; retirer son accès ne touche que la gestion. Un SUPERADMIN ajoute des personnes (compte existant), change leur rôle, retire ou rétablit leur accès, seul ou en lot, depuis « Groupe de gestion » ; chaque changement est journalisé. On ne modifie pas son propre accès ni le dernier SUPERADMIN. Le siège au Bureau, seul, n'ouvre plus la gestion.

## Rôles à distinguer

### BUREAU — décisions métier

- Examiner les dossiers d'adhésion, accepter ou refuser et communiquer la décision.
- L'inscription client est activée après confirmation de l'adresse email, sans approbation préalable. Le Bureau peut ensuite désactiver ou suspendre un compte qui n'est pas aligné avec les valeurs de l'AMEE.
- Examiner l'éligibilité au roster, décider si le dossier suit la voie du Conseil, puis valider ou refuser le profil.
- Consulter les profils privés quand la gestion de l'adhésion l'exige (chaque consultation est tracée dans l'audit).
- Après validation, suivre les dates de modification; au besoin, suspendre la visibilité du consultant et demander une nouvelle vérification du dossier complet avec motif.
- Publier et mettre à jour les articles, opportunités et galeries, ainsi que les contenus institutionnels autorisés.
- Traiter les demandes, notifications et réexamens qui relèvent du Bureau.

### COMPTA — opérations financières

- Enregistrer et vérifier les frais d'adhésion et cotisations.
- Activer ou renouveler l'adhésion lorsque les paiements requis sont validés.
- Supprimer une écriture comptable erronée; si elle a ouvert une période d'adhésion, cette période est clôturée et une nouvelle cotisation peut être saisie.
- Suivre les transactions, justificatifs, reçus et situations à régulariser.
- Donner au Bureau une visibilité claire sur les paiements associés à un dossier sans mélanger décision métier et saisie comptable. La COMPTA ne consulte pas la page d'audit ni les snapshots des écritures supprimées.

### SUPERADMIN — administration du service

- Gérer le groupe de gestion (qui entre dans la gestion et avec quel rôle), les comptes internes et l'accès technique.
- Résoudre les blocages d'accès ou incidents de compte qui ne relèvent pas d'une décision d'adhésion, de roster ou de comptabilité.
- Consulter l'audit financier, y compris l'historique des écritures supprimées; cet accès est réservé au SUPERADMIN.
- Préserver une trace des interventions et éviter d'utiliser les droits système pour contourner les étapes métier.

## Circuits de la gestion (état actuel)

- **Signalements.** Un signalement ouvre un dossier ; le Bureau affecte un enquêteur (une personne du groupe de gestion), qui est prévenu et qui est le seul à pouvoir statuer (sans suite, ou sanction). L'écran montre les dossiers non clos par défaut ; les dossiers clos restent accessibles par le filtre.
- **Tickets d'assistance.** Pas d'assignation : tout le groupe de gestion voit et répond ; la liste dit à qui est le tour ; le Bureau clôt, l'utilisateur peut aussi indiquer que sa demande est résolue.
- **Décisions.** Accepter, refuser, suspendre, demander une vérification : des modales ; un motif est obligatoire pour un refus ou une suspension ; l'utilisateur connecté et la date du jour sont enregistrés (décision du Conseil comprise : on ne saisit ni date ni auteur).
- **Corbeille.** Un contenu supprimé du CMS reste 30 jours dans la corbeille, restaurable, puis disparaît avec ses fichiers.
- **Groupe de gestion (SUPERADMIN).** Liste des personnes avec accès, rôle modifiable, retrait de l'accès, ajout par recherche ; les accès retirés sont listés à part et rétablissables.

## Enchaînement de travail validé

1. Le Bureau reçoit un dossier et vérifie les éléments métier requis.
2. Il accepte, refuse ou demande la suite prévue, avec un motif et une prochaine étape compréhensibles par la personne concernée.
3. Pour une adhésion acceptée, la Trésorerie enregistre les paiements et vérifie que les effets attendus sont appliqués.
4. Pour un profil roster, le Bureau décide de l'éligibilité et de la validation; si la voie du Conseil s'applique, le transfert et le retour de décision doivent être visibles.
5. Le système notifie la personne et met à jour son espace selon son statut. Le SUPERADMIN intervient uniquement pour les comptes et accès techniques.

## Décisions et orientations

- **Activation des clients :** la confirmation de l'adresse email active le compte et ouvre l'espace client sans validation préalable du Bureau. Le Bureau conserve la possibilité de désactiver ou suspendre le compte ensuite.
- **Adhésion : décision du Bureau, paiement traité par la COMPTA.** La COMPTA doit enregistrer et vérifier les paiements avant l'activation effective de l'adhésion.
- **Roster : décision du Bureau selon les critères d'éligibilité.** Les dossiers qui relèvent de la voie du Conseil lui sont transmis; les autres sont traités par le Bureau.
- **Preuves et enregistrement comptable :** les preuves de paiement (Orange Money, espèces ou virement bancaire) sont vérifiées hors plateforme et transmises à la COMPTA. Elle vérifie le paiement, puis saisit la transaction dans le système, qui comptabilise les recettes et dépenses utiles au suivi. Les justificatifs eux-mêmes ne sont pas téléversés dans l'application.
- **Notifications :** automatiser les emails transactionnels. Le Bureau (et le SUPERADMIN) peut consulter les échecs d'envoi et relancer un message depuis « File d'e-mails ». Pour les envois en masse, prévoir des lots d'environ 30 à 50 messages par minute, sous réserve des capacités du service email utilisé.
- **Rappels :** envoyer un rappel hebdomadaire dans l'espace concerné pour les dossiers en attente, paiements incomplets et demandes de réexamen. Le rappel informe de l'état d'avancement sans promettre un délai de décision.
- **Actions sensibles :** tout refus et toute action irréversible doivent demander une confirmation, un motif lorsque pertinent et laisser une trace d'audit.
- **Réinitialisation des mots de passe :** le SUPERADMIN peut soit envoyer à la personne un lien de réinitialisation, soit définir un nouveau mot de passe et le lui communiquer directement. Journaliser l'action dans les deux cas.
