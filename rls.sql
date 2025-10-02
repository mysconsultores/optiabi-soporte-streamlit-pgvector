alter table tickets enable row level security;
alter table ticket_messages enable row level security;
alter table kb_articles enable row level security;
alter table kb_chunks enable row level security;

create policy "kb_read_auth" on kb_articles
  for select using (auth.role() = 'authenticated' or auth.role() = 'service_role');

create policy "kb_chunks_read_auth" on kb_chunks
  for select using (auth.role() = 'authenticated' or auth.role() = 'service_role');

create policy "tickets_by_org_read" on tickets
  for select using ((auth.jwt() ->> 'org_id')::uuid = org_id or auth.role() = 'service_role');

create policy "tickets_by_org_write" on tickets
  for insert with check ((auth.jwt() ->> 'org_id')::uuid = org_id or auth.role() = 'service_role');

create policy "tickets_by_org_update" on tickets
  for update using ((auth.jwt() ->> 'org_id')::uuid = org_id or auth.role() = 'service_role')
  with check ((auth.jwt() ->> 'org_id')::uuid = org_id or auth.role() = 'service_role');

create policy "ticket_messages_by_org" on ticket_messages
  for all using (
    exists (select 1 from tickets t where t.id = ticket_id and (auth.role() = 'service_role' or (auth.jwt() ->> 'org_id')::uuid = t.org_id))
  )
  with check (
    exists (select 1 from tickets t where t.id = ticket_id and (auth.role() = 'service_role' or (auth.jwt() ->> 'org_id')::uuid = t.org_id))
  );