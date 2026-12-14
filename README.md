# Mi Veterinaria - ERP & CRM Clínico

![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Bootstrap](https://img.shields.io/badge/Bootstrap-563D7C?style=for-the-badge&logo=bootstrap&logoColor=white)

Mi Veterinaria es un ERP y CRM para centros veterinarios. La plataforma reúne el agendamiento de citas, las fichas clínicas y el seguimiento de la operación.

## Funcionalidades

| Área | Funcionalidades |
|---|---|
| Portal público | Portada con catálogo paginado de servicios, reseñas y acceso al registro de clientes. |
| Clientes | Registro de mascotas, fichas de solo lectura, historial de atenciones, reserva en horarios disponibles y cancelación de citas propias futuras sin atender. |
| Veterinarios | Agenda diaria, búsqueda de pacientes por RUT del dueño, registro de atenciones y consulta del expediente clínico, con fechas de registro y retiro de diagnósticos. |
| Jefatura | Panel de recaudación mensual de citas atendidas, recuentos de citas por sucursal y profesional, y gestión de profesionales y sus turnos semanales. |
| Administración de Django | Gestión del catálogo y de la configuración pública, incluida la puntuación y el enlace de Google. |

En **Mis Mascotas**, cada tarjeta muestra el nombre, la especie, la edad calculada, la fecha de nacimiento y los números de ficha y chip cuando están disponibles. Las tarjetas de perros, gatos y mascotas exóticas incluyen un icono junto al nombre. El registro crea la mascota y su ficha en una sola transacción.

## Demostración del sistema

<details>
<summary>Portal público y navegación principal</summary>

La portada muestra el carrusel de mascotas, el catálogo de servicios y las reseñas.

<img width="1080" height="608" alt="index-demo-01" src="https://github.com/user-attachments/assets/0cc9db34-ceb7-4ed1-8bc8-51ea3817773b" />

_GIF pendiente: portada y navegación._

</details>

<details>
<summary>Registro de clientes</summary>

El formulario comprueba la disponibilidad del nombre de usuario, el RUT y el correo durante el registro.

<img width="1080" height="608" alt="creacion-cliente-demo" src="https://github.com/user-attachments/assets/a0f4654b-ece4-4bae-b66f-2146f0c46bdf" />

_GIF pendiente: registro de un cliente._

</details>

<details>
<summary>Registro de mascotas</summary>

El portal permite registrar una mascota y consultar su ficha desde la tarjeta que se agrega a **Mis Mascotas**.

<img width="1080" height="608" alt="crear-mascota-demo" src="https://github.com/user-attachments/assets/07e85ed3-71cb-4da6-9ca1-122024dcf0e2" />

_GIF pendiente: registro de una mascota y consulta de su ficha._

</details>

<details>
<summary>Agendamiento de citas</summary>

El cliente selecciona una mascota, una sucursal, un servicio, un profesional y una hora disponible. La cita confirmada aparece en **Próximas Citas**.

<img width="1080" height="608" alt="agendar-demo" src="https://github.com/user-attachments/assets/a3d7c412-941c-402c-8d0c-45d4070e3cf2" />

_GIF pendiente: reserva de una cita._

</details>

<details>
<summary>Intranet de veterinarios</summary>

La intranet muestra la agenda diaria y permite buscar pacientes, registrar atenciones y consultar el expediente clínico.

<img width="1080" height="608" alt="vista-vet-demo" src="https://github.com/user-attachments/assets/e2ef63a3-2bef-4111-9274-a7c72e60ba98" />

_GIF pendiente: agenda y expediente clínico._

</details>

<details>
<summary>Panel de jefatura y catálogo público</summary>

El panel de jefatura muestra la recaudación mensual y los recuentos de citas. Los servicios se administran en Django y se consultan en el catálogo de la portada.

<img width="1080" height="608" alt="dashboard-admin-demo" src="https://github.com/user-attachments/assets/6fa21fe0-1ee6-44c8-af05-b2944cae961b" />

_GIF pendiente: panel de jefatura y alta de un servicio en la administración._

<img width="1080" height="608" alt="index-demo-02" src="https://github.com/user-attachments/assets/0743b851-bbe1-4522-8551-93bc1ca9b8db" />

_GIF pendiente: servicio publicado en el catálogo de la portada._

</details>

## Tecnologías

- **Backend:** Python 3.12 o superior dentro de las versiones compatibles con Django 6.0.11. La integración continua usa Python 3.14.
- **Base de datos:** PostgreSQL mediante `psycopg2-binary`. Las pruebas locales usan SQLite en memoria de forma predeterminada.
- **Interfaz:** plantillas Django, HTML, CSS, Bootstrap 5 y JavaScript sin frameworks.
- **Integraciones:** The Cat API y Dog CEO API proporcionan imágenes para el carrusel de la portada.

## Instalación y Despliegue Local

La instalación local requiere Git, Python y una instancia de PostgreSQL.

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

La configuración conecta con la base `veterinaria_db` en `localhost:5432` mediante el usuario `postgres`. La base debe existir antes de aplicar las migraciones.

El archivo `.env` se crea a partir de `.env.example`. Requiere una `SECRET_KEY` propia y la contraseña de PostgreSQL en `DB_PASSWORD`. El ejemplo habilita `DEBUG=True` y limita `ALLOWED_HOSTS` a `localhost,127.0.0.1` para desarrollo local.

El repositorio incluye las migraciones. Se aplican con:

```bash
python manage.py migrate
```

### 5. Configurar secuencia nativa de PostgreSQL

La numeración de fichas requiere una secuencia que se crea una vez en la base `veterinaria_db`. La instrucción se ejecuta en una sesión de PostgreSQL conectada a esa base:

```sql
CREATE SEQUENCE IF NOT EXISTS clinica_ficha_n_ficha_seq START WITH 1;
```

### 6. Cargar los datos de demostración (opcional)

Las fixtures permiten recorrer el sistema con datos ficticios. La carga se realiza únicamente en una base de desarrollo vacía, ya que los identificadores fijos pueden sobrescribir registros existentes.

```bash
python manage.py loaddata catalogo_inicial horarios demo_clinico
```

Incluyen el catálogo (8 servicios, sucursal y cargos), 2 veterinarios con sus horarios, 4 clientes con 5 mascotas y sus fichas, 8 citas (6 pasadas ya atendidas y 2 futuras), 5 evaluaciones y la configuración de la portada (puntuación y enlace de Google, editables desde `/admin/`). El expediente de Luna incluye ejemplos ficticios de una patología activa y otra retirada, con sus fechas.

Todos los usuarios de demostración comparten la contraseña `DemoClinica2026` (de uso exclusivo en desarrollo):

| Usuario | Rol |
|---|---|
| `dr_carlos`, `dr_maría` | Veterinarios |
| `diego_cliente`, `camila_cliente`, `tomas_cliente`, `valentina_cliente` | Clientes |

### 7. Crear la cuenta de jefatura

La cuenta de jefatura se crea como superusuario con credenciales propias del entorno:

```bash
python manage.py createsuperuser
```

### 8. Ejecutar el servidor

```bash
python manage.py runserver
```

El servidor local publica la portada en:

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

Las vistas leen datos a través de los repositorios y delegan las reglas de negocio y las escrituras a los servicios. Los repositorios consultan los modelos. Una prueba de arquitectura comprueba que las vistas no usan el ORM directamente.

## Seguridad

- Control de acceso por rol en cada vista y en las APIs, con datos filtrados por el usuario autorizado.
- Límite de intentos por IP en el login, el registro y la API pública de validación (respuesta 429).
- `DEBUG` desactivado por defecto, cookies seguras fuera de desarrollo, errores sin detalles internos y correlativos protegidos contra reservas simultáneas.
- Integración continua (`.github/workflows/ci.yml`): pruebas, chequeos de Django y auditoría de dependencias con `pip-audit`.

## Pruebas

La suite principal usa SQLite en memoria y se ejecuta sin PostgreSQL ni credenciales de base de datos:

```bash
python manage.py test clinica --settings=config.settings_test
```

Las pruebas de concurrencia de correlativos se omiten en SQLite. Para ejecutarlas en PostgreSQL, la base de pruebas debe heredar la secuencia de fichas de `template1`. La integración continua también ejecuta los chequeos de Django, comprueba que no falten migraciones y audita las dependencias.

---

## Créditos y Atribuciones

* Icono de pestaña (Favicon): <a href="https://www.flaticon.es/iconos-gratis/gato" target="_blank" title="gato iconos">Gato iconos creados por smalllikeart - Flaticon</a>

* <a href="https://www.flaticon.com/free-icons/dog" title="dog icons">Dog icons created by PLANBSTUDIO - Flaticon</a>
* <a href="https://www.flaticon.com/free-icons/kitty" title="kitty icons">Kitty icons created by Boris farias - Flaticon</a>
* <a href="https://www.flaticon.com/free-icons/parrot" title="parrot icons">Parrot icons created by Mihimihi - Flaticon</a>
