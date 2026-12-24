alter table public.users
drop constraint users_role_check,
add constraint users_role_check check (role in ('user','admin','guest'))