# LoL Pick Helper 3.0

Programa para Windows que acompanha a seleção de campeões do League of Legends e mostra, **com base em estatísticas**, qual campeão da sua lista tem o melhor matchup contra o time inimigo.

A interface mostra as artes oficiais dos campeões (do Data Dragon da Riot), o time inimigo, a melhor escolha com o detalhamento da nota e as alternativas, que você pode clicar para comparar.

Ele **só sugere**. Não clica, não escolhe e não trava nada: quem trava é você. 

## Instalar

1. Baixe o **`LoLPickHelper-Setup-x.y.z.exe`** mais recente na página de versões: https://github.com/EnzoCoutinh0/lol-pick-helper/releases/latest
2. Abra e siga o assistente (não precisa ser administrador). Ele cria atalhos no menu Iniciar e na área de trabalho e, se faltar, instala o Microsoft Edge WebView2.
3. Para desinstalar: *Configurações do Windows → Aplicativos → LoL Pick Helper*.

**Atualizações:** quando sair uma versão nova, aparece um aviso no topo do programa. Clique em **Atualizar agora**: ele baixa, instala e abre de novo sozinho. Suas listas e dados ficam guardados.

Se o Windows mostrar "O Windows protegeu o computador", clique em *Mais informações → Executar assim mesmo* (o instalador não tem assinatura digital paga).

### Gerar o instalador você mesmo (opcional)

Com Python 3 e Inno Setup 6 instalados, dê dois cliques em `build.bat`. O instalador fica na pasta `Output`.

## Interface

- **Seleção:** durante a seleção de campeões, mostra o time inimigo (com o provável adversário de rota destacado em dourado), a arte do campeão recomendado, a vantagem estimada e de onde ela vem: força no patch, matchup de rota, resto do time, seu histórico, seu domínio e seus ajustes. Clique numa alternativa para comparar.
- **Seus campeões:** sua lista por posição, com as artes. Clique nas estrelas para mudar o domínio, em **+** para adicionar (com busca) e em **Ajustar matchups** para corrigir as estatísticas com a sua experiência.
- **Runas e feitiços por confronto:** na Seleção, quando o adversário de rota é conhecido, aparece a página de runas completa (runa principal, secundárias e atributos, com ícones), os feitiços e os itens recomendados contra ele. A recomendação é a de melhor taxa de vitória entre as opções com amostra grande o bastante (pelo menos 1/4 dos jogos da mais popular), e mostra em quantos % dos jogos ela é usada.
- **Formas de jogar:** em cada campeão (em Seus campeões, na Seleção ou na tela Comparar), mostra os estilos de jogo que aparecem nos confrontos mais comuns dele na rota, agrupados por runa principal e árvore secundária (ex.: *Conquistador com Determinação*, com Demolir e Osso Revestido), cada um com taxa de vitória, % dos jogos e a página completa; mais as combinações de feitiços e de itens principais.
- **Comparar matchup:** escolha dois campeões e a rota (ex.: Hwei x Akali no Mid ou no Top) e veja, com dados globais do OP.GG: a taxa de vitória de cada um nesse confronto e em quantas partidas, quem tem vantagem na rota e mais abates solo, o estilo recomendado, a força de cada um na rota (vitória, escolha, banimento, KDA, tier), a vitória por duração da partida e a build, runas, feitiços e ordem de habilidades mais usadas contra o outro. Na Seleção, clique num inimigo (ou em “Ver o confronto em detalhe”) para abrir direto essa comparação.
- **Sugestões de ban:** na sua vez de banir (ou antes de o time inimigo escolher), mostra os 3 campeões que mais atrapalham a sua lista na sua rota.
- **Pick às cegas, composição e sinergia:** sem adversário de rota conhecido, a nota pesa o pior matchup comum; também considera o equilíbrio de dano físico/mágico do seu time, a falta de linha de frente e a sinergia com os aliados já escolhidos.
- **Aplicar no cliente:** os botões *Aplicar runas no cliente* e *Aplicar feitiços* criam a página de runas "LoL Pick Helper" e trocam os feitiços (mantendo o Flash na tecla que você já usa). Só acontece quando você clica.
- **Histórico:** cada partida registra o recomendado, o que você jogou, o adversário e o resultado, e mostra a sua taxa de vitória seguindo ou não a recomendação.
- **Modo compacto:** o botão no pé da barra lateral deixa só a recomendação numa janela pequena; *Expandir* volta ao normal.
- **Estatísticas** e **Ajustes:** chave da API, coleta de partidas, pesos da nota e pasta do jogo. Tudo é salvo na hora.

A interface usa o Microsoft Edge WebView2, que já vem no Windows 10 e 11. Se o seu PC não tiver, o programa abre a interface simples da versão anterior (e grava o motivo em `%APPDATA%\LoLPickHelper\erro_interface.log`). Para instalar o WebView2: https://developer.microsoft.com/microsoft-edge/webview2/

As artes dos campeões são baixadas uma vez (do Data Dragon da Riot ou, se falhar, do próprio cliente do LoL) e ficam guardadas em `%APPDATA%\LoLPickHelper\images`. Depois disso aparecem mesmo sem internet. Enquanto uma arte grande ainda não baixou, aparece o ícone do campeão no lugar; as artes dos seus campeões são baixadas em segundo plano assim que o programa abre.

## Primeiro uso

**Não precisa de chave nenhuma.** Por padrão as estatísticas vêm do **OP.GG**, pelo serviço de dados público que o próprio OP.GG oferece para outros apps.

1. Em **Seus campeões**, coloque o seu **Riot ID** (ex.: `Nome#BR1`), confira a região e clique em **Montar minha lista**.
2. O programa olha a sua temporada ranqueada e as suas últimas 20 partidas no OP.GG e monta a lista sozinho: cada campeão vai para as posições em que você realmente jogou com ele (ou, sem partidas recentes, para a posição em que ele costuma ser jogado).
3. Pronto. A lista se atualiza sozinha a cada 30 minutos enquanto o programa está aberto (dá para desligar em **Atualizar sozinho**). Os matchups dos seus campeões são baixados em segundo plano e atualizados a cada 12 horas. Precisa de internet.

### As estrelas (domínio)

Calculadas pelas suas partidas com o campeão:

- **experiência:** 8 ou mais jogos = +1 estrela, 25+ = +2, 60+ = +3 (sobre 1 estrela de base)
- **desempenho:** taxa de vitória (suavizada para poucos jogos) de 55% ou mais = +1, de 46% ou menos = −1

O cartão mostra os números (ex.: *40 jogos, 65% de vitória*). Se você clicar nas estrelas, o campeão vira **seu ajuste** e não é mais mudado nas atualizações. Se remover um campeão automático, ele não volta sozinho (o botão **Trazer de volta** desfaz).

### Seus matchups

A cada atualização o programa guarda contra quem você jogou na rota e se ganhou (até as suas 300 partidas mais recentes). Esse recorde entra na nota (ex.: *você vs Zed 4V/1D*) e aparece em **Matchups**, em cada campeão, junto com os melhores e piores matchups dele no OP.GG.

O que vem do OP.GG: a taxa de vitória de cada campeão na rota, a taxa de vitória contra cada adversário de rota e em que posição cada campeão costuma ser jogado (para descobrir quem é o seu adversário de rota).

### Opcional: suas próprias partidas, com chave da Riot

Se preferir montar a sua própria base, escolha **Minhas partidas, com chave da Riot** na aba Estatísticas:

1. Clique em **Pegar chave**, entre com a sua conta Riot e copie a *Development API Key* (grátis, vale 24 horas).
2. Clique em **Baixar partidas** para pegar partidas de elo alto (umas 50 por minuto) e em **Importar meu histórico** para as suas últimas 100 partidas.

Esse modo também considera os outros inimigos (não só o de rota), mas precisa de umas 2.000 partidas para ficar confiável.

## Como a nota é calculada

Para cada campeão da sua lista, na sua posição:

- **Taxa de vitória geral** do campeão nessa posição (no OP.GG, do patch atual; nas suas partidas, dos 2 patches mais recentes).
- **Matchup contra o adversário de rota:** o programa descobre qual inimigo deve ser o seu adversário de rota, pela posição em que cada campeão costuma ser jogado, e compara a taxa de vitória contra ele com a geral. Esse é o fator que mais pesa.
- **Contra os outros inimigos:** o mesmo cálculo, com peso menor (só no modo com as suas partidas).
- **Seu histórico:** se você ganha mais (ou menos) que a média com esse campeão e o seu recorde contra o adversário de rota (pelo Riot ID no OP.GG, ou pelo histórico importado).
- **Seu domínio** (1 a 5) da aba *Campeões*.
- **Ajuste manual** (opcional), se você discordar das estatísticas em algum matchup.

O resultado aparece como **vantagem estimada**: +5 é um pick bem favorável, -5 é bem desfavorável. Na aba **Ajustes** você escolhe se quer dar mais peso ao seu domínio ou às estatísticas.

## Durante a partida

Deixe o programa aberto. Quando a seleção de campeões começa, a janela vem para a frente e mostra a melhor escolha, os números que levaram a ela e as alternativas. Ela atualiza a cada pick e ban.

## Bom saber

- O programa precisa do Python só para gerar o instalador: o `build.bat` instala sozinho o PyInstaller e o pywebview.
- Os campeões inimigos só aparecem depois que eles travam (o jogo não mostra os hovers deles).
- Se o programa não achar o jogo, coloque a pasta de instalação do LoL em **Ajustes**.
- Seus dados ficam em `%APPDATA%\LoLPickHelper`: as listas, a chave e o banco de partidas (`stats.sqlite3`). Desinstalar não apaga esses dados.
- Se você usar a chave da API, ela fica salva no seu PC sem criptografia. Não compartilhe a pasta de dados.
- Os dados do OP.GG ficam guardados em `opgg_cache.json`, na pasta de dados. O botão **Atualizar agora** baixa tudo de novo.
- Se o Windows mostrar "O Windows protegeu o computador", clique em *Mais informações → Executar assim mesmo* (o programa não tem assinatura digital).

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `main.py` | Abre o programa (interface nova ou, se faltar o WebView2, a simples) |
| `webapp.py` | Ligação entre a interface nova e o resto do programa |
| `ui/index.html` | A interface nova |
| `app.py` | Interface simples (plano B) |
| `core.py` | Leitura do cliente e cálculo da nota |
| `opgg.py` | Estatísticas do OP.GG (padrão, sem chave) |
| `stats.py` | Coleta de partidas pela API da Riot (opcional) |
| `default_config.json` | Configuração inicial de exemplo |
| `build.bat` | Gera o instalador no seu PC (opcional) |
| `app.ico` | Ícone do programa |
| `NOVIDADES.md` | O que mudou na versão |
| `installer.iss` | Configuração do instalador (Inno Setup) |
| `.github/workflows/build.yml` | Gera e publica o instalador a cada versão |
