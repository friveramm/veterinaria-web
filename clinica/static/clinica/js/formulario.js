// Comportamiento común de los formularios marcados con data-enviar-una-vez:
//  - muestra los errores en línea, junto a cada campo, y enfoca el primero (sin burbujas nativas que tapen el contenido);
//  - evita enviar dos veces el mismo formulario (doble clic) desactivando el botón al enviar.
document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('form[data-enviar-una-vez]').forEach(function (form) {
        form.noValidate = true;  // las validaciones las presenta este script, en línea

        function retroalimentacion(control) {
            let aviso = control.parentElement.querySelector('.invalid-feedback');
            if (!aviso) {
                aviso = document.createElement('div');
                aviso.className = 'invalid-feedback';
                aviso.setAttribute('aria-live', 'polite');
                control.insertAdjacentElement('afterend', aviso);
            }
            return aviso;
        }

        function mostrarError(control) {
            control.classList.add('is-invalid');
            control.setAttribute('aria-invalid', 'true');
            retroalimentacion(control).textContent = control.validationMessage;
        }

        function limpiarSiEsValido(control) {
            if (!control.willValidate || !control.checkValidity()) return;
            control.classList.remove('is-invalid');
            control.setAttribute('aria-invalid', 'false');
            const aviso = control.parentElement.querySelector('.invalid-feedback');
            if (aviso) aviso.textContent = '';
        }

        form.addEventListener('input', e => limpiarSiEsValido(e.target));
        form.addEventListener('change', e => limpiarSiEsValido(e.target));

        form.addEventListener('submit', function (e) {
            const invalidos = Array.from(form.elements).filter(el => el.willValidate && !el.checkValidity());
            if (invalidos.length) {
                e.preventDefault();
                invalidos.forEach(mostrarError);
                invalidos[0].focus();
                return;
            }
            const boton = form.querySelector('button[type="submit"]');
            if (!boton) return;
            if (boton.dataset.enviando === '1') { e.preventDefault(); return; }
            boton.dataset.enviando = '1';
            boton.setAttribute('aria-disabled', 'true');
            boton.textContent = boton.dataset.textoEnviando || 'Enviando…';
        });
    });

    // Al volver con el botón "atrás" el formulario debe estar utilizable de nuevo
    window.addEventListener('pageshow', function (e) {
        if (!e.persisted) return;
        document.querySelectorAll('form[data-enviar-una-vez] button[type="submit"]').forEach(function (b) {
            b.dataset.enviando = '0'; b.removeAttribute('aria-disabled');
        });
    });
});
