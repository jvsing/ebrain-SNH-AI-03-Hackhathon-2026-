-- Generated from ebrain/db/migrations by scripts/render_sql.py. Run once, as one statement batch.
BEGIN;

create schema if not exists ebrain;

-- Running upgrade 0003 -> 0004

alter table ebrain.import_part add column expires_at timestamptz not null default now() + interval '24 hours';

create policy purge_expired on ebrain.import_part for delete to ebrain_app using (expires_at < now());

update ebrain.app_meta set value = '0004' where key = 'baseline';

UPDATE ebrain.alembic_version SET version_num='0004' WHERE ebrain.alembic_version.version_num = '0003';

COMMIT;
