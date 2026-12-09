# OMEGA 3.0 RC2 — Unified Project Exchange (candidata)

En Motor nativo Rust → Convertir mapa a Rust, selecciona un mapa JSON de World Builder o level-export.json, y un proyecto JSON nuevo. No requiere Cargo ni un motor instalado. El original y el repositorio no se modifican. Valida después el JSON mediante el bridge de RC1 y abre manualmente una copia en el editor según el manual RC1.

CLI: python native_project_exchange.py level-export.json native-project.json
Para aceptar adaptaciones: añade --allow-adaptation. La interfaz solicita consentimiento por separado.

## Alcance
Solo Explorer 3D, mapa independiente sin GDD, 5–48 casillas por eje, perímetro cerrado, máximo 512 entidades. Cada celda mide 2 unidades; X del mapa pasa a X de Rust y Y a Z. Los muros/agua se combinan en tramos horizontales sin invadir suelos. Un suelo común sostiene la escena. El título tiene el límite Rust de 128 bytes UTF-8.

- Inicio → Player; salida sin destino → Exit.
- Muros → sólidos. Puertas → pasos abiertos, agua → bloques sólidos azules.
- Enemigos → IA genérica, no perfiles de combate; hasta 32 agentes y cuatro puntos de patrulla por agente (offsets <=20).
- Objetos → reliquias obligatorias para finalizar; no se conserva inventario.
- Jefes, checkpoints, GDD vinculado y salidas con destinos: rechazados, no descartados silenciosamente.
- Mapas mayores, inválidos o incomunicados: rechazados.

Se recalcula topología y huella del mapa; no se confía en el campo validation de una exportación. El resultado contiene hashes, advertencias y estado CONVERTED_UNVERIFIED. La conversión no constituye una validación de Rust, ni prueba de jugabilidad. No migra juegos web existentes. No existe conversión inversa ni importación multiescena en esta fase. Revisa las pérdidas antes de aceptar. No distribuye Rust ni sus dependencias.
