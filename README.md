# LoL Pick Helper

Assistente para **League of Legends** e **TFT**, para Windows e em português. Na seleção de campeões, mostra qual campeão da sua lista tem a melhor chance contra o time inimigo, com runas, build e como jogar o confronto. Depois da partida, mostra onde ela foi decidida e o que se repete nas suas derrotas.

**[Baixar a versão mais recente para Windows](https://github.com/EnzoCoutinh0/lol-pick-helper/releases/latest)** · [Site](https://enzocoutinh0.github.io/lol-pick-helper/) · [O que mudou](NOVIDADES.md)

O programa **só sugere**: não escolhe, não bane, não trava campeões e não aceita partidas por você. As únicas ações no cliente (criar a página de runas e trocar os feitiços) acontecem quando você clica no botão.

## O que ele faz

**Seleção de campeões (Summoner's Rift)**
- Recomenda o melhor campeão da sua lista contra o time inimigo, pesando o matchup de rota, a força no patch, a sinergia com os aliados, a composição do time e o seu histórico. Mostra de onde vem cada ponto da nota.
- Pick às cegas: quando o adversário de rota ainda não escolheu, considera o pior matchup comum de cada campeão.
- Sugere bans na sua vez de banir, a partir do meta e do seu histórico.
- Runas, feitiços e itens contra o adversário, com **aplicar no cliente** em um clique.
- **Análise das composições** dos dois times: engage, linha de frente, controle de grupo, dano físico/mágico, como cada time vence e os pontos fracos.
- **Como jogar contra o adversário:** habilidades para respeitar (com a recarga), primeiros níveis, quando trocar, quando evitar e quando chamar o jungler. Mais o tempo de força de cada um ao longo da partida.
- **Counters** do provável adversário de rota e **duplas** que combinam com o seu parceiro de rota, marcando os campeões da sua lista.
- Distingue Ranqueada, Normal e Escolha Rápida (com menos itens e sem runas onde o modo não usa).

**Durante a partida**
- **Assistente** numa janelinha por cima do jogo: próximo dragão e Barão, diferença de ouro pelos itens (como no placar), seu farm comparado ao esperado, opções de próximos itens e o placar. Usa a API oficial do jogo e só mostra o que o jogo já mostra.
- Em ARAM, ARAM: Caos e Arena, mostra a build e os aprimoramentos do campeão que você está jogando.

**Depois da partida e Histórico**
- **Resumo pós-jogo:** KDA, farm, dano e quantos itens recomendados você fez.
- **Análise das partidas:** os momentos que pesaram em cada jogo (farm e ouro aos 10 e 14 minutos, saídas da rota que custaram tropas, mortes antes de objetivos do inimigo, visão, participação nas lutas, vantagens perdidas), com o gráfico de ouro do time.
- **Padrões nas derrotas:** o que mais se repete nas suas últimas derrotas.
- **Sua evolução:** melhores campeões, piores confrontos, vitória por rota, KDA, farm e vitórias por semana e campeões para treinar.
- **Comparar com um amigo** e **notas do patch** de todos os campeões em cerca de 1 ano de patches, com linha do tempo por campeão.

**Outros modos**
- **ARAM e ARAM: Caos:** compara o seu campeão com os do banco e diz se vale trocar; ranking completo de campeões do ARAM e itens fortes do modo.
- **ARAM: Caos e Arena:** todos os aprimoramentos de cada modo e, para cada campeão, do melhor para o pior, mais os itens prismáticos da Arena, o ranking de campeões e as duplas mais fortes (com partidas baixadas pela API da Riot com a sua chave).
- **TFT:** comps do meta com tier e posicionamento em todos os níveis, janela por cima do jogo com a comp escolhida, destaque (beta) das unidades na loja, itens a montar, prioridade no carrossel, aumentos que combinam com a comp e um botão para passar a comp para o Planejador de Time do jogo.

**Seu jogo e aparência**
- Monta a lista dos seus campeões sozinho a partir do seu Riot ID, com estrelas calculadas pelo seu desempenho.
- Comparar qualquer confronto e página completa de cada campeão (runas, feitiços, habilidades, itens, counters e duplas).
- Temas de cores, arte de fundo com qualquer skin de qualquer campeão e o tema **Cores da skin**, que usa as cores da arte escolhida.
- **Treino de skillshots:** minigame para treinar a mira contra alvos que desviam e para treinar desviar de ataques marcados no chão.
- Modo compacto para deixar ao lado do cliente, sons e atalhos.

## Instalar

1. Baixe o **`LoLPickHelper-Setup-x.y.z.exe`** em [Versões](https://github.com/EnzoCoutinh0/lol-pick-helper/releases/latest).
2. Abra e siga o assistente (não precisa ser administrador). Ele cria atalhos no menu Iniciar e na área de trabalho e, se faltar, instala o Microsoft Edge WebView2.
3. Para desinstalar: *Configurações do Windows → Aplicativos → LoL Pick Helper*.

Quando sair uma versão nova, aparece um aviso no topo do programa: **Atualizar agora** baixa, instala e reabre sozinho, mantendo os seus dados.

Se o Windows mostrar "O Windows protegeu o computador", clique em *Mais informações → Executar assim mesmo* (o instalador não tem assinatura digital paga). Se o Windows Defender apagar o arquivo, vá em *Segurança do Windows → Histórico de proteção* e escolha *Permitir no dispositivo*.

## O que o programa não faz

Para respeitar as regras da Riot para aplicativos:
- não lê a memória do jogo e não altera arquivos do jogo;
- não automatiza nada na partida nem na seleção (não escolhe, bane, trava ou aceita partidas);
- não mostra informação que o jogo esconde dos jogadores nem avisa picos de poder do inimigo;
- não mostra taxas de vitória de aprimoramentos nem de itens da Arena (só a ordem);
- no TFT, não dá recomendações que mudam em tempo real conforme o que você faz (como quando rolar a loja ou subir de nível).

## Privacidade

- Tudo fica no seu computador, em `%APPDATA%\LoLPickHelper`. Não há conta, servidor próprio, anúncios nem rastreadores.
- O programa conversa com o cliente do LoL e com o jogo só no seu PC, consulta estatísticas públicas (OP.GG e MetaBot.GG), dados oficiais da Riot (Data Dragon e, se você quiser, a API com a sua chave), arquivos públicos do jogo (Community Dragon) e procura atualizações neste repositório.
- Detalhes na [Política de Privacidade](https://enzocoutinh0.github.io/lol-pick-helper/privacidade.html) e nos [Termos de Uso](https://enzocoutinh0.github.io/lol-pick-helper/termos.html).

## Dados e créditos

- Estatísticas: [OP.GG](https://www.op.gg), pelo serviço de dados público que eles oferecem para apps, e [MetaBot.GG](https://metabot.gg) (rankings da Arena e do ARAM).
- Artes, nomes, habilidades, runas e itens: Data Dragon da Riot Games e o próprio cliente do LoL.
- Aprimoramentos e itens da Arena e do ARAM: Caos: [Community Dragon](https://communitydragon.org), com os arquivos públicos do jogo.
- Opcional: partidas baixadas com a sua chave da [API da Riot](https://developer.riotgames.com).

## Gerar o instalador você mesmo

Com Python 3 e Inno Setup 6 instalados, rode `build.bat`. O instalador fica na pasta `Output`. Cada envio para o `main` com uma versão nova em `core.py` gera e publica o instalador automaticamente pelo GitHub Actions.

## Testes

```
py -m pip install -r requirements-dev.txt
py -m pytest -q
py -m ruff check .
```

Os testes rodam sozinhos no GitHub Actions a cada envio e antes de gerar o instalador.

## Licença

[MIT](LICENSE).

## Guia completo

### Telas

- **Seleção:** durante a seleção de campeões, mostra o time inimigo (com o provável adversário de rota destacado), a arte do campeão recomendado, a vantagem estimada e de onde ela vem: força no patch, matchup de rota, resto do time, sinergia, composição, seu histórico, seu domínio e seus ajustes. Abaixo, runas e build contra o adversário, como jogar contra ele, counters, duplas com o seu parceiro e a análise das composições. Clique numa alternativa para comparar.
- **Seus campeões:** sua lista por posição. Clique nas estrelas para mudar o domínio, em **+** para adicionar (com busca e filtro por rota) e num campeão para abrir a página dele.
- **Página do campeão:** melhores runas (várias páginas, com aplicar no cliente), feitiços, ordem de habilidades com as imagens, itens iniciais, principais e do 4º ao 6º, contra quem é forte ou fraco e as duplas que combinam.
- **Comparar matchup:** escolha dois campeões e a rota e veja a taxa de vitória de cada um no confronto, quem ganha a rota, a força de cada um, a vitória por duração da partida e a build mais usada contra o outro. Na Seleção, clique num inimigo para abrir direto essa comparação.
- **ARAM e Arena:** três abas.
  - *ARAM:* ranking completo do OP.GG, com a build de cada campeão e os itens fortes do modo.
  - *ARAM: Caos* e *Arena:* ranking de campeões, aprimoramentos e itens por campeão e duplas da Arena, calculados com partidas baixadas pela API da Riot. Coloque a sua chave em Configurações → Conta e estatísticas e use **Baixar partidas** na própria aba. Quanto mais partidas, mais certo o ranking.
- **Comps de TFT:** as composições do meta, com tier, colocação média, top 4, vitória e escolha; unidades com estrelas e itens, traços e posicionamento. **Usar no jogo** escolhe a comp para a janela do TFT, e **Passar para o jogo** copia o código do Planejador de Time (no TFT: Planejador de Time → Importar → Ctrl+V).
- **Janela de TFT no jogo:** abre por cima do jogo com as unidades e o tabuleiro de cada nível, itens, traços, a loja lida da tela, itens a montar, prioridade no carrossel e, no modo Detalhes, os aumentos da comp. O "–" minimiza; volte pela barra de tarefas.
- **Destaque na loja (beta):** o programa tira uma imagem só da faixa da loja e lê os nomes das cartas com o reconhecimento de texto do Windows. Ele não lê a memória do jogo, não clica e não compra nada por você. Deixe o TFT em tela cheia sem bordas ou em janela; se a marcação ficar fora do lugar, use **Testar leitura** e ajuste a altura da loja.
- **Assistente da partida:** abre sozinho nas partidas de Summoner's Rift (desligue em Ajustes) ou pelo botão **Abrir assistente agora**.
- **Histórico:** abas *Partidas* (recomendado × jogado × resultado), *Análise* (momentos de cada partida e padrões nas derrotas), *Evolução*, *Comparar com amigo* e *Notas do patch*.
- **Modo compacto:** deixa só a recomendação numa janela pequena; *Expandir* volta ao normal (Ctrl+M liga e desliga, Esc sai).
- **Configurações:** fonte dos dados e chave da API, temas, arte de fundo, sons, pesos da nota, pasta do jogo, assistente, abrir com o Windows (minimizado), trazer a janela na seleção, tela inicial, atalho para mostrar/esconder (Ctrl+Shift+L), avisos de versão, backup e limpeza de imagens. Tudo é salvo na hora.
- **Depois da partida:** um resumo com o que mais pesou e uma coisa para treinar, que dá para salvar no diário. Na aba Jogador, metas da semana nos objetivos e a comparação com a média do seu elo. Na tela inicial, aviso quando o patch novo muda campeões da sua lista.

A interface usa o Microsoft Edge WebView2, que já vem no Windows 10 e 11. Se o seu PC não tiver, o programa avisa e abre a página de download do WebView2 (o motivo fica em `%APPDATA%\LoLPickHelper\log.txt`).

As artes são baixadas uma vez (do Data Dragon da Riot ou do próprio cliente do LoL) e ficam guardadas em `%APPDATA%\LoLPickHelper\images`, aparecendo depois mesmo sem internet.

### Primeiro uso

**Não precisa de chave nenhuma** para a seleção de campeões, as builds, o TFT e a análise das suas partidas.

1. Em **Seus campeões**, coloque o seu **Riot ID** (ex.: `Nome#BR1`), confira a região e clique em **Montar minha lista**.
2. O programa olha a sua temporada ranqueada e as suas últimas partidas no OP.GG e monta a lista sozinho, colocando cada campeão nas posições em que você realmente jogou com ele.
3. Pronto. A lista se atualiza sozinha a cada 30 minutos enquanto o programa está aberto (dá para desligar em **Atualizar sozinho**).

A análise das partidas e a evolução usam as partidas guardadas no seu cliente do LoL: basta abrir o cliente.

#### As estrelas (domínio)

Calculadas pelas suas partidas com o campeão:

- **experiência:** 8 ou mais jogos = +1 estrela, 25+ = +2, 60+ = +3 (sobre 1 estrela de base)
- **desempenho:** taxa de vitória (suavizada para poucos jogos) de 55% ou mais = +1, de 46% ou menos = −1

Se você clicar nas estrelas, o campeão vira **seu ajuste** e não é mais mudado nas atualizações. Se remover um campeão automático, ele não volta sozinho (o botão **Trazer de volta** desfaz).

#### Opcional: chave da API da Riot

Necessária só para o ranking da Arena e do ARAM: Caos e para montar a sua própria base de matchups:

1. Em **Configurações → Conta e estatísticas**, clique em **Pegar chave**, entre com a sua conta Riot e copie a *Development API Key* (grátis, vale 24 horas). Para uso próprio sem precisar renovar todo dia, dá para pedir uma *Personal API Key* no mesmo portal.
2. Cole a chave no mesmo lugar. Na tela **ARAM e Arena**, use **Baixar partidas**; nas Configurações, **Baixar partidas** e **Importar meu histórico** montam a base de matchups do Summoner's Rift.

A chave fica só no seu computador. Não coloque a chave em código nem compartilhe a pasta de dados.

### Como a nota é calculada

Para cada campeão da sua lista, na sua posição:

- **Taxa de vitória geral** do campeão nessa posição (OP.GG, patch atual).
- **Matchup contra o adversário de rota:** o programa descobre qual inimigo deve ser o seu adversário de rota, pela posição em que cada campeão costuma ser jogado, e compara a taxa de vitória contra ele com a geral. É o fator que mais pesa.
- **Resto do time inimigo, sinergia com os aliados e composição** do seu time.
- **Seu histórico:** se você ganha mais (ou menos) que a média com esse campeão e o seu recorde contra o adversário de rota.
- **Seu domínio** (1 a 5) e o **ajuste manual**, se você discordar das estatísticas em algum matchup.

O resultado aparece como **vantagem estimada**: +5 é um pick bem favorável, −5 é bem desfavorável. Em **Configurações** você escolhe se quer dar mais peso ao seu domínio ou às estatísticas.

### Bom saber

- Os campeões inimigos só aparecem depois que eles travam (o jogo não mostra os hovers deles).
- Se o programa não achar o jogo, coloque a pasta de instalação do LoL em **Ajustes**.
- Seus dados ficam em `%APPDATA%\LoLPickHelper`. Desinstalar não apaga esses dados; o botão **Abrir pasta de dados** em Ajustes mostra onde estão.
- Na primeira vez, o histórico de patches baixa cerca de 55 MB de dados da Riot; depois fica guardado.

### Arquivos

| Arquivo | Para que serve |
|---|---|
| `main.py` | Abre o programa (se faltar o WebView2, avisa e abre a página de download) |
| `webapp.py` | Abre a janela e junta o `Backend`, que a interface chama |
| `backend/` | Métodos do `Backend` divididos por área (seleção, TFT, partida, comunidade, atualização...) |
| `core.py` | Leitura do cliente do LoL, configurações e versão |
| `opgg.py` | Estatísticas do OP.GG e do MetaBot.GG |
| `stats.py` | Partidas pela API da Riot (matchups, Arena e ARAM: Caos) |
| `profiles.py` | Perfil de cada campeão, análise das composições e guia do confronto |
| `mymatches.py` | Suas partidas lidas do cliente do LoL e a análise de evolução |
| `analysis.py` | Análise de cada partida e padrões nas derrotas |
| `livegame.py` | Assistente durante a partida (API do jogo em andamento) |
| `shop.py` | Leitura da loja do TFT na tela |
| `ui/index.html` | A interface principal (estrutura da página) |
| `ui/app.css` e `ui/js/` | Estilo e código da interface principal, um arquivo por área |
| `ui/overlay.html` | A janela do TFT |
| `ui/assist.html` | A janela do assistente da partida |
| `docs/` | O site (GitHub Pages), com Termos de Uso e Política de Privacidade |
| `default_config.json` | Configuração inicial |
| `build.bat` | Gera o instalador no seu PC (opcional) |
| `installer.iss` | Configuração do instalador (Inno Setup) |
| `.github/workflows/build.yml` | Gera e publica o instalador a cada versão |
| `tests/` | Testes automáticos (pytest) |
| `NOVIDADES.md` | O que mudou em cada versão |

---

LoL Pick Helper isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
