document.addEventListener('DOMContentLoaded', function () {
    const campo = document.getElementById('patologia-catalogo');
    if (!campo) return;

    const lista = document.getElementById('resultados-patologias');
    const estado = document.getElementById('estado-patologias');
    const nombres = [...new Set(Array.from(campo.list.options, opcion => opcion.value))];
    const formulario = campo.form;
    const boton = formulario.querySelector('button[type="submit"]');
    const mensajeConfirmacion = formulario.dataset.confirmar;
    const nombreComparable = texto => texto.trim().replace(/\s+/g, ' ').toLocaleLowerCase('es-CL');
    const normalizar = texto => nombreComparable(texto).normalize('NFD').replace(/\p{M}/gu, '');
    const nombresExactos = new Set(nombres.map(nombreComparable));
    let coincidencias = [];
    let indiceActivo = -1;

    campo.removeAttribute('list');
    campo.setAttribute('role', 'combobox');
    campo.setAttribute('aria-autocomplete', 'list');
    campo.setAttribute('aria-controls', lista.id);
    campo.setAttribute('aria-expanded', 'false');

    function marcar(indice) {
        indiceActivo = indice;
        const opciones = lista.querySelectorAll('[role="option"]');
        opciones.forEach((opcion, posicion) => {
            const activa = posicion === indice;
            opcion.classList.toggle('active', activa);
            opcion.setAttribute('aria-selected', String(activa));
        });
        if (indice >= 0) {
            campo.setAttribute('aria-activedescendant', opciones[indice].id);
            opciones[indice].scrollIntoView({block: 'nearest'});
        } else {
            campo.removeAttribute('aria-activedescendant');
        }
    }

    function cerrar() {
        marcar(-1);
        lista.classList.remove('show');
        campo.setAttribute('aria-expanded', 'false');
    }

    function actualizarAccion() {
        const nombre = nombreComparable(campo.value);
        if (nombre && !nombresExactos.has(nombre)) {
            boton.textContent = 'Revisar nueva patología';
            delete formulario.dataset.confirmar;
        } else {
            boton.textContent = 'Agregar diagnóstico';
            formulario.dataset.confirmar = mensajeConfirmacion;
        }
    }

    function buscar() {
        actualizarAccion();
        const consulta = normalizar(campo.value.trim());
        coincidencias = nombres.filter(nombre => normalizar(nombre).includes(consulta));
        const opciones = coincidencias.map((nombre, indice) => {
            const opcion = document.createElement('li');
            opcion.className = 'dropdown-item text-wrap';
            opcion.id = `sugerencia-patologia-${indice}`;
            opcion.dataset.indice = indice;
            opcion.setAttribute('role', 'option');
            opcion.textContent = nombre;
            return opcion;
        });
        lista.replaceChildren(...opciones);
        marcar(-1);
        if (!opciones.length) {
            cerrar();
            estado.classList.remove('visually-hidden');
            estado.classList.add('small', 'text-muted', 'd-block', 'mt-1');
            estado.textContent = 'Sin coincidencias. Puedes crear la patología.';
            return;
        }
        estado.classList.add('visually-hidden');
        estado.textContent = `${opciones.length} ${opciones.length === 1 ? 'coincidencia' : 'coincidencias'}.`;
        lista.classList.add('show');
        campo.setAttribute('aria-expanded', 'true');
    }

    function seleccionar(indice) {
        campo.value = coincidencias[indice];
        actualizarAccion();
        estado.textContent = `${campo.value} seleccionada.`;
        cerrar();
    }

    campo.addEventListener('input', buscar);
    campo.addEventListener('click', buscar);
    campo.addEventListener('blur', cerrar);
    lista.addEventListener('pointerdown', evento => evento.preventDefault());
    lista.addEventListener('click', function (evento) {
        const opcion = evento.target.closest('[role="option"]');
        if (opcion) seleccionar(Number(opcion.dataset.indice));
    });

    campo.addEventListener('keydown', function (evento) {
        if (evento.isComposing) return;
        const abierta = lista.classList.contains('show');
        if (evento.key === 'ArrowDown' || evento.key === 'ArrowUp') {
            evento.preventDefault();
            if (!abierta) buscar();
            if (!coincidencias.length) return;
            if (evento.key === 'ArrowDown') {
                marcar(Math.min(indiceActivo + 1, coincidencias.length - 1));
            } else {
                marcar(indiceActivo < 0 ? coincidencias.length - 1 : Math.max(0, indiceActivo - 1));
            }
        } else if (evento.key === 'Enter' && abierta && indiceActivo >= 0) {
            evento.preventDefault();
            seleccionar(indiceActivo);
        } else if (evento.key === 'Escape' && abierta) {
            evento.preventDefault();
            cerrar();
        }
    });
});
