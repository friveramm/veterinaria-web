# Mi Veterinaria - ERP & CRM Clínico

![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Bootstrap](https://img.shields.io/badge/Bootstrap-563D7C?style=for-the-badge&logo=bootstrap&logoColor=white)

Plataforma Full Stack desarrollada para la administración integral de centros veterinarios. El sistema digitaliza el agendamiento de citas, el historial clínico de pacientes y las analíticas de negocio, garantizando la integridad de los datos mediante transacciones atómicas en bases de datos relacionales.

---

## Características Técnicas Destacadas

* **Arquitectura de Roles (RBAC):** Vistas y permisos estrictamente separados para Clientes, Veterinarios y Jefatura.
* **Seguridad Transaccional:** Prevención de *Race Conditions* en la generación de Fichas Clínicas utilizando `transaction.atomic()` y secuencias nativas de PostgreSQL.
* **Búsqueda AJAX en Tiempo Real:** Motor de autocompletado y validación de usuarios implementado con JavaScript (*Debouncing*) y la Fetch API para optimizar las consultas al servidor.
* **Algoritmo de Validación:** Integración del algoritmo Módulo 11 en Frontend y Backend para validar la autenticidad de los RUT chilenos.
* **Cálculo Dinámico (Propiedades):** Eliminación de redundancia de datos calculando la edad de los pacientes en tiempo real (años y meses) mediante propiedades `@property` en el ORM.

---

## Demostración del Sistema

<details>
<summary><b>Ver Demo: Portal Público y Navegación Principal</b></summary>
<br>

Exhibición de la página de inicio, carrusel automatizado con consumo asíncrono de APIs externas (The Cat API / Dog CEO API) y navegación responsiva.

<img width="1080" height="608" alt="index-demo-01" src="https://github.com/user-attachments/assets/0cc9db34-ceb7-4ed1-8bc8-51ea3817773b" />

</details>

<details>
<summary><b>Ver Demo: Registro de Clientes Nuevos</b></summary>
<br>

Formulario de registro con validación asíncrona mediante JavaScript (Debouncing) y Fetch API para comprobar disponibilidad de RUT, correo y nombre de usuario en tiempo real.

<img width="1080" height="608" alt="creacion-cliente-demo" src="https://github.com/user-attachments/assets/a0f4654b-ece4-4bae-b66f-2146f0c46bdf" />

</details>

<details>
<summary><b>Ver Demo: Registro de Mascotas</b></summary>
<br>

Módulo de autogestión donde el cliente puede dar de alta a sus mascotas. El sistema calcula la edad exacta dinámicamente en el backend mediante propiedades del ORM.

<img width="1080" height="608" alt="crear-mascota-demo" src="https://github.com/user-attachments/assets/07e85ed3-71cb-4da6-9ca1-122024dcf0e2" />
</details>

<details>
<summary><b>Ver Demo: Proceso de Agendamiento de Citas</b></summary>
<br>

Flujo completo para reservar una atención médica en línea, seleccionando sucursales, servicios y profesionales disponibles según bloques de tiempo regulados.

<img width="1080" height="608" alt="agendar-demo" src="https://github.com/user-attachments/assets/a3d7c412-941c-402c-8d0c-45d4070e3cf2" />
</details>

<details>
<summary><b>Ver Demo: Intranet Médica (Vista Veterinario)</b></summary>
<br>

Panel privado del cuerpo médico. Incluye la agenda diaria, buscador predictivo de pacientes por RUT y acceso al historial clínico cronológico (Línea de tiempo).

<img width="1080" height="608" alt="vista-vet-demo" src="https://github.com/user-attachments/assets/e2ef63a3-2bef-4111-9274-a7c72e60ba98" />

</details>

<details>
<summary><b>Ver Demo: Dashboard Analítico de Administración (Jefatura) y Catálogo en Vivo</b></summary>
<br>

Muestra el panel gerencial con métricas financieras operativas (`Sum`, `Count`, `Avg`) y el flujo dinámico de actualización de la plataforma:

#### Paso A: Gestión en Intranet Administrativa
Creación y alta de un nuevo servicio médico desde el panel privado de Jefatura.

<img width="1080" height="608" alt="dashboard-admin-demo" src="https://github.com/user-attachments/assets/6fa21fe0-1ee6-44c8-af05-b2944cae961b" />

#### Paso B: Reflejo Inmediato en Portal Público
Actualización en tiempo real del catálogo clínico en la página principal, demostrando la persistencia de datos y la renderización dinámica del ORM.

<img width="1080" height="608" alt="index-demo-02" src="https://github.com/user-attachments/assets/0743b851-bbe1-4522-8551-93bc1ca9b8db" />

</details>

---

## Tecnologías Utilizadas

* **Backend:** Python 3, Django (Arquitectura MVT)
* **Base de Datos:** PostgreSQL
* **Frontend:** HTML5, CSS3, Bootstrap 5, JavaScript Vanilla (ES6+)
* **Integraciones:** The Cat API & Dog CEO API (Consumo asíncrono frontend)

---

## Instalación y Despliegue Local

Sigue estos pasos para ejecutar el proyecto en tu entorno local:

### 1. Clonar el repositorio

```bash
git clone https://github.com/friveramm/veterinaria_web.git
cd veterinaria_web
```

### 2. Crear y activar el entorno virtual

```bash
python3 -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar la base de datos

Asegúrate de tener PostgreSQL ejecutándose localmente y crea la base de datos `veterinaria_db`. Copia `.env.example` a `.env` y completa los valores (`SECRET_KEY`, `DB_PASSWORD`). Para desarrollo local agrega `DEBUG=True` y `ALLOWED_HOSTS=localhost,127.0.0.1`; sin ellos el proyecto arranca en modo seguro de producción (`DEBUG=False`).

Luego aplica las migraciones:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Configurar secuencia nativa de PostgreSQL

Abre la consola de PostgreSQL y ejecuta la siguiente instrucción SQL para habilitar la numeración segura de fichas:

```sql
CREATE SEQUENCE IF NOT EXISTS clinica_ficha_n_ficha_seq START WITH 1;
```

### 6. Cargar los datos de demostración (opcional)

Para probar todo el sistema de punta a punta sin crear registros a mano, carga las fixtures. Hazlo solo en una base de datos vacía: usan identificadores fijos y sobrescribirían registros existentes.

```bash
python manage.py loaddata catalogo_inicial horarios demo_clinico
```

Incluyen el catálogo (8 servicios, sucursal y cargos), 2 veterinarios con sus horarios, 4 clientes con 5 mascotas y sus fichas, 8 citas (6 pasadas ya atendidas y 2 futuras), 5 evaluaciones y la configuración de la portada (puntuación y enlace de Google, editables desde `/admin/`). El expediente de Luna incluye ejemplos ficticios de una patología activa y otra retirada, con sus fechas.

Todos los usuarios de demostración comparten la contraseña `DemoClinica2026` (solo para desarrollo; no cargues estas fixtures en producción):

| Usuario | Rol |
|---|---|
| `dr_carlos`, `dr_maría` | Veterinarios |
| `diego_cliente`, `camila_cliente`, `tomas_cliente`, `valentina_cliente` | Clientes |

### 7. Crear la cuenta de jefatura

La cuenta de jefatura es un superusuario y se crea con tus propias credenciales (nunca se incluye en el repositorio):

```bash
python manage.py createsuperuser
```

### 8. Ejecutar el servidor

```bash
python manage.py runserver
```

Una vez iniciado el servidor, podrás acceder a la aplicación desde:

```text
http://127.0.0.1:8000/Inicio
```

La raíz (`/`) redirige a la portada.

---

## Estructura del Proyecto

Monolito modular en tres capas, con una sola aplicación Django:

```text
Presentación   templates/ + static/ (JS, CSS)  ->  views/
Lógica         services/   reglas de negocio y escrituras
Datos          repositories/ consultas  ->  models/  ->  PostgreSQL
```

```text
clinica/
├── views/         # Petición y respuesta, por rol: publico, clientes, veterinario, jefatura, api
├── services/      # Reglas de negocio (registro, agendamiento, atención, profesionales, etc.)
├── repositories/  # Consultas de lectura reutilizables
├── models/        # Modelos por dominio
├── utils/         # Funciones puras (RUT, nombres)
├── decorators.py  # Control de acceso por rol y límite de peticiones
├── templates/     # Plantillas base por rol y pantallas
├── static/        # CSS y JavaScript por pantalla (más rut.js y montos.js compartidos)
└── tests/         # Pruebas, incluida la que verifica las dependencias entre capas
```

Cada capa solo importa de la siguiente, y una prueba automática lo verifica. Las vistas no consultan la base de datos directamente: piden los datos a `repositories/` y delegan las reglas en `services/`.

## Seguridad

- Control de acceso por rol en cada vista y en las APIs, con datos filtrados por el usuario autorizado.
- Límite de intentos por IP en el login, el registro y la API pública de validación (respuesta 429).
- `DEBUG` desactivado por defecto, cookies seguras fuera de desarrollo, errores sin detalles internos y correlativos protegidos contra reservas simultáneas.
- Integración continua (`.github/workflows/ci.yml`): pruebas, chequeos de Django y auditoría de dependencias con `pip-audit`.

## Pruebas

Las pruebas usan SQLite en memoria, por lo que no requieren PostgreSQL ni variables de entorno:

```bash
python manage.py test clinica --settings=config.settings_test
```

---

## Créditos y Atribuciones

* Icono de pestaña (Favicon): <a href="https://www.flaticon.es/iconos-gratis/gato" target="_blank" title="gato iconos">Gato iconos creados por smalllikeart - Flaticon</a>
