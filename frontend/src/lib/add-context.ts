import { createContext, useContext } from "react";

export type Prefill = { project: string; subject?: string; predicate?: string; scope?: string };

export const AddContext = createContext<{
  prefill: Prefill | undefined;
  openAdd: (prefill: Prefill) => void;
}>({ prefill: undefined, openAdd: () => {} });

export function useAddContext() {
  return useContext(AddContext);
}
