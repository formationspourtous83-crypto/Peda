-- =====================================================================
-- Mind Impact Studio — Migration 0001 : fondation (BROUILLON DE CADRAGE)
-- Périmètre : identité, organisations, rôles, paramètres, journal d'audit.
-- Statut : proposition à valider. Testée sur PostgreSQL 16 avec un
-- simulacre du schéma "auth" de Supabase (voir test_rls.sql).
-- =====================================================================

create extension if not exists pgcrypto;

create schema if not exists app;  -- fonctions internes (non exposées par l'API)

-- ---------- Utilitaire : updated_at automatique ----------
create or replace function app.touch_updated_at() returns trigger
language plpgsql as $$
begin
  new.updated_at := now();
  return new;
end $$;

-- ---------- organizations ----------
create table public.organizations (
  id          uuid primary key default gen_random_uuid(),
  name        text not null check (length(trim(name)) between 2 and 200),
  slug        text not null unique check (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  status      text not null default 'active' check (status in ('active','suspended','archived')),
  plan        text not null default 'internal' check (plan in ('internal','trial','standard')),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create trigger organizations_touch before update on public.organizations
  for each row execute function app.touch_updated_at();

-- ---------- profiles (1-1 avec auth.users, aucun mot de passe ici) ----------
create table public.profiles (
  id          uuid primary key references auth.users(id) on delete cascade,
  full_name   text check (full_name is null or length(full_name) <= 200),
  email       text not null,
  avatar_url  text,
  preferences jsonb not null default '{}'::jsonb check (jsonb_typeof(preferences) = 'object'),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create trigger profiles_touch before update on public.profiles
  for each row execute function app.touch_updated_at();

-- Création automatique du profil à l'inscription
create or replace function app.handle_new_user() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, email) values (new.id, new.email);
  return new;
end $$;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function app.handle_new_user();

-- ---------- memberships ----------
-- owner : dirigeant ; admin : gestion ; trainer : formateur ; viewer : lecture (futur client)
create table public.memberships (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null references public.organizations(id) on delete cascade,
  user_id          uuid not null references public.profiles(id) on delete cascade,
  role             text not null check (role in ('owner','admin','trainer','viewer')),
  status           text not null default 'active' check (status in ('active','suspended')),
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),
  unique (organization_id, user_id)
);
create index memberships_user_idx on public.memberships(user_id);
create trigger memberships_touch before update on public.memberships
  for each row execute function app.touch_updated_at();

-- ---------- Fonctions d'autorisation (utilisées par toutes les politiques RLS) ----------
-- SECURITY DEFINER pour éviter la récursion RLS sur memberships.
create or replace function app.is_member(org uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.memberships m
    where m.organization_id = org and m.user_id = auth.uid() and m.status = 'active'
  );
$$;

create or replace function app.has_role(org uuid, roles text[]) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.memberships m
    where m.organization_id = org and m.user_id = auth.uid()
      and m.status = 'active' and m.role = any(roles)
  );
$$;

-- ---------- organization_settings (plafonds IA, fournisseur par défaut) ----------
-- Aucune clé API ici : les clés vivent dans les variables d'environnement serveur.
create table public.organization_settings (
  organization_id              uuid primary key references public.organizations(id) on delete cascade,
  ai_default_provider          text not null default 'anthropic' check (ai_default_provider in ('anthropic','openai')),
  ai_default_model_alias       text not null default 'redaction-standard',
  ai_monthly_budget_micros     bigint not null default 0 check (ai_monthly_budget_micros >= 0),  -- 0 = IA désactivée
  ai_per_generation_max_micros bigint not null default 0 check (ai_per_generation_max_micros >= 0),
  ai_budget_currency           text not null default 'USD' check (ai_budget_currency in ('USD','EUR')),
  timezone                     text not null default 'Europe/Paris',
  created_at                   timestamptz not null default now(),
  updated_at                   timestamptz not null default now()
);
create trigger organization_settings_touch before update on public.organization_settings
  for each row execute function app.touch_updated_at();

-- ---------- audit_logs (append-only) ----------
create table public.audit_logs (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null references public.organizations(id) on delete cascade,
  actor_id         uuid references public.profiles(id) on delete set null,
  action           text not null check (action ~ '^[a-z_]+\.[a-z_]+$'),   -- ex. document.delete
  entity_type      text not null,
  entity_id        uuid,
  metadata_json    jsonb not null default '{}'::jsonb check (jsonb_typeof(metadata_json) = 'object'),
  created_at       timestamptz not null default now()
);
create index audit_logs_org_created_idx on public.audit_logs(organization_id, created_at desc);

-- Écriture uniquement via cette fonction (acteur = utilisateur connecté, jamais fourni par le navigateur)
create or replace function app.write_audit(org uuid, p_action text, p_entity_type text, p_entity_id uuid, p_meta jsonb default '{}'::jsonb)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if not app.is_member(org) then
    raise exception 'forbidden' using errcode = '42501';
  end if;
  insert into public.audit_logs(organization_id, actor_id, action, entity_type, entity_id, metadata_json)
  values (org, auth.uid(), p_action, p_entity_type, p_entity_id, coalesce(p_meta, '{}'::jsonb));
end $$;

-- =====================================================================
-- ROW LEVEL SECURITY
-- =====================================================================
alter table public.organizations          enable row level security;
alter table public.profiles               enable row level security;
alter table public.memberships            enable row level security;
alter table public.organization_settings  enable row level security;
alter table public.audit_logs             enable row level security;

-- organizations : lecture par les membres ; modification par owner/admin ; création/suppression serveur uniquement
create policy org_select on public.organizations for select to authenticated
  using (app.is_member(id));
create policy org_update on public.organizations for update to authenticated
  using (app.has_role(id, array['owner','admin'])) with check (app.has_role(id, array['owner','admin']));

-- profiles : chacun voit et modifie le sien ; voit ceux des membres de ses organisations
create policy profiles_select on public.profiles for select to authenticated
  using (id = auth.uid() or exists (
    select 1 from public.memberships m
    where m.user_id = profiles.id and app.is_member(m.organization_id)));
create policy profiles_update on public.profiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid());

-- memberships : lecture par les membres ; gestion réservée au serveur (V1) puis owner (V2 invitations)
create policy memberships_select on public.memberships for select to authenticated
  using (app.is_member(organization_id));

-- organization_settings : lecture membres, modification owner/admin
create policy settings_select on public.organization_settings for select to authenticated
  using (app.is_member(organization_id));
create policy settings_update on public.organization_settings for update to authenticated
  using (app.has_role(organization_id, array['owner','admin']))
  with check (app.has_role(organization_id, array['owner','admin']));

-- audit_logs : lecture owner/admin ; aucune écriture directe (fonction app.write_audit), ni modification, ni suppression
create policy audit_select on public.audit_logs for select to authenticated
  using (app.has_role(organization_id, array['owner','admin']));

-- Droits : le rôle "anon" (non connecté) n'a accès à rien
revoke all on all tables in schema public from anon;
grant select, update on public.organizations, public.profiles, public.organization_settings to authenticated;
grant select on public.memberships, public.audit_logs to authenticated;
revoke all on schema app from public, anon;
grant usage on schema app to authenticated;
grant execute on function app.is_member(uuid), app.has_role(uuid, text[]),
  app.write_audit(uuid, text, text, uuid, jsonb) to authenticated;
