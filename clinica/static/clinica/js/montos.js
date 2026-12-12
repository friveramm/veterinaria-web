// Da formato chileno a los montos de la interfaz (ej: 25000 -> 25.000).
// Busca los elementos con la clase 'monto-formatear' dentro de `raiz` (por defecto, toda la página).
function formatearMontos(raiz) {
    (raiz || document).querySelectorAll('.monto-formatear').forEach(function (elemento) {
        let valor = parseInt(elemento.textContent);
        if (!isNaN(valor)) {
            elemento.textContent = new Intl.NumberFormat('es-CL').format(valor);
        }
    });
}
window.formatearMontos = formatearMontos;
document.addEventListener('DOMContentLoaded', function () { formatearMontos(); });
