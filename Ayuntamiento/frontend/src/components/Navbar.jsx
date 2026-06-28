import { Link, useLocation, useNavigate } from "react-router-dom";

export default function Navbar() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const nombre = localStorage.getItem("nombre") || "Funcionario";
  const initials = nombre.split(" ").map((n) => n[0]).join("").slice(0, 2).toUpperCase();

  function logout() {
    localStorage.clear();
    navigate("/login");
  }

  const isActive = (path) => pathname.startsWith(path);

  return (
    <nav className="bg-ayto-blue border-b-2 border-ayto-gold/50 shadow-md">
      <div className="max-w-7xl mx-auto px-6 h-14 flex items-center justify-between">

        {/* Logo + nav links */}
        <div className="flex items-center gap-8">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-white/10 flex items-center justify-center">
              <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
            </div>
            <span className="text-white font-semibold text-sm tracking-tight">Gestión Municipal</span>
          </div>

          <div className="flex items-center gap-1">
            <NavLink to="/cuarentena" active={isActive("/cuarentena")}
              icon={
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                </svg>
              }
              label="Cuarentena"
            />
            <NavLink to="/expedientes" active={isActive("/expedientes")}
              icon={
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
                </svg>
              }
              label="Expedientes"
            />
          </div>
        </div>

        {/* User + logout */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-full bg-ayto-gold/80 flex items-center justify-center">
              <span className="text-white text-xs font-bold leading-none">{initials}</span>
            </div>
            <span className="text-blue-100 text-xs font-medium hidden sm:block">{nombre}</span>
          </div>
          <button
            onClick={logout}
            className="text-xs text-blue-200 hover:text-white border border-white/20 hover:border-white/40 px-3 py-1.5 rounded-lg transition"
          >
            Salir
          </button>
        </div>

      </div>
    </nav>
  );
}

function NavLink({ to, active, icon, label }) {
  return (
    <Link
      to={to}
      className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium transition
        ${active
          ? "bg-white/15 text-white"
          : "text-blue-200 hover:text-white hover:bg-white/10"
        }`}
    >
      {icon}
      {label}
    </Link>
  );
}
