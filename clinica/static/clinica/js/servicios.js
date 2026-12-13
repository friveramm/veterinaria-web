// Paginación de los servicios de la portada sin recargar la página: se reemplaza solo la sección
// #servicios, el scroll no se mueve y la URL se actualiza (el botón "atrás" funciona).
// Sin JavaScript, las flechas siguen siendo enlaces normales (?servicios=N#servicios).
document.addEventListener('DOMContentLoaded', function () {
    const seccion = document.getElementById('servicios');
    if (!seccion) return;

    let controlador = null;  // permite cancelar la carga anterior si se pulsa otra flecha enseguida
    let altoGrilla = 0;      // la grilla conserva el alto de una página completa para que las flechas no se muevan

    function fijarAltoGrilla() {
        const grilla = seccion.querySelector('.row');
        if (!grilla) return;
        altoGrilla = Math.max(altoGrilla, grilla.offsetHeight);
        grilla.style.minHeight = altoGrilla + 'px';
    }

    async function cargar(url, guardarHistorial) {
        if (controlador) controlador.abort();
        controlador = new AbortController();
        try {
            const respuesta = await fetch(url, { signal: controlador.signal, headers: { 'X-Requested-With': 'XMLHttpRequest' } });
            if (!respuesta.ok) throw new Error('HTTP ' + respuesta.status);
            const documento = new DOMParser().parseFromString(await respuesta.text(), 'text/html');
            const nueva = documento.getElementById('servicios');
            if (!nueva) throw new Error('Sin sección de servicios');

            const sentido = document.activeElement && document.activeElement.getAttribute ? document.activeElement.getAttribute('rel') : null;
            seccion.innerHTML = nueva.innerHTML;
            if (window.formatearMontos) window.formatearMontos(seccion);
            // Solo las cards se animan al cambiar de página; el encabezado ya estaba a la vista
            seccion.querySelectorAll('.revelar').forEach(function (el) { if (!el.closest('.row')) el.classList.remove('revelar'); });
            if (window.revelarElementos) window.revelarElementos(seccion);
            fijarAltoGrilla();
            if (guardarHistorial) history.pushState({ servicios: true }, '', url);

            // El enlace pulsado desaparece al reemplazar el contenido: el foco pasa a la flecha del mismo sentido
            const siguiente = (sentido && seccion.querySelector('a[rel="' + sentido + '"]')) || seccion.querySelector('a.flecha-servicios') || seccion.querySelector('h2');
            if (siguiente) { if (!siguiente.hasAttribute('href')) siguiente.setAttribute('tabindex', '-1'); siguiente.focus({ preventScroll: true }); }
        } catch (error) {
            if (error.name === 'AbortError') return;
            window.location.href = url;  // si algo falla, navegación normal
        }
    }

    seccion.addEventListener('click', function (e) {
        const enlace = e.target.closest('a.flecha-servicios');
        if (!enlace || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;  // conserva "abrir en pestaña nueva"
        e.preventDefault();
        cargar(enlace.href, true);
    });

    window.addEventListener('popstate', function () { cargar(window.location.href, false); });
    window.addEventListener('resize', function () {
        altoGrilla = 0;
        const grilla = seccion.querySelector('.row');
        if (grilla) { grilla.style.minHeight = ''; fijarAltoGrilla(); }
    });
    fijarAltoGrilla();
});
