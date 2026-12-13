// Lista solo las horas libres del profesional elegido para la fecha seleccionada, así el cliente no tiene que
// adivinar su horario ni los bloques ya tomados. El servidor vuelve a validar la reserva al enviar el formulario.
(function () {
    const campos = {
        sucursal: document.getElementById('selector-sucursal'),
        servicio: document.getElementById('selector-servicio'),
        profesional: document.getElementById('selector-profesional'),
        dia: document.getElementById('campo-dia'),
        hora: document.getElementById('campo-hora'),
    };
    const ayuda = document.getElementById('horas-ayuda');
    if (Object.values(campos).some(c => !c) || !ayuda) return;

    const DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'];
    let controlador = null;

    function reiniciar(mensaje) {
        if (controlador) controlador.abort();
        campos.hora.innerHTML = '';
        campos.hora.add(new Option(mensaje, ''));
        campos.hora.disabled = true;
        ayuda.textContent = '';
    }

    function nombresDeDias(numeros) {
        return numeros.map(n => DIAS[n]).join(', ');
    }

    async function cargar() {
        const { sucursal, servicio, profesional, dia } = campos;
        if (!sucursal.value || !servicio.value || !profesional.value || !dia.value) {
            reiniciar('Primero elige profesional y fecha…');
            return;
        }
        reiniciar('Buscando horas…');
        controlador = new AbortController();
        const parametros = new URLSearchParams({
            profesional_id: profesional.value, sucursal_id: sucursal.value,
            servicio_id: servicio.value, dia: dia.value,
        });
        try {
            const respuesta = await fetch(`/api/horas-disponibles/?${parametros}`, { signal: controlador.signal });
            if (!respuesta.ok) throw new Error('HTTP ' + respuesta.status);
            const datos = await respuesta.json();
            campos.hora.innerHTML = '';
            if (datos.horas.length) {
                campos.hora.add(new Option('Seleccionar', ''));
                datos.horas.forEach(h => campos.hora.add(new Option(h, h)));
                campos.hora.disabled = false;
                ayuda.textContent = `${datos.horas.length} horas disponibles.`;
            } else {
                campos.hora.add(new Option('Sin horas disponibles', ''));
                const atiende = datos.dias_atencion.length ? ` Atiende: ${nombresDeDias(datos.dias_atencion)}.` : '';
                ayuda.textContent = `No quedan horas libres ese día.${atiende} Prueba con otra fecha.`;
            }
        } catch (error) {
            if (error.name === 'AbortError') return;
            reiniciar('No se pudieron cargar las horas');
            ayuda.textContent = 'No se pudieron cargar las horas. Recarga la página e inténtalo de nuevo.';
        }
        campos.hora.dispatchEvent(new Event('change'));
    }

    ['sucursal', 'servicio'].forEach(nombre => campos[nombre].addEventListener('change', () => reiniciar('Primero elige profesional y fecha…')));
    campos.profesional.addEventListener('change', cargar);
    campos.dia.addEventListener('change', cargar);
})();
