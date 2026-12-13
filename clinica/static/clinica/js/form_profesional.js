document.addEventListener('DOMContentLoaded', function () {
    const formulario = document.getElementById('form-maestro');
    if (!formulario) return;

    const {username, rut, email, primer_nombre: nombre, primer_apellido: apellido, cargo} = formulario.elements;
    const url = formulario.dataset.urlValidacion;
    const cajaServicios = document.getElementById('caja-servicios');
    const seccionServicios = document.getElementById('seccion-especialidades');
    const errorServicios = document.getElementById('error-servicios');
    const servicios = [...cajaServicios.querySelectorAll('input[name="servicios"]')];
    let verificando = false;

    function obligatorioSinEspacios(campo) {
        campo.setCustomValidity(campo.value && !campo.value.trim() ? 'Completa este campo.' : '');
    }

    for (const campo of [nombre, apellido]) {
        campo.addEventListener('input', () => obligatorioSinEspacios(campo));
    }

    function validarCorreo() {
        if (email) email.setCustomValidity(ValidacionFormulario.errorFormatoCorreo(email));
    }

    for (const evento of ['input', 'change', 'focusout']) email?.addEventListener(evento, validarCorreo);

    function validarEspecialidades() {
        const requisitos = !seccionServicios.hidden && servicios.length > 0;
        const faltan = requisitos && !servicios.some(servicio => servicio.checked);
        cajaServicios.classList.toggle('border-danger', faltan);
        errorServicios.hidden = !faltan;
        return !faltan;
    }

    function alternarEspecialidades() {
        const tipo = cargo.selectedOptions[0]?.textContent.toLowerCase() || '';
        seccionServicios.hidden = tipo.includes('recepcionista') || tipo.includes('administrador');
        if (seccionServicios.hidden) servicios.forEach(servicio => { servicio.checked = false; });
    }

    alternarEspecialidades();
    cargo.addEventListener('change', function () {
        alternarEspecialidades();
        validarEspecialidades();
    });
    cajaServicios.addEventListener('change', validarEspecialidades);

    function verificarDuplicados(campo, preparar, campoRespuesta, mensaje) {
        if (!campo) return () => null;
        let espera;
        let consultado;
        let consulta;

        function revisar() {
            clearTimeout(espera);
            const valor = campo.value;
            if (!valor || !campo.validity.valid || !url) return null;
            if (consultado === valor) return consulta;
            consultado = valor;

            const endpoint = new URL(url, window.location.origin);
            endpoint.searchParams.set(campo.name, valor);
            consulta = fetch(endpoint)
                .then(respuesta => respuesta.ok ? respuesta.json() : null)
                .then(resultado => {
                    if (!resultado || campo.value !== valor || consultado !== valor) return;
                    campo.setCustomValidity(resultado[campoRespuesta] ? mensaje : '');
                    ValidacionFormulario.actualizarCampo(campo);
                })
                .catch(() => {})
                .finally(() => {
                    if (consultado === valor) consulta = null;
                });
            return consulta;
        }

        campo.addEventListener('input', function () {
            clearTimeout(espera);
            consultado = null;
            consulta = null;
            preparar(campo);
            espera = setTimeout(revisar, 350);
        });
        campo.addEventListener('focusout', revisar);
        return revisar;
    }

    const verificarUsuario = verificarDuplicados(username, campo => {
        campo.value = campo.value.toLowerCase().replace(/\s+/g, '');
        campo.setCustomValidity('');
    }, 'username_usado', 'Este usuario ya está en uso.');

    const verificarRut = verificarDuplicados(rut, campo => {
        campo.value = RutUtil.formatear(campo.value.toUpperCase().replace(/[^0-9K]/g, ''));
        campo.setCustomValidity(campo.value && !RutUtil.validar(campo.value) ? 'Ingresa un RUT válido.' : '');
    }, 'rut_usado', 'Este RUT ya está registrado.');

    formulario.addEventListener('submit', function (evento) {
        if (verificando) {
            evento.preventDefault();
            return;
        }
        for (const campo of [nombre, apellido]) obligatorioSinEspacios(campo);
        validarCorreo();
        if (rut?.value && !RutUtil.validar(rut.value)) rut.setCustomValidity('Ingresa un RUT válido.');
        const invalido = ValidacionFormulario.primerCampoInvalido(formulario);
        const tieneEspecialidades = validarEspecialidades();
        if (invalido || !tieneEspecialidades) {
            evento.preventDefault();
            (invalido || servicios[0]).focus();
            return;
        }

        const consultas = [verificarUsuario(), verificarRut()].filter(Boolean);
        if (!consultas.length) return;
        evento.preventDefault();
        verificando = true;
        Promise.all(consultas).then(() => {
            verificando = false;
            formulario.requestSubmit();
        });
    });
});
