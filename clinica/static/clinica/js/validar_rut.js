document.addEventListener('DOMContentLoaded', function () {
    const inputRut = document.getElementById('input-rut');
    const feedbackRut = document.getElementById('rut-feedback');

    // Verificar que el input exista antes de intentar buscar el form
    if (inputRut) {
        const formProfesional = inputRut.closest('form');

        // Evento que se dispara cada vez que el usuario escribe una letra
        inputRut.addEventListener('input', function (e) {
            // Formatear en vivo
            let rutFormateado = RutUtil.formatear(this.value.toUpperCase().replace(/[^0-9K]/g, ''));
            this.value = rutFormateado;

            // Validar y cambiar colores
            if (rutFormateado.length >= 9) {
                if (RutUtil.validar(rutFormateado)) {
                    this.classList.remove('is-invalid');
                    this.classList.add('is-valid');
                    if (feedbackRut) feedbackRut.classList.add('d-none');
                } else {
                    this.classList.remove('is-valid');
                    this.classList.add('is-invalid');
                    if (feedbackRut) feedbackRut.classList.remove('d-none');
                }
            } else {
                this.classList.remove('is-valid', 'is-invalid');
                if (feedbackRut) feedbackRut.classList.add('d-none');
            }
        });

        // Evitar que el formulario se envíe si el RUT es inválido
        if (formProfesional) {
            formProfesional.addEventListener('submit', function (e) {
                if (inputRut.classList.contains('is-invalid')) {
                    e.preventDefault(); // Detiene el envío
                    inputRut.focus();
                }
            });
        }
    }
});