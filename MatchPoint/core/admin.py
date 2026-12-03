from django.contrib import admin
from .models import Bloqueio, Denuncia, AceiteLegal


@admin.register(Denuncia)
class DenunciaAdmin(admin.ModelAdmin):
    list_display = ("id", "denunciante", "denunciado", "motivo", "status", "data_hora")
    list_filter = ("status", "motivo", "data_hora")
    search_fields = ("denunciante__username", "denunciado__username", "descricao")
    readonly_fields = ("denunciante", "denunciado", "motivo", "descricao", "data_hora")


@admin.register(Bloqueio)
class BloqueioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "bloqueado", "data_hora")
    search_fields = ("usuario__username", "bloqueado__username")
    readonly_fields = ("usuario", "bloqueado", "data_hora")


admin.site.register(AceiteLegal)
