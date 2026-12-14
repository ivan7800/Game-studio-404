# REGRESSION-404 — fase 4

Compara dos report.json de Playtest con escenarios QA-404 idénticos. No ejecuta juegos ni modifica repositorios.

    python omega_regression.py ruta/baseline/report.json ruta/candidato/report.json
    python -m unittest discover -s tests -p test_omega_regression.py -v

Requiere mismo proyecto, entrada, carpeta y huella del plan; comprueba coherencia de pasos, estados, commits, hashes de build y estabilidad declarada del checkout.
NO_REGRESSION_OBSERVED: ambos pasan el escenario; no certifica el resto del juego.
REGRESSION_SUSPECTED: baseline pasa y candidato distinto falla; repetir en entorno equivalente antes de confirmar causa.
REPEATABILITY_FAILURE: mismo build, resultados distintos.
IMPROVEMENT_OBSERVED: baseline falla y candidato pasa; no sustituye aceptación.
BASELINE_NOT_PASSING: ambos fallan.
INCONCLUSIVE: identidad inestable, dependencias bloqueadas, ejecución inconclusa o mismo commit con diferente build.
INVALID: informe incoherente o no comparable.
Salida 0 solo para NO_REGRESSION_OBSERVED, 1 otros resultados válidos, 2 inválido.
No verifica firma, procedencia de los informes, hashes de capturas, hardware/versión del navegador, ni igualdad visual o rendimiento. Conservar evidencia original y repetir bajo condiciones controladas. No autoriza Publisher ni GOLD.

## Corrección de integración

Quality del commit b263118 falló en Linux y Windows. Linux declaró 596/597. Se detectó una omisión comprobable: tests/test_omega_release.py exige que todos los test_omega_*.py estén en el inventario explícito del instalador, pero faltaba test_omega_qa.py. Se incorporan los módulos y tests de las fases 2–4 y sus manuales al inventario. Hipótesis causal pendiente de confirmación por CI; no se elimina ni relaja ninguna prueba.
