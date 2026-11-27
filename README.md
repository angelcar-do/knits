# Custom Knits — versión Python

Esta carpeta es una migración inicial del backend de Custom Knits a **Python + Flask + MongoDB Atlas**. Conserva los archivos originales de interfaz (HTML convertido a Jinja, CSS, JavaScript, imágenes y fotos de productos) y mantiene temporalmente las rutas `/backend/...php` para que el JavaScript existente siga comunicándose sin reescribir todas las llamadas a la vez. Esas rutas ahora las atiende Flask; no ejecutan PHP.

## Requisitos

- Python 3.10 o superior.
- Acceso a MongoDB Atlas y una base de datos con las colecciones que ya usa el proyecto.

## Instalación en Windows (PowerShell)

```powershell
cd ruta\CustomKnits-Python
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

En `.env`, configura `MONGODB_URI`, `MONGODB_DATABASE` y `FLASK_SECRET_KEY`. Usa los mismos datos de conexión de tu instalación anterior, pero no compartas el archivo `.env`.

Genera una clave de sesión aleatoria con:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copia el resultado en `FLASK_SECRET_KEY`.

## Ejecutar

```powershell
python app.py
```

Abre `http://127.0.0.1:8000/`.

## Funcionalidades migradas en esta primera versión

- Vistas de tienda, inicio de sesión, registro, administración e historial de pedidos.
- Registro e inicio de sesión con hash bcrypt compatible con hashes PHP `PASSWORD_DEFAULT` basados en bcrypt.
- Sesiones Flask y token CSRF.
- Catálogo público y administración de productos, incluida carga de imágenes y baja lógica (ocultar/eliminar del catálogo sin borrar el documento).
- Creación de pedidos recalculando precios desde MongoDB, historial del cliente, listado administrativo y actualización de estados.
- Lectura de modelos de Custom Knits Studio y cálculo de precios usando las colecciones `studio_modelos`, `studio_reglas_precio` y `studio_materiales`.

## Antes de publicar

Esta versión está preparada para pruebas locales, no para desplegar directamente en producción. Configura una clave secreta propia, HTTPS y `COOKIE_SECURE=true` al publicar. Verifica el rol del administrador en MongoDB. Prueba las rutas y los flujos de compra con una copia de la base de datos antes de sustituir el sitio PHP original.


## Diagnóstico seguro de MongoDB y usuarios existentes

Con el entorno virtual activado, ejecuta:

```powershell
python diagnostico_mongodb.py
```

El diagnóstico muestra el nombre de la base, las colecciones, el número de usuarios y los formatos de hash encontrados. No imprime correos, contraseñas, URI ni hashes completos. No modifica documentos ni crea usuarios.

La autenticación admite hashes bcrypt generados por PHP `password_hash()` (`$2y$`) y conserva la colección `usuarios` y el campo `contrasena_hash`.
