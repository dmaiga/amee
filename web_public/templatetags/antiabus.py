from django import template
from django.template.loader import render_to_string

from amee import antiabus

register = template.Library()


@register.simple_tag
def champs_antiabus():
    """Champs cachés du contrôle anti-abus (jeton signé et champ piège), utilisables dans n'importe quel formulaire."""
    return render_to_string("auth/_antiabus.html", {
        "antiabus_jeton": antiabus.jeton_formulaire(),
        "antiabus_piege": antiabus.PIEGE,
    })
