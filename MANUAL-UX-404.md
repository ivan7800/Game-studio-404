# UX-404 — Simplicity Edition · Alpha 2

La interfaz nativa existente tiene una entrada por tareas, no un nuevo motor ni otro catálogo. Basada en TEAM-404 Alpha 2, commit 4b6a5849370f5f53e10da4099cd2373cec08afb5. No incluye ni modifica ART DEPARTMENT RC1 (PR #18); coordinar integración posterior tras aceptación de ambos.

## Primeros cinco minutos

1. Arranca GAME STUDIO 404 desde el checkout de esta rama con el entorno ya preparado según README. No instales ni actualices proveedores para aprender la interfaz.
2. En Inicio elige una de las seis tareas. Nuevo videojuego usa el asistente de creación existente; Mis proyectos permite elegir la copia local.
3. Selecciona un proyecto antes de abrir una tarea que lo requiera. El panel siempre muestra el contexto del proyecto activo.
4. Si tienes dudas, pulsa **¿Cómo funciona?**: cada uno de los 19 módulos tiene una guía breve y enlaces a herramientas relacionadas.
5. Pulsa **Asistente de estudio** y escribe, por ejemplo, "Mejorar criaturas, niebla y escenarios". Revisa las sugerencias y abre el módulo elegido. Este orientador local usa reglas de palabras clave, no un LLM, no ejecuta agentes y no edita archivos.

## Las seis tareas

| Tarea | Qué hacer primero | Siguiente paso |
|---|---|---|
| Nuevo videojuego | Abrir asistente y definir propuesta | Revisar plantilla y probar localmente |
| Mis proyectos | Seleccionar, añadir o clonar | Comprobar estado Git |
| Estudio creativo | Crear brief artístico | Desde Ayuda, abrir biblioteca, mundos o sonido |
| Equipo de IA | Seleccionar proyecto y abrir TEAM | Preparar un encargo y autorizar ejecuciones explícitamente |
| Auditar videojuego | Abrir Production Readiness o Quality Gate | Corregir bloqueos y repetir pruebas |
| Publicar videojuego | Abrir GitHub Publisher | Revisar plan, evidencias y autorización |

## Recorridos interactivos

En cualquier pantalla pulsa **¿Cómo funciona? → Recorrido paso a paso**. Elige uno de los seis objetivos o la ayuda de la herramienta actual. Cada paso indica qué hacer, qué debes comprobar y un acceso a la pantalla original. Anterior/Siguiente permiten avanzar o retroceder; no se marca ninguna prueba como superada. El recorrido permanece disponible para consultar mientras trabajas, salvo cuando se abre el asistente de creación existente. No ejecuta operaciones por ti ni sustituye las confirmaciones.

## Modos de trabajo

- Guiado (predeterminado en cada arranque): oculta árbol de herramientas y muestra acciones recomendadas. El botón Ver todas las opciones de esta pantalla recupera todas las acciones originales sin cambiar datos. Inicio, asistente y ayuda siguen disponibles.
- Profesional: árbol de módulos agrupado y acciones completas, con grupos inicialmente plegados salvo el módulo activo.
- Experto: árbol desplegado, acciones completas y diagnóstico técnico en Inicio.
- Ctrl+K: buscador anterior, sigue encontrando acciones ocultas y las muestra para navegar; no ejecuta la acción.
- Los modos son de sesión. No se modifica la configuración existente ni se escribe una nueva preferencia.

## Ejemplo: mejorar NIGHT PATROL-404

Seleccionar el proyecto local en cartera. Escribir "Mejorar criaturas, niebla, escenarios y misiones" en el asistente. Revisar sugerencias de Estudio multimedia y Diseño de juego. Abrir la herramienta elegida y preparar su borrador. Usar Auditar videojuego antes de considerar una entrega. No hay automatización de esta cadena ni acceso al nuevo Visual Engine RC1 en esta rama.

## QA y límites

Pruebas unitarias de seis accesos, cobertura de ayudas, recomendaciones en español, opciones avanzadas recuperables y modos. El smoke Tk existente se amplía con inicio guiado, asistente, navegación, alternancia de acciones y modo experto, conservando las pruebas anteriores. Los resultados nuevos dependen de CI; no afirmar aceptación sin ejecución. Revisión humana y prueba de comprensión con principiantes, accesibilidad, pantallas pequeñas, validación humana de los nuevos recorridos y tutoriales específicos de controles, integración futura de RC1 y nuevo instalador pendientes. Ningún agente o publicación se ejecuta por cambiar de modo o pedir orientación. No se ha modificado main, TEAM original, ART RC1 ni el instalador publicado.

Alpha 1: los cuatro workflows del commit f6b1e97 superados, incluidos Quality Windows/Ubuntu y smoke Tk Linux (49609356972). Alpha 2: añadidos seis recorridos de tres pasos, ayuda interactiva para cada módulo y pruebas de navegación. La nueva CI está pendiente; avanzar no acredita haber realizado una tarea. No se ha integrado ART RC1.
