// Validación en línea y protección contra envíos repetidos para los formularios marcados.
const ValidacionFormulario = (() => {
    let siguienteAviso = 0;

    function retroalimentacion(control) {
        let aviso = control.parentElement.querySelector('.invalid-feedback');
        if (!aviso) {
            aviso = document.createElement('div');
            aviso.className = 'invalid-feedback';
            aviso.setAttribute('aria-live', 'polite');
            control.insertAdjacentElement('afterend', aviso);
        }
        aviso.id ||= control.id ? `${control.id}-validacion` : `aviso-validacion-${++siguienteAviso}`;
        const referencias = (control.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
        if (!referencias.includes(aviso.id)) control.setAttribute('aria-describedby', [...referencias, aviso.id].join(' '));
        return aviso;
    }

    function actualizarCampo(control) {
        if (!control.willValidate) return true;
        const valido = control.validity.valid;
        control.classList.toggle('is-invalid', !valido);
        control.setAttribute('aria-invalid', String(!valido));
        const aviso = valido ? control.parentElement.querySelector('.invalid-feedback') : retroalimentacion(control);
        if (aviso) {
            let mensaje = control.validationMessage;
            if (control.form?.hasAttribute('data-validar-en-vivo') && !control.validity.customError) {
                if (control.validity.valueMissing) {
                    mensaje = control.dataset.errorRequerido || (control.tagName === 'SELECT' ? 'Selecciona una opción.' : 'Completa este campo.');
                }
                if ((control.validity.typeMismatch || control.validity.patternMismatch) && control.type === 'email') {
                    mensaje = 'Ingresa un correo electrónico válido.';
                }
                if (control.validity.badInput && control.type === 'time') mensaje = 'Ingresa una hora válida.';
            }
            aviso.textContent = valido ? '' : mensaje;
        }
        return valido;
    }

    function primerCampoInvalido(formulario) {
        const invalidos = [...formulario.elements].filter(control => control.willValidate && !control.validity.valid);
        invalidos.forEach(actualizarCampo);
        return invalidos[0];
    }

    function errorFormatoCorreo(campo) {
        if (!campo.value) return '';
        const [usuario, dominio] = campo.value.split('@');
        if (campo.validity.typeMismatch || !dominio?.includes('.') || usuario.split('.').some(parte => !parte)) {
            return 'Ingresa un correo electrónico válido.';
        }
        return '';
    }

    return {actualizarCampo, primerCampoInvalido, errorFormatoCorreo};
})();

document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('form[data-enviar-una-vez]').forEach(function (formulario) {
        formulario.noValidate = true;
        const enVivo = formulario.hasAttribute('data-validar-en-vivo');

        function actualizar(evento) {
            const control = evento.target;
            if (enVivo || control.classList.contains('is-invalid')) ValidacionFormulario.actualizarCampo(control);
        }

        formulario.addEventListener('input', actualizar);
        formulario.addEventListener('change', actualizar);
        if (enVivo) formulario.addEventListener('focusout', actualizar);

        formulario.addEventListener('submit', function (evento) {
            if (evento.defaultPrevented) return;
            const invalido = ValidacionFormulario.primerCampoInvalido(formulario);
            if (invalido) {
                evento.preventDefault();
                invalido.focus();
                return;
            }
            const boton = formulario.querySelector('button[type="submit"]');
            if (!boton) return;
            if (boton.dataset.enviando === '1') {
                evento.preventDefault();
                return;
            }
            boton.dataset.enviando = '1';
            boton.setAttribute('aria-disabled', 'true');
            boton.textContent = boton.dataset.textoEnviando || 'Enviando…';
        });
    });

    window.addEventListener('pageshow', function (evento) {
        if (!evento.persisted) return;
        document.querySelectorAll('form[data-enviar-una-vez] button[type="submit"]').forEach(boton => {
            boton.dataset.enviando = '0';
            boton.removeAttribute('aria-disabled');
        });
    });
});
