# organizations/models.py
#bureau detude membre de l'amee
from django.db import models
from amee.fields import SecureImageField


class Organization(models.Model):

    nom = models.CharField(max_length=255)
    sigle = models.CharField(max_length=50, blank=True)

    site_web = models.URLField(blank=True)
    email_contact = models.EmailField()
    telephone = models.CharField(max_length=50, blank=True)
    siege= models.CharField(max_length=255, blank=True)
    est_actif = models.BooleanField(default=True)

    representant_nom = models.CharField(max_length=255, blank=True)
    representant_fonction = models.CharField(max_length=255, blank=True)
    representant_email = models.EmailField(blank=True)

    logo = SecureImageField(upload_to="organisations/logos/", max_side=800, blank=True, null=True)

    cree_le = models.DateTimeField(auto_now_add=True)
    est_affilie = models.BooleanField(default=False)
    
    date_activation = models.DateField(null=True, blank=True)
   
    date_affiliation = models.DateField(null=True, blank=True)
    date_affiliation_verifiee = models.BooleanField(default=False)
    date_expiration = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return self.nom
