"""
URL configuration for MatchPoint project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path
from django.urls.conf import include
from django.conf import settings
from django.conf.urls.static import static

from core import views



urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("como-funciona/", views.como_funciona, name="como_funciona"),
    path("termos/", views.termos_uso, name="termos"),
    path("privacidade/", views.politica_privacidade, name="privacidade"),
    path("editar-usuario/", views.editar_usuario, name="editar_usuario"),
    path("cadastro/", views.cadastro_usuario, name="cadastro"),
    path("usuarios/", views.lista_de_usuarios, name="lista_de_usuarios"),
    path("jogador/<int:usuario_id>/", views.perfil_publico, name="perfil_publico"),
    path("remover-usuario/", views.remover_usuario, name="remover_usuario"),
    path("usuario/", include("usuario.urls")),

    path("encontrar-parceiros/", views.encontrar_parceiros, name="encontrar_parceiros"),
    path("interesse/<int:usuario_id>/", views.demonstrar_interesse, name="demonstrar_interesse"),
    path("interesses/", views.meus_interesses, name="meus_interesses"),
    path("interesses/<int:interesse_id>/responder/", views.responder_interesse, name="responder_interesse"),
    path("agendar-quadras/", views.agendar_quadras, name="agendar_quadras"),
    path("amistosos/", views.amistosos, name="amistosos"),
    path("sugestoes/", views.sugestoes_parceiros, name="sugestoes_parceiros"),
    # Sistema de equipes
    path("equipes/", views.equipes, name="equipes"),
path(
        "solicitar-entrada/<int:equipe_id>/",
        views.solicitar_entrada,
        name="solicitar_entrada"
    ),
    path(
        "responder-solicitacao/<int:participacao_id>/",
        views.responder_solicitacao,
        name="responder_solicitacao"
    ),
    path(
    "perfil-equipe/<int:usuario_id>/",
    views.perfil_equipe,
    name="perfil_equipe"
    ),
    path(
        "conversas/",
        views.minhas_conversas,
        name="minhas_conversas"
    ),
    path(
        "chat/<int:usuario_id>/",
        views.chat,
        name="chat"
    ),
    path("accounts/", include("django.contrib.auth.urls")),
    # Segurança integrada aos perfis dos jogadores e à página Meu perfil.
    path("bloquear/<int:usuario_id>/", views.bloquear_jogador, name="bloquear_jogador"),
    path("desbloquear/<int:usuario_id>/", views.desbloquear_jogador, name="desbloquear_jogador"),
    path("denunciar/<int:usuario_id>/", views.denunciar_jogador, name="denunciar_jogador"),
    path("seguranca/", views.seguranca, name="seguranca"),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
