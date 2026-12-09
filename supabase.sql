-- Run once in Supabase: SQL Editor > New query > paste > Run.
create table admins (email text primary key);
create table questions (
  id uuid primary key default gen_random_uuid(),
  text text not null,
  options jsonb not null,                       -- [{"t":"option text","c":true|false}]
  explanation text default '',
  exam text not null default 'unsure' check (exam in ('cysa','secplus','other','unsure')),
  priority int not null default 2 check (priority between 1 and 3),
  needs_image boolean default false,
  image_path text,
  verified boolean default false,
  keep_order boolean default false,             -- true = never shuffle (e.g. "All of the above")
  text_key text generated always as (lower(regexp_replace(text, '\s+', ' ', 'g'))) stored unique,
  created_at timestamptz default now()
);
alter table admins enable row level security;
alter table questions enable row level security;

create policy "admin reads own row" on admins for select using (email = auth.jwt()->>'email');
create policy "anyone reads questions" on questions for select using (true);
create policy "admins write questions" on questions for all
  using (exists (select 1 from admins a where a.email = auth.jwt()->>'email'))
  with check (exists (select 1 from admins a where a.email = auth.jwt()->>'email'));

insert into storage.buckets (id, name, public) values ('question-images', 'question-images', true)
  on conflict do nothing;
create policy "admins manage images" on storage.objects for all
  using (bucket_id = 'question-images' and exists (select 1 from admins a where a.email = auth.jwt()->>'email'))
  with check (bucket_id = 'question-images' and exists (select 1 from admins a where a.email = auth.jwt()->>'email'));

-- CHANGE THIS to the email you will log in with:
insert into admins (email) values ('YOU@EXAMPLE.COM');
