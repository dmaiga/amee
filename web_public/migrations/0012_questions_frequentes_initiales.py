from django.db import migrations

QUESTIONS = [
    ("Qui peut devenir membre de l'AMEE et comment adhérer ?",
     "L'adhésion s'adresse aux professionnels de l'évaluation environnementale et sociale (EES) justifiant soit de 2 ans "
     "d'expérience spécifique en EES, soit de 5 ans d'expérience dans un domaine connexe. Les bureaux d'études (personnes "
     "morales) peuvent aussi adhérer. Pour commencer, ouvrez la page « Devenir membre » et déposez votre dossier en ligne : "
     "le Bureau l'examine, puis la trésorerie enregistre votre paiement."),
    ("Combien coûte l'adhésion ?",
     "Pour un membre individuel, les frais d'inscription s'élèvent à {frais_adhesion}, suivis d'une cotisation annuelle "
     "obligatoire de {cotisation_annuelle}. Pour un bureau d'études, la cotisation annuelle est de {cotisation_bureau_etude}. "
     "Le paiement est enregistré par la trésorerie de l'association, qui vous confirme votre adhésion."),
    ("Être membre donne-t-il accès au roster des consultants ?",
     "L'adhésion donne accès aux ressources internes et aux opportunités réservées aux membres. L'inscription au roster des "
     "consultants est une démarche distincte : elle suppose que l'adhésion et la cotisation soient enregistrées, l'acceptation "
     "du règlement du roster, puis la validation de votre dossier par le Bureau. Le Bureau peut ensuite indiquer « Recommandé "
     "par l'AMEE » sur un profil validé ; cette mention ne garantit ni mission ni contrat."),
    ("Comment suivre l'actualité et les opportunités de l'association ?",
     "Les actualités, les publications et les opportunités ouvertes à tous sont sur le site, dans la rubrique Publications. "
     "Vous pouvez aussi vous abonner à la lettre d'information depuis le bas de la page Publications. Les opportunités et "
     "ressources réservées aux membres sont accessibles une fois connecté à votre espace membre."),
]


def creer(apps, schema_editor):
    Question = apps.get_model("web_public", "QuestionFrequente")
    if Question.objects.exists():
        return
    for rang, (question, reponse) in enumerate(QUESTIONS, start=1):
        Question.objects.create(question=question, reponse=reponse, ordre=rang * 10)


class Migration(migrations.Migration):
    dependencies = [("web_public", "0011_reseaux_whatsapp_faq")]
    operations = [migrations.RunPython(creer, migrations.RunPython.noop)]
