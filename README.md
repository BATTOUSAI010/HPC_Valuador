# HPC App – Generador de informes de tasación

Esta aplicación web en local replica y extiende la funcionalidad de generación de informes de tasación de plataformas como Valia, enfocándose en los distritos de Lima Top y Lima Moderna. Permite ingresar propiedades, extraer anuncios de los principales portales inmobiliarios, seleccionar comparables, calcular el valor de mercado con dos enfoques (comparativos y modelo ML) y generar informes profesionales.

## Requisitos previos

1. **Python ≥ 3.11**. Descargue e instale Python desde [python.org](https://www.python.org/downloads/) si no está instalado. Durante la instalación en Windows marque la opción *“Add Python to PATH”*.
2. **Git** (opcional, para clonar el repositorio). Puede instalarlo desde [git-scm.com](https://git-scm.com/downloads).
3. Un navegador moderno (Chrome, Firefox, Edge) para acceder al dashboard.

## Instalación paso a paso

Siga estos pasos como si no tuviera experiencia previa con sistemas. Todos los comandos se ejecutan en una terminal o consola.

### 1. Descargar el proyecto

Puede clonar este repositorio usando Git o descargar el código como archivo ZIP.

#### Opción A: clonar con Git

```bash
git clone https://github.com/su-usuario/hpc_app.git
cd hpc_app
```

#### Opción B: descargar ZIP

1. Haga clic en el botón **Code → Download ZIP** en la página del repositorio (o use el enlace proporcionado por su desarrollador).
2. Extraiga el ZIP en una carpeta de su elección.
3. Abra una terminal y vaya a la carpeta extraída:

```bash
cd ruta/del/zip-extraido/hpc_app
```

### 2. Crear un entorno virtual

Es recomendable crear un entorno virtual para aislar las dependencias de la aplicación:

```bash
python3 -m venv env

# En Windows:
env\Scripts\activate
# En macOS/Linux:
source env/bin/activate
```

Si todo ha salido bien, verá algo como `(env)` al inicio de la línea de comandos.

### 3. Instalar dependencias

Con el entorno virtual activado instale las dependencias usando `pip`:

```bash
pip install -r hpc_app/requirements.txt
```

Esto descargará e instalará las bibliotecas necesarias (Scrapy, pandas, Dash, SQLAlchemy, etc.). El proceso puede tardar unos minutos.

### 4. Configurar variables de entorno (opcional)

Por defecto la aplicación utiliza SQLite como base de datos local y guarda las fotos en la carpeta `media/`. Si desea personalizar estos valores cree un archivo `.env` en la raíz con variables como:

```
HPCS_DB_URL=postgresql+psycopg2://usuario:contraseña@localhost:5432/hpc_db
HPCS_MEDIA_ROOT=/ruta/a/media
HPCS_SCHEDULE_CRON=0 0 */15 * *
```

De lo contrario no necesita modificar nada.

### 5. Inicializar la base de datos

Antes de usar la aplicación cree la base de datos y las tablas ejecutando:

```bash
python -c "from hpc_app.db import init_db; init_db(); print('Base de datos inicializada')"
```

### 6. Ejecutar el scheduler (opcional)

Si desea que el sistema actualice automáticamente las listas de anuncios y recalcule las valoraciones cada 15 días, ejecute el scheduler en una terminal separada:

```bash
python -m hpc_app.scheduler
```

Esto iniciará un planificador que ejecuta el scraping de Urbania, Adondevivir y Properati y recalcula las valoraciones según la programación definida en `config.py`.

### 7. Lanzar el dashboard

Para abrir la aplicación web ejecute:

```bash
python -m hpc_app.dashboard.app
```

La consola mostrará una línea similar a:

```
Dash is running on http://127.0.0.1:8050/
```

Abra el enlace en su navegador. Aparecerá un formulario donde podrá:

1. Ingresar las características de un inmueble (dirección, distrito, área, dormitorios, baños, precio, etc.).
2. Subir fotos arrastrando los archivos o haciendo clic en el área de carga. Las fotos se guardarán en la carpeta `media/`.
3. Pulsar **Guardar Propiedad** para registrar la propiedad en la base de datos local.
4. Pulsar **Calcular Valor** para buscar comparables similares en la base de datos y mostrar una tabla de resultados.
5. Seleccionar hasta **5 comparables** en la tabla y luego hacer clic en **Generar Informe** para ver un resumen con el precio calculado por el modelo de máquina de aprendizaje y los rangos obtenidos de los comparables. Esta comparación se presentará en la sección inferior.

El informe se mostrará en pantalla. En una versión futura se podrá exportar como PDF mediante la biblioteca WeasyPrint.

### 8. Actualizar datos manualmente

Si prefiere ejecutar el scraping y las valoraciones manualmente sin el scheduler, puede hacerlo desde Python:

```bash
python -c "from hpc_app.scheduler import run_scrapers, run_valuations; run_scrapers(); run_valuations(); print('Datos actualizados')"
```

## Estructura del proyecto

```
hpc_app/
├── README.md               – este documento
├── requirements.txt        – lista de dependencias
└── hpc_app/                – paquete principal
    ├── config.py          – configuración global
    ├── db.py              – motor y creación de base de datos
    ├── models.py          – definiciones de tablas ORM
    ├── scraper/           – scrapers simulados para Urbania, Adondevivir y Properati
    ├── valuation/
    │   ├── comparables.py – lógica de comparables
    │   └── ml_model.py    – modelo hedónico sencillo
    ├── dashboard/
    │   └── app.py         – aplicación Dash con interfaz interactiva
    └── scheduler.py       – planificador de tareas ETL y valuación
```

## Notas finales

* La implementación de scraping aquí es una simulación. Para producción, deberá reemplazar las clases de `scraper/` por scrapers reales que extraigan datos de Urbania, Adondevivir y Properati respetando sus términos de servicio y la legislación vigente.
* La funcionalidad de exportar a PDF está planteada pero no implementada en detalle. WeasyPrint permite convertir la salida HTML del informe en un PDF imprimible.
* Si decide desplegar la aplicación en un servidor en línea, recuerde habilitar HTTPS, configurar variables de entorno seguras y proteger la base de datos con cifrado y autenticación robusta【737856559858915†L308-L319】【737856559858915†L338-L349】.

Esperamos que esta guía le permita instalar y utilizar la HPC App sin complicaciones. ¡Buena suerte con sus valoraciones!