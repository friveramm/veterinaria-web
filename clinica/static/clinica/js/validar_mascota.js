// Avisa en tiempo real si el cliente ya registró esa mascota (mismo nombre, especie y fecha de nacimiento).
document.addEventListener('DOMContentLoaded', function () {
    const nombre = document.getElementById('campo-nombre');
    const especie = document.getElementById('campo-especie');
    const fecha = document.getElementById('campo-fec-nac');
    const feedback = document.getElementById('nombre-feedback');
    const url = nombre ? nombre.getAttribute('data-url-validar') : '';
    if (!nombre || !especie || !fecha || !feedback || !url) return;

    const MENSAJE = 'Ya tienes una mascota igual: mismo nombre, especie y fecha de nacimiento.';
    let temporizador;
    let consulta = 0;  // descarta respuestas de consultas antiguas

    function marcar(repetida) {
        nombre.classList.toggle('is-invalid', repetida);
        nombre.setCustomValidity(repetida ? MENSAJE : '');
        nombre.setAttribute('aria-invalid', repetida ? 'true' : 'false');
        feedback.textContent = repetida ? MENSAJE : '';
    }

    function comprobar() {
        clearTimeout(temporizador);
        if (!nombre.value.trim() || !especie.value || !fecha.value) { marcar(false); return; }
        const actual = ++consulta;
        temporizador = setTimeout(() => {
            const params = new URLSearchParams({ nombre: nombre.value.trim(), especie: especie.value, fec_nac: fecha.value });
            fetch(`${url}?${params}`, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
                .then(r => r.json())
                .then(data => { if (actual === consulta) marcar(Boolean(data.repetida)); })
                .catch(() => { if (actual === consulta) marcar(false); });  // el servidor igualmente valida al enviar
        }, 400);
    }

    [nombre, fecha].forEach(el => el.addEventListener('input', comprobar));
    [especie, fecha].forEach(el => el.addEventListener('change', comprobar));
});
