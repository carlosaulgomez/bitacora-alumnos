# Bitácora de Alumnos

MVP local en Python para registrar bitácoras de observación conductual y pedagógica de alumnos/as de Pre-Kínder y Kínder. La aplicación permite cargar audios exportados manualmente desde WhatsApp, transcribirlos con Whisper local, revisar el texto, completar antecedentes pedagógicos y generar un PDF formal por alumno/a.

Esta primera versión no integra WhatsApp y no envía audios ni textos a servicios externos.

## Requisitos Previos

- Python 3.11 o superior.
- `ffmpeg` instalado en el sistema.
- Espacio local suficiente para audios, base de datos y modelos de transcripción.

## Instalación de Python

Descargue Python desde [python.org](https://www.python.org/downloads/) o use un gestor de paquetes de su sistema. Verifique la instalación:

```bash
python --version
```

En algunos sistemas el comando puede ser:

```bash
python3 --version
```

## Instalación de ffmpeg

macOS con Homebrew:

```bash
brew install ffmpeg
```

Windows con Chocolatey:

```bash
choco install ffmpeg
```

Windows con winget:

```bash
winget install Gyan.FFmpeg
```

Linux Ubuntu/Debian:

```bash
sudo apt update
sudo apt install ffmpeg
```

Verifique:

```bash
ffmpeg -version
```

## Instalación del Proyecto

Entre a la carpeta del proyecto:

```bash
cd bitacora-alumnos
```

Cree y active un entorno virtual:

```bash
python -m venv .venv
source .venv/bin/activate
```

En Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Instale dependencias:

```bash
pip install -r requirements.txt
```

Copie el archivo de configuración de ejemplo:

```bash
cp .env.example .env
```

Ejecute la aplicación:

```bash
streamlit run app.py
```

## Configuración de Transcripción Local

La app usa `faster-whisper` para transcribir localmente. Por defecto usa:

```env
WHISPER_MODEL_SIZE=base
WHISPER_LANGUAGE=es
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
```

Si desea usar un modelo ya descargado, indique su ruta:

```env
WHISPER_MODEL_PATH=/ruta/local/al/modelo
WHISPER_LOCAL_FILES_ONLY=true
```

Importante: la transcripción se realiza localmente. Si usa `WHISPER_MODEL_SIZE` con un nombre como `base` o `small`, la librería puede descargar el modelo la primera vez si no existe en caché. Esa descarga no envía audios ni textos, pero requiere internet. Para uso totalmente sin conexión, descargue el modelo previamente y configure `WHISPER_MODEL_PATH`.

## Flujo de Uso

1. Ingrese a **Alumnos** y registre un alumno/a.
2. Ingrese a **Nueva Bitácora**.
3. Seleccione alumno/a, fecha, hora, categoría y educadora responsable.
4. Cargue un audio exportado desde WhatsApp en formato `.ogg`, `.opus`, `.mp3`, `.m4a` o `.wav`.
5. Presione **Transcribir audio**.
6. Revise y edite la transcripción original.
7. Presione **Sugerir redacción pedagógica** y ajuste el texto final.
8. Complete conducta observada, intervención, resultado, seguimiento y observaciones.
9. Presione **Guardar bitácora**.
10. Presione **Generar PDF** y descargue el archivo.

## Estructura

```text
bitacora-alumnos/
├── app.py
├── requirements.txt
├── README.md
├── .env.example
├── data/
│   └── bitacoras.db
├── uploads/
│   └── audios/
├── outputs/
│   └── pdfs/
├── src/
│   ├── database.py
│   ├── transcriber.py
│   ├── pdf_generator.py
│   ├── text_formatter.py
│   ├── models.py
│   └── utils.py
└── templates/
    └── pdf_styles.py
```

La base de datos y carpetas necesarias se crean automáticamente al iniciar la aplicación.

## Privacidad y Seguridad

- Ejecute la aplicación localmente en un equipo autorizado por la institución.
- Proteja la carpeta `data/`, porque contiene la base SQLite.
- Proteja `uploads/` y `outputs/`, porque pueden contener audios y PDFs con información de niños/as.
- No comparta audios, transcripciones ni PDFs sin autorización.
- Revise siempre la transcripción antes de generar un PDF.
- No use esta herramienta para diagnósticos psicológicos, médicos ni etiquetas negativas.
- El lenguaje debe ser descriptivo, pedagógico y respetuoso.
- Elimine audios cuando ya no sean necesarios, según la política definida por la institución.

## Consideraciones Pedagógicas

La función de sugerencia de redacción aplica reglas simples de limpieza y formalización. No inventa información, no emite diagnósticos y evita etiquetas como “problemático”, “agresivo”, “malo” o “desobediente”. La educadora siempre debe revisar y editar el texto final.

## Próximas Mejoras Sugeridas

- Edición de alumnos/as existentes.
- Actualización de bitácoras guardadas.
- Exportación de historial a Excel.
- Panel de búsqueda avanzada.
- Gestión de usuarios locales.
- Política automática de eliminación o archivado de audios.
- Plantillas institucionales configurables para PDF.
