from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0004_perfilusuario_foto_arquivo"),
    ]

    operations = [
        migrations.AddField(
            model_name="perfilusuario",
            name="termos_aceitos_em",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
