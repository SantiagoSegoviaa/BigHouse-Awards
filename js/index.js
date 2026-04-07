function MostrarVistaRecuperar(){

    const errorLogin = document.getElementById('error-login')
    errorLogin.style.display = 'none';
    errorLogin.textContent   = '';

    document.getElementById('vista-login').classList.add('vista-oculta');
    document.getElementById('vista-recuperar').classList.remove('vista-oculta');
}

function MostrarVistaLogin() {

    const errorRecuperar = document.getElementById('error-recuperar')
    const exitoRecuperar = document.getElementById('exito-recuperar')
    errorRecuperar.style.display = 'none'
    errorRecuperar.textContent   = ''
    exitoRecuperar.style.display = 'none'
    exitoRecuperar.textContent   = ''

    document.getElementById('vista-recuperar').classList.add('vista-oculta');
    document.getElementById('vista-login').classList.remove('vista-oculta');
}

async function HandleLogin(){

    const email = document.getElementById('email').value.trim();
    const password = document.getElementById('password').value;

    if(!email || !password)
    {
        MostrarError('error-login','Completa todos los campos');
        return undefined;
    }

    const resultado = await login(email, password);

    if(resultado?.error)
    {
        MostrarError('error-login',resultado.error);
    }

}

function MostrarError(id,mensaje){

    const error = document.getElementById(id);
    error.textContent = mensaje;
    error.style.display = 'block';
}

async function HandleRecuperar(){

    const email = document.getElementById('recuperar-mail').value.trim();

    const ErrorDiv = document.getElementById('error-recuperar');
    const ExitoDiv = document.getElementById('exito-recuperar');


    if(!email)
    {
        MostrarError('error-recuperar','Ingresar mail');
        return undefined;
    }

    const resultado = await RecuperarPassword(email);

    if(resultado?.error)
    {
        MostrarError('error-recuperar',resultado.error);
    }
    else
    {
        ExitoDiv.textContent = 'Te enviamos el link de recuperación. Chequea tu mail';
        ExitoDiv.style.display = 'block';
    }
}