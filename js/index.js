if (typeof supabase !== 'undefined') {
    console.log("✅ SDK de Supabase cargado correctamente.");
} else {
    console.error("❌ Error: El SDK de Supabase no se detectó. Revisá la conexión a internet o la URL del CDN.");
}