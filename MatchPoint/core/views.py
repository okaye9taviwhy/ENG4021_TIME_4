from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions

from .models import (
    PerfilUsuario,
    Esporte,
    PerfilEsporte,
    Interesse,
    Equipe,
    ParticipacaoEquipe,
    Match,
    Conversa,
    Mensagem,
    Bloqueio,
    Denuncia,
    AceiteLegal,
)
def termos_uso(request):
    return render(request, "termos.html")

def politica_privacidade(request):
    return render(request, "privacidade.html")    

@login_required
def seguranca(request):
    """Mantém links antigos funcionando; a gestão fica em Meu perfil."""
    return redirect("editar_usuario")


def ids_usuarios_bloqueados(usuario):
    """Retorna usuários bloqueados por mim ou que me bloquearam."""
    por_mim = Bloqueio.objects.filter(usuario=usuario).values_list(
        "bloqueado_id", flat=True
    )
    por_eles = Bloqueio.objects.filter(bloqueado=usuario).values_list(
        "usuario_id", flat=True
    )
    return set(por_mim).union(por_eles)


@login_required
@require_POST
def bloquear_jogador(request, usuario_id):
    jogador = get_object_or_404(User, pk=usuario_id, is_active=True)
    if jogador == request.user:
        messages.error(request, "Você não pode bloquear a si mesmo.")
    else:
        _, criado = Bloqueio.objects.get_or_create(
            usuario=request.user, bloqueado=jogador
        )
        if criado:
            messages.success(request, "Jogador bloqueado.")
        else:
            messages.info(request, "Esse jogador já está bloqueado.")
    return redirect("perfil_publico", usuario_id=usuario_id)


@login_required
@require_POST
def desbloquear_jogador(request, usuario_id):
    jogador = get_object_or_404(User, pk=usuario_id)
    Bloqueio.objects.filter(usuario=request.user, bloqueado=jogador).delete()
    messages.success(request, "Jogador desbloqueado.")
    destino = request.POST.get("next")
    if destino == "perfil":
        return redirect("perfil_publico", usuario_id=usuario_id)
    return redirect("editar_usuario")


@login_required
@require_POST
def denunciar_jogador(request, usuario_id):
    jogador = get_object_or_404(User, pk=usuario_id, is_active=True)
    motivo = request.POST.get("motivo", "").strip()
    descricao = request.POST.get("descricao", "").strip()

    if jogador == request.user:
        messages.error(request, "Você não pode denunciar a si mesmo.")
    elif not motivo or not descricao:
        messages.error(request, "Informe o motivo e descreva o ocorrido.")
    elif len(motivo) > 100:
        messages.error(request, "O motivo deve ter até 100 caracteres.")
    else:
        Denuncia.objects.create(
            denunciante=request.user,
            denunciado=jogador,
            motivo=motivo,
            descricao=descricao,
        )
        messages.success(request, "Denúncia enviada para análise.")
    return redirect("perfil_publico", usuario_id=usuario_id)

@login_required
def editar_usuario(request):
    usuario = request.user
    perfil, criado = PerfilUsuario.objects.get_or_create(usuario=usuario)

    nomes_esportes = {
        "beach_tennis": "Beach Tennis",
        "tenis": "Tênis",
        "futevolei": "Futevôlei",
        "volei": "Vôlei",
        "padel": "Padel",
        "futebol": "Futebol / Society",
    }

    if request.method == "POST":
        nome = request.POST.get("nome", "").strip()
        senha = request.POST.get("senha", "")
        confirmar_senha = request.POST.get("confirmar_senha", "")

        esportes_selecionados = request.POST.getlist("esportes")
        dias = request.POST.getlist("dias")
        horarios = request.POST.getlist("horarios")

        try:
            idade = int(request.POST.get("idade", ""))

            if not 10 <= idade <= 100:
                raise ValueError

            tempo_jogo = request.POST.get("tempo_jogo", "")
            if tempo_jogo not in [
                "iniciante",
                "menos_1_ano",
                "1_a_3_anos",
                "mais_3_anos",
            ]:
                raise ValueError("Selecione seu tempo de experiência.")


            if senha and senha != confirmar_senha:
                raise ValueError("As senhas não coincidem.")

            if senha and len(senha) < 8:
                raise ValueError("A senha deve ter pelo menos 8 caracteres.")

            partes_nome = nome.split(maxsplit=1)

            with transaction.atomic():
                usuario.first_name = partes_nome[0]
                usuario.last_name = (
                    partes_nome[1] if len(partes_nome) > 1 else ""
                )
                usuario.save()

                perfil.idade = idade
                perfil.tempo_jogo = tempo_jogo
                perfil.dias_disponiveis = dias
                perfil.horarios_disponiveis = horarios

                # Só substitui a foto se uma nova for enviada
                if request.FILES.get("foto_arquivo"):
                    foto = request.FILES["foto_arquivo"]

                    if foto.size > 5 * 1024 * 1024:
                        raise ValueError("A foto deve ter no máximo 5 MB.")

                    try:
                        dimensoes = get_image_dimensions(foto)
                        if dimensoes is None:
                            raise ValueError
                        foto.seek(0)
                    except Exception:
                        raise ValueError("Envie um arquivo de imagem válido.")

                    perfil.foto_arquivo = foto

                perfil.save()

                # Preserva os níveis dos esportes que o usuário já tinha
                niveis_anteriores = {
                    pe.esporte.nome: pe.nivel
                    for pe in PerfilEsporte.objects.filter(usuario=usuario)
                }

                PerfilEsporte.objects.filter(usuario=usuario).delete()

                for codigo in esportes_selecionados:
                    nome_esporte = nomes_esportes.get(codigo)

                    if nome_esporte:
                        esporte, _ = Esporte.objects.get_or_create(
                            nome=nome_esporte
                        )

                        PerfilEsporte.objects.create(
                            usuario=usuario,
                            esporte=esporte,
                            nivel=niveis_anteriores.get(
                                nome_esporte, "Não informado"
                            )
                        )

                if senha:
                    usuario.set_password(senha)
                    usuario.save()
                    update_session_auth_hash(request, usuario)

            messages.success(request, "Perfil atualizado com sucesso!")
            return redirect("editar_usuario")

        except ValueError as erro:
            messages.error(
                request,
                str(erro) if str(erro) else
                "Informe uma idade válida entre 10 e 100 anos."
            )

    esportes_atuais = PerfilEsporte.objects.filter(
        usuario=usuario
    ).select_related("esporte")

    codigos_esportes = {
        "Beach Tennis": "beach_tennis",
        "Tênis": "tenis",
        "Futevôlei": "futevolei",
        "Vôlei": "volei",
        "Padel": "padel",
        "Futebol / Society": "futebol",
    }

    esportes_selecionados = [
        codigos_esportes[pe.esporte.nome]
        for pe in esportes_atuais
        if pe.esporte.nome in codigos_esportes
    ]

    nome_completo = usuario.get_full_name()

    return render(request, "editar_usuario.html", {
        "usuario": usuario,
        "perfil": perfil,
        "nome": nome_completo,
        "esportes_selecionados": esportes_selecionados,
        "dias_selecionados": perfil.dias_disponiveis,
        "horarios_selecionados": perfil.horarios_disponiveis,
        "bloqueios": Bloqueio.objects.filter(usuario=usuario)
            .select_related("bloqueado").order_by("bloqueado__first_name"),
    })


def login_usuario(request):
    erro = ""

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        senha = request.POST.get("senha", "")

        try:
            usuario_email = User.objects.get(email=email)
        except User.DoesNotExist:
            usuario_email = None

        if usuario_email:
            usuario = authenticate(
                request,
                username=usuario_email.username,
                password=senha,
            )

            if usuario is not None:
                login(request, usuario)
                return redirect("home")

        erro = "E-mail ou senha incorretos."

    return render(request, "login.html", {"erro": erro})



def cadastro_usuario(request):
    erro = ""

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        nome = request.POST.get("nome", "").strip()
        email = request.POST.get("email", "").strip().lower()
        senha = request.POST.get("senha", "")
        confirmar_senha = request.POST.get("confirmar_senha", "")

        idade = request.POST.get("idade", "")
        tempo_jogo = request.POST.get("tempo_jogo", "")

        esportes_selecionados = request.POST.getlist("esportes")
        dias = request.POST.getlist("dias")
        horarios = request.POST.getlist("horarios")
        aceitou_documentos = request.POST.get("aceitou_documentos")

        if not aceitou_documentos:
            erro = "É necessário ler e aceitar os Termos de Uso e a Política de Privacidade para criar sua conta."
        elif not username or not nome or not email or not senha:
            erro = "Preencha todos os campos."
        elif tempo_jogo not in [
            "iniciante",
            "menos_1_ano",
            "1_a_3_anos",
            "mais_3_anos",
        ]:
            erro = "Selecione seu tempo de experiência."
        elif senha != confirmar_senha:
            erro = "As senhas não coincidem."
        elif User.objects.filter(email__iexact=email).exists():
            erro = "Este e-mail já está cadastrado."
        elif User.objects.filter(username__iexact=username).exists():
            erro = "Este nome de usuário já está em uso."
        else:
            try:
                idade = int(idade)

                if idade < 10 or idade > 100:
                    raise ValueError

                partes_nome = nome.split(maxsplit=1)

                with transaction.atomic():
                    usuario = User.objects.create_user(
                        username=username,
                        email=email,
                        password=senha,
                        first_name=partes_nome[0],
                        last_name=partes_nome[1] if len(partes_nome) > 1 else "",
                    )

                    perfil = PerfilUsuario.objects.create(
                        usuario=usuario,
                        idade=idade,
                        tempo_jogo=tempo_jogo,
                        dias_disponiveis=dias,
                        horarios_disponiveis=horarios,
                    )
                    AceiteLegal.objects.create(
                        usuario=usuario,
                        versao_termos="1.0",
                        versao_privacidade="1.0",
                    )

                    nomes_esportes = {
                        "beach_tennis": "Beach Tennis",
                        "tenis": "Tênis",
                        "futevolei": "Futevôlei",
                        "volei": "Vôlei",
                        "padel": "Padel",
                        "futebol": "Futebol / Society",
                    }

                    for codigo in esportes_selecionados:
                        nome_esporte = nomes_esportes.get(codigo)

                        if nome_esporte:
                            esporte, _ = Esporte.objects.get_or_create(
                                nome=nome_esporte
                            )

                            PerfilEsporte.objects.create(
                                usuario=usuario,
                                esporte=esporte,
                                nivel="Não informado"
                            )

                login(request, usuario)
                return redirect("home")

            except (ValueError, TypeError):
                erro = "Informe uma idade válida entre 10 e 100 anos."
            except IntegrityError:
                erro = "Não foi possível criar a conta. Tente novamente."

    return render(request, "cadastro.html", {"erro": erro})



def home(request):
    return render(request, "FigmaTela.html")


def como_funciona(request):
    '''
    Esta função exibe a página que explica como o MatchPoint funciona.
    Os textos ficam nas listas abaixo e são exibidos com {% for %}
    na página como_funciona.html.
    O número de jogadores vem do banco de dados e não conta os administradores.
    '''
    passos_jogadores = [
        {
            "titulo": "Crie sua conta",
            "texto": "Cadastre-se com seu nome, e-mail e uma senha.",
        },
        {
            "titulo": "Monte seu perfil",
            "texto": "Adicione sua foto para os outros jogadores saberem com quem vão jogar.",
        },
        {
            "titulo": "Encontre parceiros",
            "texto": "Filtre os jogadores por esporte e nível e demonstre interesse em quem joga como você.",
        },
        {
            "titulo": "Marque o jogo",
            "texto": "Veja as quadras e os amistosos abertos, escolha o melhor horário e vá para a areia.",
        },
    ]

    passos_donos = [
        {
            "titulo": "Crie sua conta",
            "texto": "Cadastre-se com seu nome, e-mail e uma senha, como qualquer jogador.",
        },
        {
            "titulo": "Cadastre sua rede",
            "texto": "Informe a praia, o esporte e os horários em que a sua rede fica disponível.",
        },
        {
            "titulo": "Apareça para os jogadores",
            "texto": "Sua rede passa a ser vista por quem procura um lugar para jogar.",
        },
        {
            "titulo": "Preencha os horários vagos",
            "texto": "Receba os agendamentos e ocupe os horários que ficavam sem ninguém.",
        },
    ]

    esportes = [
        {
            "nome": "Vôlei de praia",
            "formato": "Em duplas ou 4x4",
            "descricao": "Encontre uma dupla fixa ou complete o time que está faltando gente para jogar na areia.",
        },
        {
            "nome": "Beach tennis",
            "formato": "Em duplas ou individual",
            "descricao": "Raquete e bolinha na areia. Encontre alguém do seu nível para bater uma bola na praia.",
        },
    ]

    perguntas = [
        {
            "pergunta": "Preciso pagar para usar o MatchPoint?",
            "resposta": "Não. Criar a conta, montar o perfil e buscar parceiros é gratuito.",
        },
        {
            "pergunta": "Quais esportes posso jogar?",
            "resposta": "O foco do MatchPoint é o vôlei de praia e o beach tennis, nas praias do Rio de Janeiro.",
        },
        {
            "pergunta": "Preciso jogar bem para participar?",
            "resposta": "Não. A busca separa os jogadores em iniciante, intermediário e avançado, para você encontrar quem joga como você.",
        },
        {
            "pergunta": "Como encontro um parceiro?",
            "resposta": "Entre na sua conta, abra Encontrar parceiros, use os filtros e clique em Tenho interesse no jogador que combina com você.",
        },
        {
            "pergunta": "O que é um dono de rede?",
            "resposta": "É quem monta ou administra uma rede na praia, como barracas, escolinhas e arenas, e quer ocupar os horários vagos.",
        },
        {
            "pergunta": "Já posso cadastrar a minha rede?",
            "resposta": "Ainda não. O cadastro de redes está em construção, mas você já pode criar sua conta.",
        },
    ]

    contexto = {
        "passos_jogadores": passos_jogadores,
        "passos_donos": passos_donos,
        "esportes": esportes,
        "perguntas": perguntas,
        "total_jogadores": User.objects.filter(is_superuser=False).count(),
    }
    return render(request, "como_funciona.html", contexto)


@login_required
def lista_de_usuarios(request):
    usuarios = User.objects.all().order_by("first_name")
    return render(request, "lista_de_usuarios.html", {
        "usuarios": usuarios,
    })


# PERFIL PÚBLICO DO JOGADOR - SPRINT 8
# Mostra a foto, o nome e os esportes de um jogador. O e-mail não
# aparece, para proteger a privacidade de quem usa o site.

@login_required
def perfil_publico(request, usuario_id):
    jogador = get_object_or_404(User, pk=usuario_id, is_active=True)

    esportes = (
        PerfilEsporte.objects.filter(usuario=jogador)
        .select_related("esporte").order_by("esporte__nome")
    )
    meus_esportes = set(
        PerfilEsporte.objects.filter(usuario=request.user)
        .values_list("esporte_id", flat=True)
    )
    bloqueado_por_mim = Bloqueio.objects.filter(
        usuario=request.user, bloqueado=jogador
    ).exists()
    bloqueou_voce = Bloqueio.objects.filter(
        usuario=jogador, bloqueado=request.user
    ).exists()
    interacao_bloqueada = bloqueado_por_mim or bloqueou_voce

    interesse_enviado = False
    interesse_recebido = False
    if jogador != request.user and not interacao_bloqueada:
        interesse_enviado = Interesse.objects.filter(
            usuario_origem=request.user, usuario_destino=jogador
        ).exists()
        interesse_recebido = Interesse.objects.filter(
            usuario_origem=jogador, usuario_destino=request.user
        ).exists()

    chat_disponivel = False
    if jogador != request.user and not interacao_bloqueada:
        chat_disponivel = Match.objects.filter(
            Q(usuario_1=request.user, usuario_2=jogador)
            | Q(usuario_1=jogador, usuario_2=request.user)
        ).exists()

    return render(request, "perfil_publico.html", {
        "jogador": jogador,
        "esportes": esportes,
        "meus_esportes": meus_esportes,
        "e_voce": jogador == request.user,
        "interesse_enviado": interesse_enviado,
        "interesse_recebido": interesse_recebido,
        "bloqueado_por_mim": bloqueado_por_mim,
        "bloqueou_voce": bloqueou_voce,
        "interacao_bloqueada": interacao_bloqueada,
        "chat_disponivel": chat_disponivel,
    })


@login_required
def remover_usuario(request):
    if request.method == "POST":
        request.user.delete()
        return redirect("home")

    return render(request, "remover_usuario.html")



@login_required
def encontrar_parceiros(request):
    esporte_selecionado = request.GET.get("esporte", "")
    nivel_selecionado = request.GET.get("nivel", "")
    search_query = request.GET.get("search", "").strip()

    ids_bloqueados = ids_usuarios_bloqueados(request.user)
    jogadores = (
        PerfilEsporte.objects
        .select_related("usuario", "esporte")
        .exclude(usuario=request.user)
        .exclude(usuario_id__in=ids_bloqueados)
    )

    if esporte_selecionado.isdigit():
        jogadores = jogadores.filter(
            esporte_id=int(esporte_selecionado)
        )

    if nivel_selecionado in [
        "Iniciante", "Intermediário", "Avançado"
    ]:
        jogadores = jogadores.filter(nivel=nivel_selecionado)

    # Cada palavra da busca precisa aparecer no nome, no sobrenome
    # ou no usuário. Assim "Ana Silva" encontra a Ana Silva.
    for palavra in search_query.split():
        jogadores = jogadores.filter(
            Q(usuario__first_name__icontains=palavra)
            | Q(usuario__last_name__icontains=palavra)
            | Q(usuario__username__icontains=palavra)
        )

    return render(request, "encontrar_parceiros.html", {
        "jogadores": jogadores,
        "esportes": Esporte.objects.all().order_by("nome"),
        "esporte_selecionado": esporte_selecionado,
        "nivel_selecionado": nivel_selecionado,
        "search_query": search_query,
    })


@login_required
def demonstrar_interesse(request, usuario_id):
    if request.method != "POST":
        return redirect("encontrar_parceiros")

    jogador = get_object_or_404(User, pk=usuario_id)

    if jogador == request.user:
        messages.error(request, "Você não pode demonstrar interesse em si mesmo.")
    elif jogador.id in ids_usuarios_bloqueados(request.user):
        messages.error(request, "Não é possível interagir com esse jogador.")
    else:
        _, criado = Interesse.objects.get_or_create(
            usuario_origem=request.user,
            usuario_destino=jogador,
        )

        if criado:
            messages.success(
                request, "Interesse demonstrado com sucesso!"
            )
        else:
            messages.info(
                request,
                "Você já demonstrou interesse nessa pessoa."
            )

    return redirect("encontrar_parceiros")


# INTERESSES RECEBIDOS E ENVIADOS - SPRINT 8
# Quem recebe um interesse pode aceitar ou recusar. Quando aceita,
# os dois jogadores dão match.

@login_required
def meus_interesses(request):
    ids_bloqueados = ids_usuarios_bloqueados(request.user)
    recebidos = (
        Interesse.objects
        .filter(usuario_destino=request.user)
        .exclude(usuario_origem_id__in=ids_bloqueados)
        .select_related("usuario_origem__perfil")
        .order_by("-data_hora")
    )

    enviados = (
        Interesse.objects
        .filter(usuario_origem=request.user)
        .exclude(usuario_destino_id__in=ids_bloqueados)
        .select_related("usuario_destino__perfil")
        .order_by("-data_hora")
    )

    pendentes = 0
    for interesse in recebidos:
        if interesse.status == "pendente":
            pendentes += 1

    return render(request, "interesses.html", {
        "recebidos": recebidos,
        "enviados": enviados,
        "pendentes": pendentes,
    })


@login_required
def responder_interesse(request, interesse_id):
    if request.method != "POST":
        return redirect("meus_interesses")

    # Só quem recebeu o interesse pode responder
    interesse = get_object_or_404(
        Interesse,
        pk=interesse_id,
        usuario_destino=request.user,
    )
    jogador = interesse.usuario_origem
    nome = jogador.get_full_name() or jogador.username
    resposta = request.POST.get("resposta")

    if jogador.id in ids_usuarios_bloqueados(request.user):
        messages.error(request, "Não é possível responder a esse interesse porque existe um bloqueio entre as contas.")
        return redirect("meus_interesses")

    if interesse.status != "pendente":
        messages.info(request, "Você já respondeu esse interesse.")

    elif resposta == "aceito":
        interesse.status = "aceito"
        interesse.save()

        # Cria o match, se os dois ainda não tiverem um
        ja_tem_match = (
            Match.objects.filter(usuario_1=jogador, usuario_2=request.user)
            | Match.objects.filter(usuario_1=request.user, usuario_2=jogador)
        ).exists()

        if not ja_tem_match:
            Match.objects.create(usuario_1=jogador, usuario_2=request.user)

        messages.success(request, f"Deu match com {nome}!")

    elif resposta == "recusado":
        interesse.status = "recusado"
        interesse.save()
        messages.info(request, f"Você recusou o interesse de {nome}.")

    return redirect("meus_interesses")


@login_required
def agendar_quadras(request):
    quadras = [
        {
            "nome": "Rede do Posto 9",
            "esporte": "Vôlei de praia",
            "detalhes": "Dupla · 2 de 4 vagas · Todos os níveis",
            "horario": "Hoje · 17:00",
        },
        {
            "nome": "Quadra de Areia Copacabana",
            "esporte": "Beach tennis",
            "detalhes": "Dupla · 1 de 2 vagas · Intermediário",
            "horario": "Amanhã · 08:00",
        },
        {
            "nome": "Arena Leblon",
            "esporte": "Vôlei de praia",
            "detalhes": "4x4 · 3 de 8 vagas · Iniciante",
            "horario": "Sáb · 09:30",
        },
        {
            "nome": "Quadra de Saibro 3",
            "esporte": "Tênis",
            "detalhes": "Individual · 1 de 2 vagas · Intermediário",
            "horario": "Dom · 10:00",
        },
        {
            "nome": "Arena Central",
            "esporte": "Futsal",
            "detalhes": "5x5 · 7 de 10 vagas · Todos os níveis",
            "horario": "Sáb · 20:00",
        },
    ]

    return render(
        request,
        "agendar_quadras.html",
        {"quadras": quadras},
    )

@login_required
def amistosos(request):
    '''
    Esta função exibe os amistosos abertos para participação.
    Por enquanto os dados são de exemplo, porque ainda não existe
    uma tabela de amistosos no banco de dados.
    Ela utiliza a página amistosos.html para exibir os amistosos.
    '''
    amistosos = [
        {
            'nome': 'Furacão FC x Real Vizinhança',
            'esporte': 'Futsal',
            'detalhes': 'Faltam 2 jogadores · Intermediário · Arena Central',
            'horario': 'Sáb · 16:00',
        },
        {
            'nome': 'Torneio 4x4 de Verão',
            'esporte': 'Vôlei de praia',
            'detalhes': '8 times inscritos · Todos os níveis · Posto 9',
            'horario': 'Dom · 10:00',
        },
        {
            'nome': 'Praia Fest — Duplas',
            'esporte': 'Vôlei de praia',
            'detalhes': 'Faltam 3 duplas · Iniciante · Leblon',
            'horario': 'Sex · 18:00',
        },
        {
            'nome': 'Copa das Duplas Mistas',
            'esporte': 'Beach tennis',
            'detalhes': '6 duplas inscritas · Avançado · Copacabana',
            'horario': 'Qua · 19:30',
        },
        {
            'nome': 'Amistoso Vila Norte',
            'esporte': 'Futsal',
            'detalhes': 'Faltam 5 jogadores · Todos os níveis · Ginásio Vila Norte',
            'horario': 'Ter · 20:30',
        },
    ]
    contexto = {
        'amistosos': amistosos,
    }
    return render(request, 'amistosos.html', contexto)


# SUGESTÕES DE PARCEIROS - SPRINT 8
# Sugere jogadores que praticam os mesmos esportes que o usuário,
# com o nível mais parecido primeiro.

NIVEIS = ["Iniciante", "Intermediário", "Avançado"]
MAXIMO_SUGESTOES = 12


@login_required
def sugestoes_parceiros(request):
    meus_esportes = (
        PerfilEsporte.objects
        .filter(usuario=request.user)
        .select_related("esporte")
        .order_by("esporte__nome")
    )

    # Nível do usuário em cada esporte
    meus_niveis = {}
    for perfil in meus_esportes:
        meus_niveis[perfil.esporte_id] = perfil.nivel

    ids_bloqueados = ids_usuarios_bloqueados(request.user)
    perfis = (
        PerfilEsporte.objects
        .filter(esporte_id__in=list(meus_niveis), usuario__is_active=True)
        .exclude(usuario=request.user)
        .exclude(usuario_id__in=ids_bloqueados)
        .select_related("usuario__perfil", "esporte")
    )

    # Junta os esportes em comum de cada jogador
    jogadores = {}

    for perfil in perfis:
        meu_nivel = meus_niveis[perfil.esporte_id]

        if perfil.nivel not in NIVEIS or meu_nivel not in NIVEIS:
            continue

        diferenca = abs(NIVEIS.index(perfil.nivel) - NIVEIS.index(meu_nivel))

        # Só sugere quem está no mesmo nível ou em um nível vizinho
        if diferenca > 1:
            continue

        if perfil.usuario_id not in jogadores:
            jogadores[perfil.usuario_id] = {
                "usuario": perfil.usuario,
                "esportes": [],
                "diferenca": diferenca,
            }

        jogador = jogadores[perfil.usuario_id]
        jogador["esportes"].append(perfil)
        jogador["diferenca"] = min(jogador["diferenca"], diferenca)

    sugestoes = list(jogadores.values())

    # Primeiro quem tem o mesmo nível, depois quem tem mais esportes
    # em comum, e por último em ordem alfabética
    sugestoes.sort(key=lambda jogador: (
        jogador["diferenca"],
        -len(jogador["esportes"]),
        jogador["usuario"].get_full_name().lower(),
    ))

    return render(request, "sugestoes.html", {
        "meus_esportes": meus_esportes,
        "sugestoes": sugestoes[:MAXIMO_SUGESTOES],
    })


# EQUIPES ESPORTIVAS - SPRINT 7


# Página principal das equipes
@login_required
def equipes(request):
    usuario = request.user

    # O criador da equipe é sempre o usuário autenticado.
    if request.method == "POST":
        nome = request.POST.get("nome", "").strip()
        esporte_id = request.POST.get("esporte")
        esporte = Esporte.objects.filter(id=esporte_id).first()

        if nome and esporte:
            equipe = Equipe.objects.create(
                nome=nome,
                esporte=esporte,
                criador=usuario
            )
            ParticipacaoEquipe.objects.get_or_create(
                equipe=equipe,
                usuario=usuario,
                defaults={"status": "aceito"}
            )
            return redirect("equipes")

    lista_equipes = list(Equipe.objects.select_related("esporte", "criador"))
    for equipe in lista_equipes:
        equipe.status_usuario = ParticipacaoEquipe.objects.filter(
            equipe=equipe, usuario=usuario
        ).values_list("status", flat=True).first()

    esportes = Esporte.objects.all()
    participacoes = ParticipacaoEquipe.objects.select_related(
        "equipe", "usuario"
    ).all()

    return render(request, "equipes.html", {
        "equipes": lista_equipes,
        "esportes": esportes,
        "participacoes": participacoes,
        "usuario_atual": usuario
    })


@login_required
@require_POST
def solicitar_entrada(request, equipe_id):
    usuario = request.user
    equipe = get_object_or_404(Equipe, id=equipe_id)

    # O criador já faz parte da própria equipe.
    if equipe.criador_id != usuario.id:
        participacao, criada = ParticipacaoEquipe.objects.get_or_create(
            equipe=equipe,
            usuario=usuario,
            defaults={"status": "pendente"}
        )
        if not criada and participacao.status == "recusado":
            participacao.status = "pendente"
            participacao.save(update_fields=["status"])

    return redirect("equipes")


@login_required
@require_POST
def responder_solicitacao(request, participacao_id):
    participacao = get_object_or_404(
        ParticipacaoEquipe.objects.select_related("equipe"),
        id=participacao_id
    )
    resposta = request.POST.get("resposta")

    # Somente o criador da equipe pode responder a solicitações pendentes.
    if (
        participacao.equipe.criador_id == request.user.id
        and participacao.status == "pendente"
        and resposta in ["aceito", "recusado"]
    ):
        participacao.status = resposta
        participacao.save(update_fields=["status"])

    return redirect("equipes")


@login_required
def perfil_equipe(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)
    esportes = PerfilEsporte.objects.filter(
        usuario=usuario
    ).select_related("esporte")

    return render(request, "perfil_equipe.html", {
        "usuario": usuario,
        "esportes": esportes
    })


# Mensagens: conversas reais entre contas autenticadas com match aceito.
@login_required
def minhas_conversas(request):
    ids_bloqueados = ids_usuarios_bloqueados(request.user)
    matches = Match.objects.filter(
        Q(usuario_1=request.user) | Q(usuario_2=request.user)
    ).select_related("usuario_1", "usuario_2").order_by("-data_hora")

    matches_visiveis = []
    for match in matches:
        outro = match.usuario_2 if match.usuario_1_id == request.user.id else match.usuario_1
        if outro.id not in ids_bloqueados:
            matches_visiveis.append(match)

    return render(request, "conversas.html", {
        "matches": matches_visiveis,
        "usuario_atual": request.user,
    })


@login_required
def chat(request, usuario_id):
    destinatario = get_object_or_404(User, pk=usuario_id, is_active=True)

    if destinatario == request.user:
        messages.error(request, "Você não pode conversar consigo mesmo.")
        return redirect("minhas_conversas")

    if destinatario.id in ids_usuarios_bloqueados(request.user):
        messages.error(request, "Não é possível abrir esta conversa porque existe um bloqueio entre as contas.")
        return redirect("minhas_conversas")
    # Impedir conversa entre jogadores bloqueados
    if existe_bloqueio(usuario, destinatario):

        request.session["aviso_chat"] = (
            "Esta conversa esta indisponivel devido a um bloqueio."
        )

    return redirect("minhas_conversas")

    match = Match.objects.filter(
        Q(usuario_1=request.user, usuario_2=destinatario)
        | Q(usuario_1=destinatario, usuario_2=request.user)
    ).first()
    if match is None:
        messages.info(request, "A conversa só fica disponível depois de um match.")
        return redirect("minhas_conversas")

    conversa, _ = Conversa.objects.get_or_create(match=match)

    if request.method == "POST":
        texto = request.POST.get("texto", "").strip()
        if texto:
            Mensagem.objects.create(
                conversa=conversa,
                remetente=request.user,
                texto=texto,
            )
        return redirect("chat", usuario_id=destinatario.id)

    return render(request, "chat.html", {
        "destinatario": destinatario,
        "usuario_atual": request.user,
        "mensagens": Mensagem.objects.filter(conversa=conversa).select_related("remetente"),
    })

# SISTEMA DE SEGURANCA - SPRINT FINAL


# Verificar se existe bloqueio entre dois jogadores
def existe_bloqueio(usuario, outro_usuario):

    bloqueio1 = Bloqueio.objects.filter(
        usuario=usuario,
        bloqueado=outro_usuario
    ).exists()

    bloqueio2 = Bloqueio.objects.filter(
        usuario=outro_usuario,
        bloqueado=usuario
    ).exists()

    return bloqueio1 or bloqueio2


# Pagina de seguranca
def seguranca(request):

    if not teste_local(request):
        return redirect("home")

    usuario = jogador_atual(request)

    jogadores = User.objects.filter(
        username__startswith="teste_equipe_"
    ).exclude(id=usuario.id)

    bloqueios = Bloqueio.objects.filter(
        usuario=usuario
    )

    denuncias = Denuncia.objects.filter(
        denunciante=usuario
    ).order_by("-data_hora")

    aviso = ""

    if request.method == "POST":

        jogador_id = request.POST.get("jogador")
        acao = request.POST.get("acao")

        jogador = get_object_or_404(
            jogadores,
            id=jogador_id
        )

        # Bloquear jogador
        if acao == "bloquear":

            Bloqueio.objects.get_or_create(
                usuario=usuario,
                bloqueado=jogador
            )

            aviso = "Jogador bloqueado com sucesso!"

        # Desbloquear jogador
        elif acao == "desbloquear":

            Bloqueio.objects.filter(
                usuario=usuario,
                bloqueado=jogador
            ).delete()

            aviso = "Jogador desbloqueado com sucesso!"

        # Denunciar jogador
        elif acao == "denunciar":

            motivo = request.POST.get("motivo", "")
            descricao = request.POST.get(
                "descricao", ""
            ).strip()

            motivos_validos = [
                "Comportamento inadequado",
                "Ofensas",
                "Perfil falso",
                "Spam",
                "Outro"
            ]

            if motivo in motivos_validos and descricao:

                Denuncia.objects.create(
                    denunciante=usuario,
                    denunciado=jogador,
                    motivo=motivo,
                    descricao=descricao
                )

                aviso = "Denuncia enviada com sucesso!"

            else:

                aviso = "Preencha o motivo e a descricao."

        request.session["aviso_seguranca"] = aviso

        return redirect("seguranca")

    aviso = request.session.pop(
        "aviso_seguranca", ""
    )

    return render(request, "seguranca.html", {
        "usuario_atual": usuario,
        "jogadores": jogadores,
        "bloqueios": bloqueios,
        "denuncias": denuncias,
        "aviso": aviso
    })
