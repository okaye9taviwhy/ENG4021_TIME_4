from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Bloqueio, Denuncia, Esporte, Interesse, Match, PerfilEsporte


class BloqueioDenunciaTests(TestCase):
    def setUp(self):
        self.eu = User.objects.create_user(
            username="jogador_a", password="senha12345", first_name="Jogador", last_name="A"
        )
        self.outro = User.objects.create_user(
            username="jogador_b", password="senha12345", first_name="Jogador", last_name="B"
        )
        esporte = Esporte.objects.create(nome="Vôlei")
        PerfilEsporte.objects.create(usuario=self.eu, esporte=esporte, nivel="Intermediário")
        PerfilEsporte.objects.create(usuario=self.outro, esporte=esporte, nivel="Intermediário")
        self.client.force_login(self.eu)

    def test_bloquear_remove_jogador_da_busca_e_impede_interesse(self):
        resposta = self.client.post(reverse("bloquear_jogador", args=[self.outro.id]))
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(Bloqueio.objects.filter(usuario=self.eu, bloqueado=self.outro).exists())

        busca = self.client.get(reverse("encontrar_parceiros"))
        self.assertNotContains(busca, "Jogador B")

        self.client.post(reverse("demonstrar_interesse", args=[self.outro.id]))
        self.assertFalse(Interesse.objects.filter(usuario_origem=self.eu, usuario_destino=self.outro).exists())

    def test_bloqueio_em_sentido_inverso_tambem_oculta_jogador(self):
        Bloqueio.objects.create(usuario=self.outro, bloqueado=self.eu)
        busca = self.client.get(reverse("encontrar_parceiros"))
        self.assertNotContains(busca, "Jogador B")

    def test_desbloquear_remove_bloqueio(self):
        Bloqueio.objects.create(usuario=self.eu, bloqueado=self.outro)
        resposta = self.client.post(reverse("desbloquear_jogador", args=[self.outro.id]))
        self.assertRedirects(resposta, reverse("editar_usuario"))
        self.assertFalse(Bloqueio.objects.filter(usuario=self.eu, bloqueado=self.outro).exists())

    def test_denuncia_e_salva_para_revisao(self):
        resposta = self.client.post(reverse("denunciar_jogador", args=[self.outro.id]), {
            "motivo": "Perfil falso",
            "descricao": "O perfil parece estar usando informações falsas.",
        })
        self.assertRedirects(resposta, reverse("perfil_publico", args=[self.outro.id]))
        denuncia = Denuncia.objects.get(denunciante=self.eu, denunciado=self.outro)
        self.assertEqual(denuncia.status, "Pendente")

    def test_bloqueio_impede_chat_existente(self):
        Match.objects.create(usuario_1=self.eu, usuario_2=self.outro)
        Bloqueio.objects.create(usuario=self.eu, bloqueado=self.outro)
        resposta = self.client.get(reverse("chat", args=[self.outro.id]))
        self.assertRedirects(resposta, reverse("minhas_conversas"))
