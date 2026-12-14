document.addEventListener('DOMContentLoaded', () => {
    const nombres = [...document.querySelectorAll('[data-min-letras]')];

    function nombreValido(campo) {
        const minimo = Number(campo.dataset.minLetras);
        const letras = campo.value.match(/\p{L}/gu)?.length || 0;
        const mensaje = letras < minimo ? `El nombre debe tener al menos ${minimo} letras.` : '';
        campo.setCustomValidity(mensaje);
    }

    const monto = document.getElementById('input-monto');
    const duracion = document.getElementById('input-duracion');
    const formatoCLP = new Intl.NumberFormat('es-CL');

    function numeroValido(campo) {
        const minimo = Number(campo.min);
        const invalido = campo.value && (!/^\d+$/.test(campo.value) || Number(campo.value) < minimo);
        const minimoTexto = campo === monto ? `$${formatoCLP.format(minimo)} CLP` : `${minimo} minutos`;
        campo.setCustomValidity(invalido ? `Ingresa un número entero de al menos ${minimoTexto}.` : '');
    }

    for (const [campo, validar] of [...nombres.map(nombre => [nombre, nombreValido]),
                                   ...[monto, duracion].filter(Boolean).map(numero => [numero, numeroValido])]) {
        for (const evento of ['input', 'change', 'focusout']) campo.addEventListener(evento, () => validar(campo));
        campo.form.addEventListener('submit', () => validar(campo));
    }

    const CLAVE_SCROLL = 'jefatura-scroll';
    try {
        const guardado = sessionStorage.getItem(CLAVE_SCROLL);
        sessionStorage.removeItem(CLAVE_SCROLL);
        if (guardado !== null) window.scrollTo({top: Number(guardado), behavior: 'instant'});
    } catch (error) { /* sin almacenamiento: la página carga en su posición normal */ }

    const catalogos = document.getElementById('catalogos');
    catalogos.addEventListener('submit', async (evento) => {
        if (evento.defaultPrevented) return;
        const formulario = evento.target;
        if (formulario.hasAttribute('data-confirmar')) {
            try { sessionStorage.setItem(CLAVE_SCROLL, String(window.scrollY)); } catch (error) { /* se omite */ }
            return;
        }

        const resultado = document.getElementById(`resultado-${formulario.id}`);
        if (!resultado) return;
        evento.preventDefault();

        const boton = formulario.querySelector('button[type="submit"]');
        const etiqueta = boton.dataset.etiquetaOriginal;
        try {
            const destino = formulario.getAttribute('action') || window.location.href;
            const respuesta = await fetch(destino, {
                method: 'POST',
                body: new FormData(formulario),
            });
            if (!respuesta.ok) throw new Error();
            const pagina = new DOMParser().parseFromString(await respuesta.text(), 'text/html');
            const mensaje = pagina.querySelector('#mensajes-jefatura .alert');
            if (!pagina.getElementById(formulario.id) || !mensaje) throw new Error();

            mensaje.classList.remove('fade', 'show');
            mensaje.classList.add('mt-3', 'mb-0');
            resultado.replaceChildren(mensaje);
            if (mensaje.classList.contains('alert-success')) {
                formulario.reset();
                if (formulario.id === 'form-servicio') {
                    const lista = document.getElementById('lista-servicios');
                    const actualizada = pagina.getElementById('lista-servicios');
                    window.formatearMontos(actualizada);
                    const desplazamiento = lista.scrollTop;
                    lista.replaceWith(actualizada);
                    actualizada.scrollTop = desplazamiento;
                }
            }
        } catch (error) {
            resultado.textContent = 'No se pudo confirmar el resultado. Revisa el catálogo antes de volver a enviar.';
        } finally {
            delete boton.dataset.enviando;
            boton.removeAttribute('aria-disabled');
            boton.textContent = etiqueta;
        }
    });

    for (const boton of document.querySelectorAll('#form-cargo button, #form-servicio button')) {
        boton.dataset.etiquetaOriginal = boton.textContent;
    }
});
