import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { applyStoredTheme } from "@molarverse/pq-design";
import App from "./App";
import "@molarverse/pq-design/styles.css";
import "./styles.css";

applyStoredTheme();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

import "@molarverse/pq-design/app-header.css";
