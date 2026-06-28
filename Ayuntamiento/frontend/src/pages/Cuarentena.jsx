import { useEffect, useState } from "react";
import api from "../api";
import Navbar from "../components/Navbar";

const CANAL_CONFIG = {
  web:       { label: "Web",       dot: "bg-blue-500" },
  whatsapp:  { label: "WhatsApp",  dot: "bg-emerald-500" },
  email:     { label: "Email",     dot: "bg-violet-500" },
  voz:       { label: "Voz",       dot: "bg-orange-500" },
};

const ESTADO_CONFIG = {
  PENDIENTE: { cls: "bg-amber-50 text-amber-700 border border-amber-200",   dot: "bg-amber-400" },
  APROBADA:  { cls: "bg-emerald-50 text-emerald-700 border border-emerald-200", dot: "bg-emerald-500" },
  RECHAZADA: { cls: "bg-red-50 text-red-700 border border-red-200",         dot: "bg-red-400" },
};

function StatChip({ label, value, color }) {
  return (
    <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium ${color}`}>
      <span className="font-bold text-sm">{value}</span>
      <span>{label}</span>
    </div>
  );
}

function EmptyState({ message }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-slate-400">
      <svg className="w-12 h-12 mb-4 opacity-40" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
          d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
      </svg>
      <p className="text-sm">{message}</p>
    </div>
  );
}

export default function Cuarentena() {
  const [solicitudes, setSolicitudes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtroEstado, setFiltroEstado] = useState("PENDIENTE");
  const [filtroCanal, setFiltroCanal] = useState("");
  const [selected, setSelected] = useState(new Set());
  const [detalle, setDetalle] = useState(null);
  const [procesando, setProcesando] = useState(false);
  const [toast, setToast] = useState(null);
  const [stats, setStats] = useState({ pendiente: 0, aprobada: 0, rechazada: 0 });

  async function cargar() {
    setLoading(true);
    try {
      const params = {};
      if (filtroEstado) params.estado = filtroEstado;
      if (filtroCanal) params.canal = filtroCanal;
      const { data } = await api.get("/cuarentena", { params });
      setSolicitudes(data);

      // Stats siempre con todos los estados
      const [all] = await Promise.all([api.get("/cuarentena", { params: { limit: 500 } })]);
      const allData = all.data;
      setStats({
        pendiente: allData.filter((s) => s.estado === "PENDIENTE").length,
        aprobada:  allData.filter((s) => s.estado === "APROBADA").length,
        rechazada: allData.filter((s) => s.estado === "RECHAZADA").length,
      });
    } catch {
      showToast("Error al cargar solicitudes", "error");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { cargar(); }, [filtroEstado, filtroCanal]);

  function showToast(msg, type = "ok") {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3500);
  }

  function toggleSelect(id) {
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  }

  function toggleSelectAll() {
    const pendientes = solicitudes.filter((s) => s.estado === "PENDIENTE").map((s) => s.id);
    if (pendientes.every((id) => selected.has(id))) {
      setSelected(new Set());
    } else {
      setSelected(new Set(pendientes));
    }
  }

  async function aprobarLote() {
    if (selected.size === 0) return;
    setProcesando(true);
    try {
      await api.post("/cuarentena/lote/aprobar", { ids: [...selected] });
      showToast(`${selected.size} solicitudes aprobadas. Motor cognitivo en proceso.`);
      setSelected(new Set());
      cargar();
    } catch {
      showToast("Error al aprobar lote", "error");
    } finally {
      setProcesando(false);
    }
  }

  async function aprobarUna(id) {
    setProcesando(true);
    try {
      await api.post(`/cuarentena/${id}/aprobar`);
      showToast("Solicitud aprobada. Motor cognitivo activado.");
      setDetalle(null);
      cargar();
    } catch (err) {
      showToast(err.response?.data?.detail || "Error al aprobar", "error");
    } finally {
      setProcesando(false);
    }
  }

  async function rechazarUna(id) {
    const motivo = window.prompt("Motivo del rechazo (opcional):");
    setProcesando(true);
    try {
      await api.post(`/cuarentena/${id}/rechazar`, { motivo });
      showToast("Solicitud rechazada.");
      setDetalle(null);
      cargar();
    } catch {
      showToast("Error al rechazar", "error");
    } finally {
      setProcesando(false);
    }
  }

  const pendientesCount = solicitudes.filter((s) => s.estado === "PENDIENTE").length;

  return (
    <div className="min-h-screen bg-ayto-light">
      <Navbar />

      {/* Toast */}
      {toast && (
        <div className={`fixed top-4 right-4 z-50 flex items-center gap-2 px-4 py-3 rounded-xl shadow-card-md text-white text-sm font-medium
          ${toast.type === "error" ? "bg-red-500" : "bg-emerald-600"}`}>
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            {toast.type === "error"
              ? <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              : <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />}
          </svg>
          {toast.msg}
        </div>
      )}

      <main className="max-w-7xl mx-auto px-6 py-8">

        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4 mb-6">
          <div>
            <h1 className="text-xl font-bold text-gray-900">Bandeja de Cuarentena</h1>
            <p className="text-sm text-slate-500 mt-0.5">Valida las solicitudes antes de activar el motor cognitivo</p>
          </div>

          <div className="flex items-center gap-2">
            <StatChip label="pendientes" value={stats.pendiente} color="bg-amber-50 text-amber-700" />
            <StatChip label="aprobadas"  value={stats.aprobada}  color="bg-emerald-50 text-emerald-700" />
            <StatChip label="rechazadas" value={stats.rechazada} color="bg-red-50 text-red-700" />
          </div>
        </div>

        {/* Toolbar */}
        <div className="card p-3 mb-4 flex flex-wrap items-center gap-3">
          <select
            value={filtroEstado}
            onChange={(e) => setFiltroEstado(e.target.value)}
            className="input-field !py-2 !w-auto min-w-[140px]"
          >
            <option value="">Todos los estados</option>
            <option value="PENDIENTE">Pendiente</option>
            <option value="APROBADA">Aprobada</option>
            <option value="RECHAZADA">Rechazada</option>
          </select>
          <select
            value={filtroCanal}
            onChange={(e) => setFiltroCanal(e.target.value)}
            className="input-field !py-2 !w-auto min-w-[140px]"
          >
            <option value="">Todos los canales</option>
            <option value="web">Web</option>
            <option value="whatsapp">WhatsApp</option>
            <option value="email">Email</option>
            <option value="voz">Voz</option>
          </select>

          <div className="ml-auto flex items-center gap-2">
            <button onClick={cargar} className="text-xs text-slate-500 hover:text-ayto-blue transition px-3 py-2 rounded-lg hover:bg-slate-100">
              Actualizar
            </button>
            {selected.size > 0 && (
              <button
                onClick={aprobarLote}
                disabled={procesando}
                className="btn-success flex items-center gap-1.5 !py-2 text-xs"
              >
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Aprobar {selected.size} seleccionadas
              </button>
            )}
          </div>
        </div>

        {/* Table */}
        <div className="card overflow-hidden">
          {loading ? (
            <div className="flex items-center justify-center py-20 gap-3 text-slate-400">
              <svg className="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
              </svg>
              <span className="text-sm">Cargando solicitudes…</span>
            </div>
          ) : solicitudes.length === 0 ? (
            <EmptyState message="No hay solicitudes con los filtros seleccionados" />
          ) : (
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-100">
                <tr>
                  <th className="w-10 px-5 py-3.5">
                    <input
                      type="checkbox"
                      onChange={toggleSelectAll}
                      checked={pendientesCount > 0 && solicitudes.filter((s) => s.estado === "PENDIENTE").every((s) => selected.has(s.id))}
                      className="rounded border-slate-300"
                    />
                  </th>
                  <th className="th">Ref.</th>
                  <th className="th">Canal</th>
                  <th className="th">Ciudadano</th>
                  <th className="th">Trámite</th>
                  <th className="th">Estado</th>
                  <th className="th">Fecha</th>
                  <th className="th w-12"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {solicitudes.map((s) => (
                  <tr
                    key={s.id}
                    className={`group hover:bg-slate-50/80 transition-colors
                      ${s.estado === "PENDIENTE" ? "border-l-2 border-l-amber-400" : "border-l-2 border-l-transparent"}`}
                  >
                    <td className="td">
                      {s.estado === "PENDIENTE" && (
                        <input
                          type="checkbox"
                          checked={selected.has(s.id)}
                          onChange={() => toggleSelect(s.id)}
                          className="rounded border-slate-300"
                        />
                      )}
                    </td>
                    <td className="td font-mono text-xs text-slate-400">#{s.id}</td>
                    <td className="td">
                      <CanalBadge canal={s.canal} />
                    </td>
                    <td className="td font-medium text-gray-800">{s.nombre_ciudadano || <span className="text-slate-400">—</span>}</td>
                    <td className="td text-slate-600">{s.tramite || <span className="italic text-slate-400">Sin clasificar</span>}</td>
                    <td className="td">
                      <EstadoBadge estado={s.estado} />
                    </td>
                    <td className="td text-slate-400 text-xs whitespace-nowrap">
                      {s.created_at ? new Date(s.created_at).toLocaleString("es-ES") : "—"}
                    </td>
                    <td className="td">
                      <button
                        onClick={() => setDetalle(s)}
                        className="text-xs text-ayto-blue font-medium hover:underline opacity-70 group-hover:opacity-100 transition"
                      >
                        Ver
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>

      {/* Detalle modal */}
      {detalle && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/30 backdrop-blur-sm p-4">
          <div className="bg-white rounded-2xl shadow-modal w-full max-w-xl overflow-hidden">
            {/* Colored header */}
            <div className="bg-ayto-blue px-7 py-5 flex items-center justify-between">
              <div>
                <h2 className="text-white font-bold">Solicitud #{detalle.id}</h2>
                <p className="text-blue-200 text-xs mt-0.5">{detalle.tramite || "Trámite sin clasificar"}</p>
              </div>
              <button onClick={() => setDetalle(null)} className="text-blue-200 hover:text-white transition">
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="p-7">
              <dl className="grid grid-cols-2 gap-3 text-sm mb-5">
                {[
                  ["Canal", <CanalBadge canal={detalle.canal} />],
                  ["Estado", <EstadoBadge estado={detalle.estado} />],
                  ["Ciudadano", detalle.nombre_ciudadano || "—"],
                  ["DNI", detalle.dni || "—"],
                  ["Trámite", detalle.tramite || "—"],
                  ["Fecha", detalle.created_at ? new Date(detalle.created_at).toLocaleString("es-ES") : "—"],
                ].map(([k, v]) => (
                  <div key={k} className="bg-slate-50 rounded-xl p-3">
                    <dt className="text-xs text-slate-500 mb-1 font-medium">{k}</dt>
                    <dd className="font-medium text-gray-800">{v}</dd>
                  </div>
                ))}
              </dl>

              <div className="bg-slate-50 rounded-xl p-4 mb-5">
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Descripción</p>
                <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">{detalle.descripcion_raw || "Sin descripción"}</p>
              </div>

              {detalle.estado === "PENDIENTE" && (
                <div className="flex gap-3">
                  <button
                    onClick={() => aprobarUna(detalle.id)}
                    disabled={procesando}
                    className="btn-success flex-1"
                  >
                    Aprobar y procesar
                  </button>
                  <button
                    onClick={() => rechazarUna(detalle.id)}
                    disabled={procesando}
                    className="btn-danger-soft flex-1"
                  >
                    Rechazar
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function CanalBadge({ canal }) {
  const config = CANAL_CONFIG[canal] || { label: canal, dot: "bg-slate-400" };
  return (
    <span className="badge bg-slate-50 text-slate-700 border border-slate-200">
      <span className={`w-1.5 h-1.5 rounded-full ${config.dot}`} />
      {config.label}
    </span>
  );
}

function EstadoBadge({ estado }) {
  const config = ESTADO_CONFIG[estado] || { cls: "bg-slate-100 text-slate-600", dot: "bg-slate-400" };
  return (
    <span className={`badge ${config.cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${config.dot}`} />
      {estado.charAt(0) + estado.slice(1).toLowerCase()}
    </span>
  );
}
