-- =====================================================================
-- Mind Impact Studio — Migration 0003 : stockage privé des fichiers (L2)
-- Bucket "documents" PRIVÉ. Chemin imposé : {organization_id}/{document_id}/{fichier}
-- Téléchargement uniquement par URL signée courte générée côté serveur.
-- =====================================================================

insert into storage.buckets (id, name, public, file_size_limit)
values ('documents', 'documents', false, 52428800)
on conflict (id) do nothing;

-- Conversion sûre du premier segment du chemin en UUID (évite une erreur sur un chemin malformé)
create or replace function app.path_org(object_name text) returns uuid
language plpgsql immutable as $$
begin
  return (storage.foldername(object_name))[1]::uuid;
exception when others then
  return null;
end $$;

create policy documents_bucket_select on storage.objects for select to authenticated
  using (bucket_id = 'documents' and app.is_member(app.path_org(name)));
create policy documents_bucket_insert on storage.objects for insert to authenticated
  with check (bucket_id = 'documents' and app.has_role(app.path_org(name), array['owner','admin','trainer']));
-- Pas de politique UPDATE : une version de fichier n'est jamais écrasée.
create policy documents_bucket_delete on storage.objects for delete to authenticated
  using (bucket_id = 'documents' and app.has_role(app.path_org(name), array['owner','admin']));

grant execute on function app.path_org(text) to authenticated;
