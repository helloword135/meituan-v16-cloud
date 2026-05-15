-- 在 Supabase SQL Editor 中执行一次
create table if not exists meituan_history (
    id bigserial primary key,
    project_code text not null,
    snapshot_date date not null,
    shop_name text not null,
    data jsonb not null,
    created_at timestamptz default now()
);

create index if not exists idx_meituan_history_project_date
on meituan_history(project_code, snapshot_date);

create index if not exists idx_meituan_history_project_shop
on meituan_history(project_code, shop_name);
