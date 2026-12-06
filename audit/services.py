from audit.models import AuditEvent


def enregistrer_evenement(*, domaine, action, objet, instantane, acteur=None, motif="", details=None):
    """Ajoute une trace autonome qui survit à la suppression de l’objet audité."""
    meta = getattr(objet, "_meta", None)
    if meta is None or not getattr(objet, "pk", None):
        raise ValueError("L’objet audité doit être enregistré.")
    return AuditEvent.objects.create(
        domaine=domaine,
        action=action,
        objet_type=meta.label_lower,
        objet_id=str(objet.pk),
        instantane=instantane,
        acteur=acteur,
        motif=motif.strip(),
        details=details or {},
    )
