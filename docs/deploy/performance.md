# Performance du site public

Objectif : un site public agréable pour un petit trafic (accueil, publications, médiathèque), sans infrastructure en plus. Mesures et décisions : lot 25 de [TODO.md](../../TODO.md).

## Compression et durée de cache (Apache) — facultatif, non appliqué

Décision du 2026-12-10 : pour le trafic actuel on ne touche pas à la configuration du serveur. Procédure gardée pour plus tard, si les mesures en production le justifient.

Django ne sert pas les fichiers statiques ni les médias en production : c'est Apache qui le fait, depuis les liens `static` et `media` de la racine du domaine ([checklist.md](checklist.md)). Deux petits fichiers `.htaccess` suffisent ; ils sont lus à travers les liens. À créer une fois sur le serveur (rien dans git : `staticfiles/` et `media/` ne sont pas versionnés).

```bash
# Fichiers statiques : CSS/JS versionnés par l'application (?v=…), polices et images stables
cat > ~/repositories/amee/staticfiles/.htaccess <<'EOF'
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/css application/javascript text/javascript image/svg+xml
</IfModule>
<IfModule mod_headers.c>
  Header set Cache-Control "public, max-age=2592000"
</IfModule>
EOF

# Médias : les noms de fichiers sont aléatoires et ne changent jamais (un nouvel envoi = un nouveau nom)
cat > ~/repositories/amee/media/.htaccess <<'EOF'
<IfModule mod_headers.c>
  Header set Cache-Control "public, max-age=31536000, immutable"
</IfModule>
Options -Indexes
EOF
```

Pour la page HTML elle-même, activer la compression dans `~/public_html/.htaccess`, **en dehors** du bloc géré par cPanel :

```apache
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html application/json
</IfModule>
```

Vérifier : `curl -sI -H "Accept-Encoding: gzip" https://amee-ml.com/static/web_public/css/amee.css` doit montrer `Content-Encoding: gzip` et `Cache-Control`.

Ne jamais mettre ces règles sur `private_media/` (non publié).

## Ce qui pèse vraiment

- Les images : les miniatures sont créées à l'envoi (WebP 640 px, environ 50 Ko). Le bandeau d'accueil est en WebP/JPEG de 56 à 225 Ko.
- Les vidéos téléversées : jamais lues d'avance (`preload="none"`) ; une carte n'affiche qu'une image fixe du clip (début du fichier seulement, sans lecture automatique) ; le clip se lit au clic. Un fichier non converti (sans « faststart ») peut obliger le navigateur à en lire davantage : convertir avant l'envoi. Préférer un lien YouTube ou Vimeo.
