import { backendEnv, forward } from "@/lib/server/backend";

// Same-origin endpoint for the browser. Reading request.url makes this run per request
// (Cache Components: no `dynamic` export needed or allowed); responses are no-store.
export async function GET(request: Request): Promise<Response> {
  return forward("listings", request, backendEnv());
}
