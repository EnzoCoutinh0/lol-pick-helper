# De onde vêm os dados

Mapa de tudo o que o programa busca na internet, e o que muda quando a chave de produto da Riot for aprovada.

## Dados oficiais da Riot que não precisam de chave (ficam como estão)

| O quê | De onde | Onde no código |
|---|---|---|
| Campeões, itens, runas, feitiços, artes | Data Dragon (`ddragon.leagueoflegends.com`) | `core.py`, `webapp.py` |
| Set do TFT, aumentos da Arena e do ARAM: Caos, traits | Community Dragon (`raw.communitydragon.org`) | `tftset.py`, `webapp.py`, `lore.py` |
| Seleção de campeões, partida, loja do TFT | Cliente do LoL no seu PC (LCU e API do jogo, `127.0.0.1`) | `core.py`, `livegame.py`, `shop.py` |
| Notas do patch, histórias | `leagueoflegends.com`, `universe.leagueoflegends.com`, wiki | `webapp.py`, `lore.py` |

## Estatísticas de terceiros (o que a chave da Riot substitui)

| O quê | Fonte hoje | Onde no código |
|---|---|---|
| Matchups, força no patch, builds, runas, counters, duplas | OP.GG (servidor público para apps, `mcp-api.op.gg`) | `opgg.py` |
| Seu perfil e suas partidas (sem chave) | OP.GG | `opgg.py` (`my_champions`, `my_games`) |
| Comps de TFT, itens, aumentos, histórico de TFT | OP.GG | `opgg.py` (`tft_*`) |
| Ranking da Arena e do ARAM: Caos | MetaBot (`metabot.gg`) | `opgg.py` (`mode_meta`) |
| Arena e ARAM: Caos completos | coletor próprio (`tools/collect_modes.py`) → `docs/data/modes.json` | `webapp.py` (`_shared_modes`) |
| Vídeos por campeão | coletor próprio (`tools/collect_videos.py`) → `docs/data/videos.json` | `webapp.py` (`_shared_videos`) |

## Como a troca funciona

A chave da Riot **nunca** vai dentro do programa (a Riot proíbe distribuir a chave). O caminho é:

1. Os coletores em `tools/` rodam no GitHub Actions (`.github/workflows/collect.yml`) com a chave guardada como segredo.
2. Eles publicam arquivos de totais anônimos no site: `docs/data/*.json`.
3. O programa procura primeiro esses arquivos (`sources.py`, lista `DATASETS`) e só usa OP.GG/MetaBot quando eles não existem.

## Quando a chave for aprovada

1. No GitHub: **Settings → Secrets and variables → Actions → Secrets**, crie `RIOT_API_KEY` com a chave de produto.
2. Na aba **Variables**, crie `PUBLIC_DATA` = `true` (libera o uso dos arquivos pelo programa) e, se quiser, `RATE_LIMITS` com os limites da chave de produto (ex.: `500:10,30000:600`).
3. Em **Actions → Coletar dados**, clique em **Run workflow** para a primeira coleta.

Não precisa lançar versão nova do programa: na próxima vez que ele baixar os arquivos do site, passa a usar os dados coletados.

Para quem usa a própria chave de desenvolvedor no programa (Ajustes → Fonte dos dados → API da Riot), nada muda: essa opção continua existindo.
