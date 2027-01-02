import { useEffect, useState } from "react";

const messages = {
  404: "Client ou catégorie introuvable.",
  422: "Sélection invalide. Vérifiez les filtres.",
  503: "Neo4j est temporairement indisponible.",
};

export function useAnalyse(path, refresh) {
  const [state, setState] = useState({});
  useEffect(() => {
    if (!path) return;
    // Une ancienne réponse ne doit jamais remplacer la sélection courante.
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch("/api" + path, { signal: controller.signal });
        if (!response.ok) throw new Error(messages[response.status] || "Service inaccessible.");
        const data = await response.json();
        if (!controller.signal.aborted) setState({ path, refresh, data });
      } catch (error) {
        if (!controller.signal.aborted) setState({ path, refresh,
          error: error instanceof TypeError || error instanceof SyntaxError
            ? "Connexion à l’API impossible." : error.message });
      }
    }
    load();
    return () => controller.abort();
  }, [path, refresh]);
  if (!path) return {};
  return state.path === path && state.refresh === refresh ? state : { loading: true };
}
