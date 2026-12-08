# LoL Pick Helper

Assistente para a seleção de campeões do **League of Legends** e para montar comps de **TFT**. Ele mostra, com estatísticas do OP.GG e o seu próprio histórico, qual campeão da sua lista tem a melhor chance contra o time inimigo, com runas, feitiços e itens para o confronto.

**[Baixar a versão mais recente para Windows](https://github.com/EnzoCoutinh0/lol-pick-helper/releases/latest)**

O programa **só sugere**: não clica, não escolhe e não trava campeões por você. As únicas ações no cliente (criar a página de runas e trocar os feitiços) acontecem quando você clica no botão.

## O que ele faz

**Seleção de campeões (Summoner's Rift)**
- Recomenda o melhor campeão da sua lista contra o time inimigo, pesando o matchup de rota, a força no patch, a sinergia com os aliados, a composição do time e o seu histórico.
- Pick às cegas: quando o adversário de rota ainda não escolheu, considera o pior matchup comum de cada campeão.
- Sugere bans na sua vez de banir.
- Mostra a página de runas, os feitiços e os itens recomendados contra o adversário e aplica no cliente com um clique.

**Outros modos**
- **ARAM e ARAM: Caos:** compara o seu campeão com os do banco e diz se vale trocar; no Caos, mostra os melhores aprimoramentos.
- **ARAM, ARAM: Caos e Arena:** ranking completo de campeões e, para cada campeão, todos os aprimoramentos e itens (prismáticos na Arena) do melhor para o pior, com partidas reais da API da Riot. Duplas mais fortes da Arena.
- **TFT:** itens a montar a partir dos componentes que você tem e aumentos que combinam com a comp.
- **Histórico:** resumo pós-jogo, sua análise individual (melhores campeões, piores confrontos, vitória por rota, KDA e farm por semana), comparação com um amigo e o histórico de patches de todos os campeões.
- **Seleção de campeões:** análise das duas composições, guia de como jogar contra o adversário e duplas que combinam com o seu parceiro.
- **Análise das partidas:** momentos importantes de cada partida e padrões que se repetem nas derrotas.
- **Assistente na partida:** objetivos, ouro pelos itens, farm e opções de itens, só com o que o jogo já mostra.
- **Página do campeão:** clique num campeão para ver as melhores runas (com aplicar no cliente), feitiços, ordem de habilidades, itens e contra quem ele é forte ou fraco, pelos dados do OP.GG.
- **Counters do oponente de rota:** quando o provável inimigo da sua rota é escolhido, o programa lista os campeões que mais vencem ele nessa rota (dados do OP.GG), marcando os que estão na sua lista.
- **Arena:** os campeões mais fortes agora (MetaBot.GG) combinados com a sua lista e o seu duo.
- **TFT:** comps do meta com tier, estatísticas, itens, traços e posicionamento no tabuleiro, mais uma janela por cima do jogo com a comp escolhida e o destaque (beta) das unidades que aparecem na loja.

**Seu jogo**
- Monta a lista dos seus campeões sozinho a partir do seu Riot ID, com estrelas calculadas pelo seu desempenho.
- Compara qualquer confronto (ex.: Hwei x Akali no Mid) com taxa de vitória, vantagem na rota, builds e formas de jogar.
- Histórico com o que foi recomendado, o que você jogou e o resultado.
- Modo compacto para deixar ao lado do cliente.

## Instalar

1. Baixe o **`LoLPickHelper-Setup-x.y.z.exe`** em [Versões](https://github.com/EnzoCoutinh0/lol-pick-helper/releases/latest).
2. Abra e siga o assistente (não precisa ser administrador). Ele cria atalhos no menu Iniciar e na área de trabalho e, se faltar, instala o Microsoft Edge WebView2.
3. Para desinstalar: *Configurações do Windows → Aplicativos → LoL Pick Helper*.

Quando sair uma versão nova, aparece um aviso no topo do programa: **Atualizar agora** baixa, instala e reabre sozinho, mantendo os seus dados.

Se o Windows mostrar "O Windows protegeu o computador", clique em *Mais informações → Executar assim mesmo* (o instalador não tem assinatura digital paga).

## Privacidade

- Tudo fica no seu computador, em `%APPDATA%\LoLPickHelper`. Não há conta nem servidor próprio.
- O programa conversa com o cliente do LoL só no seu PC, consulta o OP.GG e o Data Dragon da Riot, e procura atualizações neste repositório.

## Dados e créditos

- Estatísticas: [OP.GG](https://www.op.gg), pelo serviço de dados público que eles oferecem para apps.
- Artes, nomes de campeões, runas e itens: Data Dragon da Riot Games e o próprio cliente do LoL.
- Opcional: partidas baixadas com a sua chave da [API da Riot](https://developer.riotgames.com).

## Gerar o instalador você mesmo

Com Python 3 e Inno Setup 6 instalados, rode `build.bat`. O instalador fica na pasta `Output`. Cada envio para o `main` com uma versão nova em `core.py` gera e publica o instalador automaticamente pelo GitHub Actions.

## Guia completo

### Telas

- **Seleção:** durante a seleção de campeões, mostra o time inimigo (com o provável adversário de rota destacado em dourado), a arte do campeão recomendado, a vantagem estimada e de onde ela vem: força no patch, matchup de rota, resto do time, seu histórico, seu domínio e seus ajustes. Clique numa alternativa para comparar.
- **Seus campeões:** sua lista por posição, com as artes. Clique nas estrelas para mudar o domínio, em **+** para adicionar (com busca) e em **Ajustar matchups** para corrigir as estatísticas com a sua experiência.
- **Runas e feitiços por confronto:** na Seleção, quando o adversário de rota é conhecido, aparece a página de runas completa (runa principal, secundárias e atributos, com ícones), os feitiços e os itens recomendados contra ele. A recomendação é a de melhor taxa de vitória entre as opções com amostra grande o bastante (pelo menos 1/4 dos jogos da mais popular), e mostra em quantos % dos jogos ela é usada.
- **Formas de jogar:** em cada campeão (em Seus campeões, na Seleção ou na tela Comparar), mostra os estilos de jogo que aparecem nos confrontos mais comuns dele na rota, agrupados por runa principal e árvore secundária (ex.: *Conquistador com Determinação*, com Demolir e Osso Revestido), cada um com taxa de vitória, % dos jogos e a página completa; mais as combinações de feitiços e de itens principais.
- **Comparar matchup:** escolha dois campeões e a rota (ex.: Hwei x Akali no Mid ou no Top) e veja, com dados globais do OP.GG: a taxa de vitória de cada um nesse confronto e em quantas partidas, quem tem vantagem na rota e mais abates solo, o estilo recomendado, a força de cada um na rota (vitória, escolha, banimento, KDA, tier), a vitória por duração da partida e a build, runas, feitiços e ordem de habilidades mais usadas contra o outro. Na Seleção, clique num inimigo (ou em “Ver o confronto em detalhe”) para abrir direto essa comparação.
- **ARAM e ARAM: Caos:** o programa reconhece o modo sozinho. Compara o seu campeão com os do banco usando as estatísticas de ARAM do OP.GG (taxa de vitória e tier), a composição do seu time e o seu domínio, e diz se vale ficar ou trocar. Mostra runas, feitiços e itens de ARAM, com os botões de aplicar. No ARAM: Caos, mostra também os melhores aprimoramentos para o campeão.
- **Arena:** depois de travar o campeão, abre a página de Arena do OP.GG dele, com aprimoramentos e itens prismáticos. Antes disso, mostra os campeões mais fortes da Arena agora, com tier, taxa de 1º lugar e de escolha, pelos dados públicos do [MetaBot.GG](https://metabot.gg/pt_BR/league/arena/tier-list). A sugestão junta isso com o seu domínio de cada campeão e o equilíbrio (dano físico/mágico e linha de frente) com o seu duo.
- **Comps de TFT:** as composições do meta, com tier, colocação média, top 4, vitória e escolha; unidades com estrelas e itens, traços ativos, dificuldade e nível de reroll. Abra uma comp para ver o posicionamento no tabuleiro no início, no meio e no final, e clique numa unidade para ver os melhores itens dela.
- **Janela de TFT no jogo:** clique em **Usar no jogo** numa comp. Quando a partida de TFT começar, uma janela pequena abre por cima do jogo com as unidades por nível (5, 7 e final), itens e traços. Toque numa unidade quando já tiver; troque de comp pela lista no topo.
- **Destaque na loja (beta):** o programa tira uma imagem só da faixa da loja e lê os nomes das cartas com o reconhecimento de texto do Windows. As unidades da sua comp que faltam ganham uma moldura dourada com "COMPRAR". Ele não lê a memória do jogo, não clica e não compra nada por você. Deixe o TFT em tela cheia sem bordas ou em janela; se a moldura ficar fora do lugar, use **Testar leitura** na janela e ajuste a altura da loja.
- **Sugestões de ban:** na sua vez de banir (ou antes de o time inimigo escolher), mostra os 3 campeões que mais atrapalham a sua lista na sua rota.
- **Pick às cegas, composição e sinergia:** sem adversário de rota conhecido, a nota pesa o pior matchup comum; também considera o equilíbrio de dano físico/mágico do seu time, a falta de linha de frente e a sinergia com os aliados já escolhidos.
- **Aplicar no cliente:** os botões *Aplicar runas no cliente* e *Aplicar feitiços* criam a página de runas "LoL Pick Helper" e trocam os feitiços (mantendo o Flash na tecla que você já usa). Só acontece quando você clica.
- **Histórico:** cada partida registra o recomendado, o que você jogou, o adversário e o resultado, e mostra a sua taxa de vitória seguindo ou não a recomendação.
- **Modo compacto:** o botão no pé da barra lateral deixa só a recomendação numa janela pequena; *Expandir* volta ao normal.
- **Estatísticas** e **Ajustes:** chave da API, coleta de partidas, pesos da nota e pasta do jogo. Tudo é salvo na hora.

A interface usa o Microsoft Edge WebView2, que já vem no Windows 10 e 11. Se o seu PC não tiver, o programa abre a interface simples da versão anterior (e grava o motivo em `%APPDATA%\LoLPickHelper\erro_interface.log`). Para instalar o WebView2: https://developer.microsoft.com/microsoft-edge/webview2/

As artes dos campeões são baixadas uma vez (do Data Dragon da Riot ou, se falhar, do próprio cliente do LoL) e ficam guardadas em `%APPDATA%\LoLPickHelper\images`. Depois disso aparecem mesmo sem internet. Enquanto uma arte grande ainda não baixou, aparece o ícone do campeão no lugar; as artes dos seus campeões são baixadas em segundo plano assim que o programa abre.

### Primeiro uso

**Não precisa de chave nenhuma.** Por padrão as estatísticas vêm do **OP.GG**, pelo serviço de dados público que o próprio OP.GG oferece para outros apps.

1. Em **Seus campeões**, coloque o seu **Riot ID** (ex.: `Nome#BR1`), confira a região e clique em **Montar minha lista**.
2. O programa olha a sua temporada ranqueada e as suas últimas 20 partidas no OP.GG e monta a lista sozinho: cada campeão vai para as posições em que você realmente jogou com ele (ou, sem partidas recentes, para a posição em que ele costuma ser jogado).
3. Pronto. A lista se atualiza sozinha a cada 30 minutos enquanto o programa está aberto (dá para desligar em **Atualizar sozinho**). Os matchups dos seus campeões são baixados em segundo plano e atualizados a cada 12 horas. Precisa de internet.

#### As estrelas (domínio)

Calculadas pelas suas partidas com o campeão:

- **experiência:** 8 ou mais jogos = +1 estrela, 25+ = +2, 60+ = +3 (sobre 1 estrela de base)
- **desempenho:** taxa de vitória (suavizada para poucos jogos) de 55% ou mais = +1, de 46% ou menos = −1

O cartão mostra os números (ex.: *40 jogos, 65% de vitória*). Se você clicar nas estrelas, o campeão vira **seu ajuste** e não é mais mudado nas atualizações. Se remover um campeão automático, ele não volta sozinho (o botão **Trazer de volta** desfaz).

#### Seus matchups

A cada atualização o programa guarda contra quem você jogou na rota e se ganhou (até as suas 300 partidas mais recentes). Esse recorde entra na nota (ex.: *você vs Zed 4V/1D*) e aparece em **Matchups**, em cada campeão, junto com os melhores e piores matchups dele no OP.GG.

O que vem do OP.GG: a taxa de vitória de cada campeão na rota, a taxa de vitória contra cada adversário de rota e em que posição cada campeão costuma ser jogado (para descobrir quem é o seu adversário de rota).

#### Opcional: suas próprias partidas, com chave da Riot

Se preferir montar a sua própria base, escolha **Minhas partidas, com chave da Riot** na aba Estatísticas:

1. Clique em **Pegar chave**, entre com a sua conta Riot e copie a *Development API Key* (grátis, vale 24 horas).
2. Clique em **Baixar partidas** para pegar partidas de elo alto (umas 50 por minuto) e em **Importar meu histórico** para as suas últimas 100 partidas.

Esse modo também considera os outros inimigos (não só o de rota), mas precisa de umas 2.000 partidas para ficar confiável.

### Como a nota é calculada

Para cada campeão da sua lista, na sua posição:

- **Taxa de vitória geral** do campeão nessa posição (no OP.GG, do patch atual; nas suas partidas, dos 2 patches mais recentes).
- **Matchup contra o adversário de rota:** o programa descobre qual inimigo deve ser o seu adversário de rota, pela posição em que cada campeão costuma ser jogado, e compara a taxa de vitória contra ele com a geral. Esse é o fator que mais pesa.
- **Contra os outros inimigos:** o mesmo cálculo, com peso menor (só no modo com as suas partidas).
- **Seu histórico:** se você ganha mais (ou menos) que a média com esse campeão e o seu recorde contra o adversário de rota (pelo Riot ID no OP.GG, ou pelo histórico importado).
- **Seu domínio** (1 a 5) da aba *Campeões*.
- **Ajuste manual** (opcional), se você discordar das estatísticas em algum matchup.

O resultado aparece como **vantagem estimada**: +5 é um pick bem favorável, -5 é bem desfavorável. Na aba **Ajustes** você escolhe se quer dar mais peso ao seu domínio ou às estatísticas.

### Durante a partida

Deixe o programa aberto. Quando a seleção de campeões começa, a janela vem para a frente e mostra a melhor escolha, os números que levaram a ela e as alternativas. Ela atualiza a cada pick e ban.

### Bom saber

- O programa precisa do Python só para gerar o instalador: o `build.bat` instala sozinho o PyInstaller e o pywebview.
- Os campeões inimigos só aparecem depois que eles travam (o jogo não mostra os hovers deles).
- Se o programa não achar o jogo, coloque a pasta de instalação do LoL em **Ajustes**.
- Seus dados ficam em `%APPDATA%\LoLPickHelper`: as listas, a chave e o banco de partidas (`stats.sqlite3`). Desinstalar não apaga esses dados.
- Se você usar a chave da API, ela fica salva no seu PC sem criptografia. Não compartilhe a pasta de dados.
- Os dados do OP.GG ficam guardados em `opgg_cache.json`, na pasta de dados. O botão **Atualizar agora** baixa tudo de novo.
- Se o Windows mostrar "O Windows protegeu o computador", clique em *Mais informações → Executar assim mesmo* (o programa não tem assinatura digital).

### Arquivos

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

---

LoL Pick Helper isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
