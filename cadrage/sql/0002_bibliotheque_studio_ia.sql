-- =====================================================================
-- Mind Impact Studio — Migration 0002 : Bibliothèque, Studio pédagogique, IA
-- (BROUILLON DE CADRAGE — sera découpée en migrations L2 / L3 / L4)
--
-- Principe d'isolation : chaque table porte organization_id ET les tables
-- enfants référencent leur parent via (organization_id, id). Ainsi une
-- séquence ne peut matériellement pas pointer vers un programme d'une
-- autre organisation, même en cas de bug applicatif.
-- =====================================================================

-- ---------------------------------------------------------------------
-- BIBLIOTHÈQUE (L2)
-- ---------------------------------------------------------------------
create table public.documents (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null references public.organizations(id) on delete cascade,
  owner_user_id    uuid references public.profiles(id) on delete set null,
  title            text not null check (length(trim(title)) between 1 and 300),
  category         text not null check (category in ('programme','deroule','cas_pratique','evaluation',
                     'support','modele_administratif','proposition_commerciale','prompt','autre')),
  visibility       text not null default 'internal' check (visibility in ('internal','client_shared')),
  source           text not null default 'upload' check (source in ('upload','generated','import')),
  program_id       uuid,      -- lien optionnel vers un dossier de formation (FK ajoutée plus bas)
  current_version  int not null default 0 check (current_version >= 0),
  archived_at      timestamptz,
  search_vector    tsvector generated always as (to_tsvector('french', coalesce(title,''))) stored,
  created_by       uuid references public.profiles(id) on delete set null,
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),
  unique (organization_id, id)
);
create index documents_org_cat_idx on public.documents(organization_id, category) where archived_at is null;
create index documents_search_idx on public.documents using gin(search_vector);
create trigger documents_touch before update on public.documents
  for each row execute function app.touch_updated_at();

-- Version immuable : aucune politique UPDATE/DELETE
create table public.document_versions (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null,
  document_id      uuid not null,
  version_number   int not null check (version_number >= 1),
  storage_path     text not null,          -- {organization_id}/{document_id}/{version}-{nom}
  mime_type        text not null,
  size_bytes       bigint not null check (size_bytes > 0 and size_bytes <= 52428800),  -- 50 Mo max
  checksum_sha256  text not null check (checksum_sha256 ~ '^[a-f0-9]{64}$'),
  created_by       uuid references public.profiles(id) on delete set null,
  created_at       timestamptz not null default now(),
  foreign key (organization_id, document_id) references public.documents(organization_id, id) on delete cascade,
  unique (document_id, version_number),
  check (storage_path like organization_id::text || '/%')
);

-- ---------------------------------------------------------------------
-- STUDIO PÉDAGOGIQUE (L3)
-- Le brief est porté par training_programs (relation 1-1, champs typés).
-- ---------------------------------------------------------------------
create table public.training_programs (
  id                uuid primary key default gen_random_uuid(),
  organization_id   uuid not null references public.organizations(id) on delete cascade,
  title             text not null check (length(trim(title)) between 3 and 300),
  status            text not null default 'draft' check (status in ('draft','in_review','validated','archived')),
  -- Brief
  theme             text not null,
  audience          text,
  sector            text,
  level             text check (level in ('decouverte','intermediaire','avance','expert')),
  duration_minutes  int not null check (duration_minutes between 30 and 6000),
  modality          text not null default 'presentiel' check (modality in ('presentiel','distanciel','hybride')),
  group_size_min    int check (group_size_min between 1 and 500),
  group_size_max    int check (group_size_max between 1 and 500),
  prerequisites     text,
  constraints       text,
  expected_outcomes text,                 -- objectifs exprimés par le client (texte libre)
  -- Programme (contenu validé)
  skills_targeted   text,
  methods_summary   text,
  means_summary     text,
  evaluation_summary text,
  current_version   int not null default 0,
  created_by        uuid references public.profiles(id) on delete set null,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (organization_id, id),
  check (group_size_min is null or group_size_max is null or group_size_min <= group_size_max)
);
create index training_programs_org_status_idx on public.training_programs(organization_id, status);
create trigger training_programs_touch before update on public.training_programs
  for each row execute function app.touch_updated_at();

alter table public.documents add constraint documents_program_fk
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete set null (program_id);

create table public.training_objectives (
  id                uuid primary key default gen_random_uuid(),
  organization_id   uuid not null,
  program_id        uuid not null,
  objective         text not null check (length(trim(objective)) >= 5),
  bloom_level       text check (bloom_level in ('memoriser','comprendre','appliquer','analyser','evaluer','creer')),
  assessment_method text,
  sort_order        int not null default 0,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete cascade,
  unique (organization_id, id)
);
create index training_objectives_program_idx on public.training_objectives(program_id, sort_order);

-- Déroulé : séquences et pauses. La somme des durées est contrôlée par le code
-- (service déterministe) et exposée par la vue program_duration_check.
create table public.training_sequences (
  id                uuid primary key default gen_random_uuid(),
  organization_id   uuid not null,
  program_id        uuid not null,
  kind              text not null default 'sequence' check (kind in ('sequence','pause')),
  title             text not null,
  duration_minutes  int not null check (duration_minutes between 1 and 600),
  start_offset_minutes int check (start_offset_minutes >= 0),
  day_number        int not null default 1 check (day_number between 1 and 30),
  methods           text,
  resources         text,
  key_message       text,
  sort_order        int not null default 0,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete cascade,
  unique (organization_id, id)
);
create index training_sequences_program_idx on public.training_sequences(program_id, sort_order);

-- Liaison séquence ↔ objectifs (traçabilité objectifs → contenus)
create table public.sequence_objectives (
  organization_id uuid not null,
  sequence_id     uuid not null,
  objective_id    uuid not null,
  primary key (sequence_id, objective_id),
  foreign key (organization_id, sequence_id)  references public.training_sequences(organization_id, id) on delete cascade,
  foreign key (organization_id, objective_id) references public.training_objectives(organization_id, id) on delete cascade
);

create table public.learning_activities (
  id                uuid primary key default gen_random_uuid(),
  organization_id   uuid not null,
  sequence_id       uuid not null,
  kind              text not null check (kind in ('exercice','mise_en_situation','etude_de_cas','jeu_de_role','atelier','autre')),
  title             text not null,
  instructions      text,                -- consignes stagiaires
  expected_output   text,
  trainer_notes     text,                -- corrigé / notes formateur
  is_fictional      boolean not null default true,  -- cas pratiques présentés comme fictifs
  duration_minutes  int check (duration_minutes between 1 and 600),
  sort_order        int not null default 0,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  foreign key (organization_id, sequence_id) references public.training_sequences(organization_id, id) on delete cascade
);

create table public.assessments (
  id                 uuid primary key default gen_random_uuid(),
  organization_id    uuid not null,
  program_id         uuid not null,
  type               text not null check (type in ('positionnement','formative','quiz','a_chaud','a_froid')),
  title              text not null,
  questions_json     jsonb not null default '[]'::jsonb check (jsonb_typeof(questions_json) = 'array'),
  scoring_rules_json jsonb not null default '{}'::jsonb check (jsonb_typeof(scoring_rules_json) = 'object'),
  created_at         timestamptz not null default now(),
  updated_at         timestamptz not null default now(),
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete cascade
);

-- Plan de diapositives (Supports P0) — export PPTX à partir de ces lignes
create table public.slides (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null,
  program_id       uuid not null,
  sequence_id      uuid,
  layout           text not null default 'contenu' check (layout in ('titre','section','contenu','deux_colonnes','citation','activite','synthese')),
  title            text not null,
  bullets_json     jsonb not null default '[]'::jsonb check (jsonb_typeof(bullets_json) = 'array'),
  speaker_notes    text,
  content_nature   text not null default 'exemple' check (content_nature in ('fait','exemple','hypothese','fiction')),
  sort_order       int not null default 0,
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete cascade,
  foreign key (organization_id, sequence_id) references public.training_sequences(organization_id, id) on delete set null (sequence_id)
);

-- Historique : instantané immuable du dossier complet avant chaque modification importante
create table public.program_versions (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null,
  program_id       uuid not null,
  version_number   int not null check (version_number >= 1),
  label            text,
  snapshot_json    jsonb not null check (jsonb_typeof(snapshot_json) = 'object'),
  created_by       uuid references public.profiles(id) on delete set null,
  created_at       timestamptz not null default now(),
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete cascade,
  unique (program_id, version_number)
);

-- Contrôle de durée (lecture) : écart entre durée prévue et somme du déroulé
create view public.program_duration_check with (security_invoker = true) as
select p.id as program_id, p.organization_id, p.duration_minutes as planned_minutes,
       coalesce(sum(s.duration_minutes) filter (where s.kind = 'sequence'), 0) as teaching_minutes,
       coalesce(sum(s.duration_minutes) filter (where s.kind = 'pause'), 0)    as pause_minutes
from public.training_programs p
left join public.training_sequences s on s.program_id = p.id
group by p.id;

-- ---------------------------------------------------------------------
-- TRAITEMENTS LONGS ET IA (L3/L4)
-- ---------------------------------------------------------------------
create table public.jobs (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null references public.organizations(id) on delete cascade,
  kind             text not null check (kind in ('ai_generation','export')),
  status           text not null default 'queued' check (status in ('queued','processing','completed','failed','cancelled')),
  program_id       uuid,
  attempts         int not null default 0 check (attempts between 0 and 5),
  error_code       text,
  error_message    text,            -- message lisible, jamais de secret ni de contenu brut
  result_document_id uuid,
  created_by       uuid references public.profiles(id) on delete set null,
  created_at       timestamptz not null default now(),
  started_at       timestamptz,
  finished_at      timestamptz,
  updated_at       timestamptz not null default now(),
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete set null (program_id),
  foreign key (organization_id, result_document_id) references public.documents(organization_id, id) on delete set null (result_document_id)
);
create index jobs_org_status_idx on public.jobs(organization_id, status, created_at desc);
create trigger jobs_touch before update on public.jobs
  for each row execute function app.touch_updated_at();

-- Journal des générations + consommation (fusion ai_generations / ai_usage du cahier des charges : relation 1-1)
create table public.ai_generations (
  id               uuid primary key default gen_random_uuid(),
  organization_id  uuid not null references public.organizations(id) on delete cascade,
  user_id          uuid references public.profiles(id) on delete set null,
  job_id           uuid references public.jobs(id) on delete set null,
  program_id       uuid,
  provider         text not null check (provider in ('anthropic','openai')),
  model            text not null,
  prompt_key       text not null,          -- ex. studio.programme
  prompt_version   text not null,          -- ex. v1 (prompts versionnés dans le code)
  status           text not null check (status in ('succeeded','failed','rejected_budget','rejected_policy','invalid_output')),
  input_hash       text,                   -- empreinte de l'entrée, pas l'entrée elle-même
  output_json      jsonb,                  -- conservé selon la politique de rétention (décision à prendre)
  input_tokens     int not null default 0 check (input_tokens >= 0),
  output_tokens    int not null default 0 check (output_tokens >= 0),
  estimated_cost_micros bigint not null default 0 check (estimated_cost_micros >= 0),  -- 1 000 000 = 1 unité monétaire
  currency         text not null default 'USD',
  latency_ms       int check (latency_ms >= 0),
  error_code       text,
  created_at       timestamptz not null default now(),
  foreign key (organization_id, program_id) references public.training_programs(organization_id, id) on delete set null (program_id)
);
create index ai_generations_org_month_idx on public.ai_generations(organization_id, created_at desc);

-- =====================================================================
-- ROW LEVEL SECURITY
-- Règle générale : membre actif = lecture ; owner/admin/trainer = écriture ;
-- suppression = owner/admin. Les journaux IA sont écrits par le serveur.
-- =====================================================================
do $$
declare t text;
begin
  foreach t in array array['documents','training_programs','training_objectives','training_sequences',
                           'sequence_objectives','learning_activities','assessments','slides']
  loop
    execute format('alter table public.%I enable row level security', t);
    execute format('create policy %I on public.%I for select to authenticated using (app.is_member(organization_id))', t||'_select', t);
    execute format('create policy %I on public.%I for insert to authenticated with check (app.has_role(organization_id, array[''owner'',''admin'',''trainer'']))', t||'_insert', t);
    execute format('create policy %I on public.%I for update to authenticated using (app.has_role(organization_id, array[''owner'',''admin'',''trainer''])) with check (app.has_role(organization_id, array[''owner'',''admin'',''trainer'']))', t||'_update', t);
    execute format('create policy %I on public.%I for delete to authenticated using (app.has_role(organization_id, array[''owner'',''admin'']))', t||'_delete', t);
    execute format('grant select, insert, update, delete on public.%I to authenticated', t);
  end loop;
end $$;

-- Tables immuables : lecture + insertion seulement
alter table public.document_versions enable row level security;
create policy document_versions_select on public.document_versions for select to authenticated using (app.is_member(organization_id));
create policy document_versions_insert on public.document_versions for insert to authenticated
  with check (app.has_role(organization_id, array['owner','admin','trainer']));
grant select, insert on public.document_versions to authenticated;

alter table public.program_versions enable row level security;
create policy program_versions_select on public.program_versions for select to authenticated using (app.is_member(organization_id));
create policy program_versions_insert on public.program_versions for insert to authenticated
  with check (app.has_role(organization_id, array['owner','admin','trainer']));
grant select, insert on public.program_versions to authenticated;

-- Jobs et journaux IA : lecture membres ; écriture exclusivement serveur (clé service, jamais exposée)
alter table public.jobs enable row level security;
create policy jobs_select on public.jobs for select to authenticated using (app.is_member(organization_id));
grant select on public.jobs to authenticated;

alter table public.ai_generations enable row level security;
create policy ai_generations_select on public.ai_generations for select to authenticated
  using (app.has_role(organization_id, array['owner','admin']));
grant select on public.ai_generations to authenticated;

grant select on public.program_duration_check to authenticated;
revoke all on all tables in schema public from anon;
