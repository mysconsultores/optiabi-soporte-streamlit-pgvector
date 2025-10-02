create extension if not exists vector;
create extension if not exists pgcrypto;

create table if not exists orgs (
  id uuid primary key default gen_random_uuid(),
  name text not null
);

create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  org_id uuid references orgs(id),
  email text unique not null,
  role text default 'agent'
);

create table if not exists tickets (
  id uuid primary key default gen_random_uuid(),
  org_id uuid references orgs(id),
  created_by uuid references users(id),
  status text not null default 'open',
  priority text default 'normal',
  module text,
  severity text,
  sla_due_at timestamptz,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table if not exists ticket_messages (
  id uuid primary key default gen_random_uuid(),
  ticket_id uuid references tickets(id) on delete cascade,
  sender text not null,
  message text not null,
  attachments jsonb,
  created_at timestamptz default now()
);

create table if not exists kb_articles (
  id uuid primary key default gen_random_uuid(),
  org_id uuid references orgs(id),
  title text not null,
  slug text unique,
  tags text[],
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table if not exists kb_chunks (
  id uuid primary key default gen_random_uuid(),
  article_id uuid references kb_articles(id) on delete cascade,
  content text not null,
  embedding vector(1536)
);

create index if not exists kb_chunks_embedding_idx
  on kb_chunks
  using ivfflat (embedding vector_cosine_ops);

create or replace function match_kb_chunks(
  query_embedding vector(1536),
  match_count int default 5,
  min_sim float default 0.50
) returns table (
  id uuid, article_id uuid, content text, similarity float
) language sql stable as $$
  select c.id, c.article_id, c.content,
         1 - (c.embedding <=> query_embedding) as similarity
  from kb_chunks c
  where 1 - (c.embedding <=> query_embedding) >= min_sim
  order by c.embedding <-> query_embedding
  limit match_count;
$$;