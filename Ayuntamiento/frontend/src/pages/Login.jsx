import { useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const { data } = await axios.post("/api/auth/login", { email, password });
      localStorage.setItem("token", data.access_token);
      localStorage.setItem("nombre", data.nombre);
      localStorage.setItem("rol", data.rol);
      navigate("/cuarentena");
    } catch (err) {
      setError(err.response?.data?.detail || "Error de autenticación");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex">

      {/* ── Panel izquierdo — identidad de marca ── */}
      <div className="hidden lg:flex lg:w-[42%] bg-ayto-blue flex-col justify-between p-12 relative overflow-hidden">
        {/* Subtle geometric background */}
        <div className="absolute inset-0 opacity-[0.04]" style={{
          backgroundImage: "radial-gradient(circle at 1px 1px, white 1px, transparent 0)",
          backgroundSize: "32px 32px"
        }} />

        <div className="relative">
          <div className="w-12 h-12 bg-white/10 rounded-2xl flex items-center justify-center mb-10">
            <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
            </svg>
          </div>

          <h1 className="text-3xl font-bold text-white leading-snug mb-4">
            Gestión de<br />Expedientes<br />
            <span className="text-ayto-gold">con IA integrada</span>
          </h1>
          <p className="text-blue-200 text-sm leading-relaxed max-w-xs">
            Plataforma municipal autónoma para la tramitación de expedientes. Omnicanal, trazable y conforme al ENS.
          </p>
        </div>

        <div className="relative">
          <div className="grid grid-cols-3 gap-3 mb-8">
            {[
              { label: "4 Canales", sub: "Web · WA · Email · Voz" },
              { label: "RAG + IA", sub: "Normativa local indexada" },
              { label: "ENS", sub: "Audit log inmutable" },
            ].map((f) => (
              <div key={f.label} className="bg-white/8 border border-white/10 rounded-xl p-3">
                <p className="text-white text-xs font-semibold mb-0.5">{f.label}</p>
                <p className="text-blue-300 text-xs leading-tight">{f.sub}</p>
              </div>
            ))}
          </div>
          <p className="text-blue-400 text-xs">
            Ley 40/2015 — IA como Técnico Virtual Asistente. Nunca firma ni decide.
          </p>
        </div>
      </div>

      {/* ── Panel derecho — formulario ── */}
      <div className="flex-1 flex items-center justify-center bg-slate-50 p-8">
        <div className="w-full max-w-sm">

          {/* Mobile logo */}
          <div className="lg:hidden flex items-center gap-2 mb-8">
            <div className="w-9 h-9 bg-ayto-blue rounded-xl flex items-center justify-center">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
            </div>
            <span className="font-bold text-ayto-blue">Gestión Municipal</span>
          </div>

          <div className="mb-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-1">Acceso al sistema</h2>
            <p className="text-sm text-slate-500">Introduce tus credenciales de funcionario</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1.5">
                Correo electrónico
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="funcionario@ayuntamiento.es"
                className="input-field"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-600 uppercase tracking-wide mb-1.5">
                Contraseña
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="input-field"
              />
            </div>

            {error && (
              <div className="flex items-center gap-2 bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl px-4 py-3">
                <svg className="w-4 h-4 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M12 9v2m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
                </svg>
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full mt-2 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
                  </svg>
                  Verificando…
                </>
              ) : "Acceder"}
            </button>
          </form>

          <p className="text-xs text-center text-slate-400 mt-8 leading-relaxed">
            Acceso restringido a personal autorizado.<br />
            Ley 40/2015 — Uso regulado por normativa de administración electrónica.
          </p>
        </div>
      </div>

    </div>
  );
}
