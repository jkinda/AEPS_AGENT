-- Agent AEPS : comptes, autorisation par l'administrateur, blocage. À exécuter une fois dans l'éditeur SQL de Supabase.
-- Chaque contrôle est fait par la base de données, pas par la page web.
create table public.comptes (
  id uuid primary key references auth.users on delete cascade,
  email text not null, nom text not null default '', organisme text not null default '', motif text not null default '',
  statut text not null default 'attente' check (statut in ('attente','autorise','bloque')),
  admin boolean not null default false, cree_le timestamptz not null default now(), decide_le timestamptz);
create table public.journal (
  id bigint generated always as identity primary key, le timestamptz not null default now(),
  par text not null, compte text not null, avant text not null, apres text not null);
create table public.moteur (
  id int primary key default 1 check (id = 1), version text not null, contenu jsonb not null check (jsonb_typeof(contenu) = 'object'), maj_le timestamptz not null default now());

create function public.est_autorise() returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.comptes where id = (select auth.uid()) and statut = 'autorise') $$;
create function public.est_admin() returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.comptes where id = (select auth.uid()) and statut = 'autorise' and admin) $$;

-- Une inscription crée une demande en attente. Le statut n'est jamais lu dans ce que la personne envoie.
create function public.inscrire() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.comptes (id, email, nom, organisme, motif) values (new.id, coalesce(new.email,''),
    left(coalesce(new.raw_user_meta_data->>'nom',''),80), left(coalesce(new.raw_user_meta_data->>'organisme',''),120), left(coalesce(new.raw_user_meta_data->>'motif',''),400));
  return new;
end $$;
create trigger inscription after insert on auth.users for each row execute function public.inscrire();
create function public.suivre_email() returns trigger language plpgsql security definer set search_path = '' as
$$ begin update public.comptes set email = coalesce(new.email,'') where id = new.id; return new; end $$;
create trigger changement_email after update of email on auth.users for each row execute function public.suivre_email();

create function public.decider(cible uuid, nouveau text) returns void language plpgsql security definer set search_path = '' as $$
declare a public.comptes; moi text;
begin
  if not public.est_admin() then raise exception 'Réservé à l''administrateur.'; end if;
  if nouveau not in ('autorise','bloque') then raise exception 'Statut inconnu.'; end if;
  select * into a from public.comptes where id = cible for update;
  if a.id is null then raise exception 'Compte introuvable.'; end if;
  if a.admin then raise exception 'Le compte administrateur ne se modifie pas ici.'; end if;
  if a.statut = nouveau then return; end if;
  select email into moi from public.comptes where id = auth.uid();
  update public.comptes set statut = nouveau, decide_le = now() where id = cible;
  insert into public.journal (par, compte, avant, apres) values (moi, a.email, a.statut, nouveau);
end $$;

alter table public.comptes enable row level security;
alter table public.journal enable row level security;
alter table public.moteur enable row level security;
create policy "son compte, ou tous pour l'administrateur" on public.comptes for select to authenticated using (id = (select auth.uid()) or (select public.est_admin()));
create policy "journal pour l'administrateur" on public.journal for select to authenticated using ((select public.est_admin()));
create policy "moteur pour les comptes autorisés" on public.moteur for select to authenticated using ((select public.est_autorise()));
create policy "publication par l'administrateur" on public.moteur for insert to authenticated with check ((select public.est_admin()));
create policy "mise à jour par l'administrateur" on public.moteur for update to authenticated using ((select public.est_admin())) with check ((select public.est_admin()));

revoke all on public.comptes, public.journal, public.moteur from anon, authenticated;
grant select on public.comptes, public.journal to authenticated;
grant select, insert, update on public.moteur to authenticated;
revoke execute on function public.est_autorise(), public.est_admin(), public.inscrire(), public.suivre_email(), public.decider(uuid, text) from public, anon, authenticated;
grant execute on function public.est_autorise(), public.est_admin(), public.decider(uuid, text) to authenticated;
