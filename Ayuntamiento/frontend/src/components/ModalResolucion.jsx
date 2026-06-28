/**
 * ModalResolucion — confirmación cuando el funcionario aprueba y resuelve un expediente.
 */
export default function ModalResolucion({ resultado, onClose }) {
  if (!resultado) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm p-4">
      <div className="bg-white rounded-2xl shadow-modal max-w-md w-full overflow-hidden">

        {/* Green header band */}
        <div className="bg-emerald-600 px-7 py-5">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-white/20 flex items-center justify-center flex-shrink-0">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <div>
              <h2 className="text-white font-bold">Expediente Resuelto</h2>
              <p className="text-emerald-100 text-xs mt-0.5">Registrado correctamente en el sistema</p>
            </div>
          </div>
        </div>

        <div className="p-7">
          <dl className="grid grid-cols-2 gap-3 text-sm mb-6">
            <div className="bg-slate-50 rounded-xl p-3">
              <dt className="text-xs text-slate-500 mb-1 font-medium">Nº Expediente</dt>
              <dd className="font-mono font-bold text-ayto-blue">{resultado.numero_expediente}</dd>
            </div>
            <div className="bg-slate-50 rounded-xl p-3">
              <dt className="text-xs text-slate-500 mb-1 font-medium">Trámite</dt>
              <dd className="font-semibold text-gray-800 text-sm">{resultado.tramite || "—"}</dd>
            </div>
            <div className="bg-slate-50 rounded-xl p-3">
              <dt className="text-xs text-slate-500 mb-1 font-medium">Resuelto por</dt>
              <dd className="font-semibold text-gray-800">{resultado.resuelto_por_nombre}</dd>
            </div>
            <div className="bg-slate-50 rounded-xl p-3">
              <dt className="text-xs text-slate-500 mb-1 font-medium">Fecha y hora</dt>
              <dd className="text-gray-600 text-xs">{new Date(resultado.timestamp).toLocaleString("es-ES")}</dd>
            </div>
          </dl>

          <p className="text-xs text-slate-400 italic mb-5 leading-relaxed">
            Ley 40/2015 — La resolución ha sido aprobada por el funcionario competente y queda
            registrada con trazabilidad completa en el audit log del sistema.
          </p>

          <button onClick={onClose} className="btn-primary w-full">
            Cerrar
          </button>
        </div>

      </div>
    </div>
  );
}
