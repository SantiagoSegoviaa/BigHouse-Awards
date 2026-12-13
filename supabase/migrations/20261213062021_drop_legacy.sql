-- Droppear legacy ya que se reviso el schema a tener en prod

drop trigger if exists al_crear_usuario on auth.users;
drop function if exists public.crear_perfil_usuario();

drop table if exists
  public.resultados,
  public.votos,
  public.clip_etiquetas,
  public.clip_categorias,
  public.clips,
  public.etapa,
  public.categorias,
  public.usuarios
cascade;