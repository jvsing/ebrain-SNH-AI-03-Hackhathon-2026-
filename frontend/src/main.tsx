import { QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import App from "./app/App";
import { SessionProvider } from "./app/SessionProvider";
import { queryClient } from "./lib/session";
import { initializeTheme } from "./lib/theme";
import "./styles/index.css";

const root = document.getElementById("root");
if (!root) throw new Error("Missing application root");
const basename = document.querySelector<HTMLMetaElement>('meta[name="ebrain-base"]')?.content || "/";

initializeTheme();
createRoot(root).render(
  <StrictMode>
    <BrowserRouter basename={basename}>
      <QueryClientProvider client={queryClient}>
        <SessionProvider><App /></SessionProvider>
      </QueryClientProvider>
    </BrowserRouter>
  </StrictMode>,
);
