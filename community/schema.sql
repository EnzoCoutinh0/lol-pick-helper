-- Banco da comunidade do LoL Pick Helper (Supabase).
-- Cole tudo no SQL Editor do projeto e clique em Run. Pode rodar de novo sem problema.

-- ---------------------------------------------------------------- feedback
create table if not exists public.feedback (
  id          bigserial primary key,
  created_at  timestamptz not null default now(),
  user_id     uuid default auth.uid(),
  kind        text not null check (char_length(kind) <= 20),
  message     text not null check (char_length(message) between 3 and 2000),
  context     jsonb not null default '{}'::jsonb,
  app_version text check (char_length(app_version) <= 20),
  done        boolean not null default false
);
alter table public.feedback enable row level security;
-- qualquer pessoa pode mandar; ninguém lê pelo app (você lê no painel do Supabase)
drop policy if exists "enviar feedback" on public.feedback;
create policy "enviar feedback" on public.feedback for insert to anon, authenticated with check (true);

-- ---------------------------------------------------------------- builds
create table if not exists public.builds (
  id          uuid primary key default gen_random_uuid(),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  user_id     uuid not null default auth.uid() references auth.users(id) on delete cascade,
  author      text not null check (char_length(author) between 1 and 40),
  champion    text not null check (char_length(champion) between 1 and 40),
  role        text not null default '' check (char_length(role) <= 12),
  title       text not null check (char_length(title) between 3 and 80),
  description text not null default '' check (char_length(description) <= 2000),
  items       int[] not null check (cardinality(items) between 1 and 6),
  starter     int[] not null default '{}' check (cardinality(starter) <= 4),
  runes       jsonb not null default '{}'::jsonb,
  spells      int[] not null default '{}' check (cardinality(spells) <= 2),
  skill_order text not null default '' check (char_length(skill_order) <= 40),
  patch       text not null default '' check (char_length(patch) <= 10),
  votes       int not null default 0,
  hidden      boolean not null default false
);
create index if not exists builds_champion on public.builds (champion, votes desc);
alter table public.builds enable row level security;

drop policy if exists "ver builds" on public.builds;
create policy "ver builds" on public.builds for select using (not hidden or user_id = auth.uid());
drop policy if exists "criar build" on public.builds;
create policy "criar build" on public.builds for insert to authenticated with check (user_id = auth.uid());
drop policy if exists "editar a sua" on public.builds;
create policy "editar a sua" on public.builds for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
drop policy if exists "apagar a sua" on public.builds;
create policy "apagar a sua" on public.builds for delete to authenticated using (user_id = auth.uid());

-- runas: o app só aceita ids numéricos. Sem isso, alguém podia gravar texto qualquer pela API do
-- Supabase e esse texto chegaria à tela de quem abre a aba Builds.
create or replace function public.runes_ok(r jsonb) returns boolean language sql immutable as $$
  select r = '{}'::jsonb or (
    jsonb_typeof(r) = 'object'
    and (select bool_and(k in ('primary','secondary','keystone','primary_runes','secondary_runes','shards'))
           from jsonb_object_keys(r) k)
    and jsonb_typeof(r->'primary'->'id') = 'number'
    and jsonb_typeof(r->'secondary'->'id') = 'number'
    and jsonb_typeof(r->'keystone'->'id') = 'number'
    and jsonb_typeof(r->'primary_runes') = 'array' and jsonb_array_length(r->'primary_runes') = 3
    and jsonb_typeof(r->'secondary_runes') = 'array' and jsonb_array_length(r->'secondary_runes') = 2
    and jsonb_typeof(r->'shards') = 'array' and jsonb_array_length(r->'shards') = 3
    and (select bool_and(jsonb_typeof(x->'id') = 'number')
           from jsonb_array_elements((r->'primary_runes') || (r->'secondary_runes')) x)
    and (select bool_and(jsonb_typeof(x) = 'number') from jsonb_array_elements(r->'shards') x)
    and (select bool_and(jsonb_typeof(x->'name') in ('string','null') or not (x ? 'name'))
           from jsonb_array_elements(jsonb_build_array(r->'primary', r->'secondary', r->'keystone')
                                     || (r->'primary_runes') || (r->'secondary_runes')) x)
    and length(r::text) <= 2000
  )
$$;
alter table public.builds drop constraint if exists builds_runes_ok;
-- "not valid": não trava se já houver linhas antigas; as novas e as editadas passam pela regra.
alter table public.builds add constraint builds_runes_ok check (public.runes_ok(runes)) not valid;

-- quem publica não escolhe os votos nem esconde/mostra (isso é da moderação, no painel)
create or replace function public.builds_guard() returns trigger language plpgsql as $$
begin
  -- a soma dos votos (função do próprio banco) e o painel passam direto
  if current_user not in ('authenticated', 'anon') then
    return new;
  end if;
  if tg_op = 'INSERT' then
    new.votes := 0; new.hidden := false;
  else
    new.votes := old.votes; new.hidden := old.hidden; new.user_id := old.user_id;
  end if;
  new.updated_at := now();
  return new;
end $$;
drop trigger if exists builds_guard on public.builds;
create trigger builds_guard before insert or update on public.builds
  for each row execute function public.builds_guard();

-- máximo de 30 builds por pessoa
create or replace function public.builds_limit() returns trigger language plpgsql as $$
begin
  if (select count(*) from public.builds where user_id = new.user_id) >= 30 then
    raise exception 'Limite de 30 builds por pessoa.';
  end if;
  return new;
end $$;
drop trigger if exists builds_limit on public.builds;
create trigger builds_limit before insert on public.builds for each row execute function public.builds_limit();

-- ---------------------------------------------------------------- votos
create table if not exists public.build_votes (
  build_id uuid not null references public.builds(id) on delete cascade,
  user_id  uuid not null default auth.uid() references auth.users(id) on delete cascade,
  value    smallint not null check (value in (-1, 1)),
  primary key (build_id, user_id)
);
alter table public.build_votes enable row level security;
drop policy if exists "ver meus votos" on public.build_votes;
create policy "ver meus votos" on public.build_votes for select to authenticated using (user_id = auth.uid());
drop policy if exists "votar" on public.build_votes;
create policy "votar" on public.build_votes for insert to authenticated with check (user_id = auth.uid());
drop policy if exists "mudar voto" on public.build_votes;
create policy "mudar voto" on public.build_votes for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
drop policy if exists "tirar voto" on public.build_votes;
create policy "tirar voto" on public.build_votes for delete to authenticated using (user_id = auth.uid());

-- soma dos votos guardada na build (atualizada sozinha)
create or replace function public.build_votes_sum() returns trigger language plpgsql security definer set search_path = public as $$
declare b uuid := coalesce(new.build_id, old.build_id);
begin
  update public.builds set votes = coalesce((select sum(value) from public.build_votes where build_id = b), 0) where id = b;
  return null;
end $$;
drop trigger if exists build_votes_sum on public.build_votes;
create trigger build_votes_sum after insert or update or delete on public.build_votes
  for each row execute function public.build_votes_sum();
