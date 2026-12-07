import { useQuery } from "@tanstack/react-query";
import { api, responseData } from "../../lib/api/client";
import type { Schema } from "../../lib/api/types";

export function isActive(job: Schema<"ImportJobView">) {
  return job.status === "STAGING" || job.status === "WAITING_AGENT" || job.status === "READY";
}

export function useFeatures() {
  return useQuery({
    queryKey: ["client-config"],
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/client-config", {
      signal, params: { query: { include_features: true } },
    })),
  });
}

/** Progress is read from the server, so a reload or a new sign-in shows the same state. */
export function useImports(interval: number | false = false) {
  const config = useFeatures();
  const enabled = config.data?.features?.import === true;
  const imports = useQuery({
    queryKey: ["imports"], enabled,
    queryFn: async ({ signal }) => responseData(await api.GET("/api/v1/imports", {
      signal, headers: { "X-EBrain-Background": "1" },
    })),
    refetchInterval: (query) => interval && query.state.data?.items.some((job) => job.status === "WAITING_AGENT") ? interval : false,
  });
  return { config, imports, enabled };
}
