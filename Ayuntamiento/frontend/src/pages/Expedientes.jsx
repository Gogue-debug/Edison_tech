import { useEffect, useState } from "react";
import api from "../api";
import Navbar from "../components/Navbar";
import ModalResolucion from "../components/ModalResolucion";

const ESTADO_CONFIG = {
  BORRADOR:  { cls: "bg-amber-50 text-amber-700 border border-amber-200",     dot: "bg-amber-400",   row: "border-l-amber-400" },
  RESUELTO:  { cls: "bg-emerald-50 text-emerald-700 border border-emerald-200", dot: "bg-emerald-500", row: "border-l-emerald-400" },
  RECHAZADO: { cls: "bg-red-50 text-red-700 border border-red-200",           dot: "bg-red-400",     row: "border-l-red-300" },
};

function EmptyState({ message }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-slate-400">
      <svg className="w-12 h-12 mb-4 opacity-40" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
          d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
      </svg>
      <p className="text-sm">{message}</p>
    </div>
  );
}

function EstadoBadge({ estado }) {
  const config = ESTADO_CONFIG[estado] || { cls: "bg-slate-100 text-slate-600 border border-slate-200", dot: "bg-slate-400" };
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium ${config.cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${config.dot}`} />
      {estado.charAt(0) + estado.slice(1).toLowerCase()}
    </span>
  );
}

export default function Expedientes() {
  const [expedientes, setExpedientes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filtroEstado, setFiltroEstado] = useState("");
  const [detalle, setDetalle] = useState(null);
  const [procesando, setProcesando] = useState(false);
  const [resolucion, setResolucion] = useState(null);
  const [toast, setToast] = useState(null);
  const [stats, setStats] = useState({ borrador: 0, resuelto: 0, rechazado: 0 });

  async function cargar() {
    setLoading(true);
    try {
      const params = {};
      if (filtroEstado) params.estado = filtroEstado;
      const { data } = await api.get("/expedientes", { params });
      setExpedientes(data);

      const all = await api.get("/expedientes", { params: { limit: 500 } });
      const allData = all.data;
      setStats({
        borrador:  allData.filter((e) => e.estado === "BORRADOR").length,
        resuelto:  allData.filter((e) => e.estado === "RESUELTO").length,
        rechazado: allData.filter((e) => e.estado === "RECHAZADO").length,
      });
    } catch {
      showToast("Error al cargar expedientes", "error");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { cargar(); }, [filtroEstado]);

  function showToast(msg, type = "ok") {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3500);
  }

  async function abrirDetalle(id) {
    try {
      const { data } = await api.get(`/expedientes/${id}`);
      setDetalle(data);
    } catch {
      showToast("Error al cargar expediente", "error");
    }
  }

  async function resolverExpediente(id) {
    setProcesando(true);
    try {
      const { data } = await api.post(`/expedientes/${id}/resolver`);
      setResolucion(data);
      cargar();
      if (detalle?.id === id) {
        const { data: updated } = await api.get(`/expedientes/${id}`);
        setDetalle(updated);
      }
    } catch (err) {
      showToast(err.response?.data?.detail || "Error al resolver expediente", "error");
    } finally {
      setProcesando(false);
    }
  }

  async function rechazarBorrador(id) {
    const motivo = window.prompt("Motivo del rechazo:");
    if (motivo === null) return;
    setProcesando(true);
    try {
      await api.post(`/expedientes/${id}/rechazar`, { motivo });
      showToast("Borrador rechazado.");
      setDetalle(null);
      cargar();
    } catch {
      showToast("Error al rechazar borrador", "error");
    } finally {
      setProcesando(false);
    }
  }

  function descargarPDF(id) {
    api.get(`/expedientes/${id}/pdf`, { responseType: "blob" }).then(({ data }) => {
      const url = URL.createObjectURL(data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `expediente_${id}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    });
  }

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

      <ModalResolucion resultado={resolucion} onClose={() => setResolucion(null)} />

      <main className="max-w-7xl mx-auto px-6 py-8">

        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4 mb-6">
          <div>
            <h1 className="text-xl font-bold text-gray-900">Expedientes</h1>
            <p className="text-sm text-slate-500 mt-0.5">Registro y resolución de expedientes del sistema</p>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium bg-amber-50 text-amber-700">
              <span className="font-bold text-sm">{stats.borrador}</span>
              <span>en borrador</span>
            </div>
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium bg-emerald-50 text-emerald-700">
              <span className="font-bold text-sm">{stats.resuelto}</span>
              <span>resueltos</span>
            </div>
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium bg-red-50 text-red-700">
              <span className="font-bold text-sm">{stats.rechazado}</span>
              <span>rechazados</span>
            </div>
          </div>
        </div>

        {/* Toolbar */}
        <div className="card p-3 mb-4 flex items-center gap-3">
          <select
            value={filtroEstado}
            onChange={(e) => setFiltroEstado(e.target.value)}
            className="input-field !py-2 !w-auto min-w-[160px]"
          >
            <option value="">Todos los estados</option>
            <option value="BORRADOR">Borrador</option>
            <option value="RESUELTO">Resuelto</option>
            <option value="RECHAZADO">Rechazado</option>
          </select>
          <button onClick={cargar} className="ml-auto text-xs text-slate-500 hover:text-ayto-blue transition px-3 py-2 rounded-lg hover:bg-slate-100">
            Actualizar
          </button>
        </div>

        {/* Table */}
        <div className="card overflow-hidden">
          {loading ? (
            <div className="flex items-center justify-center py-20 gap-3 text-slate-400">
              <svg className="animate-spin w-5 h-5" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
              </svg>
              <span className="text-sm">Cargando expedientes…</span>
            </div>
          ) : expedientes.length === 0 ? (
            <EmptyState message="No hay expedientes todavía. Aprueba solicitudes en la bandeja de cuarentena." />
          ) : (
            <table className="w-full text-sm">
              <thead className="bg-slate-50 border-b border-slate-100">
                <tr>
                  <th className="th">Nº Expediente</th>
                  <th className="th">Solicitud</th>
                  <th className="th">Trámite</th>
                  <th className="th">Estado</th>
                  <th className="th">Creado</th>
                  <th className="th w-16"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-50">
                {expedientes.map((e) => {
                  const rowBorder = ESTADO_CONFIG[e.estado]?.row || "border-l-transparent";
                  return (
                    <tr key={e.id} className={`group hover:bg-slate-50/80 transition-colors border-l-2 ${rowBorder}`}>
                      <td className="td font-mono text-xs text-slate-500">
                        EXP-{String(e.id).padStart(6, "0")}
                      </td>
                      <td className="td text-slate-400 text-xs">#{e.solicitud_id}</td>
                      <td className="td font-medium text-gray-800">
                        {e.tramite || <span className="italic text-slate-400">—</span>}
                      </td>
                      <td className="td">
                        <EstadoBadge estado={e.estado} />
                      </td>
                      <td className="td text-slate-400 text-xs whitespace-nowrap">
                        {e.created_at ? new Date(e.created_at).toLocaleString("es-ES") : "—"}
                      </td>
                      <td className="td">
                        <button
                          onClick={() => abrirDetalle(e.id)}
                          className="text-xs text-ayto-blue font-medium hover:underline opacity-70 group-hover:opacity-100 transition"
                        >
                          Ver
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </main>

      {/* Detalle modal */}
      {detalle && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/30 backdrop-blur-sm p-4">
          <div className="bg-white rounded-2xl shadow-modal w-full max-w-3xl max-h-[90vh] flex flex-col overflow-hidden">

            {/* Colored header */}
            <div className="bg-ayto-blue px-8 pt-6 pb-5 flex items-center justify-between flex-shrink-0">
              <div>
                <p className="text-blue-300 text-xs font-medium mb-0.5">Expediente</p>
                <h2 className="text-white font-bold text-lg">EXP-{String(detalle.id).padStart(6, "0")}</h2>
                <p className="text-blue-200 text-sm mt-0.5">{detalle.tramite || "Trámite sin clasificar"}</p>
              </div>
              <div className="flex items-center gap-3">
                <EstadoBadge estado={detalle.estado} />
                <button onClick={() => setDetalle(null)} className="text-blue-200 hover:text-white transition ml-2">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            </div>

            {/* Body */}
            <div className="flex-1 overflow-y-auto p-8">
              {detalle.ordenanzas_usadas && detalle.ordenanzas_usadas.length > 0 && (
                <div className="mb-5">
                  <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Normativa aplicada (RAG)</p>
                  <div className="flex flex-wrap gap-2">
                    {detalle.ordenanzas_usadas.map((o, i) => (
                      <span key={i} className="badge bg-ayto-blue/5 text-ayto-blue border border-ayto-blue/20">
                        {o.titulo}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Texto de resolución</p>
                <div className="bg-slate-50 rounded-xl p-5 font-mono text-xs leading-relaxed whitespace-pre-wrap text-gray-700 border border-slate-100">
                  {detalle.borrador_texto || "La resolución está siendo generada…"}
                </div>
              </div>
            </div>

            {/* Actions */}
            <div className="flex-shrink-0 border-t border-slate-100 px-8 py-5 flex gap-3">
              <button
                onClick={() => descargarPDF(detalle.id)}
                className="flex items-center gap-2 bg-slate-100 text-slate-700 px-4 py-2.5 rounded-xl text-sm font-medium hover:bg-slate-200 transition"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                    d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                Descargar PDF
              </button>

              {detalle.estado === "BORRADOR" && (
                <>
                  <button
                    onClick={() => resolverExpediente(detalle.id)}
                    disabled={procesando}
                    className="btn-success flex-1"
                  >
                    Aprobar y Resolver
                  </button>
                  <button
                    onClick={() => rechazarBorrador(detalle.id)}
                    disabled={procesando}
                    className="btn-danger-soft px-5"
                  >
                    Rechazar
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
