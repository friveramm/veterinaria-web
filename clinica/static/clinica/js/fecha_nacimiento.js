// Avisa en tiempo real si la fecha de nacimiento es posterior a hoy, sin esperar a enviar el formulario.
document.addEventListener('DOMContentLoaded', function () {
    const input = document.getElementById('campo-fec-nac');
    const feedback = document.getElementById('fec-nac-feedback');
    if (!input || !feedback) return;

    const MENSAJE = 'La fecha de nacimiento no puede ser posterior a hoy.';

    // Fecha de hoy en la zona horaria del navegador, con formato AAAA-MM-DD (comparable como texto)
    function hoyISO() {
        const d = new Date();
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    }

    function validar() {
        const futura = input.value !== '' && input.value > hoyISO();
        input.classList.toggle('is-invalid', futura);
        input.setCustomValidity(futura ? MENSAJE : '');  // también bloquea el envío con el aviso nativo
        feedback.textContent = futura ? MENSAJE : '';
        input.setAttribute('aria-invalid', futura ? 'true' : 'false');
    }

    input.addEventListener('input', validar);
    input.addEventListener('change', validar);
    validar();
});
