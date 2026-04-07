async function getSession(){
    const { data : {session} } = await db.auth.getSession();
    return session;
}

async function getPerfil(){

    const session = await getSession();
    if(!session)
        return null;

    const {data, error} = await db
        .from('usuarios')
        .select('*')
        .eq('id_usuario',session.user.id)
        .single()
    if(error)
        return null;

    return data;
}

async function login(email,password){

    const {data, error} = await db.auth.signInWithPassword({email,password});

    if(error)
        return {error: error.message}

    const perfil = await getPerfil();

    if(!perfil)
        return {error : 'No se ha encontrado el perfil del usuario'}

    if(perfil.debe_cambiar_password)
        window.location.href='cambiar-password.html';
    else
        window.location.href='feed.html';
}

async function logout(){

    await db.auth.signOut();
    window.location.href= 'index.html';
}

async function proteger(){

    const session = await getSession();

    if(!session){
        window.location.href='index.html';
        return null;
    }

    const perfil = await getPerfil();

    if(perfil.debe_cambiar_password)
    {
        window.location.href='cambiar-password.html';
        return null
    }
    return perfil;
}

async function protegerAdmin(){

    const perfil = await proteger();

    if(!perfil)
        return null;

    if(perfil.rol !== 'admin')
    {
        window.location.href='feed.html';
        return null;
    }

    return perfil;
}

async function RecuperarPassword(email){

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    
    if (!emailRegex.test(email)) {
        return { error: "El formato del correo es inválido. Asegurate de incluir el '@' y un dominio (ej: .com)." };
    }

    const {data: usuario, error: errorBusqueda} = await db
        .from('usuarios')
        .select('email')
        .eq('email',email)
        .single();

    if(!usuario || errorBusqueda)
        return {error : "Correo no registrado para los BigHouse Awards"}

    const { error } = await db.auth.resetPasswordForEmail(
        email,
        // En desarrollo (luego cambiar)
        { redirectTo: 'http://localhost:5500/cambiar-password.html' }

    )

    if(error)
        return {error : error.message}
    else
        return {ok : true}

}

async function ActualizarPassword(passwordnueva){


    const session = await getSession();

    if(!session)
    {
        window.location.href='index.html';
        return null;
    }

    const { error } = await db.auth.updateUser( { password: passwordnueva})

    if(error)
        return {error : error.message}


    const {error : errorUpdate} = await db
        .from('usuarios')
        .update({debe_cambiar_password: false})
        .eq('id_usuario',session.user.id)
    
    if(errorUpdate)
        return {error : errorUpdate.message}
    else
        window.location.href='feed.html';

}