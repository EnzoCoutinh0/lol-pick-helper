## Novidades da versão 6.2.5

- O programa não cobre mais a janela do LoL sozinho:
  - A opção "Manter a janela por cima do jogo" vinha ligada nas versões antigas e continuava salva. Ela foi desligada uma vez para todos. Quem quiser usar pode ligar de novo nas Configurações.
  - Na seleção de campeões, o programa agora só pisca na barra de tarefas em vez de abrir por cima do cliente. Para voltar ao jeito antigo, ligue nas Configurações a opção de trazer a janela para a frente.

## Novidades da versão 6.2.4

- Corrigida a janelinha da partida, que com um monitor só abria escondida atrás do jogo e parecia ter fechado. Agora ela aparece por cima do jogo e não tira o jogo da frente. Vale também para a janela do TFT.
- As janelas do programa só ficam por cima enquanto o jogo está na frente. Ao abrir o navegador ou outro programa, elas passam para trás sozinhas, sem precisar minimizar. Vale também para a opção "Manter a janela por cima do jogo".
- A janelinha volta para onde você a deixou, inclusive no segundo monitor. Antes ela voltava sempre para o monitor principal.
- Fechar ou minimizar a janelinha durante a partida devolve a frente para o jogo, em vez de abrir a janela grande do programa por cima dele.
- Corrigido um erro no Windows que podia esconder o seu resumo (sequência de vitórias e desafio da semana).

## Novidades da versão 6.2.3

- Corrigida a build para este jogo que às vezes saía com itens de dano físico para campeões de dano mágico (como Akali AD). Assassinos de dano mágico (Akali, Evelynn, Katarina, Diana, Ekko...) agora recebem itens de mago, e os itens principais da build nunca são trocados.
- Estilos raros ou fora do comum do campeão não são mais escolhidos sozinhos para a partida.
- A lista para trocar a build na partida agora troca os itens de verdade. As opções são: **Automática**, as suas builds, **Build do app para este jogo** (adaptada ao time inimigo) e **Build do OP.GG** (a mais comum, sem trocas). A lista mostra qual está em uso.

## Novidades da versão 6.2.2

- Nova tela **Treino de skillshots**, com dois modos e três dificuldades:
  - **Acertar:** 60 segundos para acertar bonecos que andam, mudam de direção e, no Médio e no Difícil, tentam desviar. Q (ou clique) lança uma linha rápida e W faz um impacto no chão que cai depois de meio segundo.
  - **Desviar:** ataques aparecem marcados no chão antes de sair. Ande com o botão direito, use D ou F para um salto curto e aguente o máximo que puder com 3 vidas.
- Guarda o seu recorde em cada modo e dificuldade.

## Novidades da versão 6.2.1

- Corrigida a janela de escolher campeão (no simulador e nas outras telas), que saía cortada para a esquerda em monitores menores.
- Tradução em inglês e espanhol mais completa: botões e títulos de uma palavra só ("Habilidades", "Fechar", "Jogador"...) agora são traduzidos, os nomes das habilidades vêm no idioma escolhido e nomes como "Fogo de Raposa" não são mais traduzidos pela metade.

## Novidades da versão 6.2.0

- **Visual novo "noite hextech":** fundo azul-tinta com verde-água e latão, painéis de vidro e uma animação própria para cada ícone do menu. A barra lateral agora cabe em janelas baixas.
- **Runas sem perder páginas:** o programa edita a página dele ou pergunta qual trocar quando as suas estão cheias, com botão Desfazer.
- **Seleção de campeões:** simulador de seleção fora da fila (botão "Simular uma seleção"), aviso quando um aliado está com o mouse no campeão sugerido e o ban que um aliado já marcou sai das sugestões.
- **Histórico:** busca, exportação em planilha, sequência de vitórias e derrotas, quem mais te vence na rota, marcos, filtro por fila, com e sem o seu duo, horários em que você rende mais, melhor rota e resumo da semana.
- **Partida:** farm esperado pelo tempo de jogo e botão que salva a build como conjunto de itens na loja do jogo.
- **Avisos:** som e barra de tarefas piscando quando a fila encontrar partida.
- **Configurações:** busca, diagnóstico com um clique, modo streamer que esconde os Riot IDs e botão "Restaurar padrão".
- Atalhos: Ctrl+1 a Ctrl+9 trocam de tela.
- Cerca de 400 textos novos traduzidos para inglês e espanhol.
- A chave da Riot fica protegida pelo Windows, o log não guarda chaves nem Riot ID e o atualizador confere o instalador antes de rodar.

## Novidades da versão 6.1.1

- Corrigida a lista para trocar a build da partida (Automática, suas builds ou Build do OP.GG): ela fechava sozinha a cada 2 segundos e não dava para escolher. Vale na janelinha por cima do jogo e na tela da partida.

## Novidades da versão 6.1.0

- **Build para este jogo:** para campeões com caminhos de build bem diferentes, o programa escolhe o caminho pelo time inimigo e diz por quê. Exemplo: Kayn vermelho (Rhaast, lutador) contra Illaoi, Sion e Darius, e Kayn azul (Assassino das Sombras) contra um time de atiradores e magos frágeis. Vale também para outros campeões com mais de um estilo forte (lutador ou tanque, AP ou AD, letalidade).
- **Itens contra o time inimigo, para todos os campeões:** a build não é mais sempre a mesma. Os itens principais ficam, e os seguintes mudam conforme quem está do outro lado: corte de cura contra quem se cura muito (Soraka, Aatrox, Illaoi...), resistência mágica contra 3 ou mais de dano mágico, armadura contra 4 ou mais de dano físico, penetração contra várias linhas de frente e item de proteção contra assassinos. Os itens trocados ficam destacados, cada um com o motivo, e a bota também segue o time inimigo.
- A build automática da partida e da janelinha por cima do jogo também troca esses itens.
- Aparece na seleção de campeões (no campeão sugerido e no que você escolheu) e na partida em andamento, com os itens, a runa, os feitiços e por que não a outra opção.

## Novidades da versão 6.0.6

- Corrigida a janela escura quando o Windows diz que o WebView2 está instalado mas os arquivos dele foram apagados (comum em Windows customizados). O instalador agora percebe isso, limpa o registro velho e reinstala o WebView2 (pede permissão de administrador uma vez).
- Nesse caso o programa avisa o que aconteceu em vez de abrir uma janela vazia.

## Novidades da versão 6.0.5

- Corrigida a janela que abria toda escura em alguns Windows customizados: se a página não carregar em 25 segundos, o programa reabre sozinho sem aceleração de vídeo e passa a abrir sempre assim nesse PC.
- Os erros do WebView2 agora ficam registrados no log.txt.

## Novidades da versão 6.0.4

- Abre em Windows customizados (Tiny11, Atlas, ReviOS e parecidos) que apagam o registro do WebView2: o programa agora acha o WebView2 pela pasta.
- O instalador instala sozinho o que faltar no Windows: baixa o Microsoft Edge WebView2 completo e o .NET Framework 4.8.1 da Microsoft. O .NET pede permissão de administrador só para essa parte.
- Se mesmo assim faltar o WebView2 ou o .NET Framework, o aviso diz qual dos dois falta e abre o download certo, em vez de abrir uma janela em branco.

## Novidades da versão 6.0.3

- Removidas as animações por campeão da versão 6.0.2. A tela Campeões volta a mostrar o efeito de antes ao escolher um campeão.

## Novidades da versão 6.0.2

- Animação própria para cada um dos 173 campeões na tela Campeões: fica ligada no perfil do campeão escolhido e acende ao passar o mouse nos cards da grade.
- Cada animação carrega só quando o campeão aparece, para o app continuar leve. Desligadas em "Leves" e "PC fraco".

## Novidades da versão 6.0.1

**Correções**
- Fotos de campeões e ícones não aparecem mais cortados.
- Partida ao vivo contra bots e personalizadas: rotas estimadas para mostrar o confronto, a build e o farm.
- A tela da partida não volta para "Esperando" quando o jogo demora a responder.
- A janelinha por cima do jogo explica o que vai aparecer em vez de ficar em branco.
- Ícone de runa gigante nas builds exóticas.

**Animações**
- Animações de campeão refeitas: faixas do Amumu, névoa e kunais da Akali, gancho, lança, língua, tentáculos, sombra, luz e chão rachando.
- O ícone da tela escolhida se redesenha ao abrir.

**Mais leve**
- O efeito 3D do fundo carrega só depois que o app abre e para durante a partida.
- Minimizado, o app consulta o jogo com menos frequência.

## Novidades da versão 6.0.0

**Visual e animações**
- Visual novo: telas mais limpas, botões e campos modernos, ícones na proporção certa e textos sempre com maiúscula.
- Animações refeitas com Motion, GSAP e Three.js: barra lateral que desliza até o ícone, telas e janelas que entram com suavidade, abertura com brasão dourado desenhado e partículas no fundo feitas pela placa de vídeo.
- Tela Campeões redesenhada, com animação de abertura de cada campeão baseada nas habilidades dele (as correntes do Aatrox, por exemplo).
- Ordem de habilidades redesenhada, com cartões de prioridade.
- Opção de efeitos "PC fraco": sem animações, arte de fundo e sombras.
- Modo tela de toque no lugar do modo compacto, com navegação embaixo e botões grandes.

**Partida ao vivo**
- Na janela grande: farm, ouro, abates, confronto com dicas, build e primeiro item contra o adversário, bota contra o time inimigo e os itens dos 10 jogadores, sem precisar apertar Tab.
- Janelinha por cima do jogo pode mostrar só os itens.

**Builds e runas**
- Suas builds salvas no PC, escolhidas sozinhas pelo confronto, com troca durante a partida e página de runas mandada para o jogo.
- Montador de runas no estilo do cliente, com fragmentos, e escolha do campeão pela foto.
- Runa para este jogo: a pedra fundamental escolhida olhando os dois times, com explicação.
- Builds exóticas (Ezreal AP, Katarina AD e outras), com vitória em partidas reais.
- Assinaturas dos melhores jogadores: itens que o topo do ranking faz fora da build comum.
- Counters da rota não somem em campeões pouco jogados.

**Mais**
- Galeria de skins com arte grande, vídeo do Skin Spotlights (sem vídeos de Wild Rift) e opção de usar como fundo.
- Calendário dos dias jogados na tela do jogador.
- Minigame de itens: monte desde os componentes básicos até o item final.
- Corrigido: Configurações travando ao pular para uma seção.

## Novidades da versão 5.9.1

**Segurança**
- Builds da comunidade: as runas publicadas passam por uma verificação no programa e no banco, para ninguém conseguir esconder código numa build.
- Atualização automática mais segura: o programa só baixa instaladores das releases oficiais e confere a soma de verificação (SHA-256) antes de instalar.

**Programa**
- Registro de erros em log.txt; no Feedback de "Problema" dá para mandar o registro junto ou copiar com um clique.
- A janela refaz o desenho ao maximizar, voltar de minimizada ou mudar de tamanho (a tela não fica mais cortada no meio).
- Código reorganizado por área, com testes automáticos e licença MIT.

## Novidades da versão 5.9.0

**TFT**
- Sets antigos: escolha um set passado e veja unidades, traits e as comps do meta daquele set.
- Comps de Duplas (Double Up).
- TFT mais leve: imagens guardadas no disco, comps abrem na hora e a loja só é lida com o jogo aberto.

**Builds**
- Outras formas de jogar: builds por estilo (AD, AP, tanque, crítico...) dos melhores jogadores de cada campeão, atualizadas sozinhas.
- Aba Builds da comunidade: monte e publique builds, vote nas dos outros e filtre por campeão (login com Discord ou Google).

**Partidas e evolução**
- Resumo depois da partida: resultado, o que mais pesou e uma coisa para treinar, com botão para salvar no diário.
- Aba Jogador: metas da semana nos objetivos e comparação com a média do seu elo.
- Tela inicial: aviso quando o patch novo muda campeões da sua lista.

**Programa**
- A antiga aba Estatísticas agora fica dentro das Configurações, em grupos com atalhos.
- Opções novas: abrir junto com o Windows (minimizado), sempre abrir minimizado, trazer a janela na seleção de campeões, tela inicial, atalho para mostrar ou esconder a janela (Ctrl+Shift+L), avisos de versão com "Procurar agora", backup e restauração, limpeza das imagens guardadas.
- Feedback direto pelo programa.
- Listas de criadores, profissionais e vídeos atualizadas pelo site, sem precisar de versão nova.
- Ícone e site novos.

## Novidades da versão 5.8.1

- Vídeos específicos no perfil: Guiven (guia de Irelia), Kennzy (Fiddlesticks), Raazgriz (guia de Cho'Gath ADC), Faker (Zed contra Ryu e LeBlanc), MadLife (Blitzcrank), Likkrit (Brand no Mundial 2016), Tabe (Annie suporte no Mundial 2013), Kami e Dopa from Bahia (Twisted Fate) e Canyon (Nidalee).

## Novidades da versão 5.8.0

- Perfil do campeão: nova lista "Profissionais e criadores ligados" ao campeão, separada em Brasil e internacionais, com 280 ligações em 100 campeões (Faker de LeBlanc e Ryze, Canyon de Nidalee e Kindred, Keria de Rakan e Milio, Robo de Renekton, Tinowns de LeBlanc, Vento de Nidalee, Raazgriz de Cho'Gath e muitos outros).
- Cada profissional e criador tem uma mini descrição: em que times jogou, títulos e pelo que é conhecido.
- Os vídeos específicos de cada um entram na próxima atualização; até lá, cada nome tem um link para os vídeos dele com o campeão.

## Novidades da versão 5.7.0

- Criadores e profissionais com vídeo escolhido um por um: 34 monos brasileiros (Arthur Lanches no Teemo, Gragolandia no Gragas, Keio na Evelynn, Rei do Retorno no Garen, Nagasawa na Akali e outros), profissionais do Brasil (Kaze de Sylas, Tutsz de Akali, Revolta de Lee Sin, Kami de Orianna...) e de fora (Faker de Azir, Keria de Renata, Froggen de Anivia, xPeke de Kassadin...). Tudo aparece no perfil do campeão, junto dos outros criadores.
- Nova aba Vídeos de pros, com todos esses vídeos separados em Brasil, fora e monos brasileiros.
- Guias e gameplays: o perfil mostra vídeos exatos de guia em português, mono brasileiro, guia em inglês, one trick, história e apresentação assim que a lista do projeto estiver publicada.
- Personagens fora do LoL com imagem: Mihira, Tianna Crownguard, Jarvan III, Cassandra Kiramman, Isolde, Kusho, Mylo e Claggor.
- Nenhum vídeo precisa mais de chave do YouTube.

## Novidades da versão 5.6.0

- Seleção de campeões: o quadro "Contra essa composição" foi refeito no estilo do destaque, dividido ao meio. De um lado o melhor da sua lista, do outro o melhor fora dela, cada um com a arte do campeão, o tier no meta, a nota e os motivos, e os outros candidatos logo abaixo com o tier de cada um.
- Agora aparece uma barra com os campeões que o seu time já escolheu (com a rota e quem ainda está escolhendo) e os inimigos.
- Perfil do campeão: todas as skins, com o vídeo de apresentação de cada uma tocando dentro do app.
- Criadores: todo campeão agora tem jogadores profissionais e streamers da rota dele, brasileiros (micaO e brTT nos atiradores, YoDa e Tockers no meio, Robo e Ayel no topo, Revolta e Shini na selva, esA e Ceos no suporte, e o Mylon, que joga de tudo) e gringos. O botão abre o vídeo mais visto do criador jogando com aquele campeão.
- TFT: os filtros de trait ficaram mais bonitos, com ícone em hexágono e os níveis de ativação.

## Novidades da versão 5.5.0

- Campeões: cada campeão agora mostra o que ele é (humano, yordle, vastaya, darkin, Aspecto, ser celestial, criatura do Vazio...) e a idade estimada pela história oficial.
- Relações para todos os campeões, com mais de 200 ligações (família, casais como Leona e Diana, mentores, aliados, rivais e inimigos) e as especulações famosas dos fãs separadas e marcadas como teoria (Akali e Kayn, Sett e Aphelios, Ezreal e Lux...).
- Personagens que não estão no LoL agora aparecem com imagem, tiradas do TFT: Alune, Silco, Vander, Powder, Violet, Sevika, Smeech, Renni, Loris e outros de Arcane.
- Aba Campeões com filtros por cidade e região, por categoria (o que o campeão é) e por função.
- Vídeos: os de história, guias e criadores tocam dentro do app numa janela que fecha. Com uma chave grátis da API do YouTube, o app escolhe o vídeo com mais visualizações e melhor taxa de curtidas para cada busca.
- Correções: a arte de fundo da tela principal não corta mais no meio quando a tela rola, e o minigame de itens completa o item depois que você vende uma peça errada (e avisa quando falta ouro para combinar).

## Novidades da versão 5.4.0

- Nova aba Campeões: escolha qualquer campeão (com filtro por região) e veja a história oficial, a região, os outros campeões da mesma região, as relações (inclusive com personagens que não são jogáveis, como Alune, Vander e Silco), vídeos e teorias sobre a história, e criadores de conteúdo separados em brasileiros e gringos.
- Tela de espera: clique num campeão da sua lista para abrir a história e o perfil dele.
- Vídeos dos combos abrem dentro do app, sem sair para o navegador.
- Página do campeão: habilidades e combos com a imagem de cada habilidade, do ataque básico e do Flash.
- Notas do patch: nerfs, buffs e ajustes dos campeões agora vêm da imagem de resumo da Riot (lida no seu computador). Se não der para ler a imagem, continua a classificação pelos números.
- Janela da partida: farm em tempo real com a meta até o momento, quadro "Seu confronto agora" (tropas, nível, ouro e abates contra o adversário de rota, comparado com a previsão de antes da partida) e placar de ouro de todos os jogadores enquanto você segura Tab no jogo.
- Correções: bloco das comps do TFT esticado, e o minigame de itens agora funciona como a loja (o item maior fica mais barato com os componentes que você tem e não se forma sozinho antes da hora).

## Novidades da versão 5.3.0

- Logo novo: cristal azul numa moldura dourada, no app, no ícone do programa e no site.
- Notas do patch refeitas: agora vêm das notas oficiais da Riot, com o número certo (26.x) e atualização automática quando sai patch novo. Resumo no estilo das notas oficiais (pioraram, melhoraram, ajustes, itens e novidades) e divisões para campeões, itens, runas, modos de jogo, sistemas, skins e correções. A busca mostra o histórico de um campeão, item ou skin nos últimos patches.
- Itens: corrigidos o botão quebrado, os itens repetidos e os atributos que não apareciam. Os itens do Summoner's Rift estão separados por classe (atirador, lutador, assassino, mago, tanque, suporte, botas, iniciais e componentes), com os principais atributos em cada card e a taxa de combinação na receita. Novas abas com os itens que só existem na Arena, no ARAM e ARAM: Caos, e os itens do TFT por categoria (componentes, combinados, radiantes, artefatos do Ornn, emblemas, suporte e itens de trait), com o que cada um faz.
- Minigame "Monte o item": compre os componentes certos com o ouro exato para montar o item, como na loja do jogo.
- Página de runas: todas as árvores e runas, com explicação simples, quando usar, exemplos de campeões e a descrição oficial completa.
- Criadores de conteúdo: o perfil do campeão e a página do campeão mostram jogadores famosos que jogam com ele (quando conhecidos) e buscas prontas de guias e partidas.
- Montador de comps do TFT: vagas extras no time para aprimoramentos e itens do Tático (até 18 unidades), e escolha de itens por categoria, incluindo artefatos, radiantes e emblemas.

## Novidades da versão 5.2.0

- Abertura com as cores do seu tema: a animação inicial usa o tema salvo no app (Grafite, Arcane, a paleta da skin e os outros).
- Perfil do campeão: na tela de seleção e na página do campeão, o botão "Perfil do campeão" mostra a história oficial, as relações mais conhecidas (família, casais, mentores, aliados, rivais e inimigos, incluindo a série Arcane) e vídeos. Clique numa relação para abrir o perfil do outro campeão.
- TFT, Explorar comps: dezenas de variações, com as comps do OP.GG, as fases de cada uma (início e meio de jogo), versões de nível 10 e comps montadas pelo app para cada trait. Procure por unidade, trait ou nome, e filtre por um ou mais traits ativos.
- TFT, Montar comp: escolha até 10 unidades (filtro por custo e trait), veja os traits ativos e quanto falta para o próximo nível, coloque itens em cada unidade (com os itens mais usados nela pelo OP.GG), escolha até 3 aprimoramentos pela descrição, complete o time automaticamente, salve suas comps, passe o código para o Planejador de Time ou use a comp na janela do jogo.

## Novidades da versão 5.1.4

- Suas partidas de TFT: agora também vêm do OP.GG (pelo seu Riot ID), além do cliente do LoL. O programa guarda cada partida nova, então o histórico cresce conforme você joga. Corrigido o "Lendo o histórico" que ficava girando sem parar.
- Meta por elo funcionando: compara a taxa de vitória dos 10 campeões mais jogados da rota em Prata, Esmeralda e Mestre+ (filtro de elo da análise do OP.GG), com quem melhora e quem piora no elo alto.
- Página do campeão: combos do OP.GG com vídeo, além da ordem sugerida.

## Novidades da versão 5.1.3

- Exportar PDF corrigido: o relatório da partida e a tela Jogador saem num documento limpo, em página A4, com as cores e os gráficos (antes saía uma coluna estreita e cortada).
- Gráficos de "Evolução por semana" voltaram ao tamanho certo (tinham ficado pequenos na 5.1).
- Partidas curtas (rendição aos 15 minutos) agora têm rota: o cliente não marca a rota nelas, então o programa descobre pelo Golpear, pelo item de suporte ou pela rota mais comum do campeão. Elas passam a contar na análise por rota e nos confrontos.
- Loja do TFT: uma unidade da comp nunca é lida com a chave errada, e compras de unidades fora das comps são guardadas certinho para as sugestões.
- Itens: enquanto a lista nova de itens baixa, o assistente da partida continua usando a lista anterior.

## Novidades da versão 5.1.2

- "Contra essa composição": a coluna "Melhor que você sabe jogar" agora segue a mesma ordem e a mesma nota da recomendação principal logo abaixo, com os motivos de composição de cada campeão. Antes eram duas contas diferentes e podiam indicar campeões diferentes.
- "Melhor no geral" não mostra mais uma nota numa escala diferente: mostra o que cada ideia resolve, o tier e o confronto.

## Novidades da versão 5.1.1

- Corrigido um fechamento repentino do programa: a camada que marca a loja do TFT era recriada a cada partida, e os restos dela podiam ser apagados por outra parte do programa, o que derrubava tudo (erro 0x80000003). Agora ela vive numa única thread durante a sessão e só é fechada nela mesma.
- Outras pequenas proteções contra erros na explicação dos campeões e na área de transferência.

## Novidades da versão 5.1

**Correções**
- Caminho de itens até o 6º não repete mais o mesmo item.
- Loja do TFT: uma unidade fora da comp (ex.: Senna) não é mais confundida com uma parecida da comp (Leona). A leitura ficou bem mais rápida (uma leitura por vez e só quando a loja muda), e as unidades da comp continuam marcadas depois de compradas ("+★"), porque mais cópias sobem a estrela.
- Remakes não contam mais como derrota no histórico, na análise nem em Seus campeões.

**Relatório pós-partida**
- Depois de cada partida aparece um aviso "Relatório da partida pronto": KDA, farm, participação, ouro, dano e visão comparados com a sua média e com as suas últimas partidas do mesmo campeão, e o desempenho por fase (rotas, meio e fim de jogo). Dá para exportar em PDF.

**O que muda o seu resultado**
- Novo painel na Análise: em que tipo de composição inimiga você perde mais (tanques, poke, mergulho, controle, dano mágico ou físico), partidas longas ou curtas, confrontos difíceis e os campeões em que você vai melhor ou pior.

**Nova tela: Jogador**
- Forma recente, vitória por rota, campeão principal, favoritos, com quem você joga (duos), campeões mais banidos nas suas partidas e meta por elo (quando o OP.GG oferecer esse filtro).
- Diário de aprendizado, objetivos acompanhados pelas suas partidas e três missões diárias com metas um pouco acima da sua média. Exportação em PDF.

**Seleção de campeões**
- Campeões banidos em destaque no topo, com ícones grandes.
- Quando um campeão da sua lista é banido ou escolhido, aparecem campeões parecidos que ainda estão livres.
- Plano de jogo: uma leitura dos dois times (como o seu time ganha e com o que tomar cuidado).

**Nova tela: Itens**
- Biblioteca com todos os itens do patch, busca por nome ou efeito e filtro por atributo.
- Comparador de duas builds: atributos, custo, vida efetiva contra dano físico e mágico e dano de exemplo, para aprender o que cada atributo faz.

**Página do campeão**
- "Sobre o campeão": função, passiva e habilidades, pontos fortes e fracos, dicas oficiais para jogar com ele e contra ele, e combos.

**TFT**
- "Suas partidas de TFT": colocação média, top 4, evolução, as composições e unidades que você mais usa e as últimas partidas.

## Novidades da versão 5.0

**Patches novos aparecem sozinhos**
- O programa confere a cada 3 horas se saiu patch novo. Quando sai, atualiza campeões, itens e a tela de Patches (com as mudanças do novo patch), mesmo com o programa aberto, e avisa.

**Arena e ARAM: Caos com dados coletados pelo projeto**
- Os dados de partidas reais passam a ser coletados pela API oficial da Riot num serviço automático do projeto e publicados no site. O programa só baixa o arquivo: ninguém precisa de chave.
- Fica ativo assim que a Riot aprovar a chave do programa. Até lá, as telas usam OP.GG e MetaBot.GG.
- Aprimoramentos e itens da Arena agora são ordenados pelos mais escolhidos com cada campeão, como pede a política da Riot (sem taxa de vitória nem nota de desempenho).

**Assistente da partida**
- "Item em construção" mostra o item que os seus componentes montam, o que falta e o seu ouro. As opções seguintes aparecem como opções da build, sem ordem de compra.

**Visual próprio**
- Novo tema padrão "Grafite", com identidade própria. Os temas ganharam nomes neutros, e o site do programa usa as mesmas cores.

## Novidades da versão 4.9

**Bans pelos picks marcados**
- Na fase de bans, se você ou seus aliados já marcaram campeões (por exemplo, você de Blitzcrank e o seu ADC de Caitlyn), as sugestões de ban passam a ser quem mais vence essas escolhas nas rotas delas, pelo OP.GG. O seu pick e o do seu duo pesam mais.

**Escolhas que combinam com o seu duo**
- "Contra essa composição" agora também pesa quem vai bem junto com o seu parceiro de rota (ADC + suporte, jungle + mid ou top), mesmo que ele só tenha marcado o campeão. Campeões que combinam muito com ele entram como ideia.
- Os campeões marcados pelos aliados já contam como parte do time na recomendação.

**Assistente da partida**
- Janela maior e sem barras de rolagem: ela ajusta a altura para caber tudo.
- Novo quadro "Seu próximo item": entende o item que você está montando pelos componentes na mochila, mostra o que já tem, o que falta e quanto custa, se o seu ouro já fecha o item ou qual componente dá para comprar, e o item seguinte da build.
- Itens de cada jogador no placar.

**Seus campeões com todas as suas partidas**
- Agora soma as partidas guardadas pelo cliente do LoL (normais e ranqueadas) e a maestria dos campeões. Campeões com maestria alta entram na lista mesmo sem partidas recentes.
- O número de partidas de um campeão vale em todas as rotas em que ele está na sua lista (antes ficava só na rota da última partida).
- Nova opção "Contar partidas normais" (ligada por padrão). Desligada, só partidas ranqueadas contam.
- Comparar com amigos funciona com contas sem ranqueada: usa as últimas partidas da pessoa.

## Novidades da versão 4.8

**Contra essa composição (seleção de campeões)**
- Novo quadro que analisa o time inimigo e o seu: falta de engage, de linha de frente, de dano mágico ou físico e de controle, poke e mergulho do inimigo, inimigo sem linha de frente, carregadores sem fuga, time inimigo que inicia lutas e time quase todo de dano físico.
- Mostra o **melhor que você sabe jogar** (da sua lista) e o **melhor no geral** (ideias fora da lista, fortes na posição pelo OP.GG), com o que cada um resolve e o confronto com o adversário de rota. Atualiza a cada pick.

**Correções**
- A janela não volta mais ao tamanho normal quando a seleção começa: se estiver maximizada, continua maximizada. Só reaparece se estiver minimizada.
- Corrigido o erro que parava a leitura da seleção quando o cliente mandava um campeão inimigo ainda sem confirmação (os últimos picks não apareciam). Os picks inimigos confirmados também passam a ser lidos pelas ações da seleção.
- O programa não fecha mais por causa de chamadas repetidas à janela durante a seleção.
- Erros agora ficam registrados em `erro.log` e `travamento.log`, na pasta de dados do programa, para facilitar a correção.

## Novidades da versão 4.7

**Análise das partidas (Histórico → Análise)**
- Escolha uma partida sua e veja os momentos que pesaram, lidos da linha do tempo do jogo no cliente do LoL: farm e ouro contra o adversário aos 10 e 14 minutos, saídas da rota (gank ou roam) que não deram abate e custaram tropas, mortes logo antes de o inimigo pegar dragão, Barão ou torre, mortes fora da rota, pouca visão, baixa participação nas lutas e vantagens de ouro perdidas.
- Gráfico da diferença de ouro do time minuto a minuto, com os momentos marcados.
- **Padrões nas suas derrotas:** o que mais se repete nas suas últimas derrotas (por exemplo, "morrer antes de objetivos em 5 de 8 derrotas").
- É uma análise por regras, que aponta possíveis motivos para você revisar.

**Assistente durante a partida**
- Janelinha por cima do jogo nas partidas de Summoner's Rift (abre sozinha; dá para desligar em Ajustes): tempo do próximo dragão e do Barão, dragões de cada time, diferença de ouro do time e contra o adversário de rota (pelo valor dos itens, como no placar), seu farm por minuto comparado ao esperado, opções de próximos itens da build e de defesa contra o inimigo mais forte, e o placar com nível, KDA e quem está morto.
- Usa a API oficial do jogo no seu PC e só mostra o que o jogo já mostra. Não faz nada sozinho.

**Site**
- Página do programa com Termos de Uso e Política de Privacidade (também em inglês), pronta para o GitHub Pages.
- O aviso legal da Riot agora aparece em Ajustes.

## Novidades da versão 4.6

**Notas do patch de todos os campeões**
- Histórico de 1 ano de patches (cerca de 24), com todos os campeões que mudaram em cada um: atributos, recargas, custos, alcances e mudanças nas habilidades, marcando o que melhorou e o que piorou.
- Barra de patches com o resumo de cada um, filtros (melhoraram, pioraram, ajustes, meus campeões) e busca: digite um campeão para ver a linha do tempo dele.
- Baixado uma vez dos dados oficiais da Riot e guardado no seu PC.

**Análise das composições (na seleção de campeões)**
- Para o seu time e o inimigo: engage, linha de frente, controle de grupo, divisão de dano físico/mágico, como cada time vence (lutas 5x5, poke, pegar alvos, mergulho, split push, proteger o atirador) e os pontos fracos.
- Calculada a partir das habilidades de cada campeão nos dados da Riot.

**Como jogar contra o adversário**
- Habilidades para respeitar (com tipo de controle e recarga), primeiros níveis, quando trocar, quando evitar e quando chamar o jungler.
- Corrigido: o tempo de força e a dica do confronto não apareciam na seleção de campeões.

**Duplas**
- Na seleção, quando o seu parceiro de rota escolhe, aparecem os campeões da sua lista que mais vencem junto com ele.
- Na página do campeão, as duplas que mais combinam, por posição do parceiro.

**Sua análise (Histórico → Evolução)**
- Lida das suas partidas guardadas no cliente do LoL: melhores campeões (vitória, KDA, farm por minuto), piores confrontos, vitória por rota, evolução de KDA, farm e vitórias por semana e campeões para treinar.

## Novidades da versão 4.5

**Skins e fundo**
- Nova tela de versões, leve: depois de escolher o campeão, aparece a lista de skins pelo nome e uma prévia só da skin em que o mouse está. Clique para usar no fundo.
- Só aparecem skins de verdade: as variações de cor (como "(Rubi)", "(Pérola)") e as poucas skins sem arte no Data Dragon ficam de fora. Testamos as 2.145 skins dos 173 campeões.
- O fundo aparece na hora numa versão leve e troca para a arte grande quando ela chega. Com o cliente do LoL aberto, a arte vem do próprio cliente, sem internet, e fica guardada no seu PC.
- **Tema "Cores da skin":** o programa (e a janela do TFT) usa as cores fortes da skin escolhida, com contraste conferido para a leitura.

**Correções**
- As imagens dos feitiços não ficam mais esticadas na página do campeão.

**Limpeza**
- Removido código que não era mais usado (os atalhos antigos que abriam o OP.GG e outras sobras).

## Novidades da versão 4.4

**Arte de fundo com skins**
- Depois de escolher o campeão do fundo, aparecem todas as skins dele (sem os cromas), com a imagem de cada uma. Clique numa e a arte dela vira o fundo do programa. O botão "Escolher skin" em Ajustes troca depois.

**Modo compacto**
- A janela volta a ser redesenhada certinho ao entrar e sair do modo compacto, e não sai mais da tela quando volta ao tamanho normal.
- O botão "Expandir" ganhou uma faixa no topo e não cobre mais o conteúdo quando você rola a tela.
- A caixa de runas e feitiços usa a largura toda da janela pequena.

## Novidades da versão 4.3

**ARAM: Caos e Arena com dados dentro do programa**
- Nova aba **ARAM: Caos** e aba **Arena** reformulada, sem abrir o OP.GG.
- **Todos os aprimoramentos** de cada modo, com nome, nível (Prata, Ouro, Prismático), ícone e descrição, direto dos arquivos do jogo.
- **Ranqueados para cada campeão**, do melhor para o pior, calculados com partidas reais baixadas pela API oficial da Riot: o programa compara o resultado do campeão com e sem cada aprimoramento. Com poucos jogos de um campeão, a ordem se apoia no resultado geral do aprimoramento. Os que ainda não apareceram nas partidas ficam no fim, para a lista ficar completa.
- **Itens prismáticos da Arena** e itens de cada campeão, também ranqueados.
- **Ranking completo de campeões** da Arena (taxa de 1º lugar e colocação média) e do ARAM: Caos (taxa de vitória), por tier.
- **Duplas mais fortes da Arena** e os **aprimoramentos em alta** de cada modo.
- Para baixar as partidas é preciso a chave da API da Riot (de graça, em developer.riotgames.com), colocada na tela Estatísticas. A coleta começa pelas suas partidas e segue pelos jogadores delas.
- Na partida de Arena, o programa mostra os aprimoramentos e itens prismáticos do seu campeão na própria tela, sem abrir o OP.GG. No ARAM: Caos, a lista da partida usa os dados coletados quando houver partidas suficientes.

## Novidades da versão 4.2.1

- Na aba ARAM: botões para abrir o ranking do ARAM: Caos e do ARAM normal no site do OP.GG, numa janela do programa.
- Na aba Arena: botão "Ranking completo da Arena", que abre a página de Arena do OP.GG numa janela do programa. O OP.GG não libera os dados da Arena para outros programas, então a lista própria continua com os 8 primeiros do MetaBot.GG.

## Novidades da versão 4.2

**TFT**
- **Passar comp para o jogo:** botão que copia o código do Planejador de Time da comp. No TFT, abra o Planejador de Time, clique em Importar e cole com Ctrl+V. Fica na janela do TFT e em cada comp da tela Comps de TFT.
- O botão "–" da janela do TFT agora minimiza a janela de verdade. Ela volta pela barra de tarefas ou por "Abrir janela no jogo".
- Corrigidas as imagens que não carregavam (K'Sante, Sett, Seraphine e outras): a janela redesenhava tudo a cada leitura da loja e cortava a busca pela imagem certa. Agora ela só redesenha quando algo muda e lembra qual imagem funcionou.

**ARAM e Arena**
- O ranking do ARAM agora tem todos os campeões, por tier, montado pelo OP.GG em segundo plano (cerca de um minuto na primeira vez, depois fica guardado por 12 horas). Enquanto monta, aparece o topo do MetaBot.GG e uma barra de progresso.
- A animação da lista não reinicia mais sozinha.

## Novidades da versão 4.1

**TFT**
- **Comps em todos os níveis:** além do nível 5, do 7 e da comp final (que vêm do OP.GG), agora aparecem os níveis do meio, marcados como transição, mostrando quem entra e quem sai de um tabuleiro para o outro. A janela troca sozinha para o seu nível.
- **Prioridade no carrossel:** os componentes que mais servem para os itens recomendados da comp, pesando as unidades principais, e quais itens prontos pegar se aparecerem.
- **Loja nova:** as cartas da loja aparecem com a imagem da unidade, um selo "comprar" nas que são da sua comp e um indicador de leitura ao vivo.
- Os tabuleiros agora cabem inteiros no quadro.
- Corrigida a imagem da Seraphine (e de outras unidades com variações).
- Corrigida a janela que ficava em branco ao voltar do modo Detalhes para o compacto.

**ARAM e Arena (tela nova)**
- Ranking dos campeões mais fortes do ARAM e da Arena (MetaBot.GG), por tier, com filtro por classe e busca.
- No ARAM, os itens fortes do modo (os que mais aparecem nas builds dos campeões do topo) e, ao clicar num campeão, a build dele no ARAM com o atalho para os aprimoramentos do ARAM: Caos.
- Na Arena, clicar num campeão abre a página dele na Arena do OP.GG, com os aprimoramentos e itens prismáticos do meta.

**Aprimoramentos do ARAM: Caos**
- Agora na mesma ordem do OP.GG (os mais escolhidos com o campeão primeiro).
- Os de tipo de dano errado ficam de fora: um mago como o Brand não vê mais aprimoramentos de ataque físico, e vice-versa.
- Botão para abrir a lista mais atual no OP.GG, que pode ter aprimoramentos novos antes dos dados abertos.

**Interface**
- O botão "Expandir" do modo compacto voltou a ser legível em todos os temas.
- A barra de rolagem segue a cor do tema.

## Novidades da versão 4.0

**TFT**
- **Itens a montar:** toque nos componentes que você tem (clique direito tira) e veja os itens prontos que dá para montar, com os da sua comp primeiro e para qual unidade eles vão.
- **Aumentos que combinam com a comp:** no modo Detalhes, os aumentos ligados aos traços da comp (coroas, corações e emblemas), com o nível (Prata, Ouro ou Prismático). Como a Riot não permite mostrar a colocação média de aumentos, a sugestão é pela afinidade com os traços.

**Depois da partida**
- **Resumo pós-jogo:** KDA (comparado com a média do campeão), farm por minuto, dano em campeões, quantos dos itens principais recomendados você fez e a taxa de vitória média do campeão.

**Histórico**
- **Evolução:** gráfico da sua taxa de vitória e do número de partidas por semana, com filtro por campeão e por rota.
- **Comparar com um amigo:** digite o Riot ID de alguém para ver os campeões dele, os que vocês dois jogam e duplas que combinam.
- **Notas do patch:** o que mudou do patch anterior para o atual nos campeões da sua lista (atributos, tempos de recarga, custos e alcances), marcando o que melhorou e o que piorou.

**Temas**
- Cinco temas novos, com contraste conferido para leitura: Noxus carmesim, Freljord gelo, Piltover cobre, Ionia sakura e Neon esports. A janela do TFT segue o tema escolhido.

## Novidades da versão 3.9

**Correções**
- O programa reconhece o campeão que você está escolhendo (também quando só passa o mouse ou marca a intenção) e mostra no topo da seleção as runas e os feitiços dele, com os botões de aplicar, e o caminho de itens até o 6º.
- "Fortes contra" e "Fracos contra" com dados: a página do campeão usa todos os confrontos da rota.
- Modo compacto: o botão Expandir voltou a aparecer, Esc e Ctrl+M também saem, e a troca tem animação.

**Tipos de partida**
- O programa separa Normal, Ranqueada e Dinâmico. No Normal e na Ranqueada, os itens vão até o 6º. No Dinâmico, em que você escolhe campeão e runas antes da fila e as partidas são curtas, a página não mostra runas e sugere menos itens.

**Página do campeão**
- Mais páginas de runas (até 5), cada uma com o botão de aplicar, e mais opções de feitiços.
- A ordem de habilidades mostra a imagem e o nome de cada habilidade, incluindo a passiva.

**Seleção de campeões**
- Aviso de composição: time só com dano físico ou só mágico, sem linha de frente ou com pouco controle de grupo, com campeões da sua lista que resolvem.
- Itens contra time cheio de dano mágico ou físico, de acordo com a classe do seu campeão.
- Tempo de força: em que fase da partida você e o seu oponente de rota ganham mais.
- Dica do confronto do OP.GG (vem em inglês).
- Ban personalizado: junta o meta com os campeões contra quem você mais perdeu nessa rota.

**Você**
- Na tela de espera: aviso carinhoso depois de várias derrotas seguidas, quem está ganhando hoje, desafio da semana com barra de progresso e campeões para aprender (parecidos com os seus e fortes no patch).

**Conforto**
- Temas Hextech dourado, Arcane roxo e Shadow Isles verde, e a arte de um campeão como fundo.
- Sons curtos (início da seleção, novo melhor campeão e dodge) com volume ajustável.
- Atalhos: Ctrl+R aplica as runas mostradas, Ctrl+T abre a janela do TFT e Ctrl+M liga e desliga o modo compacto.

## Novidades da versão 3.8

- **Fila e cliques:** as marcas do TFT usavam uma camada transparente por cima da tela inteira, inclusive do cliente, e isso podia atrapalhar cliques como o de Encontrar partida. Agora a camada só aparece com o jogo na tela, cobre só a faixa da loja, some quando não há nada para marcar e só é mostrada se o Windows confirmar que os cliques passam por ela.
- **Janela do TFT detalhada:** o botão Detalhes aumenta a janela e mostra o posicionamento no tabuleiro em cada nível (início, meio e final), além dos itens das unidades principais.
- **Comp pelo seu nível:** o programa lê o seu nível na tela ("Nv. 6") e mostra sozinho a parte da comp desse momento, para não perder no early game. Dá para trocar à mão.
- **Aprimoramentos completos:** todos os aprimoramentos do campeão, do melhor para o pior, com filtro por tier.
- **ARAM: Caos sem runas** também na tela de seleção.
- **Animação de dodge:** quando a seleção é cancelada e você volta para a fila, a tela racha e avisa "Alguém deu dodge!".
- **Relógio do menu:** os ponteiros voltam para a posição original no fim da animação.

## Novidades da versão 3.7

- **Builds corrigidas:** runas, feitiços e itens voltaram a aparecer (o erro "KeyError: 0" vinha do formato do OP.GG). Os feitiços aparecem com nome.
- **Itens com opções:** além dos 3 itens principais, a página do campeão e a tela do ARAM mostram outras opções de itens principais e as melhores opções para o 4º, 5º e 6º item, com taxa de vitória.
- **ARAM e ARAM: Caos separados:** no ARAM normal aparecem runas, feitiços e itens; no Caos aparecem os aprimoramentos, feitiços e itens, sem runas.
- **Aprimoramentos certos:** saíram os que o OP.GG manda sem nome e com nota estranha (170). Os mais escolhidos vêm primeiro, com a nota de desempenho (0 a 100) e a porcentagem de escolha.
- **TFT: comps para o que você tem:** o programa percebe quando você compra uma unidade na loja e sugere as comps que mais aproveitam as suas unidades. Dá para trocar de comp com um toque.
- **TFT mais discreto:** em cima do jogo, a carta da sua comp ganha só cantoneiras douradas finas. Também dá para desligar as marcas no jogo e ver só na janela do TFT.
- **Ícones animados:** a engrenagem gira, as barras sobem, os ponteiros do relógio giram, uma abelhinha passa pela colmeia, uma flecha bate no escudo e cai, a mira procura e foca, e as flechas de comparar se alinham.
- **Abertura mais leve** e dica do menu que não fica mais atrás das janelas.

## Novidades da versão 3.6

- **Abre sozinho no meio da partida:** ao abrir o programa com uma partida já rolando, ou quando a partida começa, ele detecta o jogo e abre a tela do seu campeão. No Summoner's Rift abre a página do campeão na sua rota (runas, itens, habilidades e confrontos); no ARAM, no ARAM: Caos e na Arena abre a tela da partida com a build e os aprimoramentos.

- **Tela durante a partida de ARAM e ARAM: Caos:** quando a partida começa, o programa detecta pelo cliente que você está em jogo, descobre o seu campeão e mostra a build de ARAM dele: taxa de vitória, tier, itens iniciais, botas, itens principais, runas, feitiços e os melhores aprimoramentos. A tela volta ao normal quando a partida acaba.
- **Tela durante a partida de Arena:** mostra o seu campeão e a sua dupla, e abre sozinha (se a opção estiver ligada) a página de Arena do OP.GG desse campeão, com aprimoramentos, itens prismáticos e build. Isso vale também quando você abre o programa com a partida já rolando.

## Novidades da versão 3.5.3

- **Página do campeão:** runas, feitiços, habilidades e itens voltaram a aparecer. A página agora usa a análise geral do campeão no OP.GG, que traz a build completa da rota. Antes ela usava o confronto do campeão contra ele mesmo, que o OP.GG devolve sem build.

## Novidades da versão 3.5.2

- **Loja do TFT:** a leitura contínua agora liga sempre que a janela do TFT está aberta com uma comp escolhida, sem depender de o programa reconhecer a partida. Fora do jogo ela não encontra cartas e não marca nada. A janela mostra há quantos segundos a loja foi lida pela última vez.

## Novidades da versão 3.5.1

- **Loja do TFT:** corrigido o erro "elements of type UInt8 can only be passed in a winrt.system.Array or a buffer", que impedia a leitura. O jogo agora também é encontrado pelo nome do processo e pela fase do cliente, e a janela do TFT diz se achou a janela do jogo.
- **Troca de conta mais rápida:** Seus campeões aparecem assim que a lista de partidas chega (uma consulta só). Os adversários de rota de cada partida, que antes eram buscados um por um antes de tudo, agora chegam em segundo plano.

## Novidades da versão 3.5

- **Página do campeão:** clique na foto ou no nome de um campeão (em Seus campeões, no campeão recomendado ou nos counters) para abrir a página dele. Ela traz taxa de vitória, de escolha e de banimento, KDA, as melhores páginas de runas (com botão para aplicar no cliente), feitiços, ordem de habilidades nível a nível, itens iniciais, botas, itens principais, opções de fim de jogo e os campeões contra quem ele é forte ou fraco. Dá para trocar de rota no topo.
- **Seus campeões puxados do OP.GG:** o programa lê o seu perfil no OP.GG sempre, mesmo com a fonte de estatísticas em "Riot". Os campeões que você joga entram sozinhos e todos ganham estrelas pelo seu histórico, inclusive os que você adicionou na mão; só as estrelas que você clicou ficam como estão. Quem estava com a fonte "Riot" sem chave da API volta para o OP.GG, com "Atualizar sozinho" ligado, e os campeões do modelo padrão (Garen e Malphite) saem quando os seus chegam.
- **Mais leve e liso:** partículas desenhadas com imagens prontas a 30 quadros por segundo, que param sozinhas se o computador estiver sofrendo. Também saíram as animações que redesenhavam a tela inteira o tempo todo, o 3D dos cards faz no máximo um cálculo por quadro e a tela de seleção não se redesenha várias vezes por segundo enquanto os dados chegam.

## Novidades da versão 3.4

- **Counters do oponente de rota:** assim que o provável inimigo da sua rota é escolhido, aparece logo abaixo da recomendação um bloco com os melhores counters contra ele. São até 6 campeões que mais vencem ele nessa rota, pelas partidas do OP.GG (não só os da sua lista), com a taxa de vitória e o número de jogos. O programa marca os que estão na sua lista e os que você não tem, e tem um botão para adicionar os outros à lista. Clique num counter para abrir o confronto em detalhe. Funciona mesmo se você não tiver lista para a rota.

## Novidades da versão 3.3

- **Abertura animada:** ao abrir, um emblema hextech se desenha, os anéis giram e o núcleo acende. Clique para pular.
- **Fundo vivo:** brasas douradas e faíscas arcanas sobem devagar atrás de todas as telas.
- **Revelação do campeão:** quando a recomendação muda, a arte entra com um feixe de luz e anéis de energia, as letras do nome caem uma a uma, a nota sobe contando e as barras se enchem com brilho.
- **Cards em 3D:** os cards de campeões, comps e Arena inclinam seguindo o mouse, com um reflexo de luz.
- **Menu:** o destaque dourado desliza até a seção escolhida e o ícone dá um pulo.
- **Entradas animadas:** cards, listas e campeões do seletor aparecem em sequência ao trocar de tela.
- **Botões:** onda de luz ao clicar, e faíscas nos botões principais.
- **Tela de espera:** um núcleo hextech pulsando, com anéis girando.
- **Inimigos:** cada campeão inimigo que aparece entra com um "pop" brilhante.
- **Efeitos leves:** em Ajustes, escolha entre efeitos completos e leves (para computadores mais fracos). Se o Windows estiver com animações reduzidas, os efeitos ficam desligados.

## Novidades da versão 3.2.1

- **Loja do TFT:** a faixa lida foi recalibrada com uma captura real da loja (antes cortava o começo do primeiro nome). O programa agora acha a janela do jogo sozinho, então a leitura começa mesmo se o aviso do cliente não chegar, e funciona em janela também. Cada carta é lida separadamente, o que deixa o reconhecimento mais preciso.
- **Arena:** depois que você trava o campeão, a tela continua mostrando ele durante a partida. Um botão (ou a abertura automática, se ligada) mostra a página de Arena do OP.GG desse campeão, com aprimoramentos, itens prismáticos, itens e ordem de habilidades.
- **Aplicar runas:** se todas as suas páginas estiverem em uso, o programa substitui a página selecionada em vez de desistir, e mostra o motivo exato quando o cliente recusa.
- **Trocar de Riot ID:** a conta nova é carregada na hora, antes dos matchups, e os dados e campeões automáticos da conta anterior saem da tela.
- **Adicionar campeão:** filtro por rota (Top, Jungle, Mid, ADC, Suporte), já aberto na rota em que você está adicionando.
- **Cliente mais leve:** fora da seleção de campeões, o programa só confere a fase do cliente a cada 2 segundos, sem consultar a seleção.
- **Visual:** textura hexagonal no fundo, cantos dourados nos painéis, títulos com degradê, barra lateral com brilho, barra de rolagem no estilo do programa e correção da imagem que se desalinhava ao passar o mouse nos cards.

## Novidades da versão 3.2

- **Janela de TFT por cima do jogo:** escolha uma comp com **Usar no jogo** e, quando a partida de TFT começar, uma janela pequena abre sozinha por cima do jogo. Ela mostra as unidades no nível 5, no nível 7 e no final, com itens e traços. Toque numa unidade quando já tiver para ver quantas faltam, e troque de comp pela lista no topo. Dá para arrastar, recolher e fechar.
- **Destaque na loja (beta):** o programa lê os nomes das 5 cartas da loja na tela (com o reconhecimento de texto do próprio Windows, sem mexer no jogo) e marca com uma moldura dourada e "COMPRAR" as unidades da sua comp que ainda faltam. Funciona com o TFT em tela cheia sem bordas ou em janela. Se a moldura ficar fora do lugar, use **Testar leitura** e ajuste a altura da loja.
- **Arena com dados reais:** a tela da Arena mostra os campeões mais fortes agora, com tier, taxa de 1º lugar e de escolha (dados do MetaBot.GG), e a sugestão junta isso com a sua lista e o seu duo.
- **Visual novo:** fundo com brilho em movimento, moldura animada no campeão recomendado, brilho ao passar o mouse nos cards e nas comps, números que sobem animados, transição entre telas e carregamento com blocos animados. Se o Windows estiver com animações reduzidas, os efeitos ficam desligados.

## Novidades da versão 3.1

- **ARAM:** o programa reconhece o modo e compara o seu campeão com os do banco pelas estatísticas de ARAM do OP.GG. Diz se vale trocar e mostra runas, feitiços e itens de ARAM, com botões para aplicar.
- **ARAM: Caos:** tudo do ARAM, mais os melhores aprimoramentos para o campeão.
- **Arena:** sugestão pela sua lista e pelo equilíbrio com o seu duo (o OP.GG não publica estatísticas de campeão para a Arena).
- **Comps de TFT:** nova tela com as comps do meta: tier, colocação média, top 4, vitória, escolha, unidades com itens, traços, posicionamento no tabuleiro por fase e os melhores itens de cada unidade.
- **Mais rápido na seleção:** os dados da rota (ou do ARAM) que você vai jogar passam na frente na fila de downloads.
