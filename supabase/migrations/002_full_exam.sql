alter table public.questions
  add column if not exists qnum int unique,
  add column if not exists qtype text not null default 'mcq',
  add column if not exists answer_text text not null default '',
  add column if not exists answer_letters text not null default '',
  add column if not exists votes jsonb not null default '{}',
  add column if not exists flags text[] not null default '{}',
  add column if not exists images jsonb not null default '[]';

do $$ begin
  alter table public.questions add constraint questions_qtype_check
    check (qtype in ('mcq','multi','hotspot','scenario'));
exception when duplicate_object then null;
end $$;

create table if not exists public.allowed_users (
  email text primary key
);
alter table public.allowed_users enable row level security;

drop policy if exists "read own allow row" on public.allowed_users;
create policy "read own allow row" on public.allowed_users
  for select using (email = auth.jwt()->>'email');

drop policy if exists "anyone reads questions" on public.questions;
drop policy if exists "allow-listed read" on public.questions;
create policy "allow-listed read" on public.questions
  for select using (
    exists (select 1 from public.allowed_users u where u.email = auth.jwt()->>'email')
    or exists (select 1 from public.admins a where a.email = auth.jwt()->>'email')
  );

insert into storage.buckets (id, name, public)
  values ('question-images', 'question-images', false)
  on conflict (id) do update set public = false;

drop policy if exists "allow-listed read images" on storage.objects;
create policy "allow-listed read images" on storage.objects
  for select using (
    bucket_id = 'question-images'
    and (
      exists (select 1 from public.allowed_users u where u.email = auth.jwt()->>'email')
      or exists (select 1 from public.admins a where a.email = auth.jwt()->>'email')
    )
  );

create table if not exists public.progress (
  user_email text not null,
  qnum int not null,
  correct boolean not null,
  at timestamptz not null default now(),
  primary key (user_email, qnum)
);
alter table public.progress enable row level security;

drop policy if exists "own progress read" on public.progress;
create policy "own progress read" on public.progress
  for select using (user_email = auth.jwt()->>'email');
drop policy if exists "own progress insert" on public.progress;
create policy "own progress insert" on public.progress
  for insert with check (user_email = auth.jwt()->>'email');
drop policy if exists "own progress update" on public.progress;
create policy "own progress update" on public.progress
  for update using (user_email = auth.jwt()->>'email')
  with check (user_email = auth.jwt()->>'email');
