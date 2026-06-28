import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import "./index.css";

import Login from "./pages/Login";
import Cuarentena from "./pages/Cuarentena";
import Expedientes from "./pages/Expedientes";

function PrivateRoute({ children }) {
  const token = localStorage.getItem("token");
  return token ? children : <Navigate to="/login" replace />;
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/cuarentena"
          element={
            <PrivateRoute>
              <Cuarentena />
            </PrivateRoute>
          }
        />
        <Route
          path="/expedientes"
          element={
            <PrivateRoute>
              <Expedientes />
            </PrivateRoute>
          }
        />
        <Route path="*" element={<Navigate to="/cuarentena" replace />} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
);
