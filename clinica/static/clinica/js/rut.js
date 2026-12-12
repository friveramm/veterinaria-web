// Utilidades de RUT chileno compartidas por las pantallas de registro, profesionales y mascotas.
// Expone el objeto global RutUtil con formatear() y validar().
(function (global) {
    // Da formato visual con puntos y guion (ej: 123456785 -> 12.345.678-5)
    function formatear(rut) {
        let actual = rut.replace(/^0+/, "");
        if (actual != '' && actual.length > 1) {
            let sinPuntos = actual.replace(/\./g, "");
            let actualLimpio = sinPuntos.replace(/-/g, "");
            let inicio = actualLimpio.substring(0, actualLimpio.length - 1);
            let rutPuntos = "";
            let j = 1;
            for (let i = inicio.length - 1; i >= 0; i--) {
                rutPuntos = inicio.charAt(i) + rutPuntos;
                if (j % 3 == 0 && j <= inicio.length - 1) {
                    rutPuntos = "." + rutPuntos;
                }
                j++;
            }
            let dv = actualLimpio.substring(actualLimpio.length - 1);
            return rutPuntos + "-" + dv;
        }
        return rut;
    }

    // Valida el dígito verificador con Módulo 11 (espera el formato con guion)
    function validar(rutCompleto) {
        if (!/^[0-9]+[-|‐]{1}[0-9kK]{1}$/.test(rutCompleto.replace(/\./g, ''))) return false;
        let tmp = rutCompleto.replace(/\./g, '').split('-');
        let digv = tmp[1].toUpperCase();
        let rut = tmp[0];
        if (digv == 'K') digv = 10;
        if (digv == '0') digv = 11;
        let suma = 0;
        let multiplo = 2;
        for (let i = rut.length - 1; i >= 0; i--) {
            suma = suma + rut.charAt(i) * multiplo;
            if (multiplo < 7) multiplo++;
            else multiplo = 2;
        }
        let res = 11 - (suma % 11);
        return res == digv;
    }

    global.RutUtil = { formatear: formatear, validar: validar };
})(window);
