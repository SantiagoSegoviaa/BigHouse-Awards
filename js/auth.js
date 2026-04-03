async function getSession(){
    const { data : {session} } = await db.auth.getSession();
    return session;
}