# Unified Intelligence & Narrative Studio — OMEGA 3.0 RC5

Motor nativo Rust → Estudio IA y narrativa. Elige un proyecto Rust JSON schema 1 y una escena. Selecciona una entidad Enemy, añade perfil Sentinel, Hunter, Creature o Civilian y edita el parche JSON. Los valores iniciales coinciden con intelligence.rs; overrides permite cambiar detección, velocidades, memoria, daño, intervalo, patrulla y social (neutral, faction, hearing, radio). Las patrullas son offsets X,Z, máximo cuatro puntos y ±20 unidades; en 2D Z=0. Hasta 32 agentes avanzados.

Plantilla diálogo convierte el Enemy seleccionado en NPC neutral estacionario y genera una conversación con aceptar/rechazar. Objetivo desde GDD importa literalmente el objetivo de una revisión validada del nivel seleccionado (hasta 100 bytes), con SHA-256 mostrado. No importa campañas, enemigos del GDD ni misiones completas. Aceptar la plantilla marca la flag como activa, no verifica que se haya realizado una tarea real.

El parche schema game-studio-404/native-narrative/v1 tiene agents, talks, objectives, rules y exit_flag. Los agentes sustituyen el perfil de las entidades indicadas; conversaciones, objetivos y reglas se añaden sin borrar las anteriores. No se permite añadir una segunda conversación al mismo NPC ni convertir en hostil un NPC que conserve conversación. exit_flag null conserva la condición de salida; una condición existente diferente no se sustituye. Flags 0–15 compartidas con la lógica existente; revisa conflictos.

- talks: {npc, nodes:[{text, choices:[{label,next,requires,grant}]}]}. next null termina, índices desde 0; requires/grant null desactivados. 8 conversaciones, 8 nodos y 3 respuestas por nodo.
- objectives: {title,flag}, hasta 8.
- rules: {event:{"Collect":ID},requires:null,once:true,action:{"Open":ID}}. Enter/Exit solo para Decoration con body.trigger; Collect solo Relic. Open requiere sólido estático; Health entero -100..100; Flag {"slot":0,"value":true}; Message texto <=160 bytes. Máximo 64 reglas. No scripts.
- Los textos tienen límites UTF-8 del motor y no admiten controles. Se avisa de nodos inaccesibles sin condiciones y conversaciones sin cierre; no se simula la satisfacibilidad de flags, la línea de visión, la navegación ni la ejecución de eventos.

Validar parche comprueba estructura y referencias de IA, narrativa y lógica de la escena seleccionada. Exportar variante revalida el hash del original y crea un JSON nuevo sin sobrescribir. No cambia el repositorio ni el proyecto original. Valida el proyecto completo después con el bridge RC1; prueba en Rust compilado. No incluye ni publica Rust, no cambia el instalador publicado y no certifica jugabilidad.
