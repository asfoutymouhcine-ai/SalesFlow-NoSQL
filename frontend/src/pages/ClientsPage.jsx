import { useState } from "react";
import ClientForm from "../components/ClientForm";
import ClientSearch from "../components/ClientSearch";

export default function ClientsPage() {
  const [version, setVersion] = useState(0);

  return (
    <main>
      <h1>Clients</h1>
      <h2>Nouveau client</h2>
      <ClientForm onCreated={() => setVersion((v) => v + 1)} />
      <ClientSearch version={version} />
    </main>
  );
}
