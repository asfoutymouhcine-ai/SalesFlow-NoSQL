import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import ClientsPage from "./pages/ClientsPage";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <ClientsPage />
  </StrictMode>
);
