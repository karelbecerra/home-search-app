import { backendEnv, forward } from "@/lib/server/backend";

export async function GET(request: Request): Promise<Response> {
  return forward("cities", request, backendEnv());
}
