"""Adresses de départ des seeds du Bureau : **une seule constante**, partagée par `seed_members_be`,
`seed_board_membership` et `seed_groupe_gestion`.

Ces adresses (@amee.com) ne sont pas celles des personnes. Les seeds retrouvent les personnes par leur adresse :
un changement d'adresse se fait ici, une seule fois (voir TODO.md, lot 24).
"""

# (nom complet, adresse, fonction au Bureau)
MEMBRES_BUREAU = (
    ('Samballa Mady DIAKITE', 'sm.diakite@amee.com', 'Président'),
    ('Fousseyni T. TRAORE', 'f.traore@amee.com', 'Secrétaire général'),
    ('Mamadou GABA', 'm.gaba@amee.com', 'Secrétaire général adjoint'),
    ("N'Faly KONE", 'n.kone@amee.com', 'Secrétaire à l’Organisation et à la Mobilisation'),
    ('Soumaïla Seydou YALCOUYE', 's.yalcouye@amee.com', 'Premier Secrétaire à l’Organisation et à la Mobilisation'),
    ('Mme Mafing KONE', 'm.kone@amee.com', 'Deuxième Secrétaire à l’Organisation et à la Mobilisation'),
    ('Ahmadou H. DICKO', 'a.dicko@amee.com', 'Secrétaire à la Formation et au Partenariat'),
    ('Sidiki DIAKITE', 's.diakite@amee.com', 'Premier Secrétaire à la Formation et au Partenariat'),
    ('Saran Niakoro DEMBELE', 's.dembele@amee.com', 'Secrétaire adjoint à la Formation et au Partenariat'),
    ('Ibrahima CAMARA', 'i.camara@amee.com', 'Secrétaire à l’Information et à la Communication'),
    ('Mme Assa CAMARA', 'a.camara@amee.com', 'Secrétaire Adjoint à l’Information et à la Communication'),
    ('Issa M. SIDIBE', 'i.sidibe@amee.com', 'Secrétaire aux métiers de l’environnement'),
    ('Coumba dite Astan SANGARE', 'c.sangare@amee.com', 'Premier Secrétaire aux métiers de l’environnement'),
    ('Habiboulaye D. MAIGA', 'h.maiga@amee.com', 'Deuxième Secrétaire aux métiers de l’environnement'),
    ('Elisée SAYE', 'e.saye@amee.com', 'Secrétaire aux conflits'),
    ('Lassana TRAORE', 'l.traore@amee.com', 'Trésorier'),
    ('Hawa SIDIBE', 'h.sidibe@amee.com', 'Trésorier Adjoint'),
    ('Modibo DEMBELE', 'm.dembele@amee.com', '1er Commissaire aux comptes'),
    ('Mme Assitan PLEA', 'a.plea@amee.com', '2ème Commissaire aux comptes'),
)

# Les quatre personnes du groupe de gestion : (adresse, rôle de gestion). Adresses réelles, confirmées par
# le responsable du projet le 2026-12-12 (elles ne sont pas dans MEMBRES_BUREAU).
GROUPE_GESTION = (
    ("mdmaiga01@gmail.com", "SUPERADMIN"),
    ("camaraassa055@gmail.com", "BUREAU"),
    ("hdmaiga3@gmail.com", "BUREAU"),
    ("lassanatr@gmail.com", "COMPTA"),
)
