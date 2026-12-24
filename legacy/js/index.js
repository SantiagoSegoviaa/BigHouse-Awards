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

    if (resultado?.error) {
        MostrarError('error-login', resultado.error);
    } else {
        window.location.href = 'feed.html'
        const res = await fetch(`${API_URL}/users/me`, {
            headers: { Authorization: `Bearer ${accessToken}` },
        });
        console.log(await res.json());
    }

}

const API_URL = 'http://127.0.0.1:8000';
let accessToken = null;

async function login(email, password) {
    try {
        const res = await fetch(`${API_URL}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password }),
        });
        const data = await res.json();

        if (!res.ok) {
            const mensajes = { invalid_credentials: 'Email o contraseña incorrectos' };
            return { error: mensajes[data.detail] ?? 'No se pudo iniciar sesión' };
        }

        accessToken = data.access_token;
        localStorage.setItem('refresh_token', data.refresh_token);
        return data;
    } catch {
        return { error: 'No se pudo conectar con el servidor' };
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