/**
 * ModalModoDemo — aparece cuando el funcionario pulsa "Enviar al Gestor".
 * Informa de que estamos en Modo Demo y que la integración real está pendiente.
 */

export default function ModalModoDemo({ resultado, onClose }) {
  if (!resultado) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-white rounded-2xl shadow-2xl max-w-lg w-full mx-4 p-8">
        {/* Header */}
        <div className="flex items-center gap-3 mb-5">
          <div className="w-12 h-12 rounded-full bg-amber-100 flex items-center justify-center flex-shrink-0">
            <svg className="w-6 h-6 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M12 9v2m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
            </svg>
          </div>
          <div>
            <h2 className="text-lg font-bold text-gray-800">Modo Demo Activo</h2>
            <p className="text-sm text-amber-600 font-medium">Integración con gestor municipal pendiente</p>
          </div>
        </div>

        {/* Message */}
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 mb-5 text-sm text-gray-700 leading-relaxed">
          {resultado.mensaje}
        </div>

        {/* Details */}
        <dl className="grid grid-cols-2 gap-3 text-sm mb-6">
          <div className="bg-gray-50 rounded-lg p-3">
            <dt className="text-xs text-gray-500 mb-0.5">Gestor objetivo</dt>
            <dd className="font-semibold text-ayto-blue">{resultado.gestor_nombre}</dd>
          </div>
          <div className="bg-gray-50 rounded-lg p-3">
            <dt className="text-xs text-gray-500 mb-0.5">Nº expediente mock</dt>
            <dd className="font-mono font-semibold text-gray-800">{resultado.numero_expediente_mock}</dd>
          </div>
          <div className="bg-gray-50 rounded-lg p-3">
            <dt className="text-xs text-gray-500 mb-0.5">Estado simulado</dt>
            <dd className="font-semibold text-green-700">{resultado.estado_simulado}</dd>
          </div>
          <div className="bg-gray-50 rounded-lg p-3">
            <dt className="text-xs text-gray-500 mb-0.5">Timestamp</dt>
            <dd className="text-gray-700 text-xs">{new Date(resultado.timestamp).toLocaleString("es-ES")}</dd>
          </div>
        </dl>

        {/* Legal note */}
        <p className="text-xs text-gray-400 italic mb-5">
          Ley 40/2015 — Este borrador es una asistencia técnica. El expediente real requiere
          revisión y firma del funcionario competente antes de cualquier efecto jurídico.
        </p>

        <button
          onClick={onClose}
          className="w-full bg-ayto-blue text-white font-semibold py-2.5 rounded-xl hover:bg-blue-900 transition"
        >
          Entendido — Cerrar
        </button>
      </div>
    </div>
  );
}
