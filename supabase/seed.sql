-- =========================================================
-- seed.sql: datos de prueba SOLO para la base LOCAL.
-- Se carga solo en cada "npx supabase db reset".
-- Nunca va a producción ni lleva datos reales.
--
-- Usuarios (todos con contraseña: password123)
--   admin@test.local  → Admin  (role admin)
--   facu@test.local   → Facu
--   juan@test.local   → Juan   (is_public = true)
--   mati@test.local   → Mati   (tagging_allowed = false)
-- =========================================================

-- 1. Usuarios de Auth (los que pueden hacer login)
insert into auth.users (
  instance_id, id, aud, role, email, encrypted_password,
  email_confirmed_at, raw_app_meta_data, raw_user_meta_data,
  created_at, updated_at,
  confirmation_token, email_change, email_change_token_new, recovery_token
)
select
  '00000000-0000-0000-0000-000000000000',
  u.id,
  'authenticated',
  'authenticated',
  u.email,
  extensions.crypt('password123', extensions.gen_salt('bf')),
  now(),
  '{"provider": "email", "providers": ["email"]}',
  jsonb_build_object('name', u.name),
  now(),
  now(),
  '', '', '', ''
from (values
  ('00000000-0000-0000-0000-000000000001'::uuid, 'admin@test.local', 'Admin'),
  ('00000000-0000-0000-0000-000000000002'::uuid, 'facu@test.local',  'Facu'),
  ('00000000-0000-0000-0000-000000000003'::uuid, 'juan@test.local',  'Juan'),
  ('00000000-0000-0000-0000-000000000004'::uuid, 'mati@test.local',  'Mati')
) as u(id, email, name);

-- 2. Identidades: Auth las necesita para el login con email y contraseña
insert into auth.identities (
  id, user_id, provider_id, provider, identity_data,
  last_sign_in_at, created_at, updated_at
)
select
  gen_random_uuid(),
  u.id,
  u.id::text,
  'email',
  jsonb_build_object('sub', u.id::text, 'email', u.email, 'email_verified', true),
  now(), now(), now()
from auth.users u
where u.email like '%@test.local';

-- 3. Perfiles de la app
--    (cuando exista el trigger de perfil, este paso se borra: lo hará el trigger)
insert into public.users (id, name, role, is_public, tagging_allowed, must_change_password) values
  ('00000000-0000-0000-0000-000000000001', 'Admin', 'admin', false, true,  false),
  ('00000000-0000-0000-0000-000000000002', 'Facu',  'user',  false, true,  false),
  ('00000000-0000-0000-0000-000000000003', 'Juan',  'user',  true,  true,  false),
  ('00000000-0000-0000-0000-000000000004', 'Mati',  'user',  false, false, false);