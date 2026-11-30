# Sistema Municipal de Permisos de Circulación — Ilustre Municipalidad de Linares

**Evaluación Sumativa 3 (40%) — Programación Front-End**  
**Carrera:** Ingeniería de Ejecución en Informática — Universidad Católica del Maule (UCM)  
**Docente:** Pablo Vilches Valenzuela  
**Integrantes:** Diego Abdías Saldaña Fuentes y Benjamín [Apellido]  
**Fecha de entrega:** 30 de noviembre de 2026  

---

## 1. Descripción y continuidad con Evaluación 2

Esta solución amplía el portal municipal de la **Ilustre Municipalidad de Linares** desarrollado en la Evaluación 2, migrando completamente la persistencia desde `localStorage` hacia una arquitectura real compuesta por:

* **Frontend Web:** Angular 21 + Bootstrap 5.3 + Reactive Forms (diseño institucional limpio de Linares).
* **Backend API REST:** FastAPI + Pydantic v2 + SQLAlchemy 2.0 + autenticación JWT (`Bearer`) + generación real de comprobantes en PDF (`ReportLab`).
* **Base de Datos Relacional:** PostgreSQL 16 en contenedor Docker (`permisos_linares`) con 9 tablas relacionadas e integridad referencial.
* **Frontend Móvil:** Ionic Angular conectado a la misma API REST para consulta de vehículos, permisos, saldos, pagos y comprobantes.

---

## 2. Estructura del proyecto

```text
LinaresPermisoCirculacionUCM/
├── backend/                     # API REST FastAPI, ORM SQLAlchemy, PostgreSQL y PDF
│   ├── app/
│   │   ├── database.py          # Conexión PostgreSQL (DATABASE_URL)
│   │   ├── models.py            # 9 modelos ORM relacionales
│   │   ├── schemas.py           # Esquemas de validación Pydantic v2
│   │   ├── security.py          # Hashing de contraseñas y JWT
│   │   ├── seed.py              # Carga inicial de datos de prueba
│   │   ├── pdf_generator.py     # Generador de boletas PDF (ReportLab)
│   │   └── main.py              # Endpoints FastAPI y CORS
│   ├── docker-compose.yml       # Contenedor PostgreSQL 16 + volumen persistente
│   ├── requirements.txt         # Dependencias Python
│   └── .env                     # Variable DATABASE_URL (no subir secretos reales)
├── src/                         # Frontend Web Angular 21 (Portal Municipalidad de Linares)
│   └── app/
│       ├── components/          # navbar, footer, loading-overlay, alert-banner
│       ├── guards/              # auth-guard (protección de rutas privadas)
│       ├── models/              # Interfaces TypeScript (permiso.ts)
│       ├── pages/               # inicio, login, consulta, pago, comprobante, historial, admin-tarifas
│       └── services/            # auth, permiso, log, loading, alert
├── frontend-mobile/             # App móvil Ionic Angular conectada a la misma API
├── evidencias/                  # Capturas de pantalla de pruebas mínimas
└── README.md
```

---

## 3. Requisitos previos

* **Docker Desktop** (para levantar PostgreSQL 16).
* **Python 3.11+** (para FastAPI).
* **Node.js 20+** y **Angular CLI / Ionic CLI** (para Web y Móvil).

---

## 4. Instalación y ejecución paso a paso

### Paso 1: Configurar variables de entorno del Backend

Dentro de la carpeta `backend/`, crear el archivo `.env` con el siguiente contenido de desarrollo:

```env
DATABASE_URL=postgresql+psycopg2://linares_user:linares_password@localhost:5432/permisos_linares
```

### Paso 2: Levantar la base de datos PostgreSQL (Docker)

```bash
cd backend
docker compose up -d
```

*(Verificar con `docker ps` que el contenedor `linares_postgres` esté en estado `Up` exponiendo `0.0.0.0:5432->5432/tcp`.)*

### Paso 3: Instalar dependencias, poblar datos iniciales y levantar FastAPI

```bash
python -m venv venv
# En Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# En Linux/macOS:
# source venv/bin/activate

pip install -r requirements.txt

# Crear las 9 tablas y cargar datos iniciales de Linares (seed.py):
python -c "from app.database import engine, Base, SessionLocal; import app.models; from app.seed import run_seed; Base.metadata.create_all(bind=engine); db = SessionLocal(); run_seed(db); db.close(); print('BD lista')"

# Iniciar servidor API en el puerto 8000:
uvicorn app.main:app --reload --port 8000
```

* **Swagger UI (documentación interactiva):** `http://127.0.0.1:8000/docs`
* **Verificación de salud:** `http://127.0.0.1:8000/health`

### Paso 4: Levantar el Frontend Web (Angular)

En una **segunda terminal**, desde la raíz del proyecto:

```bash
npm install
npm start
```

Abrir en el navegador: **`http://localhost:4200`**

### Paso 5: Levantar la App Móvil (Ionic Angular)

En una **tercera terminal**, dentro de `frontend-mobile/`:

```bash
cd frontend-mobile
npm install
ionic serve
```

Abrir en el navegador: **`http://localhost:8100`**

---

## 5. Usuarios de prueba y datos precargados (`seed.py`)

El sistema inicia con datos ficticios reales persistidos en PostgreSQL para la **Ilustre Municipalidad de Linares**:

| Rol | Nombre | Correo / RUT (identificador) | Contraseña | Vehículos precargados |
| :--- | :--- | :--- | :--- | :--- |
| `admin` | Administrador Municipal Linares | `admin@linares.cl` / `11111111-1` | `Admin1234!` | Acceso a todos los clientes, vehículos, tarifas, cargos y reset |
| `cliente` | Juan Pérez | `juan.perez@correo.cl` / `12345678-9` | `Cliente1234!` | `ABCD12` (Toyota Yaris 2020 — `PENDIENTE`) y `EFGH34` (Hyundai Tucson 2022 — `PENDIENTE`) |
| `cliente` | María Gómez | `maria.gomez@correo.cl` / `98765432-1` | `Cliente1234!` | `XYZW99` (Chevrolet Sail 2022 — `PAGADO`, folio `LIN-2026-00001`) |

**Tarifas 2026 precargadas:** Automóvil (`$65.000`), Camioneta (`$85.000`), SUV (`$95.000`) y Motocicleta (`$32.000`).  
**Cargos adicionales precargados:** Derecho emisión sello verde (`$3.500` fijo) y Aporte fondo común municipal (`5%`).

---

## 6. Endpoints de la API REST (`http://127.0.0.1:8000`)

| Método | Ruta | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Público | Verifica estado operativo del servicio (usado por `LogService`). |
| `POST` | `/auth/register` | Público | Registra un nuevo cliente y emite token JWT. |
| `POST` | `/auth/login` | Público | Autentica por RUT o correo (`identificador` + `password`) y retorna `access_token`. |
| `GET` | `/auth/me` | Bearer | Retorna perfil del usuario autenticado. |
| `GET` | `/municipalidad` | Público | Datos institucionales de la Ilustre Municipalidad de Linares. |
| `GET` / `POST` | `/tarifas` | Público / Admin | Consulta (`?periodo=2026`) y creación de tarifas base por tipo de vehículo. |
| `GET` / `POST` | `/cargos` | Público / Admin | Consulta y creación de cargos adicionales (`MONTO` o `PORCENTAJE`). |
| `GET` / `POST` | `/vehiculos` | Bearer | Lista vehículos del cliente (o todos si es `admin`) y permite registrar vehículos. |
| `GET` | `/vehiculos/patente/{patente}` | Bearer | Búsqueda directa por patente normalizada. |
| `POST` | `/cotizar` | Bearer | Calcula desglose por vehículo, total y cuotas (`TOTAL` o `CUOTAS`) en backend. |
| `GET` / `POST` | `/compras` | Bearer | Lista historial de compras y registra nueva compra transaccional con copia histórica. |
| `GET` | `/compras/{compra_id}` | Bearer | Detalle completo de una compra, sus cuotas y comprobantes. |
| `POST` | `/compras/{compra_id}/pagar-cuota` | Bearer | Paga la cuota 2 pendiente (`{"numero_cuota": 2}`), salda la compra y emite boleta. |
| `GET` | `/comprobantes/{comprobante_id}/pdf` | Bearer | Genera y descarga la boleta oficial en formato `application/pdf` desde la BD. |
| `GET` | `/admin/clientes` | Admin | Lista los clientes registrados en la BD. |
| `POST` | `/admin/seed-reset` | Admin | Restaura los datos iniciales de prueba (`{"force_reset": true}`). |

---

## 7. Servicios reutilizables obligatorios y validaciones

* **`LogService` (`src/app/services/log.ts`):** registra fecha/hora, nivel (`INFO`, `WARN`, `ERROR`), operación y contexto en login, prueba `/health`, consultas, cotizaciones, pagos, cuotas y descarga de PDF sin exponer contraseñas ni tokens.
* **`LoadingService` (`src/app/services/loading.ts`) + `LoadingOverlay`:** muestra spinner bloqueante en todas las solicitudes asíncronas y se cierra siempre tanto en éxito como en error para evitar dobles clics.
* **`AlertService` (`src/app/services/alert.ts`) + `AlertBanner`:** centraliza notificaciones de éxito, error, advertencia e información en toda la aplicación.
* **Reactive Forms:** implementados en Login, Consulta/Búsqueda, Confirmación de Pago y Mantenedor de Tarifas y Cargos con validaciones y mensajes claros.

---

## 8. Guía paso a paso para probar los casos mínimos exigidos

1. **Conexión API, logs y alertas (éxito y error):**
   * En la pantalla de Inicio (`http://localhost:4200`), abrir consola (`F12`) y presionar **Probar API** → verificar spinner, alerta verde y log `[INFO] (HEALTH)`.
   * En **Iniciar Sesión**, ingresar una clave incorrecta → verificar alerta roja (`401`) y log `[ERROR] (LOGIN)`.
2. **Clientes 1:N y administración de tarifas/cargos:**
   * Iniciar sesión como `admin@linares.cl` / `Admin1234!`.
   * Abrir **Admin Tarifas** para verificar las tarifas/cargos persistidos en PostgreSQL y crear una tarifa o cargo nuevo.
   * En **Permiso de Circulación**, usar el filtro de clientes para ver los vehículos asociados a cada cliente (Juan Pérez posee 2 vehículos).
3. **Compra multivehículo en 2 cuotas, pago de cuota 2 y PDF:**
   * Iniciar sesión como **Juan Pérez** (`juan.perez@correo.cl` / `Cliente1234!`).
   * Seleccionar ambos vehículos (`ABCD12` y `EFGH34`), elegir **En 2 Cuotas (50% / 50%)** y presionar **Cotizar**.
   * Confirmar pago → se genera la compra en estado `PARCIALMENTE_PAGADO`, Cuota 1 pagada, Cuota 2 pendiente y boleta descargable en **PDF**.
   * Ir a **Historial y Cuotas**, presionar **Pagar Cuota 2** → el saldo pasa a `$0`, el estado cambia a `PAGADO` y se emite el segundo comprobante **PDF**.
   * Recargar el navegador (`F5`) para confirmar persistencia real en PostgreSQL.
4. **Compra con pago total y rechazo de duplicados:**
   * Desde **Admin Tarifas**, usar **Reiniciar Datos de Prueba** (o probar con otro vehículo) y ejecutar una compra en modalidad **Pago Total** verificando saldo `$0` y descarga de **PDF**.
   * Iniciar sesión como **María Gómez** (`maria.gomez@correo.cl` / `Cliente1234!`): comprobar que `XYZW99` figura `PAGADO` y bloqueado para evitar cobro duplicado, y descargar su comprobante `LIN-2026-00001`.
5. **Continuidad móvil (Ionic Angular):**
   * Iniciar sesión en `http://localhost:8100` con un cliente de prueba y verificar que sus vehículos, permisos, saldos, historial y comprobantes coinciden con la web y la base de datos.

---

## 9. Evidencias

Las capturas demostrativas de cada caso de prueba (login, errores/logs/alertas, clientes 1:N, mantenedor de tarifas, compra multivehículo, pago total, pago cuota 1 y cuota 2, rechazo de duplicados, PDF descargado y app Ionic) se adjuntan en la carpeta `evidencias/`.
