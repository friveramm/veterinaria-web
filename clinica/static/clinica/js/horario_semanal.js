document.addEventListener('DOMContentLoaded', () => {
    const formulario = document.getElementById('form-semana-laboral');
    if (!formulario) return;

    const dias = [...formulario.querySelectorAll('[data-dia]')];
    const plantilla = document.getElementById('plantilla-bloque-turno');
    const boton = formulario.querySelector('button[type="submit"]');
    const estado = document.getElementById('estado-semana-laboral');
    const aviso = document.getElementById('error-semana-laboral');
    const minimo = Number(formulario.dataset.minimoMinutos);
    let guardando = false;

    const atiende = dia => dia.querySelector('[data-atiende]').checked;
    const bloques = dia => [...dia.querySelectorAll('[data-bloque-turno]')];
    const minutos = hora => {
        const [horas, mins, segundos = 0] = hora.split(':').map(Number);
        return horas * 60 + mins + segundos / 60;
    };
    const datosBloque = bloque => ({
        id: bloque.dataset.turnoId,
        sucursal_id: bloque.querySelector('[data-sucursal]').value,
        hora_inicio: bloque.querySelector('[data-inicio]').value,
        hora_fin: bloque.querySelector('[data-termino]').value,
    });
    const leerSemana = () => dias.map(dia => ({
        dia: Number(dia.dataset.dia), atiende: atiende(dia),
        turnos: atiende(dia) ? bloques(dia).map(datosBloque) : [],
    }));

    const inicial = JSON.stringify(leerSemana());

    function desplegar(dia, abierto) {
        dia.querySelector('[data-horas-dia]').hidden = !abierto;
        const control = dia.querySelector('[data-editar-dia]');
        control.setAttribute('aria-expanded', String(abierto));
        control.textContent = abierto ? 'Ocultar horario' : 'Editar horario';
    }

    function actualizarDia(dia) {
        const trabaja = atiende(dia);
        const turnos = bloques(dia);
        const resumen = [];
        dia.querySelector('[data-editar-dia]').hidden = !trabaja;
        if (!trabaja) desplegar(dia, false);

        for (const bloque of turnos) {
            const inicio = bloque.querySelector('[data-inicio]');
            const fin = bloque.querySelector('[data-termino]');
            const sucursal = bloque.querySelector('[data-sucursal]');
            inicio.disabled = sucursal.disabled = !trabaja;
            fin.disabled = !trabaja || !inicio.value;

            bloque.querySelector('[data-accion-quitar]').hidden = turnos.length <= 1;
            let error = '';
            if (trabaja && inicio.value && fin.value) {
                const desde = minutos(inicio.value);
                const hasta = minutos(fin.value);
                if (desde >= hasta) error = 'El término debe ser posterior al inicio.';
                else if (hasta - desde < minimo) error = `El turno debe durar al menos ${minimo / 60} horas.`;
                else if (turnos.some(otro => {
                    if (otro === bloque) return false;
                    const horario = datosBloque(otro);
                    return horario.hora_inicio && horario.hora_fin &&
                        desde < minutos(horario.hora_fin) && hasta > minutos(horario.hora_inicio);
                })) error = 'Este bloque se superpone con otro turno del mismo día.';

                resumen.push(`${inicio.value.slice(0, 5)}–${fin.value.slice(0, 5)} · ${sucursal.selectedOptions[0]?.textContent || ''}`);
            }
            fin.setCustomValidity(error);
            if (error || fin.classList.contains('is-invalid')) ValidacionFormulario.actualizarCampo(fin);
        }

        dia.querySelector('[data-resumen-dia]').textContent = trabaja
            ? resumen.join(' / ') || 'Falta definir el horario'
            : 'Sin atención';
    }

    function actualizarEstado() {
        const hayCambios = JSON.stringify(leerSemana()) !== inicial;
        boton.disabled = guardando || !hayCambios;
        estado.textContent = hayCambios ? 'Hay cambios de horario sin guardar.' : '';
    }

    for (const dia of dias) actualizarDia(dia);

    formulario.addEventListener('change', evento => {
        const interruptor = evento.target.closest('[data-atiende]');
        if (!interruptor) return;
        const dia = interruptor.closest('[data-dia]');
        desplegar(dia, interruptor.checked);
        actualizarDia(dia);
        actualizarEstado();
    });

    function validarCampo(evento) {
        const campo = evento.target;
        const dia = campo.closest('[data-dia]');
        if (!dia || !campo.closest('[data-bloque-turno]')) return;
        if (campo.matches('[data-inicio]') && !campo.value) {
            campo.closest('[data-bloque-turno]').querySelector('[data-termino]').value = '';
        }
        actualizarDia(dia);
        ValidacionFormulario.actualizarCampo(campo);
        actualizarEstado();
    }

    for (const tipo of ['input', 'change', 'focusout']) formulario.addEventListener(tipo, validarCampo);

    formulario.addEventListener('click', evento => {
        const control = evento.target.closest('[data-editar-dia], [data-agregar-bloque], [data-quitar-bloque]');
        if (!control || guardando) return;
        const dia = control.closest('[data-dia]');
        if (control.matches('[data-editar-dia]')) {
            desplegar(dia, control.getAttribute('aria-expanded') !== 'true');
            return;
        }
        if (control.matches('[data-agregar-bloque]')) {
            const copia = plantilla.content.firstElementChild.cloneNode(true);
            dia.querySelector('[data-bloques]').append(copia);
            copia.querySelector('[data-inicio]').focus({preventScroll: true});
        } else {
            control.closest('[data-bloque-turno]').remove();
            dia.querySelector('[data-agregar-bloque]').focus({preventScroll: true});
        }
        actualizarDia(dia);
        actualizarEstado();
    });

    formulario.addEventListener('submit', async evento => {
        evento.preventDefault();
        if (boton.disabled) return;
        dias.forEach(actualizarDia);
        const invalido = ValidacionFormulario.primerCampoInvalido(formulario);
        if (invalido) {
            desplegar(invalido.closest('[data-dia]'), true);
            invalido.focus();
            invalido.scrollIntoView({block: 'nearest'});
            return;
        }

        const envio = new FormData(formulario);
        envio.set('semana_horaria', JSON.stringify(leerSemana()));
        const controles = [...formulario.elements].filter(control => !control.disabled && control !== boton);
        controles.forEach(control => { control.disabled = true; });
        guardando = true;
        actualizarEstado();
        aviso.hidden = true;
        try {
            const respuesta = await fetch(formulario.action, {method: 'POST', body: envio, credentials: 'same-origin'});
            const resultado = await respuesta.json();
            if (!respuesta.ok || !resultado.guardado) throw new Error(resultado.error);
            const destino = new URL(formulario.dataset.destino, window.location.href);
            if (destino.pathname === window.location.pathname) window.location.reload();
            else window.location.assign(destino);
            return;
        } catch (error) {
            aviso.textContent = error instanceof SyntaxError || !error.message
                ? 'No se pudo guardar el horario. Vuelve a intentarlo.'
                : error.message;
            aviso.hidden = false;
            controles.forEach(control => { control.disabled = false; });
            guardando = false;
            actualizarEstado();
        }
    });
});
