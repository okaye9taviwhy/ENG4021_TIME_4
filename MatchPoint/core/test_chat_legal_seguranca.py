from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import AceiteLegal, Bloqueio, Conversa, Match, Mensagem


class ChatLegalESegurancaTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username="jogador_a",
            email="a@example.com",
            password="senha12345",
            first_name="Jogador",
            last_name="A",
        )
        self.outro = User.objects.create_user(
            username="jogador_b",
            email="b@example.com",
            password="senha12345",
            first_name="Jogador",
            last_name="B",
        )
        self.client.force_login(self.usuario)

    def test_chat_exige_match(self):
        resposta = self.client.get(
            reverse("chat", args=[self.outro.id])
        )
        self.assertRedirects(resposta, reverse("minhas_conversas"))
        self.assertEqual(Conversa.objects.count(), 0)

    def test_chat_abre_e_salva_mensagem_depois_do_match(self):
        Match.objects.create(usuario_1=self.usuario, usuario_2=self.outro)

        resposta = self.client.get(
            reverse("chat", args=[self.outro.id])
        )
        self.assertEqual(resposta.status_code, 200)

        resposta = self.client.post(
            reverse("chat", args=[self.outro.id]),
            {"texto": "Oi, vamos jogar?"},
        )
        self.assertRedirects(resposta, reverse("chat", args=[self.outro.id]))
        self.assertEqual(Mensagem.objects.count(), 1)
        self.assertEqual(Mensagem.objects.first().remetente, self.usuario)

    def test_bloqueio_impede_conversa(self):
        Match.objects.create(usuario_1=self.usuario, usuario_2=self.outro)
        Bloqueio.objects.create(usuario=self.usuario, bloqueado=self.outro)

        resposta = self.client.get(
            reverse("chat", args=[self.outro.id])
        )
        self.assertRedirects(resposta, reverse("minhas_conversas"))
        self.assertEqual(Mensagem.objects.count(), 0)

    def test_lista_de_conversas_exibe_match(self):
        Match.objects.create(usuario_1=self.usuario, usuario_2=self.outro)
        resposta = self.client.get(reverse("minhas_conversas"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Jogador B")
        self.assertContains(resposta, reverse("chat", args=[self.outro.id]))

    def test_pagina_de_seguranca_exige_login(self):
        self.client.logout()
        resposta = self.client.get(reverse("seguranca"))
        self.assertRedirects(
            resposta,
            f"/usuario/login/?next={reverse('seguranca')}",
        )

    def test_termos_e_privacidade_estao_publicados(self):
        self.assertEqual(self.client.get(reverse("termos")).status_code, 200)
        self.assertEqual(self.client.get(reverse("privacidade")).status_code, 200)

    def test_cadastro_nao_aceita_sem_checkbox_legal(self):
        resposta = self.client.post(reverse("cadastro"), {
            "username": "novo_usuario",
            "nome": "Novo Usuario",
            "email": "novo@example.com",
            "senha": "senha12345",
            "confirmar_senha": "senha12345",
            "idade": "22",
            "tempo_jogo": "iniciante",
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(User.objects.filter(username="novo_usuario").exists())
        self.assertContains(resposta, "É necessário ler e aceitar")

    def test_cadastro_registra_versoes_aceitas(self):
        resposta = self.client.post(reverse("cadastro"), {
            "username": "novo_usuario",
            "nome": "Novo Usuario",
            "email": "novo@example.com",
            "senha": "senha12345",
            "confirmar_senha": "senha12345",
            "idade": "22",
            "tempo_jogo": "iniciante",
            "aceitou_documentos": "on",
        })
        self.assertRedirects(resposta, reverse("home"))
        novo_usuario = User.objects.get(username="novo_usuario")
        aceite = AceiteLegal.objects.get(usuario=novo_usuario)
        self.assertEqual(aceite.versao_termos, "1.0")
        self.assertEqual(aceite.versao_privacidade, "1.0")

    def test_excluir_conta_exige_confirmacao_post(self):
        resposta = self.client.get(reverse("remover_usuario"))
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.usuario.pk).exists())

        resposta = self.client.post(reverse("remover_usuario"))
        self.assertRedirects(resposta, reverse("home"))
        self.assertFalse(User.objects.filter(pk=self.usuario.pk).exists())
