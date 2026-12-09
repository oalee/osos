import { searchDocs } from '../lib/data.mjs';
export const GET = () => new Response(JSON.stringify(searchDocs()), { headers: { 'content-type': 'application/json' } });
