-- Tests d'isolation multi-organisation et de droits par rôle.
-- Chaque assertion qui échoue interrompt le script (ON_ERROR_STOP).
\set ON_ERROR_STOP on
\set QUIET on

-- ---------- Jeu de données (en super-utilisateur, comme le ferait le serveur) ----------
insert into auth.users values
  ('00000000-0000-0000-0000-00000000000a','dirigeant@exemple.test'),
  ('00000000-0000-0000-0000-00000000000b','autre@exemple.test'),
  ('00000000-0000-0000-0000-00000000000c','lecteur@exemple.test');
insert into public.organizations(id,name,slug) values
  ('aaaaaaaa-0000-0000-0000-000000000000','Organisation A','org-a'),
  ('bbbbbbbb-0000-0000-0000-000000000000','Organisation B','org-b');
insert into public.memberships(organization_id,user_id,role) values
  ('aaaaaaaa-0000-0000-0000-000000000000','00000000-0000-0000-0000-00000000000a','owner'),
  ('bbbbbbbb-0000-0000-0000-000000000000','00000000-0000-0000-0000-00000000000b','owner'),
  ('aaaaaaaa-0000-0000-0000-000000000000','00000000-0000-0000-0000-00000000000c','viewer');
insert into public.training_programs(id,organization_id,title,theme,duration_minutes) values
  ('11111111-0000-0000-0000-00000000000a','aaaaaaaa-0000-0000-0000-000000000000','Programme A','Gestion des conflits',420),
  ('11111111-0000-0000-0000-00000000000b','bbbbbbbb-0000-0000-0000-000000000000','Programme B','Secret B',420);
insert into public.training_sequences(organization_id,program_id,title,duration_minutes) values
  ('aaaaaaaa-0000-0000-0000-000000000000','11111111-0000-0000-0000-00000000000a','Ouverture',30);
insert into storage.objects(bucket_id,name) values
  ('documents','aaaaaaaa-0000-0000-0000-000000000000/doc1/1-a.docx'),
  ('documents','bbbbbbbb-0000-0000-0000-000000000000/doc2/1-b.docx');

-- ---------- T1 : l'utilisateur A ne voit que son organisation ----------
begin;
set local role authenticated;
set local request.jwt.claim.sub = '00000000-0000-0000-0000-00000000000a';
do $$ begin
  if (select count(*) from public.organizations) <> 1 then raise exception 'T1a organisations visibles <> 1'; end if;
  if (select count(*) from public.training_programs) <> 1 then raise exception 'T1b programmes visibles <> 1'; end if;
  if exists (select 1 from public.training_programs where theme = 'Secret B') then raise exception 'T1c fuite B'; end if;
  if (select count(*) from storage.objects) <> 1 then raise exception 'T1d fichiers visibles <> 1'; end if;
end $$;
commit;

-- ---------- T2 : A ne peut pas écrire dans B (insertion refusée) ----------
begin;
set local role authenticated;
set local request.jwt.claim.sub = '00000000-0000-0000-0000-00000000000a';
do $$ begin
  begin
    insert into public.training_programs(organization_id,title,theme,duration_minutes)
      values ('bbbbbbbb-0000-0000-0000-000000000000','Intrus','x',60);
    raise exception 'T2a insertion croisée acceptée';
  exception when insufficient_privilege then null; end;
  begin
    insert into storage.objects(bucket_id,name) values ('documents','bbbbbbbb-0000-0000-0000-000000000000/x/1-x.pdf');
    raise exception 'T2b dépôt de fichier croisé accepté';
  exception when insufficient_privilege then null; end;
end $$;
-- Modification / suppression croisées : 0 ligne affectée
update public.training_programs set title = 'Piraté' where id = '11111111-0000-0000-0000-00000000000b';
delete from public.training_programs where id = '11111111-0000-0000-0000-00000000000b';
commit;
do $$ begin
  if (select title from public.training_programs where id='11111111-0000-0000-0000-00000000000b') <> 'Programme B'
    then raise exception 'T2c programme B modifié ou supprimé'; end if;
end $$;

-- ---------- T3 : une séquence ne peut pas rattacher A à un programme de B (FK composite) ----------
do $$ begin
  begin
    insert into public.training_sequences(organization_id,program_id,title,duration_minutes)
      values ('aaaaaaaa-0000-0000-0000-000000000000','11111111-0000-0000-0000-00000000000b','Croisée',30);
    raise exception 'T3 rattachement inter-organisation accepté';
  exception when foreign_key_violation then null; end;
end $$;

-- ---------- T4 : le rôle viewer lit mais n'écrit pas ----------
begin;
set local role authenticated;
set local request.jwt.claim.sub = '00000000-0000-0000-0000-00000000000c';
do $$ begin
  if (select count(*) from public.training_programs) <> 1 then raise exception 'T4a viewer ne lit pas'; end if;
  begin
    insert into public.training_programs(organization_id,title,theme,duration_minutes)
      values ('aaaaaaaa-0000-0000-0000-000000000000','Par viewer','x',60);
    raise exception 'T4b viewer a pu créer';
  exception when insufficient_privilege then null; end;
  if (select count(*) from public.audit_logs) <> 0 then raise exception 'T4c viewer lit le journal'; end if;
end $$;
commit;

-- ---------- T5 : non connecté (anon) ne voit rien ----------
begin;
set local role anon;
do $$ begin
  begin
    perform 1 from public.training_programs;
    raise exception 'T5 anon a accès aux programmes';
  exception when insufficient_privilege then null; end;
end $$;
commit;

-- ---------- T6 : journal d'audit — écriture via fonction, acteur imposé, pas de falsification ----------
begin;
set local role authenticated;
set local request.jwt.claim.sub = '00000000-0000-0000-0000-00000000000a';
select app.write_audit('aaaaaaaa-0000-0000-0000-000000000000','program.create','training_program',null,'{}');
do $$ begin
  begin
    perform app.write_audit('bbbbbbbb-0000-0000-0000-000000000000','program.create','training_program',null,'{}');
    raise exception 'T6a audit écrit dans B';
  exception when insufficient_privilege then null; end;
  begin
    insert into public.audit_logs(organization_id,action,entity_type) values ('aaaaaaaa-0000-0000-0000-000000000000','x.y','z');
    raise exception 'T6b insertion directe dans le journal acceptée';
  exception when insufficient_privilege then null; end;
  if (select actor_id from public.audit_logs limit 1) <> '00000000-0000-0000-0000-00000000000a'
    then raise exception 'T6c acteur incorrect'; end if;
end $$;
commit;

-- ---------- T7 : contrôle de durée ----------
do $$ begin
  if (select teaching_minutes from public.program_duration_check where program_id='11111111-0000-0000-0000-00000000000a') <> 30
    then raise exception 'T7 calcul de durée incorrect'; end if;
end $$;

-- ---------- T8 : profil créé automatiquement à l'inscription ----------
do $$ begin
  if (select count(*) from public.profiles) <> 3 then raise exception 'T8 profils non créés'; end if;
end $$;

\echo 'TOUS LES TESTS RLS ET ISOLATION SONT PASSÉS (T1 à T8)'
