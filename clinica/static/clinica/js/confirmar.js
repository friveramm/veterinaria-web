// Confirmación de acciones destructivas con un modal propio (sin cuadros nativos del navegador).
// Uso: <form data-confirmar="Mensaje" data-confirmar-boton="Texto del botón">. Requiere _confirmar.html y Bootstrap.
document.addEventListener('DOMContentLoaded', function () {
    const modalEl = document.getElementById('modal-confirmar');
    if (!modalEl || !window.bootstrap) return;
    const modal = new bootstrap.Modal(modalEl);
    const mensaje = document.getElementById('modal-confirmar-mensaje');
    const aceptar = document.getElementById('modal-confirmar-aceptar');
    let pendiente = null;  // { form, boton }

    // En la fase de captura se detiene el envío antes de que lo vean los demás scripts del formulario
    document.addEventListener('submit', function (e) {
        const form = e.target;
        if (!form.dataset || !form.dataset.confirmar || form.dataset.confirmado === '1') return;
        if (!form.checkValidity()) return;  // los errores de campo los muestra formulario.js
        e.preventDefault();
        e.stopImmediatePropagation();
        pendiente = { form: form, boton: e.submitter || null };
        mensaje.textContent = form.dataset.confirmar;
        aceptar.textContent = form.dataset.confirmarBoton || 'Confirmar';
        modal.show();
    }, true);

    aceptar.addEventListener('click', function () {
        if (!pendiente) return;
        const { form, boton } = pendiente;
        pendiente = null;
        modal.hide();
        form.dataset.confirmado = '1';
        form.requestSubmit(boton || undefined);
        delete form.dataset.confirmado;
    });

    modalEl.addEventListener('hidden.bs.modal', function () { pendiente = null; });
});
