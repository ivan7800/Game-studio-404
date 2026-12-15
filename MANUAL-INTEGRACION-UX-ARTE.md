# GAME-STUDIO-404 — Simplicity RC1 integrada

## Una sola entrada
La aplicación nativa conserva las seis tareas: Nuevo videojuego, Mis proyectos, Estudio creativo, Equipo de IA, Auditar videojuego y Publicar videojuego. Guiado es el modo inicial; Profesional y Experto recuperan opciones completas. El asistente local sugiere rutas, no ejecuta agentes. ¿Cómo funciona? ofrece ayuda y recorridos de tres pasos. No se ha añadido una aplicación separada.

## Estudio creativo
1. Selecciona tu juego en la cartera.
2. Pulsa Estudio creativo → Abrir estudio artístico.
3. En el navegador local, comprueba el nombre del proyecto del escritorio. Se preselecciona solo una coincidencia exacta y única; si falta o hay varias, elige explícitamente la identidad artística o crea una nueva desde Definir estilo y personajes. No se escribe ni sincroniza automáticamente el catálogo del escritorio.
4. Define el estilo, prepara escenarios, capas, sprites o efectos y revisa recursos. Las herramientas adicionales están plegadas. Exporta el archivo original y registra su huella si lo necesitas. El inventario guarda metadatos, no archivos originales.
5. Exporta copias del inventario y de la identidad antes de cerrar o cambiar de navegador. Mantén el origen http://127.0.0.1:8765; el almacenamiento pertenece al perfil de ese navegador. Guarda los resultados antes de cerrar la aplicación nativa, que detiene su servidor artístico.

No se abre otro servidor si el puerto está ocupado. No se cambian puertos automáticamente para evitar aparentar pérdida de datos. El estudio artístico se abre en el navegador predeterminado (no está incrustado en Tk). Audio, diseño y gestión de agentes conservan sus pantallas originales. TEAM y SWARM no reciben una entrega automáticamente.

## Preparación
En un checkout de confianza, usa Python 3.11+ y Node 22/npm para preparar paquetes ya fijados:
```text
python docs/visual-prompt-engine/visual-engine/release/prepare.py
```
No usar --generate-locks en esta candidata. Sigue las instrucciones existentes para instalar y arrancar la aplicación de escritorio. Las dependencias se comprueban al abrir arte; no hay instalación silenciosa. El candidato Windows con opción de compilación --with-art incorpora las cuatro bibliotecas de navegador, sus manifiestos y textos de licencia desde npm ci, por lo que no necesita npm para abrir arte ya instalado. El instalador conserva la identidad base 3.2.0-alpha.2 durante aceptación: es candidato privado de integración, no release. Para crear su EXE desde un checkout preparado:
```text
python installer/build.py --with-art GAME-STUDIO-404-SIMPLICITY-RC1-Setup-x64.exe
```
Requiere Go para compilar; no ejecuta el instalador. No publicar ni firmar automáticamente.

## Evidencias de origen
- UX Alpha 2 600c730: cuatro workflows correctos, Quality 49624840145.
- ART RC1 23c541b: aceptación Windows/Ubuntu 49626454661 correcta; artefactos piloto NIGHT PATROL y locks disponibles. No certifica calidad artística humana.
- PR interno #20 fusionado exclusivamente hacia release/game-studio-404-simplicity-rc1, commit 35e3fbd. Comparación previa: 109 archivos artísticos y 41 archivos TEAM/UX sin solapamientos. Las ramas de origen permanecen intactas.
- La integración cambia GUI, entrada artística y empaquetado. Requiere nueva CI conjunta en ambas plataformas y verificación del instalador real. Aceptación física, estudio de usabilidad, validación de arte humano, firma digital y proveedores reales siguen pendientes. No GOLD ni publicación oficial.
