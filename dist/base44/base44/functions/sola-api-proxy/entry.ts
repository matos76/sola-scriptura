/**
 * Base44 Backend Function — Proxy Seguro para a API Bíblica Sola Scriptura
 * Permite que seu app Base44 consuma os 62.204 versículos (ARC 1911 / Geneva),
 * as 50.905 referências cruzadas, o Estúdio Interlinear e o Léxico hospedados no backend Python.
 *
 * Configure o segredo SOLA_API_URL no painel Base44 (ex.: https://sola-scriptura.onrender.com).
 */
Deno.serve(async (req: Request) => {
  try {
    const apiBase = (Deno.env.get('SOLA_API_URL') || '').replace(/\/+$/, '');
    if (!apiBase) {
      return Response.json(
        { error: 'Configure o segredo SOLA_API_URL no Base44 com a URL do servidor Sola Scriptura.' },
        { status: 500 }
      );
    }

    const body = await req.json();
    const endpoint = String(body?.endpoint || '/api/meta');
    const allowedPrefixes = ['/api/meta', '/api/bible/', '/api/graph/', '/api/interlinear/', '/api/lexicon', '/api/library', '/api/share/'];
    if (!allowedPrefixes.some((p) => endpoint.startsWith(p))) {
      return Response.json({ error: 'Endpoint não permitido pelo proxy público.' }, { status: 403 });
    }

    const upstream = await fetch(`${apiBase}${endpoint}`);
    const data = await upstream.json();
    return Response.json(data, { status: upstream.status });
  } catch (err) {
    return Response.json({ error: String(err) }, { status: 500 });
  }
});
