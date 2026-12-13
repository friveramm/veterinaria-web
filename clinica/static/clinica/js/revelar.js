// Aparición suave de los elementos con la clase .revelar al hacer scroll.
// Sin JavaScript, sin IntersectionObserver o con movimiento reducido, todo se muestra de inmediato.
(function () {
    const reducido = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!('IntersectionObserver' in window) || reducido) return;

    document.documentElement.classList.add('con-js');

    const observador = new IntersectionObserver(function (entradas) {
        entradas.forEach(function (entrada) {
            if (!entrada.isIntersecting) return;
            entrada.target.classList.add('visible');
            observador.unobserve(entrada.target);
        });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });

    window.revelarElementos = function (raiz) {
        (raiz || document).querySelectorAll('.revelar:not(.visible)').forEach(function (el) {
            observador.observe(el);
        });
    };

    document.addEventListener('DOMContentLoaded', function () { window.revelarElementos(); });
})();
