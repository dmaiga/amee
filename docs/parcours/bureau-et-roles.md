# Persona : Bureau et rôles associés

**État : parcours validé.**

Cette fiche regroupe les rôles internes qui interviennent dans les parcours adhésion, roster, client, contenu et trésorerie. Les droits actuels dépendent du rôle et des domaines d'accès dans le backoffice.

## Rôles à distinguer

### BUREAU — décisions métier

- Examiner les dossiers d'adhésion, accepter ou refuser et communiquer la décision.
- Désactiver ou suspendre un compte client qui n'est pas aligné avec les valeurs de l'AMEE. L'approbation préalable du Bureau ne doit pas être une condition d'ouverture de l'espace client.
- Examiner l'éligibilité au roster, décider si le dossier suit la voie du Conseil, puis valider ou refuser le profil.
- Après validation, suivre les dates de modification; au besoin, suspendre la visibilité du consultant et demander une nouvelle vérification du dossier complet avec motif.
- Publier et mettre à jour les articles, opportunités et galeries, ainsi que les contenus institutionnels autorisés.
- Traiter les demandes, notifications et réexamens qui relèvent du Bureau.

### COMPTA — opérations financières

- Enregistrer et vérifier les frais d'adhésion et cotisations.
- Activer ou renouveler l'adhésion lorsque les paiements requis sont validés.
- Suivre les transactions, justificatifs, reçus et situations à régulariser.
- Donner au Bureau une visibilité claire sur les paiements associés à un dossier sans mélanger décision métier et saisie comptable.

### SUPERADMIN — administration du service

- Gérer les comptes internes, les rôles et les accès aux domaines du backoffice.
- Résoudre les blocages d'accès ou incidents de compte qui ne relèvent pas d'une décision d'adhésion, de roster ou de comptabilité.
- Préserver une trace des interventions et éviter d'utiliser les droits système pour contourner les étapes métier.

## Enchaînement de travail validé

1. Le Bureau reçoit un dossier et vérifie les éléments métier requis.
2. Il accepte, refuse ou demande la suite prévue, avec un motif et une prochaine étape compréhensibles par la personne concernée.
3. Pour une adhésion acceptée, la Trésorerie enregistre les paiements et vérifie que les effets attendus sont appliqués.
4. Pour un profil roster, le Bureau décide de l'éligibilité et de la validation; si la voie du Conseil s'applique, le transfert et le retour de décision doivent être visibles.
5. Le système notifie la personne et met à jour son espace selon son statut. Le SUPERADMIN intervient uniquement pour les comptes et accès techniques.

## Décisions et orientations

- **Validation des clients : pas d'approbation préalable du Bureau.** La confirmation de l'adresse email suffit pour ouvrir l'espace client. Le code actuel prévoit encore une validation préalable; ce contrôle devra donc être retiré du parcours d'activation. Le Bureau garde la possibilité de désactiver un compte qui n'est pas aligné avec les valeurs de l'AMEE.
- **Adhésion : décision du Bureau, paiement traité par la COMPTA.** La COMPTA doit enregistrer et vérifier les paiements avant l'activation effective de l'adhésion.
- **Roster : décision du Bureau selon les critères d'éligibilité.** Les dossiers qui relèvent de la voie du Conseil lui sont transmis; les autres sont traités par le Bureau.
- **Preuves et enregistrement comptable :** les preuves de paiement (Orange Money, espèces ou virement bancaire) sont vérifiées hors plateforme et transmises à la COMPTA. Elle vérifie le paiement, puis saisit la transaction dans le système, qui comptabilise les recettes et dépenses utiles au suivi. Les justificatifs eux-mêmes ne sont pas téléversés dans l'application.
- **Notifications :** automatiser les emails transactionnels. Le SUPERADMIN doit pouvoir consulter les échecs d'envoi et relancer un message. Pour les envois en masse, prévoir des lots d'environ 30 à 50 messages par minute, sous réserve des capacités du service email utilisé.
- **Rappels :** envoyer un rappel hebdomadaire dans l'espace concerné pour les dossiers en attente, paiements incomplets et demandes de réexamen. Le rappel informe de l'état d'avancement sans promettre un délai de décision.
- **Actions sensibles :** tout refus et toute action irréversible doivent demander une confirmation, un motif lorsque pertinent et laisser une trace d'audit.
- **Réinitialisation des mots de passe :** le SUPERADMIN peut soit envoyer à la personne un lien de réinitialisation, soit définir un nouveau mot de passe et le lui communiquer directement. Journaliser l'action dans les deux cas.
