# Comunidade: feedback e builds dos jogadores

O feedback e as builds da comunidade usam um projeto grátis do [Supabase](https://supabase.com) (banco de dados com login pronto). Enquanto ele não está configurado:

- o botão **Feedback** abre um formulário de issue no GitHub já preenchido;
- a aba **Builds da comunidade** mostra um aviso e não deixa publicar.

## Configurar (uma vez, uns 15 minutos)

1. Crie uma conta e um projeto em supabase.com (plano Free). Guarde a senha do banco num lugar seguro.
2. **SQL Editor → New query**: cole todo o arquivo [`community/schema.sql`](community/schema.sql) e clique em **Run**. Ele cria as tabelas `feedback`, `builds` e `build_votes` com as regras de quem pode ler e gravar.
3. **Authentication → Sign In / Providers**: ligue **Discord** e/ou **Google**.
   - Discord: crie um app em discord.com/developers/applications, copie o *Client ID* e o *Client Secret* para o Supabase e, no Discord, em *OAuth2 → Redirects*, cole o *Callback URL* que o Supabase mostra.
   - Google: mesma ideia no Google Cloud Console (*Credenciais → ID do cliente OAuth*).
4. **Authentication → URL Configuration → Redirect URLs**: adicione `http://127.0.0.1:*/auth/callback` (o programa recebe o retorno do login numa porta local que muda a cada vez).
5. **Project Settings → API**: copie a **Project URL** e a chave **anon public**.
6. Cole as duas em `community.py`:
   ```python
   SUPABASE_URL = "https://xxxx.supabase.co"
   SUPABASE_ANON_KEY = "eyJ..."
   ```
   A chave *anon* pode ir no programa: ela é pública por natureza, e quem decide o que cada pessoa pode fazer são as regras do passo 2. **Nunca** coloque a chave *service_role* no programa.

Para testar sem lançar versão, crie `%APPDATA%\LoLPickHelper\community.json` com `{"url": "...", "anon_key": "..."}`.

## No dia a dia

- **Feedback:** *Table Editor → feedback*. Marque `done` quando resolver. Pedidos de criador faltando chegam com `kind = creator`. Para incluir o criador, edite `docs/data/curated.json` e faça commit: todos os programas recebem a mudança em até 12 h.
- **Denúncias de builds:** chegam como feedback com `kind = report` e o id da build em `context`. Para esconder uma build, em *Table Editor → builds* marque `hidden`.
- Cada pessoa pode ter até 30 builds. Os votos são somados pelo próprio banco.
