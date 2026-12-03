
from django.conf import settings
from django.db import models



class PerfilUsuario(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil"
    )
    foto = models.URLField(blank=True)
    
    foto_arquivo = models.ImageField(
    upload_to="perfis/",
    blank=True,
    null=True
)
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )

    # New registration information
    idade = models.PositiveSmallIntegerField(null=True, blank=True)
    tempo_jogo = models.CharField(max_length=30, blank=True)
    dias_disponiveis = models.JSONField(default=list, blank=True)
    horarios_disponiveis = models.JSONField(default=list, blank=True)
    termos_aceitos_em = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.usuario.username



class Esporte(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nome


class PerfilEsporte(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="esportes"
    )
    esporte = models.ForeignKey(
        Esporte,
        on_delete=models.CASCADE,
        related_name="perfis"
    )
    nivel = models.CharField(max_length=50)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "esporte"],
                name="usuario_esporte_unico"
            )
        ]

    def __str__(self):
        return f"{self.usuario.username} - {self.esporte.nome}"


class Match(models.Model):
    usuario_1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="matches_como_usuario_1"
    )
    usuario_2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="matches_como_usuario_2"
    )
    data_hora = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Match {self.id}"


class Conversa(models.Model):
    match = models.OneToOneField(
        Match,
        on_delete=models.CASCADE,
        related_name="conversa"
    )

    def __str__(self):
        return f"Conversa {self.id}"


class Mensagem(models.Model):
    conversa = models.ForeignKey(
        Conversa,
        on_delete=models.CASCADE,
        related_name="mensagens"
    )
    remetente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mensagens_enviadas"
    )
    texto = models.TextField()
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data_hora"]

    def __str__(self):
        return f"Mensagem {self.id}"


class Interesse(models.Model):
    usuario_origem = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interesses_enviados"
    )
    usuario_destino = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interesses_recebidos"
    )
    status = models.CharField(max_length=30, default="pendente")
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["usuario_origem", "usuario_destino"],
                name="interesse_origem_destino_unico"
            )
        ]

    def __str__(self):
        return f"{self.usuario_origem} -> {self.usuario_destino}"

class Equipe(models.Model):
    nome = models.CharField(max_length=100)
    esporte = models.ForeignKey(Esporte, on_delete=models.CASCADE)
    criador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    def __str__(self):
        return self.nome


class ParticipacaoEquipe(models.Model):
    equipe = models.ForeignKey(Equipe, on_delete=models.CASCADE)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    status = models.CharField(max_length=20, default="pendente")

    def __str__(self):
        return self.usuario.username

# SISTEMA DE BLOQUEIOS E DENUNCIAS - SPRINT FINAL

class Bloqueio(models.Model):

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bloqueios_realizados"
    )

    bloqueado = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bloqueios_recebidos"
    )

    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("usuario", "bloqueado")

    def __str__(self):
        return f"{self.usuario} bloqueou {self.bloqueado}"


class Denuncia(models.Model):

    denunciante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="denuncias_realizadas"
    )

    denunciado = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="denuncias_recebidas"
    )

    motivo = models.CharField(max_length=100)

    descricao = models.TextField()

    status = models.CharField(
        max_length=30,
        default="Pendente"
    )

    data_hora = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Denuncia {self.id} - {self.motivo}"

class AceiteLegal(models.Model):
    """Registra a versão dos documentos legais aceita no cadastro."""

    id = models.BigAutoField(primary_key=True)
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="aceite_legal",
    )
    versao_termos = models.CharField(max_length=20, default="1.0")
    versao_privacidade = models.CharField(max_length=20, default="1.0")
    aceito_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Aceite legal de {self.usuario.username}"
