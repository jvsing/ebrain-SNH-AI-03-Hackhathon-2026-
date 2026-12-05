import { QueryClient } from "@tanstack/react-query";
import { ApiFailure } from "./api/client";

declare global {
  interface Window {
    __ebrainMeshMemory?: unknown;
  }
}

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 0,
      gcTime: 0,
      retry: (count, error) => count < 1 && (!(error instanceof ApiFailure) || error.status === 503),
    },
    mutations: { retry: false, gcTime: 0 },
  },
});

export let privateDataVersion = 0;

export function clearPrivateData() {
  privateDataVersion++;
  queryClient.clear();
  delete window.__ebrainMeshMemory;
}
