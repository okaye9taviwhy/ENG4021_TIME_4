# Merge das duas linhas de migração existentes no branch main.
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0003_denuncia_bloqueio"),
        ("core", "0004_perfilusuario_foto_arquivo"),
    ]

    operations = []
