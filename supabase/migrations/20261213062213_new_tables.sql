-- =========================================================
-- 0002 init: esquema inicial de BigHouse Awards
-- Tablas + RLS activo (deny-all) en todas.
-- Funciones, triggers y permisos del backend van en migraciones siguientes.
-- =========================================================

-- =========================================================
-- USERS: perfil de cada persona (el login vive en auth.users)
-- =========================================================
create table public.users (
  id                   uuid primary key
                       references auth.users(id) on delete cascade,       -- mismo id que Auth; si se borra allá, se borra acá
  name                 text not null
                       check (char_length(name) between 1 and 50),        -- nombre visible, sin vacíos ni textos gigantes
  avatar_key           text,                                              -- ruta en R2 (no URL: las firmadas vencen)
  role                 text not null default 'user'
                       check (role in ('user','admin')),                  -- permisos
  is_public            boolean not null default false,                    -- clips visibles sin login (todo o nada)
  tagging_allowed      boolean not null default true,                     -- si es false, nadie lo puede etiquetar
  must_change_password boolean not null default true,                     -- todavía no definió su contraseña
  created_at           timestamptz not null default now()
  -- sin email: ya está en auth.users
);


-- =========================================================
-- CATEGORIES: premios del evento actual (se borran al finalizar)
-- =========================================================
create table public.categories (
  id          uuid primary key default gen_random_uuid(),
  name        text not null check (char_length(name) between 1 and 80),
  description text,
  icon_svg    text,                                                       -- código SVG del ícono; el back lo sanitiza y el front lo muestra como <img>
  sort_order  int  not null default 0,                                    -- editable por el admin; también es el orden de revelación
  created_at  timestamptz not null default now()
);


-- =========================================================
-- STAGE: momento actual del evento (UNA sola fila)
-- upload → voting → [tiebreak] → results → upload
-- =========================================================
create table public.stage (
  id         int primary key default 1 check (id = 1),                    -- fuerza una única fila
  name       text not null
             check (name in ('upload','voting','tiebreak','results')),
  ends_at    timestamptz,                                                 -- null = sin límite; si vence, se cierra sola
  updated_at timestamptz not null default now()
);
insert into public.stage (id, name) values (1, 'upload');


-- =========================================================
-- CLIPS: videos e imágenes (sobreviven entre eventos)
-- status: processing → ready | error
-- =========================================================
create table public.clips (
  id               uuid primary key default gen_random_uuid(),            -- va en la URL /clip/{id}
  title            text not null check (char_length(title) between 1 and 100),
  description      text check (char_length(description) <= 500),
  media_type       text not null check (media_type in ('video','image')),
  status           text not null default 'processing'
                   check (status in ('processing','ready','error')),      -- solo 'ready' se ve y se vota
  error_reason     text,                                                  -- por qué falló, para mostrarlo
  upload_key       text not null unique,                                  -- crudo subido; unique = sin clips duplicados por reintentos
  file_key         text,                                                  -- archivo final en R2 (null mientras procesa)
  thumbnail_key    text,                                                  -- miniatura en R2
  uploaded_by      uuid not null
                   references public.users(id) on delete cascade,
  size_bytes       bigint,                                                -- peso final en R2 (bigint: puede pasar los 2 GB)
  duration_seconds numeric(6,2),                                          -- solo videos; ffprobe da decimales
  aspect_ratio     numeric(6,4)
                   check (aspect_ratio between 9.0/21 and 21.0/9),        -- ancho ÷ alto real, lo mide el worker; piso 9:21, techo 21:9
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),                    -- lo actualiza un trigger
  constraint ready_has_file
    check (status <> 'ready' or (file_key is not null and aspect_ratio is not null))  -- un clip ready siempre tiene archivo y aspecto
);


-- =========================================================
-- CLIP_CATEGORIES: postulaciones (clip ↔ categoría, muchos a muchos)
-- =========================================================
create table public.clip_categories (
  clip_id     uuid not null references public.clips(id) on delete cascade,
  category_id uuid not null references public.categories(id) on delete cascade,  -- al finalizar el evento se van solas
  primary key (clip_id, category_id)                                      -- no postular dos veces a la misma
);


-- =========================================================
-- CLIP_TAGS: quién aparece en cada clip (clip ↔ usuario)
-- =========================================================
create table public.clip_tags (
  clip_id uuid not null references public.clips(id) on delete cascade,
  user_id uuid not null references public.users(id) on delete cascade,
  primary key (clip_id, user_id)
);


-- =========================================================
-- COMMENTS: comentarios en los clips
-- =========================================================
create table public.comments (
  id         uuid primary key default gen_random_uuid(),
  clip_id    uuid not null references public.clips(id) on delete cascade,  -- si se borra el clip, se van sus comentarios
  user_id    uuid not null references public.users(id) on delete cascade,  -- si se borra el usuario, también
  body       text not null check (char_length(body) between 1 and 400),    -- el comentario, máx. 400 caracteres
  created_at timestamptz not null default now()
  -- sin updated_at: los comentarios no se editan, solo se borran
  -- sin columna likes: se cuentan desde comment_likes
);


-- =========================================================
-- CLIP_LIKES: quién le dio like a cada clip
-- =========================================================
create table public.clip_likes (
  user_id    uuid not null references public.users(id) on delete cascade,
  clip_id    uuid not null references public.clips(id) on delete cascade,  -- si se borra el clip, se van sus likes
  created_at timestamptz not null default now(),
  primary key (user_id, clip_id)                                           -- 1 like por persona por clip
);


-- =========================================================
-- COMMENT_LIKES: quién le dio like a cada comentario
-- =========================================================
create table public.comment_likes (
  user_id    uuid not null references public.users(id) on delete cascade,
  comment_id uuid not null references public.comments(id) on delete cascade, -- si se borra el comentario, se van sus likes
  created_at timestamptz not null default now(),
  primary key (user_id, comment_id)                                        -- 1 like por persona por comentario
);


-- =========================================================
-- VOTES: un voto por usuario por categoría
-- =========================================================
create table public.votes (
  user_id     uuid not null references public.users(id) on delete cascade,
  category_id uuid not null,
  clip_id     uuid not null,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),                         -- cuándo cambió el voto
  primary key (user_id, category_id),                                     -- 1 voto por categoría; cambiar = update
  foreign key (clip_id, category_id)
    references public.clip_categories(clip_id, category_id)
    on delete cascade                                                     -- solo clips postulados en ESA categoría
);


-- =========================================================
-- TIEBREAKS: clips empatados en el 1° puesto
-- =========================================================
create table public.tiebreaks (
  category_id uuid not null,
  clip_id     uuid not null,
  primary key (category_id, clip_id),
  foreign key (clip_id, category_id)
    references public.clip_categories(clip_id, category_id) on delete cascade
);


-- =========================================================
-- TIEBREAK_VOTES: segunda ronda (separada de los votos originales)
-- =========================================================
create table public.tiebreak_votes (
  user_id     uuid not null references public.users(id) on delete cascade,
  category_id uuid not null,
  clip_id     uuid not null,
  created_at  timestamptz not null default now(),
  primary key (user_id, category_id),                                     -- 1 voto por desempate
  foreign key (category_id, clip_id)
    references public.tiebreaks(category_id, clip_id) on delete cascade   -- solo clips empatados
);


-- =========================================================
-- RESULTS: ganador de cada categoría del evento actual
-- =========================================================
create table public.results (
  category_id uuid not null references public.categories(id) on delete cascade,
  position    int  not null default 1,                                    -- hoy solo 1°; preparado para podio
  clip_id     uuid references public.clips(id) on delete set null,        -- si se borra el clip, el resultado queda
  vote_count  int  not null,
  decided_by  text not null
              check (decided_by in ('votes','tiebreak','draw')),          -- draw = sorteo
  revealed    boolean not null default false,                             -- los usuarios solo ven los revelados
  revealed_at timestamptz,
  primary key (category_id, position)                                     -- un solo clip por puesto
);


-- =========================================================
-- RESULTS_HISTORY: ganadores de eventos pasados
-- SIN FKs a propósito: copia en texto que sobrevive a cualquier borrado
-- =========================================================
create table public.results_history (
  id               bigint generated always as identity primary key,       -- interno, no va en URLs
  event_name       text,                                                  -- nombre de la juntada (pendiente)
  category_name    text not null,
  position         int  not null,
  clip_title       text not null,
  author_name      text not null,
  original_clip_id uuid,                                                  -- referencia informativa, sin FK
  decided_by       text,
  archived_at      timestamptz not null default now()
);


-- =========================================================
-- STORAGE_USAGE: contador de espacio en R2 (UNA sola fila)
-- =========================================================
create table public.storage_usage (
  id          int primary key default 1 check (id = 1),
  used_bytes  bigint not null default 0 check (used_bytes >= 0),
  limit_bytes bigint not null default 9500000000,                         -- 9,5 GB: margen bajo los 10 GB gratis
  max_clips_per_user int check (max_clips_per_user > 0)                   -- tope de clips por persona; null = sin límite
);
insert into public.storage_usage (id) values (1);


-- =========================================================
-- SEGURIDAD: RLS activo en todas las tablas, sin policies.
-- Nadie entra por la Data API (anon / authenticated): solo el backend.
-- =========================================================
alter table public.users            enable row level security;
alter table public.categories       enable row level security;
alter table public.stage            enable row level security;
alter table public.clips            enable row level security;
alter table public.clip_categories  enable row level security;
alter table public.clip_tags        enable row level security;
alter table public.comments         enable row level security;
alter table public.clip_likes       enable row level security;
alter table public.comment_likes    enable row level security;
alter table public.votes            enable row level security;
alter table public.tiebreaks        enable row level security;
alter table public.tiebreak_votes   enable row level security;
alter table public.results          enable row level security;
alter table public.results_history  enable row level security;
alter table public.storage_usage    enable row level security;