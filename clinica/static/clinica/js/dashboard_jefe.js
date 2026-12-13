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

    for (const formulario of document.querySelectorAll('#catalogos form')) {
        formulario.addEventListener('submit', () => {
            if (!formulario.checkValidity()) return;
            try { sessionStorage.setItem(CLAVE_SCROLL, String(window.scrollY)); } catch (error) { /* se omite */ }
        });
    }
});
