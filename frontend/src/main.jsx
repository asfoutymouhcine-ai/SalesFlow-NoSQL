import React from "react";
import { createRoot } from "react-dom/client";
import Dashboard from "./pages/Dashboard";
import "./pages/dashboard.css";

document.title = "Analyses des ventes · SalesFlow";
createRoot(document.getElementById("root")).render(<Dashboard />);
